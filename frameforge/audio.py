"""Local track validation, a shared export/audition mix and bounded beat analysis."""

from array import array
from dataclasses import dataclass, replace
import math
from pathlib import Path
import shutil
import subprocess
import sys

from .media import path_key
from .model import ANIMATIONS, number


@dataclass(frozen=True)
class Track:
    label: str
    path: Path
    offset: str
    volume: str
    start: str
    end: str
    loop: bool
    fade_in: str
    fade_out: str
    available: float | None = None

    def validate(self):
        for name, limit in (("offset", 86400), ("start", 86400), ("volume", 10),
                            ("fade_in", 3600), ("fade_out", 3600)):
            number(getattr(self, name), f"{self.label} {name.replace('_', ' ')}", 0, limit)
        if self.end:
            number(self.end, f"{self.label} trim end", float(self.start) + 0.001, 86400)


def tracks_for(settings):
    tracks = []
    for key, label in (("audio", "Music"), ("narration", "Narration")):
        value = getattr(settings, key)
        if value and not getattr(settings, f"{key}_muted"):
            options = (getattr(settings, f"{key}_{name}") for name in (
                "offset", "volume", "start", "end", "loop", "fade_in", "fade_out"))
            tracks.append(Track(label, Path(value).expanduser().absolute(), *options))
    return tracks


def protect_audio(settings, output):
    for value in (settings.audio, settings.narration):
        if value:
            path = Path(value).expanduser().absolute()
            if path_key(path) == path_key(output) or (
                    output.exists() and path.exists() and path.samefile(output)):
                raise ValueError("The destination is an audio input.")


def probe_track(tools, track):
    from .ffmpeg import probe

    track.validate()
    if not track.path.is_file():
        raise ValueError(f"{track.label} file is missing. Browse for a local audio file or mute it.")
    try:
        info = probe(tools, track.path, timeout=20)
    except RuntimeError as error:
        raise ValueError(f"Unable to read the {track.label.lower()} file. Choose another file or mute it.") from error
    stream = next((item for item in info.get("streams", ()) if item.get("codec_type") == "audio"), None)
    if stream is None:
        raise ValueError(f"{track.label} needs a file with a readable audio stream.")
    for reported in (stream.get("duration"), info.get("format", {}).get("duration")):
        try:
            seconds = float(reported)
        except (ValueError, TypeError):
            continue
        if math.isfinite(seconds) and seconds > 0:
            start = float(track.start)
            if start >= seconds or (track.end and float(track.end) > seconds + 0.005):
                raise ValueError(f"{track.label} trim must stay within the {seconds:.3f}s source.")
            return replace(track, available=min(seconds, float(track.end or seconds)) - start)
    return replace(track, available=float(track.end) - float(track.start)) if track.end else track


def prepare_tracks(tools, settings, working, run, duration):
    from .ffmpeg import base_command

    if settings.audio_remove or settings.format in ANIMATIONS:
        return []
    tracks = []
    for index, original in enumerate(tracks_for(settings)):
        track = probe_track(tools, original)
        window = duration - float(track.offset)
        if window > 0 and track.loop and (float(track.start) or track.end):
            clip = working / f"loop-{index}.mka"
            clip_length = min(window, track.available) if track.available is not None else window
            if clip_length * 192000 + 16 * 1024**2 > shutil.disk_usage(working).free:
                raise OSError(f"Free destination space for the {track.label.lower()} loop clip.")
            command = [*base_command(tools, settings), "-ss", track.start,
                       "-protocol_whitelist", "file,pipe", "-i", str(track.path), "-map", "0:a:0"]
            run([*command, "-t", f"{clip_length:.9f}", "-ac", "2", "-ar", "48000",
                 "-sample_fmt", "s16", "-c:a", "flac", str(clip)])
            track = replace(track, path=clip, start="0", end="")
        tracks.append(track)
    return tracks


def mix_arguments(tracks, duration, first_input=1, seek=0, listen=None):
    inputs, filters, labels = [], [], []
    for track in tracks:
        offset = float(track.offset)
        usable = duration - offset
        if not track.loop and track.available is not None:
            usable = min(usable, track.available)
        if usable <= 0:
            continue
        index = first_input + len(labels)
        if track.loop:
            inputs += ["-stream_loop", "-1"]
        if float(track.start):
            inputs += ["-ss", track.start]
        inputs += ["-protocol_whitelist", "file,pipe", "-i", str(track.path)]
        chain = [f"atrim=duration={usable:.9f}", "asetpts=PTS-STARTPTS",
                 "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo",
                 f"volume={track.volume}"]
        for fade_type, value in (("in", track.fade_in), ("out", track.fade_out)):
            fade = min(float(value), usable)
            if fade:
                start = 0 if fade_type == "in" else usable - fade
                chain.append(f"afade=t={fade_type}:st={start:.9f}:d={fade:.9f}")
        stream = f"[{index}:a:0]" + ",".join(chain)
        if offset:
            # Concatenate generated silence so long offsets need no delay buffer.
            gap, audible = f"[gap{index}]", f"[audio{index}]"
            filters.append(f"anullsrc=r=48000:cl=stereo,atrim=end_sample={round(offset * 48000)}{gap}")
            filters.append(stream + audible)
            stream = f"{gap}{audible}concat=n=2:v=0:a=1"
        label = f"[track{index}]"
        filters.append(f"{stream},apad,atrim=duration={duration:.9f}{label}")
        labels.append(label)
    if not tracks:
        return [], []
    if labels:
        limiter = "alimiter=limit=0.95:level=false:latency=true"
        output = f"amix=inputs={len(labels)}:duration=first:normalize=1,{limiter}"
    else:
        output = f"anullsrc=r=48000:cl=stereo,atrim=duration={duration:.9f}"
    if listen is not None:
        output += f",atrim=start={seek:.9f}:duration={listen:.9f},asetpts=PTS-STARTPTS"
    filters.append("".join(labels) + output + "[mix]")
    return inputs, ["-filter_complex", ";".join(filters), "-map", "[mix]"]


def estimated_audio_kbps(settings):
    if settings.format in ANIMATIONS or settings.audio_remove or not tracks_for(settings):
        return 0
    return 1536 if settings.format == "avi" else 128


@dataclass(frozen=True)
class Beats:
    bpm: float
    interval: float
    first: float
    confidence: float


def detect_beats(envelope, step=0.01):
    novelty = [max(0, second - first) for first, second in zip(envelope, envelope[1:])]
    peak = max(novelty, default=0)
    pulses = [index for index in range(1, len(novelty) - 1)
              if novelty[index] > max(125, peak * 0.3) and
              novelty[index] > novelty[index - 1] and novelty[index] >= novelty[index + 1]]
    onsets = []
    for index in pulses:
        if not onsets or index - onsets[-1] >= 0.24 / step:
            onsets.append(index)
    gaps = [second - first for first, second in zip(onsets, onsets[1:])]
    valid = sorted(gap for gap in gaps if 0.27 <= gap * step <= 1.2)
    if len(valid) < 5:
        raise ValueError("Insufficient beat confidence. Try a longer clip with a steady rhythm.")
    interval = valid[len(valid) // 2]
    matching = sum(abs(gap - interval) <= max(2, interval * 0.07) for gap in gaps)
    confidence = matching / len(gaps)
    if confidence < 0.65:
        raise ValueError("Insufficient beat confidence. Try a steady, clearly accented passage.")
    seconds = interval * step
    return Beats(60 / seconds, seconds, (onsets[0] + 1) * step, confidence)


def analyze_beats(tools, track, control):
    from .ffmpeg import WINDOW_FLAGS

    control.check()
    track = probe_track(tools, track)
    seconds = min(track.available if track.available is not None else 180, 180)
    command = [tools.ffmpeg, "-v", "error", "-nostdin", "-ss", track.start,
               "-protocol_whitelist", "file,pipe", "-i", str(track.path), "-map", "0:a:0",
               "-t", str(seconds), "-ac", "1", "-ar", "8000", "-f", "s16le", "pipe:1"]
    control.check()
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          stdin=subprocess.DEVNULL, creationflags=WINDOW_FLAGS) as process:
        control.attach(process)
        envelope = []
        try:
            while data := process.stdout.read(160):
                control.check()
                values = array("h", data)
                if sys.byteorder != "little":
                    values.byteswap()
                envelope.append(math.sqrt(sum(value * value for value in values) / len(values)))
            control.check()
            if process.wait():
                raise ValueError("FFmpeg could not decode the selected beat-analysis region.")
        finally:
            if process.poll() is None:
                process.kill()
            control.detach(process)
    return detect_beats(envelope)


def audition_clip(tools, settings, folder, frames, frame, fps, control):
    from .encoder import execute
    from .ffmpeg import base_command

    duration, seek = frames / fps, frame / fps
    end = min(frames, frame + max(1, round(15 * fps)))
    tracks = prepare_tracks(tools, settings, folder, lambda args: execute(args, settings, control), duration)
    inputs, mix = mix_arguments(tracks, duration, first_input=0, seek=seek, listen=(end - frame) / fps)
    if not mix:
        raise ValueError("Enable an audio track to audition the mix.")
    path = folder / "audition.wav"
    command = [*base_command(tools, settings), *inputs, *mix, "-c:a", "pcm_s16le", str(path)]
    execute(command, settings, control)
    return path, frame, end
