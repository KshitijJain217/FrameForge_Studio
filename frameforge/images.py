"""Bounded image decoding, composition and preview rendering."""

from functools import lru_cache
import math

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps, UnidentifiedImageError

Image.MAX_IMAGE_PIXELS = 48_000_000


class InvalidImage(ValueError):
    pass


def read_image(path, settings, preview_size=None):
    try:
        with Image.open(path) as opened:
            if opened.width * opened.height > Image.MAX_IMAGE_PIXELS:
                raise InvalidImage(f"{path.name}: image exceeds the safe single-image pixel limit.")
            if preview_size and not settings.crop:
                opened.draft("RGB", preview_size)
            oriented = ImageOps.exif_transpose(opened) if settings.exif else opened
            try:
                result = oriented.convert("RGBA" if settings.transparency else "RGB")
            finally:
                if oriented is not opened:
                    oriented.close()
            return result
    except (OSError, ValueError, SyntaxError, UnidentifiedImageError,
            Image.DecompressionBombError) as error:
        raise InvalidImage(f"{path.name}: {error}") from error


def transform(image, settings):
    if settings.crop:
        left, top, right, bottom = map(int, settings.crop.split(","))
        right, bottom = min(image.width, right), min(image.height, bottom)
        if right <= left or bottom <= top:
            raise ValueError("Crop coordinates fall outside an image.")
        image = image.crop((left, top, right, bottom))
    if settings.flip_x:
        image = ImageOps.mirror(image)
    if settings.flip_y:
        image = ImageOps.flip(image)
    if float(settings.rotation):
        color = (0, 0, 0, 0) if image.mode == "RGBA" else settings.background
        image = image.rotate(-float(settings.rotation), expand=True,
                             resample=Image.Resampling.BICUBIC, fillcolor=color)
    for factor, enhancer in ((settings.brightness, ImageEnhance.Brightness),
                             (settings.contrast, ImageEnhance.Contrast),
                             (settings.saturation, ImageEnhance.Color)):
        if float(factor) != 1:
            image = enhancer(image).enhance(float(factor))
    if settings.grayscale:
        grayscale = ImageOps.grayscale(image).convert(image.mode)
        if image.mode == "RGBA":
            grayscale.putalpha(image.getchannel("A"))
        image = grayscale
    return image


def render_source(source, settings, dimensions, preview=False):
    image = read_image(source.path, settings, dimensions if preview else None)
    try:
        working = transform(image, settings)
        try:
            mode = "RGBA" if settings.transparency else "RGB"
            resample = Image.Resampling.BILINEAR if preview else Image.Resampling.LANCZOS
            if settings.resize == "Stretch":
                return working.resize(dimensions, resample)
            if settings.resize == "Fill":
                return ImageOps.fit(working, dimensions, method=resample)
            if settings.resize == "Crop":
                return center_crop(working, dimensions, settings)
            fitted = ImageOps.contain(working, dimensions, method=resample)
            try:
                canvas = new_canvas(mode, dimensions, settings)
                point = ((canvas.width - fitted.width) // 2, (canvas.height - fitted.height) // 2)
                canvas.paste(fitted, point)
                return canvas
            finally:
                fitted.close()
        finally:
            if working is not image:
                working.close()
    finally:
        image.close()


def new_canvas(mode, dimensions, settings):
    color = (0, 0, 0, 0) if mode == "RGBA" else settings.background
    return Image.new(mode, dimensions, color)


def center_crop(image, dimensions, settings):
    width, height = min(dimensions[0], image.width), min(dimensions[1], image.height)
    left, top = (image.width - width) // 2, (image.height - height) // 2
    cropped = image.crop((left, top, left + width, top + height))
    try:
        canvas = new_canvas(image.mode, dimensions, settings)
        canvas.paste(cropped, ((canvas.width - width) // 2, (canvas.height - height) // 2))
        return canvas
    finally:
        cropped.close()


def source_dimensions(path, correct_exif=True):
    try:
        with Image.open(path) as source:
            if source.width * source.height > Image.MAX_IMAGE_PIXELS:
                raise InvalidImage("Image exceeds the safe single-image pixel limit.")
            orientation = source.getexif().get(274, 1) if correct_exif else 1
            return source.size[::-1] if orientation in {5, 6, 7, 8} else source.size
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise InvalidImage(f"{path.name}: {error}") from error


def source_tags(path):
    with Image.open(path) as source:
        exif = source.getexif()
        tags = {}
        for tag, key in ((270, "title"), (315, "artist"), (306, "date"), (33432, "copyright")):
            if isinstance(exif.get(tag), str):
                tags[key] = exif[tag].replace("\x00", "")[:4096]
        for key in ("title", "comment", "description"):
            value = source.info.get(key) or source.info.get(key.title())
            if isinstance(value, str):
                tags.setdefault("comment" if key == "description" else key,
                                value.replace("\x00", "")[:4096])
        return tags


@lru_cache(maxsize=16)
def load_font(path, size):
    if path:
        return ImageFont.truetype(path, size)
    for candidate in ("segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def draw_overlay(image, settings, timestamp, frame, scale=1):
    if settings.overlay_mode == "Timestamp":
        elapsed = max(0, round(timestamp * 1000))
        minutes, remaining = divmod(elapsed, 60000)
        text = f"{minutes:02d}:{remaining / 1000:06.3f}"
    elif settings.overlay_mode == "Frame number":
        text = f"Frame {frame:,}"
    else:
        text = settings.overlay
    pieces = [piece for piece in (text, settings.watermark) if piece]
    if not pieces or not float(settings.opacity):
        return
    text = "\n".join(pieces)
    font = load_font(settings.font, max(6, round(int(settings.font_size) * scale)))
    draw = ImageDraw.Draw(image)
    left, top, right, bottom = draw.multiline_textbbox((0, 0), text, font=font,
                                                        align=settings.alignment.lower())
    margin = max(3, round(18 * scale))
    width, height = right - left, bottom - top
    x = {"Left": margin, "Center": (image.width - width) // 2,
         "Right": image.width - width - margin}[settings.alignment]
    y = {"Top": margin, "Middle": (image.height - height) // 2,
         "Bottom": image.height - height - margin}[settings.position]
    color = tuple(int(settings.font_color[i:i+2], 16) for i in (1, 3, 5))
    overlay = Image.new("RGBA", (max(1, min(width, image.width)), max(1, min(height, image.height))))
    try:
        ImageDraw.Draw(overlay).multiline_text(
            (-left, -top), text, font=font, fill=(*color, round(float(settings.opacity) * 255)),
            align=settings.alignment.lower()
        )
        if image.mode == "RGBA":
            image.alpha_composite(overlay, dest=(x, y))
        else:
            image.paste(overlay, (x, y), overlay)
    finally:
        overlay.close()


def animate(base, following, settings, position, length, frame, fps, total):
    motion = settings.motion
    ratio = position / max(1, length - 1)
    result = base
    if motion != "None" and length > 1:
        zoom, center = {
            "Zoom in": (1 + 0.2 * ratio, 0.5),
            "Zoom out": (1.2 - 0.2 * ratio, 0.5),
            "Pan": (1.18, ratio),
            "Ken Burns": (1.1 + 0.14 * ratio, 0.25 + 0.5 * ratio),
        }[motion]
        width, height = base.size
        crop_width, crop_height = width / zoom, height / zoom
        x, y = (width - crop_width) * center, (height - crop_height) / 2
        result = base.resize(base.size, Image.Resampling.BICUBIC,
                             box=(x, y, x + crop_width, y + crop_height))

    span = min(length - 1, math.ceil(float(settings.transition_duration) * fps))
    if following is not None and span and position >= length - span:
        mix = (position - (length - span) + 1) / (span + 1)
        if settings.transition == "Crossfade":
            changed = Image.blend(result, following, mix)
        else:
            offset = round(mix * base.width)
            changed = new_canvas(base.mode, base.size, settings)
            changed.paste(result, (-offset, 0))
            changed.paste(following, (base.width - offset, 0))
        if result is not base:
            result.close()
        result = changed

    static_text = bool(settings.overlay or settings.watermark) or settings.overlay_mode != "Text"
    if static_text:
        if result is base:
            result = base.copy()
        draw_overlay(result, settings, frame / fps, frame + 1)
    opacity = 1.0
    if float(settings.fade_in):
        opacity = min(opacity, frame / (fps * float(settings.fade_in)))
    if float(settings.fade_out):
        opacity = min(opacity, (total - frame - 1) / (fps * float(settings.fade_out)))
    if opacity < 1:
        background = new_canvas(base.mode, base.size, settings)
        changed = Image.blend(background, result, max(0, opacity))
        background.close()
        if result is not base:
            result.close()
        result = changed
    return result
