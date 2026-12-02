"""FFmpeg detection, command construction and media checks."""

from dataclasses import dataclass, replace
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

from .model import ANIMATIONS, BASE, CODECS, ENCODING_PRESETS, integer, rate

WINDOW_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


@dataclass(frozen=True)
class Tools:
    ffmpeg: str
    ffprobe: str


def tool_pair(manual=""):
    suffix = ".exe" if os.name == "nt" else ""
    frozen = getattr(sys, "frozen", False)
    project = Path(sys.executable).parent if frozen else Path(__file__).resolve().parents[1]
    locations = [project, project / "bin", project / "ffmpeg" / "bin"]
    if frozen:
        locations.append(Path(sys._MEIPASS) / "bin")
    candidates = [folder / f"ffmpeg{suffix}"
                  for folder in locations]
    if manual:
        selected = Path(manual).expanduser()
        candidates.insert(0, selected / f"ffmpeg{suffix}" if selected.is_dir() else selected)
    ffmpeg_on_path, probe_on_path = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if ffmpeg_on_path:
        candidates.append(Path(ffmpeg_on_path))
    for program in candidates:
        if program.is_file():
            probe_path = program.with_name("ffprobe" + suffix)
            if not probe_path.is_file() and probe_on_path:
                probe_path = Path(probe_on_path)
            if probe_path.is_file():
                return Tools(str(program.resolve()), str(probe_path.resolve()))
    raise FileNotFoundError("Install FFmpeg and FFprobe, or select ffmpeg.exe under Resources.")


def capture(args, timeout=30):
    try:
        result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True,
                                encoding="utf-8", errors="replace", timeout=timeout,
                                creationflags=WINDOW_FLAGS, check=False)
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"{Path(args[0]).name} timed out.") from error
    if result.returncode:
        raise RuntimeError(result.stderr.strip()[-4000:] or f"{Path(args[0]).name} failed.")
    return result.stdout


@lru_cache(maxsize=8)
def encoders(executable, modified=0):
    listing = capture([executable, "-hide_banner", "-encoders"])
    return set(re.findall(r"^\s*[VAS][A-Z.]{5}\s+([^=\s]+)", listing, re.MULTILINE))


def encoder_candidates(settings, available):
    requested = CODECS[settings.format][settings.codec]
    options = [requested, *CODECS[settings.format].values()]
    compatible = [codec for codec in options if codec in available]
    if not compatible:
        raise RuntimeError(f"FFmpeg has no compatible {settings.format.upper()} encoder.")
    amf = {"libx264": "h264_amf", "libx265": "hevc_amf"}.get(requested)
    return [amf, compatible[0]] if settings.hardware and amf in available else [compatible[0]]


def base_command(tools, settings):
    threads = str(settings.filtering_threads)
    return [tools.ffmpeg, "-hide_banner", "-loglevel", "warning", "-nostdin", "-y",
            "-filter_threads", threads, "-filter_complex_threads", threads,
            "-stats_period", "0.5", "-progress", "pipe:1", "-nostats"]


def input_pipe(settings, dimensions):
    pixel = "rgba" if settings.transparency and settings.format in ANIMATIONS else "rgb24"
    return ["-f", "rawvideo", "-pixel_format", pixel, "-video_size",
            f"{dimensions[0]}x{dimensions[1]}", "-framerate", str(rate(settings.fps)),
            "-i", "pipe:0"]


def palette_command(tools, settings, dimensions, palette, frames):
    stride = max(1, frames // 120)
    filters = (
        f"select=not(mod(n\\,{stride})),scale=w='min(320,iw)':h=-1:flags=fast_bilinear,"
        "lutrgb=r=floor(val/8)*8:g=floor(val/8)*8:b=floor(val/8)*8,"
        f"palettegen=max_colors={settings.palette}:reserve_transparent={int(settings.transparency)}"
    )
    return [*base_command(tools, settings), *input_pipe(settings, dimensions), "-vf", filters,
            "-frames:v", "1", "-threads:v", "1", "-update", "1", str(palette)]


def audio_arguments(settings, path, duration, pretrimmed=False, available_duration=None):
    if path is None:
        return [], []
    args = ["-stream_loop", "-1"] if settings.audio_loop else []
    if not pretrimmed and float(settings.audio_start):
        args += ["-ss", settings.audio_start]
    args += ["-protocol_whitelist", "file,pipe", "-i", str(path)]
    usable = duration
    if not settings.audio_loop and available_duration is not None:
        usable = min(usable, available_duration)
    if not pretrimmed and settings.audio_end:
        usable = min(usable, float(settings.audio_end) - float(settings.audio_start))
    filters = [f"atrim=duration={usable:.9f}", "asetpts=PTS-STARTPTS",
               f"volume={settings.audio_volume}"]
    fade_in, fade_out = (min(usable, float(value)) for value in
                         (settings.audio_fade_in, settings.audio_fade_out))
    if fade_in:
        filters.append(f"afade=t=in:st=0:d={fade_in:.9f}")
    if fade_out:
        filters.append(f"afade=t=out:st={usable - fade_out:.9f}:d={fade_out:.9f}")
    filters += ["apad", f"atrim=duration={duration:.9f}"]
    codec = {"webm": "libopus", "avi": "pcm_s16le"}.get(settings.format, "aac")
    return args, ["-map", "1:a:0", "-af", ",".join(filters), "-c:a", codec]


def encoder_settings(settings, encoder):
    if encoder == CODECS[settings.format][settings.codec] or settings.format in ANIMATIONS:
        return settings
    updates = {}
    if encoder in {"libx264", "libx265"} and settings.preset not in ENCODING_PRESETS:
        updates["preset"] = BASE.preset
    if not settings.bitrate:
        if encoder in {"libx264", "libx265", "libvpx", "libvpx-vp9", "h264_amf", "hevc_amf"}:
            field, limit = "crf", 63
        else:
            field, limit = "quality", 100
        try:
            integer(getattr(settings, field), field, 0, limit)
        except ValueError:
            updates[field] = getattr(BASE, field)
    return replace(settings, **updates) if updates else settings


def output_command(tools, settings, dimensions, output, encoder, duration, *,
                   palette=None, audio=None, pretrimmed=False, metadata=None,
                   available_audio=None, tracks=()):
    settings = encoder_settings(settings, encoder)
    command = base_command(tools, settings) + input_pipe(settings, dimensions)
    if tracks and settings.format not in ANIMATIONS:
        from .audio import mix_arguments

        audio_in, audio_out = mix_arguments(tracks, duration)
        if audio_out:
            codec = {"webm": "libopus", "avi": "pcm_s16le"}.get(settings.format, "aac")
            audio_out += ["-c:a", codec]
            if settings.format != "avi":
                audio_out += ["-b:a", "128k"]
    else:
        audio_in, audio_out = audio_arguments(settings, audio, duration, pretrimmed, available_audio)
    pixel = settings.pixel_format if settings.pixel_format != "Auto" else "yuv420p"
    if palette is not None:
        command += ["-i", str(palette), "-filter_complex",
                    f"[0:v][1:v]paletteuse=dither={settings.dither}:diff_mode=rectangle[v]",
                    "-map", "[v]"]
    else:
        command += audio_in + ["-map", "0:v:0"]
    command += [*audio_out, "-t", f"{duration:.9f}"] if audio_out else ["-an"]
    command += ["-map_metadata", "-1", "-map_chapters", "-1"]
    for key, value in (metadata or {}).items():
        command += ["-metadata", f"{key}={value}"]
    command += ["-c:v", encoder, "-threads:v", str(settings.encoding_threads)]
    if settings.format not in ANIMATIONS:
        constraints = {"mjpeg": "yuvj420p", "mpeg4": "yuv420p", "libvpx": "yuv420p",
                       "h264_amf": "yuv420p", "hevc_amf": "yuv420p"}
        command += ["-pix_fmt", constraints.get(encoder, pixel)]
        if encoder in {"libx264", "libx265"}:
            command += ["-preset", settings.preset]
            if not settings.bitrate:
                command += ["-crf", str(min(51, int(settings.crf)))]
            if encoder == "libx264":
                command += ["-x264-params", "rc-lookahead=10:sync-lookahead=2"]
            if encoder == "libx265":
                command += ["-x265-params",
                            f"pools={settings.encoding_threads}:frame-threads=1:rc-lookahead=10"]
        elif encoder in {"libvpx", "libvpx-vp9"}:
            command += ["-deadline", "good", "-cpu-used", "3", "-lag-in-frames", "8"]
            if not settings.bitrate:
                command += ["-crf", settings.crf]
                if encoder == "libvpx-vp9":
                    command += ["-b:v", "0"]
        elif encoder.endswith("_amf"):
            command += ["-quality", "speed" if settings.mode == "Eco" else "balanced"]
            if not settings.bitrate:
                qp = str(min(51, int(settings.crf)))
                command += ["-rc", "cqp", "-qp_i", qp, "-qp_p", qp]
        elif not settings.bitrate:
            command += ["-q:v", str(2 + round((100 - int(settings.quality)) * 29 / 100))]
        if settings.bitrate:
            command += ["-b:v", f"{settings.bitrate}k"]
        if settings.format in {"mp4", "mov"}:
            command += ["-movflags", "+faststart"]
            if encoder in {"libx265", "hevc_amf"}:
                command += ["-tag:v", "hvc1"]
    elif settings.format == "gif":
        loop = {"Infinite": "0", "Finite": settings.loop_count, "No loop": "-1"}
        command += ["-loop", loop[settings.loop_mode],
                    "-final_delay", str(max(1, round(100 / float(rate(settings.fps)))))]
        if int(settings.compression) < 2:
            command += ["-gifflags", "0"]
    elif settings.format == "webp":
        loop = {"Infinite": "0", "Finite": settings.loop_count, "No loop": "1"}
        command += ["-loop", loop[settings.loop_mode], "-quality", settings.quality,
                    "-compression_level", str(min(6, int(settings.compression)))]
        if settings.transparency or settings.pixel_format in {"rgb24", "rgba"}:
            command += ["-pix_fmt", "bgra"]
        elif settings.pixel_format != "Auto":
            command += ["-pix_fmt", pixel]
    elif settings.format == "apng":
        plays = {"Infinite": "0", "Finite": settings.loop_count, "No loop": "1"}
        rgb = "rgba" if settings.transparency else "rgb24"
        command += ["-plays", plays[settings.loop_mode], "-pix_fmt",
                    rgb if settings.pixel_format == "Auto" else pixel,
                    "-compression_level", settings.compression,
                    "-final_delay", str(1 / rate(settings.fps))]
    return command + [str(output)]


def probe(tools, path, count_frames=False, timeout=300):
    options = ["-count_frames"] if count_frames else []
    return json.loads(capture([tools.ffprobe, "-v", "error", *options, "-show_streams",
                               "-show_format", "-of", "json", "-protocol_whitelist",
                               "file,pipe", str(path)], timeout=timeout))


def webp_structure(path):
    """Verify RIFF chunk boundaries and animated frame headers with constant memory."""
    frames, duration, static = 0, 0, False
    width = height = None
    with path.open("rb") as handle:
        header = handle.read(12)
        if len(header) != 12 or header[:4] != b"RIFF" or header[8:] != b"WEBP":
            raise RuntimeError("The output is not a WebP file.")
        limit = struct.unpack_from("<I", header, 4)[0] + 8
        if limit != path.stat().st_size:
            raise RuntimeError("The WebP has an incomplete RIFF payload.")
        while handle.tell() + 8 <= limit:
            tag, length = struct.unpack("<4sI", handle.read(8))
            end = handle.tell() + length + length % 2
            if end > limit:
                raise RuntimeError("The WebP contains an incomplete chunk.")
            if tag == b"VP8X" and length >= 10:
                payload = handle.read(10)
                width = int.from_bytes(payload[4:7], "little") + 1
                height = int.from_bytes(payload[7:10], "little") + 1
            elif tag == b"ANMF" and length >= 16:
                duration += int.from_bytes(handle.read(16)[12:15], "little")
                frames += 1
            elif tag in {b"VP8 ", b"VP8L"}:
                static = True
            handle.seek(end)
    if not frames and not static:
        raise RuntimeError("The WebP contains no image frames.")
    return {"width": width, "height": height, "frames": frames or 1,
            "duration": duration / 1000 if frames else None}


def verify(tools, output, dimensions, expected_frames):
    if not output.is_file() or not output.stat().st_size:
        raise RuntimeError("FFmpeg produced an empty file.")
    if output.suffix == ".webp":
        riff = webp_structure(output)
        if riff["width"] is not None and (riff["width"], riff["height"]) != dimensions:
            raise RuntimeError("The WebP has unexpected dimensions.")
        if riff["frames"] < 2 and expected_frames > 1 and riff["duration"] is None:
            raise RuntimeError("The WebP is missing animated frames.")
        if riff["duration"] is not None:
            return {"webp": riff}
    data = probe(tools, output)
    video = next((stream for stream in data.get("streams", [])
                  if stream.get("codec_type") == "video"), None)
    if video is None or (video.get("width"), video.get("height")) != dimensions:
        raise RuntimeError("FFprobe could not verify a video stream with the expected dimensions.")
    reported = video.get("nb_frames")
    if reported and str(reported).isdigit() and int(reported) != expected_frames:
        raise RuntimeError(f"FFprobe reports {reported} frames. Expected {expected_frames}.")
    return data
