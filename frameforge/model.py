"""Validated export settings, canvas geometry and rational sequence timing."""

from bisect import bisect_right
from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from itertools import accumulate, chain
import math
import re

from .media import path_key
from .sequence import segment_ranges


CODECS = {
    "mp4": {"H.264": "libx264", "H.265": "libx265", "MPEG-4": "mpeg4"},
    "avi": {"MPEG-4": "mpeg4", "Motion JPEG": "mjpeg"},
    "mov": {"H.264": "libx264", "H.265": "libx265", "MPEG-4": "mpeg4"},
    "mkv": {"H.264": "libx264", "H.265": "libx265", "MPEG-4": "mpeg4",
            "VP9": "libvpx-vp9"},
    "webm": {"VP9": "libvpx-vp9", "VP8": "libvpx"},
    "gif": {"GIF": "gif"},
    "webp": {"WebP": "libwebp"},
    "apng": {"APNG": "apng"},
}
ANIMATIONS = {"gif", "webp", "apng"}
TIMING_FIELDS = {"Image rate": "image_rate", "Frame delay": "frame_delay",
                 "Target duration": "total_duration"}
AUTO_MODE = "Automatic Low Resource"
ENCODING_PRESETS = ("ultrafast", "superfast", "veryfast", "faster", "fast", "medium",
                    "slow", "slower", "veryslow")
RESOLUTIONS = {"360p": (640, 360), "480p": (854, 480), "720p": (1280, 720),
               "1080p": (1920, 1080), "1440p": (2560, 1440), "4K": (3840, 2160)}
ASPECTS = {"16:9": 16 / 9, "9:16": 9 / 16, "4:3": 4 / 3,
           "1:1": 1, "21:9": 21 / 9}


def number(value, label, low, high):
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError):
        raise ValueError(f"{label} must be a number.") from None
    if not math.isfinite(result) or not low <= result <= high:
        raise ValueError(f"{label} must be between {low} and {high}.")
    return result


def integer(value, label, low, high):
    result = number(value, label, low, high)
    if int(result) != result:
        raise ValueError(f"{label} must be a whole number.")
    return int(result)


def rate(value, label="Frame rate"):
    try:
        result = Fraction(str(value)).limit_denominator(100_000)
    except (ValueError, ZeroDivisionError, TypeError, OverflowError):
        raise ValueError(f"{label} must be a number or fraction.") from None
    number(result, label, 0.5, 120)
    return result


def valid_name(name):
    text = name.strip()
    if (not text or text.endswith((".", " ")) or
            re.search(r'[<>:"/\\|?*\x00-\x1f]', text) or
            re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])",
                         text.split(".")[0].rstrip())):
        raise ValueError("Enter a valid Windows output filename.")
    return text


def encoding_controls(container, codec, bitrate):
    animation = container in ANIMATIONS
    target_rate = bool(bitrate) and not animation
    h26x = codec in {"H.264", "H.265"}
    return {
        "preset": h26x,
        "crf": not target_rate and (h26x or codec in {"VP8", "VP9"}),
        "bitrate": not animation,
        "quality": not target_rate and codec in {"WebP", "MPEG-4", "Motion JPEG"},
        "compression": animation,
    }


@dataclass(frozen=True)
class Settings:
    format: str = "mp4"
    codec: str = "H.264"
    fps: str = "30"
    image_rate: str = "30"
    timing: str = "Image rate"
    frame_delay: str = "0.1"
    total_duration: str = "10"
    speed: str = "1"
    reverse: bool = False
    ping_pong: bool = False
    repeat: str = "1"
    skip_stride: str = "1"
    allow_drops: bool = False
    skip_invalid: bool = False
    resolution: str = "1080p"
    width: str = "1920"
    height: str = "1080"
    aspect: str = "Original"
    custom_aspect: str = "16:9"
    resize: str = "Fit"
    background: str = "#000000"
    crf: str = "20"
    bitrate: str = ""
    preset: str = "fast"
    quality: str = "80"
    compression: str = "4"
    pixel_format: str = "Auto"
    preserve_metadata: bool = False
    hardware: bool = False
    mode: str = "Balanced"
    threads: str = ""
    filter_threads: str = ""
    priority: str = "Auto"
    loop_mode: str = "Infinite"
    loop_count: str = "2"
    palette: str = "256"
    dither: str = "sierra2_4a"
    transparency: bool = False
    crop: str = ""
    rotation: str = "0"
    flip_x: bool = False
    flip_y: bool = False
    brightness: str = "1"
    contrast: str = "1"
    saturation: str = "1"
    grayscale: bool = False
    exif: bool = True
    motion: str = "None"
    transition: str = "None"
    transition_duration: str = "0.4"
    fade_in: str = "0"
    fade_out: str = "0"
    audio: str = ""
    audio_remove: bool = False
    audio_muted: bool = False
    audio_offset: str = "0"
    audio_volume: str = "1"
    audio_start: str = "0"
    audio_end: str = ""
    audio_loop: bool = False
    audio_fade_in: str = "0"
    audio_fade_out: str = "0"
    narration: str = ""
    narration_muted: bool = False
    narration_offset: str = "0"
    narration_volume: str = "1"
    narration_start: str = "0"
    narration_end: str = ""
    narration_loop: bool = False
    narration_fade_in: str = "0"
    narration_fade_out: str = "0"
    overlay: str = ""
    overlay_mode: str = "Text"
    watermark: str = ""
    font: str = ""
    font_size: str = "32"
    font_color: str = "#ffffff"
    opacity: str = "1"
    position: str = "Bottom"
    alignment: str = "Center"

    @classmethod
    def from_dict(cls, data):
        defaults = asdict(cls())
        values = {key: value for key, value in data.items()
                  if key in defaults and type(value) is type(defaults[key])}
        result = cls(**values)
        result.validate()
        return result

    def validate(self):
        if self.format not in CODECS or self.codec not in CODECS[self.format]:
            raise ValueError("Choose a compatible output format and codec.")
        rate(self.fps)
        encoding = encoding_controls(self.format, self.codec, self.bitrate)
        if self.timing == "Image rate":
            rate(self.image_rate, "Image rate")
        elif self.timing == "Frame delay":
            number(self.frame_delay, "Seconds per image", 0.001, 86400)
        elif self.timing == "Target duration":
            number(self.total_duration, "Target duration", 0.001, 86400)
        ranges = {
            "speed": (0.01, 100), "rotation": (-360, 360),
            "brightness": (0, 4), "contrast": (0, 4), "saturation": (0, 4),
            "opacity": (0, 1), "fade_in": (0, 3600), "fade_out": (0, 3600),
            "transition_duration": (0, 3600),
        }
        for key, bounds in ranges.items():
            number(getattr(self, key), key.replace("_", " ").capitalize(), *bounds)
        integers = {
            "repeat": (1, 1000), "skip_stride": (1, 10000), "width": (2, 8192),
            "height": (2, 8192), "loop_count": (1, 65535),
            "palette": (4, 256), "font_size": (6, 400),
        }
        for key, bounds in (("crf", (0, 63)), ("quality", (0, 100)), ("compression", (0, 9))):
            if encoding[key]:
                integers[key] = bounds
        for key, bounds in integers.items():
            integer(getattr(self, key), key.replace("_", " ").capitalize(), *bounds)
        for key in ("threads", "filter_threads"):
            if getattr(self, key):
                integer(getattr(self, key), key.replace("_", " ").capitalize(), 1, 64)
        if self.bitrate and encoding["bitrate"]:
            integer(self.bitrate, "Bitrate (kbps)", 16, 500000)
        if self.format not in ANIMATIONS and not self.audio_remove:
            from .audio import tracks_for

            for track in tracks_for(self):
                track.validate()
        for color in (self.background, self.font_color):
            if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                raise ValueError("Enter colors as #RRGGBB.")
        if self.crop:
            try:
                box = [int(value) for value in self.crop.split(",")]
                if len(box) != 4 or min(box) < 0 or box[2] <= box[0] or box[3] <= box[1]:
                    raise ValueError
            except ValueError:
                raise ValueError("Crop must use left,top,right,bottom coordinates.") from None
        options = {
            "timing": TIMING_FIELDS,
            "resolution": ("Original", "Custom", *RESOLUTIONS),
            "aspect": ("Original", "Custom", *ASPECTS),
            "resize": ("Fit", "Fill", "Crop", "Stretch", "Letterbox"),
            "preset": ENCODING_PRESETS,
            "pixel_format": ("Auto", "yuv420p", "yuv444p", "rgb24", "rgba"),
            "mode": ("Eco", "Balanced", "Performance", AUTO_MODE),
            "priority": ("Auto", "Low", "Normal", "Above normal"),
            "loop_mode": ("Infinite", "Finite", "No loop"),
            "dither": ("sierra2_4a", "sierra2", "bayer", "floyd_steinberg", "none"),
            "motion": ("None", "Zoom in", "Zoom out", "Pan", "Ken Burns"),
            "transition": ("None", "Crossfade", "Slide"),
            "overlay_mode": ("Text", "Timestamp", "Frame number"),
            "position": ("Top", "Middle", "Bottom"),
            "alignment": ("Left", "Center", "Right"),
        }
        for field, choices in options.items():
            if field == "preset" and not encoding["preset"]:
                continue
            if getattr(self, field) not in choices:
                raise ValueError(f"Unsupported {field.replace('_', ' ')} selection.")
        if self.aspect == "Custom":
            self.aspect_ratio()
        if self.format in {"mp4", "mov", "avi"} and self.codec in {"MPEG-4", "Motion JPEG"}:
            if self.pixel_format not in {"Auto", "yuv420p"}:
                raise ValueError("This codec requires a 4:2:0 pixel format.")
        if self.format not in ANIMATIONS and self.pixel_format in {"rgb24", "rgba"}:
            raise ValueError("Choose a YUV pixel format for the selected video encoder.")
        if self.format == "webm" and self.codec == "VP8" and self.pixel_format == "yuv444p":
            raise ValueError("VP8 requires yuv420p.")
        if self.format == "apng" and self.pixel_format.startswith("yuv"):
            raise ValueError("APNG requires an RGB pixel format.")
        if self.format == "webp" and self.pixel_format == "yuv444p":
            raise ValueError("WebP requires RGB or yuv420p.")

    def aspect_ratio(self):
        if self.aspect != "Custom":
            return ASPECTS.get(self.aspect)
        try:
            value = Fraction(self.custom_aspect.replace(":", "/"))
        except (ValueError, ZeroDivisionError):
            raise ValueError("Enter an aspect ratio such as 16:9.") from None
        return number(value, "Aspect ratio", 0.1, 10)

    def dimensions(self, first):
        if self.resolution == "Custom":
            width, height = int(self.width), int(self.height)
        else:
            width, height = RESOLUTIONS.get(self.resolution, first)
        ratio = self.aspect_ratio()
        if ratio:
            width = round(height * ratio)
        if max(width, height) > 8192:
            factor = 8192 / max(width, height)
            width, height = round(width * factor), round(height * factor)
        if self.format not in {"gif", "apng"}:
            width, height = width + width % 2, height + height % 2
        return max(2, width), max(2, height)

    @property
    def encoding_threads(self):
        return int(self.threads or {"Eco": 1, "Balanced": 3, "Performance": 6,
                                    AUTO_MODE: 1}[self.mode])

    @property
    def filtering_threads(self):
        return int(self.filter_threads or {"Eco": 1, "Balanced": 2, "Performance": 4,
                                           AUTO_MODE: 1}[self.mode])


def sequence_order(count, settings):
    indices = range(0, count, int(settings.skip_stride))
    if settings.reverse:
        indices = indices[::-1]
    back = indices[-2:0:-1] if settings.ping_pong else range(0)
    return indices, back


def sequence_indices(count, settings):
    forward, back = sequence_order(count, settings)
    for _ in range(int(settings.repeat)):
        yield from chain(forward, back)


def display_duration(source, settings, count):
    if source.duration:
        number(source.duration, "Image duration", 0.001, 86400)
        seconds = Fraction(source.duration)
    elif source.segment and source.segment.duration:
        seconds = Fraction(source.segment.duration)
    elif settings.timing == "Target duration":
        seconds = Fraction(settings.total_duration) / count
    elif settings.timing == "Frame delay":
        seconds = Fraction(settings.frame_delay)
    else:
        seconds = 1 / rate(settings.image_rate, "Image rate")
    return seconds / Fraction(settings.speed)


@dataclass(frozen=True)
class SampledRun:
    start: int
    count: int
    length: int
    phase: int
    stride: int
    first_index: int
    ticks: tuple
    prefix: tuple

    def index(self, offset):
        return self.first_index + (self.phase + offset * self.stride) % self.length

    def elapsed(self, count):
        cycles, remainder = divmod(count, len(self.ticks))
        return cycles * self.prefix[-1] + self.prefix[remainder]


class TimingPlan:
    """Map occurrence, encoded frame and source index without expanding repeats."""

    def __init__(self, sources, settings):
        self.fps = rate(settings.fps)
        self.reverse = settings.reverse
        self._drops = None
        stride = int(settings.skip_stride)
        groups = list(segment_ranges(sources))
        raw_count = sum((end - start) * (segment.repeat if segment else 1)
                        for segment, start, end in groups)
        self.forward = len(range(0, raw_count, stride))
        back = max(0, self.forward - 2) if settings.ping_pong else 0
        self.cycle = self.forward + back
        self.count = self.cycle * int(settings.repeat)
        self.runs, self.starts, self.totals = [], [], [Fraction(0)]
        raw_start = sampled_start = 0
        if not raw_count:
            self.frames = 0
            return
        base = display_duration(replace(sources[0], duration="", segment=None),
                                settings, self.count) * self.fps
        for segment, left, right in groups:
            length = right - left
            raw_length = length * (segment.repeat if segment else 1)
            phase = -raw_start % stride
            count = len(range(phase, raw_length, stride))
            raw_start += raw_length
            if not count:
                continue
            period = min(count, length // math.gcd(length, stride))
            indices = [left + (phase + index * stride) % length for index in range(period)]
            if any(sources[index].duration for index in indices):
                ticks = tuple(display_duration(sources[index], settings, self.count) * self.fps
                              if sources[index].duration or (segment and segment.duration) else base
                              for index in indices)
            elif segment and segment.duration:
                ticks = (display_duration(sources[indices[0]], settings, self.count) * self.fps,)
            else:
                ticks = (base,)
            run = SampledRun(sampled_start, count, length, phase, stride, left, ticks,
                             tuple(accumulate(ticks, initial=Fraction(0))))
            self.runs.append(run)
            self.starts.append(sampled_start)
            self.totals.append(self.totals[-1] + run.elapsed(count))
            sampled_start += count
        self.cycle_ticks = self.cycle_prefix(self.cycle)
        self.frames = self.boundary(self.count)

    def forward_prefix(self, count):
        if count == self.forward:
            return self.totals[-1]
        index = bisect_right(self.starts, count) - 1
        run = self.runs[index]
        return self.totals[index] + run.elapsed(count - run.start)

    def oriented_prefix(self, count):
        if self.reverse:
            return self.totals[-1] - self.forward_prefix(self.forward - count)
        return self.forward_prefix(count)

    def cycle_prefix(self, count):
        if count <= self.forward:
            return self.oriented_prefix(count)
        return (self.totals[-1] + self.oriented_prefix(self.forward - 1)
                - self.oriented_prefix(2 * self.forward - count - 1))

    def boundary(self, occurrence):
        if not self.count:
            return 0
        cycles, remaining = divmod(occurrence, self.cycle)
        return math.floor(cycles * self.cycle_ticks + self.cycle_prefix(remaining) + Fraction(1, 2))

    def source_index(self, occurrence):
        offset = occurrence % self.cycle
        if offset >= self.forward:
            offset = 2 * self.forward - offset - 2
        if self.reverse:
            offset = self.forward - offset - 1
        run = self.runs[bisect_right(self.starts, offset) - 1]
        return run.index(offset - run.start)

    def __iter__(self):
        start = 0
        for occurrence in range(self.count):
            end = self.boundary(occurrence + 1)
            yield self.source_index(occurrence), start, end
            start = end

    def at_frame(self, frame):
        if not 0 <= frame < self.frames:
            raise ValueError("Frame is outside the export timeline.")
        lo, hi = 0, self.count
        while lo < hi:
            mid = (lo + hi) // 2
            if self.boundary(mid + 1) <= frame:
                lo = mid + 1
            else:
                hi = mid
        return self.source_index(lo), self.boundary(lo), self.boundary(lo + 1)

    def first_frame_for(self, source):
        for run in self.runs:
            if run.first_index <= source < run.first_index + run.length:
                divisor = math.gcd(run.length, run.stride)
                distance = source - run.first_index - run.phase
                if distance % divisor:
                    return None
                cycle = run.length // divisor
                offset = (distance // divisor * pow(run.stride // divisor, -1, cycle)) % cycle
                if offset >= run.count:
                    return None
                if self.reverse:
                    offset += (run.count - offset - 1) // cycle * cycle
                position = run.start + offset
                occurrence = self.forward - position - 1 if self.reverse else position
                start, end = self.boundary(occurrence), self.boundary(occurrence + 1)
                return start if end > start else None
        return None

    @property
    def drops(self):
        return self.count_drops()

    def count_drops(self, cancelled=None):
        if self._drops is None:
            if not self.count or all(min(run.ticks) >= 1 for run in self.runs):
                self._drops = 0
            elif all(max(run.ticks) <= 1 for run in self.runs):
                self._drops = self.count - self.frames
            else:
                # Each global repeat resets the rounding phase when the cycle ends on a frame.
                count = self.cycle if self.cycle_ticks.denominator == 1 else self.count
                start = drops = 0
                for occurrence in range(1, count + 1):
                    if cancelled and occurrence % 512 == 0 and cancelled():
                        raise InterruptedError("Timing calculation superseded.")
                    end = self.boundary(occurrence)
                    drops += start == end
                    start = end
                self._drops = drops * (self.count // count)
        return self._drops


def timeline(sources, settings):
    yield from TimingPlan(sources, settings)


def estimate(sources, settings):
    plan = TimingPlan(sources, settings)
    return plan.frames, plan.drops


def warnings_for(sources, settings, plan=None, dimensions=None):
    plan = plan if plan is not None else TimingPlan(sources, settings)
    frames, drops = plan.frames, plan.drops
    messages = []
    if drops:
        messages.append(f"{drops:,} image occurrences receive zero frames. Raise encoded FPS, "
                        "lengthen the image timing, reduce export speed, or allow drops.")
    if settings.format == "gif":
        seconds = frames / float(plan.fps)
        size = dimensions or (None if settings.resolution == "Original" else
                              settings.dimensions((640, 480)))
        if plan.fps > 20 or (100 / plan.fps).denominator != 1:
            messages.append("GIF rounds delays to 0.01 seconds. Short delays may play slower in some viewers.")
        if seconds >= 30 or frames >= 600 or (size is not None and max(size) >= 1080):
            messages.append(f"This {frames:,}-frame GIF may be large. Size depends on the images. "
                            "Try a smaller canvas, MP4, or animated WebP.")
    if settings.motion != "None" or settings.transition != "None":
        messages.append("Motion and transitions render each output frame and increase CPU use; "
                        "crossfades or slides hold one additional frame.")
    if (settings.audio or settings.narration) and not settings.audio_remove and settings.format in ANIMATIONS:
        messages.append("Animation formats export without audio.")
    if settings.format == "webp" and settings.loop_mode == "Finite":
        messages.append("WebP loop counts represent total plays and are interpreted by the viewer.")
    if settings.format == "gif" and settings.loop_mode == "Finite":
        messages.append("GIF finite loop counts represent repetitions after the first play.")
    if settings.timing == "Target duration" and any(
            item.duration or (item.segment and item.segment.duration) for item in sources):
        messages.append("Image and segment overrides can change the target duration.")
    return messages


def check_destination(sources, output):
    if not output.parent.is_dir():
        raise ValueError("Choose an existing output directory.")
    valid_name(output.name)
    key = path_key(output)
    exists = output.exists()
    for item in sources:
        if key == path_key(item.path) or (exists and item.path.exists() and output.samefile(item.path)):
            raise ValueError("The destination is one of the source images.")


BASE = Settings()
PRESETS = {
    "Low Resource MP4": replace(BASE, mode="Eco", resolution="720p", preset="veryfast"),
    "Balanced 1080p MP4": BASE,
    "High Quality MP4": replace(BASE, crf="16", preset="slow"),
    "Small File Size MP4": replace(BASE, crf="28", preset="medium", resolution="720p"),
    "Smooth 60 FPS Video": replace(BASE, fps="60", image_rate="60"),
    "Optimized GIF": replace(BASE, format="gif", codec="GIF", fps="10", image_rate="10",
                             resolution="360p", palette="128", dither="bayer"),
    "High Quality GIF": replace(BASE, format="gif", codec="GIF", fps="20", image_rate="20",
                                resolution="480p"),
    "Animated WebP": replace(BASE, format="webp", codec="WebP", fps="15", image_rate="15",
                             resolution="720p"),
    "Vertical Social Media Video": replace(BASE, resolution="Custom", width="1080",
                                            height="1920", aspect="9:16"),
    "Slideshow": replace(BASE, timing="Frame delay", frame_delay="3", transition="Crossfade"),
}

PRESET_DESCRIPTIONS = {
    "Low Resource MP4": "720p MP4 with one encoder thread. Uses less CPU and loses some fine detail.",
    "Balanced 1080p MP4": "1080p H.264 at 30 FPS for general playback and sharing.",
    "High Quality MP4": "Preserves more detail. Encoding takes longer and files can be larger.",
    "Small File Size MP4": "720p MP4 with stronger compression. Fine detail may soften.",
    "Smooth 60 FPS Video": "Displays 60 source images per second. Higher FPS uses more processing.",
    "Optimized GIF": "360p at 10 FPS with 128 colors to limit size.",
    "High Quality GIF": "480p at 20 FPS with 256 colors. Files can grow quickly.",
    "Animated WebP": "720p animation at 15 FPS. Check playback support in the viewer.",
    "Vertical Social Media Video": "1080 × 1920 MP4. Fit mode pads wide images.",
    "Slideshow": "Holds each image for three seconds and crossfades into the next one.",
}
