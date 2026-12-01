"""Streaming export worker and cancellation-safe publication."""

from collections import deque
from dataclasses import dataclass, replace
import logging
import math
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from .ffmpeg import (WINDOW_FLAGS, base_command, encoder_candidates, encoders,
                     output_command, palette_command, probe, verify)
from .model import ANIMATIONS, CODECS, check_destination, estimate, rate, sequence_order, timeline
from .resources import MIB, sample, set_priority


class Cancelled(RuntimeError):
    pass


@dataclass(frozen=True)
class Progress:
    stage: str
    fraction: float = 0
    images: int = 0
    total_images: int = 0
    elapsed: float = 0
    speed: str = ""
    fps: str = ""
    bytes_written: int = 0
    detail: str = ""


@dataclass(frozen=True)
class Result:
    output: Path
    encoder: str
    frames: int
    seconds: float
    skipped: tuple
    probe_data: dict


class Control:
    def __init__(self):
        self.event = threading.Event()
        self.lock = threading.Lock()
        self.process = None

    @property
    def pid(self):
        with self.lock:
            return self.process.pid if self.process else None

    def cancel(self):
        with self.lock:
            self.event.set()
            if self.process is not None:
                terminate(self.process)

    def check(self):
        if self.event.is_set():
            raise Cancelled("Export cancelled.")

    def attach(self, process):
        with self.lock:
            self.process = process
            if self.event.is_set():
                terminate(process)

    def detach(self, process):
        with self.lock:
            if self.process is process:
                self.process = None

    def publish(self, temporary, output, overwrite):
        with self.lock:
            self.check()
            if overwrite:
                os.replace(temporary, output)
            elif os.name == "nt":
                os.rename(temporary, output)
            else:
                os.link(temporary, output)
                temporary.unlink()


def terminate(process):
    try:
        if process.poll() is None:
            process.kill()
    except (ProcessLookupError, OSError):
        pass


def read_progress(stream, state):
    for raw in iter(stream.readline, b""):
        key, separator, value = raw.decode("utf-8", errors="replace").strip().partition("=")
        if separator and key in {"speed", "fps", "total_size", "out_time_us", "frame"}:
            state[key] = value


def read_errors(stream, errors):
    for raw in iter(stream.readline, b""):
        errors.append(raw.decode("utf-8", errors="replace").strip()[-3000:])


def execute(command, settings, control, feed=None):
    control.check()
    process = subprocess.Popen(command, stdin=subprocess.PIPE if feed else subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               creationflags=WINDOW_FLAGS)
    control.attach(process)
    state, errors = {}, deque(maxlen=15)
    readers = [
        threading.Thread(target=read_progress, args=(process.stdout, state), daemon=True),
        threading.Thread(target=read_errors, args=(process.stderr, errors), daemon=True),
    ]
    for reader in readers:
        reader.start()
    broken_pipe = False
    try:
        set_priority(process.pid, settings.priority, settings.mode)
        if feed:
            try:
                feed(process.stdin, state)
                process.stdin.close()
            except BrokenPipeError:
                broken_pipe = True
        while process.poll() is None:
            if control.event.wait(0.1):
                terminate(process)
        for reader in readers:
            reader.join()
        control.check()
        if process.returncode or broken_pipe:
            raise RuntimeError("\n".join(errors) or "FFmpeg closed unexpectedly while encoding.")
    finally:
        terminate(process)
        process.wait()
        for reader in readers:
            reader.join()
        for stream in (process.stdin, process.stdout, process.stderr):
            if stream and not stream.closed:
                try:
                    stream.close()
                except BrokenPipeError:
                    pass
        control.detach(process)


class Reporter:
    def __init__(self, callback, control, directory, start):
        self.callback = callback
        self.control = control
        self.directory = directory
        self.start = start
        self.last_update = 0
        self.last_resource_check = 0
        self.low_memory = False

    def __call__(self, stage, fraction=0, images=0, total=0, state=None,
                 detail="", force=False, working_file=None):
        now = time.monotonic()
        if now - self.last_resource_check >= 1:
            self.last_resource_check = now
            usage = sample(self.directory, self.control.pid)
            if usage.disk < 16 * MIB:
                raise OSError("Destination has less than 16 MiB free. Free storage or change folders.")
            if usage.available is not None and usage.available < 128 * MIB:
                raise MemoryError("Available RAM fell below 128 MiB. Close other applications.")
            self.low_memory = usage.available is not None and usage.available < 512 * MIB
        if not force and now - self.last_update < 0.12:
            return
        self.last_update = now
        if self.low_memory:
            detail = f"Low available memory. {detail}".strip()
        state = state or {}
        size = state.get("total_size", "")
        bytes_written = int(size) if size.isdecimal() else 0
        if working_file:
            try:
                bytes_written = max(bytes_written, working_file.stat().st_size)
            except FileNotFoundError:
                pass
        self.callback(Progress(stage, fraction, images, total, now - self.start,
                               state.get("speed", ""), state.get("fps", ""), bytes_written,
                               detail))


def prepare_sources(sources, settings, control, report):
    from .images import InvalidImage, read_image, source_dimensions

    skipped = []
    if settings.skip_invalid:
        valid = []
        for index, item in enumerate(sources, 1):
            control.check()
            try:
                image = read_image(item.path, settings)
                image.close()
                valid.append(item)
            except InvalidImage as error:
                skipped.append(str(error))
                logging.warning("Skipping source: %s", error)
            report("Checking images", 0, index, len(sources))
        sources = valid
    if not sources:
        raise ValueError("No readable source images remain.")
    first = next((index for index, start, end in timeline(sources, settings)
                  if end > start), None)
    if first is None:
        raise ValueError("The selected timing produces no frames.")
    dimensions = settings.dimensions(source_dimensions(sources[first].path, settings.exif))
    return sources, skipped, dimensions, first


def stream_frames(pipe, state, settings, sources, dimensions, frames, stage,
                  report, control, output, offset, weight):
    from .images import animate, draw_overlay, render_source

    positions = ((index, start, end) for index, start, end in timeline(sources, settings)
                 if end > start)
    fps = float(rate(settings.fps))
    current = following = None
    next_entry = next(positions, None)
    completed = 0
    cached_index = None
    packed = None
    dynamic = bool(settings.motion != "None" or settings.transition != "None" or
                   settings.overlay_mode != "Text" or float(settings.fade_in)
                   or float(settings.fade_out))
    forward, back = sequence_order(len(sources), settings)
    total = (len(forward) + len(back)) * int(settings.repeat)
    try:
        while next_entry is not None:
            control.check()
            index, start, end = next_entry
            next_entry = next(positions, None)
            if current is None or cached_index != index:
                if current is not None:
                    current.close()
                current = render_source(sources[index], settings, dimensions)
                cached_index = index
                packed = None
            if settings.transition != "None" and next_entry is not None and end - start > 1:
                following = render_source(sources[next_entry[0]], settings, dimensions)
            if not dynamic and packed is None:
                draw_overlay(current, settings, 0, 0)
                packed = current.tobytes()
            for frame in range(start, end):
                control.check()
                if dynamic:
                    rendered = animate(current, following, settings, frame - start, end - start,
                                       frame, fps, frames)
                    try:
                        pipe.write(rendered.tobytes())
                    finally:
                        if rendered is not current:
                            rendered.close()
                else:
                    pipe.write(packed)
                report(stage, offset + weight * (frame + 1) / frames,
                       completed, total, state, working_file=output)
            completed += 1
            if following is not None:
                current.close()
                current, following = following, None
                cached_index = next_entry[0]
        report(stage, offset + weight, completed, total, state, working_file=output, force=True)
    finally:
        if current is not None:
            current.close()
        if following is not None:
            following.close()


def export(tools, sources, settings, destination, *, control=None, progress=None, overwrite=False):
    from .images import InvalidImage, source_tags

    start = time.monotonic()
    control = control or Control()
    output = Path(destination).absolute()
    settings.validate()
    if output.suffix.lower() != "." + settings.format:
        raise ValueError("The output extension must match the selected format.")
    if not sources:
        raise ValueError("Import at least one image.")
    check_destination(sources, output)
    if output.exists() and not overwrite:
        raise FileExistsError(f"Output already exists: {output.name}")
    if settings.format not in ANIMATIONS:
        settings = replace(settings, transparency=False)
    report = Reporter(progress or (lambda _: None), control, output.parent, start)
    report("Preparing export", force=True)
    control.check()
    usable, skipped, dimensions, first = prepare_sources(sources, settings, control, report)
    frames, drops = estimate(usable, settings)
    if drops and not settings.allow_drops:
        raise ValueError("These settings drop source images. Increase output FPS, lower image rate, "
                         "or explicitly allow dropped frames.")
    duration = frames / float(rate(settings.fps))
    if settings.bitrate:
        estimate_bytes = duration * int(settings.bitrate) * 125
        if estimate_bytes + 32 * MIB > sample(output.parent).disk:
            raise OSError("Available storage is below the target bitrate size estimate.")

    audio = None
    available_audio = None
    if settings.audio and not settings.audio_remove and settings.format not in ANIMATIONS:
        audio = Path(settings.audio).expanduser().absolute()
        if output.exists() and audio.is_file() and audio.samefile(output):
            raise ValueError("The destination is the background audio source.")
        if not audio.is_file():
            raise ValueError("Choose a readable file containing an audio stream.")
        audio_info = probe(tools, audio)
        audio_stream = next((item for item in audio_info.get("streams", [])
                             if item.get("codec_type") == "audio"), None)
        if audio_stream is None:
            raise ValueError("Choose a readable file containing an audio stream.")
        for reported in (audio_stream.get("duration"), audio_info.get("format", {}).get("duration")):
            try:
                seconds = float(reported)
            except (ValueError, TypeError):
                continue
            if math.isfinite(seconds) and seconds > 0:
                available_audio = seconds - float(settings.audio_start)
                if available_audio <= 0:
                    raise ValueError("Audio trim start must be before the end of the source.")
                break
    available = encoders(tools.ffmpeg, Path(tools.ffmpeg).stat().st_mtime_ns)
    candidates = encoder_candidates(settings, available)
    metadata = source_tags(usable[first].path) if settings.preserve_metadata else None
    with tempfile.TemporaryDirectory(prefix=".frameforge-", dir=output.parent) as directory:
        working = Path(directory)
        temporary = working / ("output." + settings.format)
        palette = None
        pretrimmed = False
        if audio and settings.audio_loop and (float(settings.audio_start) or settings.audio_end):
            clip = working / "loop.mka"
            command = base_command(tools, settings)
            command += ["-ss", settings.audio_start, "-protocol_whitelist", "file,pipe",
                        "-i", str(audio), "-map", "0:a:0"]
            if settings.audio_end:
                command += ["-t", str(float(settings.audio_end) - float(settings.audio_start))]
            command += ["-c:a", "flac", str(clip)]
            report("Preparing audio", force=True)
            execute(command, settings, control)
            audio, pretrimmed = clip, True

        def feed(path, stage, offset, weight):
            return lambda pipe, state: stream_frames(
                pipe, state, settings, usable, dimensions, frames, stage,
                report, control, path, offset, weight)

        if settings.format == "gif":
            palette = working / "palette.png"
            report("Generating GIF palette", force=True)
            execute(palette_command(tools, settings, dimensions, palette, frames),
                    settings, control, feed(palette, "Generating GIF palette", 0, 0.48))
        offset = 0.48 if palette else 0.0
        detail = ""
        if candidates[0] != CODECS[settings.format][settings.codec] and settings.format != "webp":
            detail = f"Using compatible encoder {candidates[0]}."
        for attempt, encoder in enumerate(candidates):
            report("Encoding", offset, detail=detail, force=True)
            try:
                command = output_command(tools, settings, dimensions, temporary, encoder, duration,
                                         palette=palette, audio=audio, pretrimmed=pretrimmed,
                                         metadata=metadata, available_audio=available_audio)
                execute(command, settings, control, feed(temporary, "Encoding", offset, 0.98 - offset))
                break
            except (Cancelled, InvalidImage):
                raise
            except RuntimeError as error:
                if attempt + 1 == len(candidates):
                    raise
                temporary.unlink(missing_ok=True)
                detail = f"{encoder} failed. Retrying in software with {candidates[attempt + 1]}."
                logging.warning("%s %s", detail, error)
        report("Verifying output", 0.99, force=True)
        control.check()
        data = verify(tools, temporary, dimensions, frames)
        check_destination(sources, output)
        control.publish(temporary, output, overwrite)
    return Result(output, encoder, frames, duration, tuple(skipped), data)
