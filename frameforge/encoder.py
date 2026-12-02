"""Streaming export worker and cancellation-safe publication."""

from collections import deque
from dataclasses import dataclass, replace
import logging
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import time

from .ffmpeg import (WINDOW_FLAGS, encoder_candidates, encoders, output_command,
                     palette_command, verify)
from .audio import estimated_audio_kbps, prepare_tracks, protect_audio
from .model import ANIMATIONS, CODECS, TimingPlan, check_destination
from .resources import MIB, resource_profile, sample, set_priority
from .staging import process_identity, write_owner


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
        self.staging = None
        self.owner = None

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
            if self.staging:
                try:
                    write_owner(self.staging, self.owner, process_identity(process.pid))
                except OSError:
                    logging.debug("Unable to record staging subprocess", exc_info=True)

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
        self.context = ""
        self.encoder_detail = ""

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
        detail = " ".join(part for part in (self.context, self.encoder_detail, detail) if part)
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


def prepare_sources(sources, settings, control, report, *, with_plan=False):
    from .images import InvalidImage, read_image, source_dimensions

    skipped = []
    if settings.skip_invalid:
        valid, checked = [], {}
        for index, item in enumerate(sources, 1):
            control.check()
            if item.path not in checked:
                try:
                    read_image(item.path, settings).close()
                    checked[item.path] = None
                except InvalidImage as error:
                    checked[item.path] = str(error)
                    skipped.append(str(error))
                    logging.warning("Skipping source: %s", error)
            if checked[item.path] is None:
                valid.append(item)
            report("Checking images", 0, index, len(sources))
        sources = valid
    if not sources:
        raise ValueError("No readable source images remain.")
    plan = TimingPlan(sources, settings)
    if not plan.frames:
        raise ValueError("The selected timing produces no frames.")
    first = plan.at_frame(0)[0]
    dimensions = settings.dimensions(source_dimensions(sources[first].path, settings.exif))
    prepared = sources, skipped, dimensions, first
    return (*prepared, plan) if with_plan else prepared


def stream_frames(pipe, state, settings, sources, dimensions, frames, stage,
                  report, control, output, offset, weight, plan=None):
    from .images import animate, draw_overlay, render_source

    plan = plan if plan is not None else TimingPlan(sources, settings)
    positions = ((number, index, start, end) for number, (index, start, end) in enumerate(plan)
                 if end > start)
    fps = float(plan.fps)
    current = following = None
    next_entry = next(positions, None)
    cached_index = None
    packed = None
    dynamic = bool(settings.motion != "None" or settings.transition != "None" or
                   settings.overlay_mode != "Text" or float(settings.fade_in)
                   or float(settings.fade_out))
    total = plan.count
    try:
        while next_entry is not None:
            control.check()
            completed, index, start, end = next_entry
            next_entry = next(positions, None)
            if current is None or cached_index != index:
                if current is not None:
                    current.close()
                current = render_source(sources[index], settings, dimensions)
                cached_index = index
                packed = None
            if settings.transition != "None" and next_entry is not None and end - start > 1:
                following = render_source(sources[next_entry[1]], settings, dimensions)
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
            if following is not None:
                current.close()
                current, following = following, None
                cached_index = next_entry[1]
        report(stage, offset + weight, total, total, state, working_file=output, force=True)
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
    protect_audio(settings, output)
    if output.exists() and not overwrite:
        raise FileExistsError(f"Output already exists: {output.name}")
    if settings.format not in ANIMATIONS:
        settings = replace(settings, transparency=False)
    report = Reporter(progress or (lambda _: None), control, output.parent, start)
    usage = sample(output.parent)
    settings, report.context = resource_profile(settings, usage)
    report("Preparing export", force=True)
    control.check()
    usable, skipped, dimensions, first, plan = prepare_sources(sources, settings, control, report,
                                                               with_plan=True)
    frames = plan.frames
    if not settings.allow_drops and plan.count_drops(control.check):
        raise ValueError("These settings drop source images. Increase output FPS, lower image rate, "
                         "or explicitly allow dropped frames.")
    duration = frames / float(plan.fps)
    summary = f"{duration:.3f}s, {frames:,} frames, {plan.count:,} image occurrences."
    report.context = f"{report.context} {summary}".strip()
    report("Timing resolved", total=plan.count, force=True)
    reserve = 0
    if settings.bitrate and settings.format not in ANIMATIONS:
        estimate_bytes = duration * (int(settings.bitrate) + estimated_audio_kbps(settings)) * 125
        # MP4/MOV fast-start can need extra temporary working space.
        reserve = estimate_bytes * (2 if settings.format in {"mp4", "mov"} else 1)
        if reserve + 32 * MIB > usage.disk:
            raise OSError("Available storage is below the target bitrate size estimate.")
    available = encoders(tools.ffmpeg, Path(tools.ffmpeg).stat().st_mtime_ns)
    candidates = encoder_candidates(settings, available)
    metadata = source_tags(usable[first].path) if settings.preserve_metadata else None
    with tempfile.TemporaryDirectory(prefix=".frameforge-", dir=output.parent) as directory:
        working = Path(directory)
        control.staging, control.owner = working, process_identity()
        write_owner(working, control.owner)
        temporary = working / ("output." + settings.format)
        palette = None
        def prepare_audio(command):
            report("Preparing audio", force=True)
            execute(command, settings, control)

        tracks = prepare_tracks(tools, settings, working, prepare_audio, duration)
        if reserve and reserve + 32 * MIB > sample(output.parent).disk:
            raise OSError("Free more destination space for the video and prepared audio clips.")

        def feed(path, stage, offset, weight):
            return lambda pipe, state: stream_frames(
                pipe, state, settings, usable, dimensions, frames, stage,
                report, control, path, offset, weight, plan)

        if settings.format == "gif":
            palette = working / "palette.png"
            report("Generating GIF palette", force=True)
            execute(palette_command(tools, settings, dimensions, palette, frames),
                    settings, control, feed(palette, "Generating GIF palette", 0, 0.48))
        offset = 0.48 if palette else 0.0
        detail = ""
        if candidates[0] != CODECS[settings.format][settings.codec] and settings.format != "webp":
            detail = f"Requested {settings.codec}."
        for attempt, encoder in enumerate(candidates):
            try:
                command = output_command(tools, settings, dimensions, temporary, encoder, duration,
                                         palette=palette, tracks=tracks, metadata=metadata)
                controls = {"-preset": "preset", "-crf": "CRF", "-b:v": "bitrate", "-q:v": "quality scale",
                            "-qp_i": "QP", "-pix_fmt": "pixel format"}
                applied = [f"{controls[flag]} {value}" for flag, value in zip(command, command[1:])
                           if flag in controls]
                encoder_info = f"{encoder} ({', '.join(applied)})" if applied else encoder
                report.encoder_detail = f"{detail} Using {encoder_info}.".strip()
                report("Encoding", offset, force=True)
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
        if tracks and not any(stream.get("codec_type") == "audio" for stream in data.get("streams", ())):
            raise RuntimeError("FFprobe could not verify the requested audio mix.")
        check_destination(sources, output)
        protect_audio(settings, output)
        control.publish(temporary, output, overwrite)
    return Result(output, encoder, frames, duration, tuple(skipped), data)
