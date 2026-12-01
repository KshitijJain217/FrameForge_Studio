"""One-worker preview rendering and bounded thumbnail caching."""

from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from PIL import Image, ImageTk

from .images import draw_overlay, render_source, source_dimensions
from .model import ANIMATIONS


class Preview:
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="preview")
        self.cache = OrderedDict()
        self.current = None
        self.pending = None
        self.sequence = 0
        self.picture = None
        self.thumbnail_pictures = []

    def request(self, source, settings, max_size, position, elapsed, canvas_source, neighbors=()):
        self.sequence += 1
        self.pending = (self.sequence, source, settings, max_size, position,
                        elapsed, canvas_source, neighbors)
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
            if number != self.sequence and self.picture is not None and image is None:
                return None
            if image is None:
                self.picture = None
                widget.configure(image="", text="Preview unavailable")
            else:
                self.picture = ImageTk.PhotoImage(image, master=widget)
                widget.configure(image=self.picture, text="")
            if number == self.sequence:
                self.thumbnail_pictures = [ImageTk.PhotoImage(item, master=widget)
                                           for item in nearby]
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
        key = (source, settings, dimensions)
        if key not in self.cache:
            self.cache[key] = render_source(source, settings, dimensions, preview=True)
            if len(self.cache) > 12:
                _, discarded = self.cache.popitem(last=False)
                discarded.close()
        self.cache.move_to_end(key)
        return self.cache[key].copy()

    def render(self, request):
        number, source, settings, max_size, index, elapsed, canvas_source, neighbors = request
        nearby = []
        try:
            image_size = source_dimensions(source.path, settings.exif)
            try:
                canvas_size = source_dimensions(canvas_source.path, settings.exif)
            except ValueError:
                canvas_size = image_size
            width, height = settings.dimensions(canvas_size)
            scale = min(max_size[0] / width, max_size[1] / height, 1)
            dimensions = max(2, round(width * scale)), max(2, round(height * scale))
            if settings.format not in ANIMATIONS:
                settings = replace(settings, transparency=False)
            image = self.cached(source, settings, dimensions)
            try:
                draw_overlay(image, settings, elapsed, index + 1, scale)
            except Exception:
                image.close()
                raise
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
            return number, None, str(error), nearby

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)
