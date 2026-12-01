"""Validated export settings, canvas geometry and rational sequence timing."""

from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from itertools import chain
import math
import re

from .media import path_key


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
    audio_volume: str = "1"
    audio_start: str = "0"
    audio_end: str = ""
    audio_loop: bool = False
    audio_fade_in: str = "0"
    audio_fade_out: str = "0"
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
        rate(self.image_rate, "Image rate")
        ranges = {
            "frame_delay": (0.001, 86400), "total_duration": (0.001, 86400),
            "speed": (0.01, 100), "rotation": (-360, 360),
            "brightness": (0, 4), "contrast": (0, 4), "saturation": (0, 4),
            "opacity": (0, 1), "fade_in": (0, 3600), "fade_out": (0, 3600),
            "transition_duration": (0, 3600), "audio_volume": (0, 10),
            "audio_start": (0, 86400), "audio_fade_in": (0, 3600),
            "audio_fade_out": (0, 3600),
        }
        for key, bounds in ranges.items():
            number(getattr(self, key), key.replace("_", " ").capitalize(), *bounds)
        integers = {
            "repeat": (1, 1000), "skip_stride": (1, 10000), "width": (2, 8192),
            "height": (2, 8192), "crf": (0, 63), "quality": (0, 100),
            "compression": (0, 9), "loop_count": (1, 65535),
            "palette": (4, 256), "font_size": (6, 400),
        }
        for key, bounds in integers.items():
            integer(getattr(self, key), key.replace("_", " ").capitalize(), *bounds)
        for key in ("threads", "filter_threads"):
            if getattr(self, key):
                integer(getattr(self, key), key.replace("_", " ").capitalize(), 1, 64)
        if self.bitrate:
            integer(self.bitrate, "Bitrate (kbps)", 16, 500000)
        if self.audio_end:
            number(self.audio_end, "Audio end", float(self.audio_start) + 0.001, 86400)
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
            "timing": ("Image rate", "Frame delay", "Target duration"),
            "resolution": ("Original", "Custom", *RESOLUTIONS),
            "aspect": ("Original", "Custom", *ASPECTS),
            "resize": ("Fit", "Fill", "Crop", "Stretch", "Letterbox"),
            "preset": ("ultrafast", "superfast", "veryfast", "faster", "fast",
                       "medium", "slow", "slower", "veryslow"),
            "pixel_format": ("Auto", "yuv420p", "yuv444p", "rgb24", "rgba"),
            "mode": ("Eco", "Balanced", "Performance"),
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
        return int(self.threads or {"Eco": 1, "Balanced": 3, "Performance": 6}[self.mode])

    @property
    def filtering_threads(self):
        return int(self.filter_threads or {"Eco": 1, "Balanced": 2, "Performance": 4}[self.mode])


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
    elif settings.timing == "Target duration":
        seconds = Fraction(settings.total_duration) / count
    elif settings.timing == "Frame delay":
        seconds = Fraction(settings.frame_delay)
    else:
        seconds = 1 / rate(settings.image_rate, "Image rate")
    return seconds / Fraction(settings.speed)


def timeline(sources, settings):
    forward, back = sequence_order(len(sources), settings)
    count = (len(forward) + len(back)) * int(settings.repeat)
    fps = rate(settings.fps)
    elapsed = Fraction(0)
    last_end = 0
    for index in sequence_indices(len(sources), settings):
        elapsed += display_duration(sources[index], settings, count)
        end = math.floor(elapsed * fps + Fraction(1, 2))
        yield index, last_end, end
        last_end = end


def estimate(sources, settings):
    if not sources:
        return 0, 0
    forward, back = sequence_order(len(sources), settings)
    count = (len(forward) + len(back)) * int(settings.repeat)
    if not any(source.duration for source in sources):
        per_image = display_duration(sources[0], settings, count) * rate(settings.fps)
        frames = math.floor(per_image * count + Fraction(1, 2))
        return frames, max(0, count - frames) if per_image < 1 else 0
    frames = drops = 0
    for _, start, frames in timeline(sources, settings):
        drops += start == frames
    return frames, drops


def warnings_for(sources, settings):
    frames, drops = estimate(sources, settings)
    messages = []
    if drops:
        messages.append(f"{drops:,} sequence positions have no encoded frame at the selected FPS.")
    if settings.format == "gif" and rate(settings.fps) > 20:
        messages.append("GIF stores delays in centiseconds. Many viewers slow down high-FPS GIFs.")
    if settings.format == "gif" and frames * (1 if settings.resolution == "Original"
                                                else settings.dimensions((640, 480))[0]) > 300_000:
        messages.append("This GIF may be large. Consider MP4 or animated WebP for better compression.")
    if settings.motion != "None" or settings.transition != "None":
        messages.append("Motion and transitions render each output frame and increase CPU use; "
                        "crossfades or slides hold one additional frame.")
    if settings.audio and not settings.audio_remove and settings.format in ANIMATIONS:
        messages.append("Animation formats export without audio.")
    if settings.format == "webp" and settings.loop_mode == "Finite":
        messages.append("WebP loop counts represent total plays and are interpreted by the viewer.")
    if settings.format == "gif" and settings.loop_mode == "Finite":
        messages.append("GIF finite loop counts represent repetitions after the first play.")
    if settings.timing == "Target duration" and any(item.duration for item in sources):
        messages.append("Per-image durations override the target-duration allocation.")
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
