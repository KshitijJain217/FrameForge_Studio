"""One-worker preview rendering and bounded thumbnail caching."""

from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from functools import lru_cache

from PIL import Image, ImageTk

from .images import animate, draw_overlay, render_source, source_dimensions
from .model import ANIMATIONS


COMPOSITION_FIELDS = ("exif", "transparency", "crop", "flip_x", "flip_y", "rotation",
                      "brightness", "contrast", "saturation", "grayscale", "resize", "background")
PREVIEW_FIELDS = ("format", "resolution", "width", "height", "aspect", "custom_aspect",
                  "motion", "transition", "transition_duration", "fade_in", "fade_out",
                  "overlay", "overlay_mode", "watermark", "font", "font_size", "font_color",
                  "opacity", "position", "alignment") + COMPOSITION_FIELDS


def preview_key(settings):
    # Containers affect the preview only through canvas alignment and transparency.
    return (settings.format not in {"gif", "apng"},
            settings.transparency and settings.format in ANIMATIONS,
            *(getattr(settings, name) for name in PREVIEW_FIELDS if name not in {"format", "transparency"}))


@lru_cache(maxsize=128)
def preview_size(path, modified, size, exif):
    return source_dimensions(path, exif)


class Preview:
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="preview")
        self.cache = OrderedDict()
        self.current = None
        self.pending = None
        self.sequence = 0
        self.request_key = None
        self.picture = None
        self.displayed_source = None
        self.thumbnail_pictures = []

    def request(self, source, settings, max_size, position, elapsed, canvas_source, neighbors=(),
                timing=None):
        source_key = (source.path, source.modified, source.size)
        canvas_key = canvas_source if settings.resolution == "Original" else None
        animated = (settings.motion != "None" or settings.transition != "None" or
                    float(settings.fade_in) or float(settings.fade_out))
        overlay_position = (position, elapsed, timing) if animated or settings.overlay_mode != "Text" else None
        key = (source_key, max_size, canvas_key, tuple(neighbors), overlay_position,
               preview_key(settings))
        if key == self.request_key:
            return
        self.request_key = key
        self.sequence += 1
        self.pending = (self.sequence, source, settings, max_size, position,
                        elapsed, canvas_source, neighbors, timing)
        self.start()

    def start(self):
        if self.current is None and self.pending is not None:
            request, self.pending = self.pending, None
            self.current = self.pool.submit(self.render, request)

    def poll(self, widget, thumbnails):
        if self.current is None or not self.current.done():
            return None
        future, self.current = self.current, None
        number, image, info, nearby = future.result()
        self.start()
        try:
            if number != self.sequence:
                return None
            if image is None:
                source = self.request_key[0]
                self.request_key = None
                if self.displayed_source != source:
                    self.displayed_source = None
                    self.picture = None
                    widget.configure(image="", text="Preview unavailable")
            else:
                self.displayed_source = self.request_key[0]
                self.picture = ImageTk.PhotoImage(image, master=widget)
                widget.configure(image=self.picture, text="")
            if nearby or self.thumbnail_pictures:
                self.thumbnail_pictures = [ImageTk.PhotoImage(item, master=widget) for item in nearby]
                for index, thumbnail in enumerate(thumbnails):
                    picture = self.thumbnail_pictures[index] if index < len(nearby) else ""
                    thumbnail.configure(image=picture)
            return info
        finally:
            if image is not None:
                image.close()
            for item in nearby:
                item.close()

    def cached(self, source, settings, dimensions):
        key = (source.path, source.modified, source.size, dimensions,
               tuple(getattr(settings, name) for name in COMPOSITION_FIELDS))
        if key not in self.cache:
            self.cache[key] = render_source(source, settings, dimensions, preview=True)
            if len(self.cache) > 12:
                _, discarded = self.cache.popitem(last=False)
                discarded.close()
        self.cache.move_to_end(key)
        return self.cache[key].copy()

    def render(self, request):
        number, source, settings, max_size, index, elapsed, canvas_source, neighbors, timing = request
        nearby = []
        image = following = None
        try:
            image_size = preview_size(source.path, source.modified, source.size, settings.exif)
            canvas_size = image_size
            if settings.resolution == "Original" and canvas_source.path != source.path:
                try:
                    canvas_size = preview_size(canvas_source.path, canvas_source.modified,
                                               canvas_source.size, settings.exif)
                except ValueError:
                    pass
            width, height = settings.dimensions(canvas_size)
            scale = min(max_size[0] / width, max_size[1] / height, 1)
            dimensions = max(2, round(width * scale)), max(2, round(height * scale))
            if settings.format not in ANIMATIONS:
                settings = replace(settings, transparency=False)
            image = self.cached(source, settings, dimensions)
            if timing is None:
                draw_overlay(image, settings, elapsed, index + 1, scale)
            else:
                start, end, frame, fps, total, neighbor = timing
                if neighbor is not None:
                    following = self.cached(neighbor, settings, dimensions)
                rendered = animate(image, following, settings, frame - start, end - start,
                                   frame, fps, total, scale)
                if rendered is not image:
                    image.close()
                    image = rendered
            for neighbor in neighbors:
                try:
                    nearby.append(self.cached(neighbor, settings, (64, 40)))
                except ValueError:
                    placeholder = Image.new("RGB", (64, 40), "#283747")
                    nearby.append(placeholder)
            info = (f"{source.path.name}   ·   {image_size[0]} × {image_size[1]}   ·   "
                    f"{source.size / 1024:,.1f} KiB")
            return number, image, info, nearby
        except Exception as error:
            if image is not None:
                image.close()
            return number, None, str(error), nearby
        finally:
            if following is not None:
                following.close()

    def close(self):
        self.pending = None
        self.picture = None
        self.thumbnail_pictures.clear()
        future, self.current = self.current, None
        self.pool.shutdown(wait=False, cancel_futures=True)
        if future is None:
            self.release()
        else:
            future.add_done_callback(self.release)

    def release(self, future=None):
        if future and not future.cancelled() and future.exception() is None:
            _, image, _, nearby = future.result()
            if image is not None:
                image.close()
            for item in nearby:
                item.close()
        for image in self.cache.values():
            image.close()
        self.cache.clear()
