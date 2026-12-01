"""CustomTkinter settings form shared by export, effects and resource tabs."""

from dataclasses import asdict
import tkinter as tk
from tkinter import colorchooser, filedialog

import customtkinter as ctk

from .model import ANIMATIONS, ASPECTS, CODECS, RESOLUTIONS, Settings


FPS_VALUES = ("0.5", "1", "5", "10", "15", "23.976", "24", "25", "29.97", "30",
              "50", "59.94", "60", "120")


PAGE_FIELDS = {
    "Export": [
        ("Container and encoding",),
        ("format", "Output format", tuple(CODECS)),
        ("codec", "Video or animation codec", tuple(CODECS["mp4"])),
        ("preset", "Encoding preset", ("ultrafast", "superfast", "veryfast", "faster",
                                      "fast", "medium", "slow", "slower", "veryslow")),
        ("crf", "Constant rate factor", "Lower values preserve more detail for CRF encoders."),
        ("bitrate", "Target bitrate (kbps)", "Leave empty to use the chosen quality controls."),
        ("quality", "Output quality (0–100)"),
        ("compression", "Compression level (0–9)"),
        ("pixel_format", "Pixel format", ("Auto", "yuv420p", "yuv444p", "rgb24", "rgba")),
        ("preserve_metadata", "Copy supported title, author and date tags"),
        ("Canvas",),
        ("resolution", "Resolution", ("Original", *RESOLUTIONS, "Custom")),
        ("width", "Custom width (px)"), ("height", "Custom height (px)"),
        ("aspect", "Aspect ratio", ("Original", *ASPECTS, "Custom")),
        ("custom_aspect", "Custom aspect ratio"),
        ("resize", "Resize mode", ("Fit", "Fill", "Crop", "Stretch", "Letterbox")),
        ("background", "Padding color", "color"),
        ("Animation",),
        ("loop_mode", "Loop mode", ("Infinite", "Finite", "No loop")),
        ("loop_count", "Finite loop count"),
        ("palette", "GIF palette colors (4–256)"),
        ("dither", "GIF dithering", ("sierra2_4a", "sierra2", "bayer", "floyd_steinberg", "none")),
        ("transparency", "Preserve animation transparency"),
    ],
    "Timing": [
        ("timing", "Source timing", ("Image rate", "Frame delay", "Target duration")),
        ("image_rate", "Images per second", "fps"),
        ("fps", "Encoded frames per second", "fps"),
        ("frame_delay", "Seconds per image"),
        ("total_duration", "Target duration (seconds)"),
        ("speed", "Playback multiplier", "speed"),
        ("repeat", "Sequence repetitions"),
        ("skip_stride", "Keep every Nth source image"),
        ("reverse", "Play sequence in reverse"),
        ("ping_pong", "Ping-pong playback"),
        ("allow_drops", "Allow frames to be dropped when timing requires it"),
        ("skip_invalid", "Skip unreadable images after validation"),
    ],
    "Effects": [
        ("Image adjustments",),
        ("crop", "Crop (left, top, right, bottom)"),
        ("rotation", "Clockwise rotation (degrees)"),
        ("brightness", "Brightness multiplier"),
        ("contrast", "Contrast multiplier"),
        ("saturation", "Saturation multiplier"),
        ("flip_x", "Flip horizontally"), ("flip_y", "Flip vertically"),
        ("grayscale", "Grayscale"), ("exif", "Correct EXIF orientation"),
        ("Motion and transitions",),
        ("motion", "Motion", ("None", "Zoom in", "Zoom out", "Pan", "Ken Burns")),
        ("transition", "Transition", ("None", "Crossfade", "Slide")),
        ("transition_duration", "Transition length (seconds)"),
        ("fade_in", "Fade in (seconds)"), ("fade_out", "Fade out (seconds)"),
        ("Text and watermark",),
        ("overlay_mode", "Overlay type", ("Text", "Timestamp", "Frame number")),
        ("overlay", "Title or caption"), ("watermark", "Watermark text"),
        ("font", "Custom font (optional)", "font"),
        ("font_size", "Font size (px)"), ("font_color", "Text color", "color"),
        ("opacity", "Text opacity (0–1)"),
        ("position", "Vertical position", ("Top", "Middle", "Bottom")),
        ("alignment", "Horizontal alignment", ("Left", "Center", "Right")),
    ],
    "Audio": [
        ("audio", "Background audio", "audio"), ("audio_remove", "Export without audio"),
        ("audio_volume", "Volume multiplier"), ("audio_start", "Trim start (seconds)"),
        ("audio_end", "Trim end (seconds)"), ("audio_loop", "Loop the audio to fill the video"),
        ("audio_fade_in", "Fade in (seconds)"), ("audio_fade_out", "Fade out (seconds)"),
    ],
    "Resources": [
        ("mode", "Resource mode", ("Eco", "Balanced", "Performance")),
        ("threads", "Encoder threads (blank for auto)"),
        ("filter_threads", "Filter threads (blank for auto)"),
        ("priority", "Encoder priority", ("Auto", "Low", "Normal", "Above normal")),
        ("hardware", "Try AMD hardware encoding with software fallback"),
    ],
}


class Tooltip:
    def __init__(self, widget, text):
        self.widget, self.text, self.window, self.timer = widget, text, None, None
        widget.bind("<Enter>", self.schedule, add="+")
        widget.bind("<Leave>", self.hide, add="+")

    def schedule(self, _):
        self.timer = self.widget.after(650, self.show)

    def show(self):
        self.timer = None
        self.window = tk.Toplevel(self.widget)
        self.window.overrideredirect(True)
        x = self.widget.winfo_rootx()
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.window.geometry(f"+{x}+{y}")
        tk.Label(self.window, text=self.text, bg="#243347", fg="#f5f8ff",
                 padx=9, pady=5, wraplength=300, justify="left").pack()

    def hide(self, _):
        if self.timer:
            self.widget.after_cancel(self.timer)
            self.timer = None
        if self.window:
            self.window.destroy()
            self.window = None


class Form:
    def __init__(self, parent, settings, changed):
        self.tabs = ctk.CTkTabview(parent)
        self.tabs.pack(fill="both", expand=True)
        self.pages, self.next_rows = {}, {}
        self.widgets = {}
        self.changed = changed
        self.updating = True
        self.variables = {name: tk.BooleanVar(value=value) if isinstance(value, bool)
                          else tk.StringVar(value=value)
                          for name, value in asdict(settings).items()}
        for page, fields in PAGE_FIELDS.items():
            box = ctk.CTkScrollableFrame(self.tabs.add(page), fg_color="transparent")
            box.pack(fill="both", expand=True)
            box.grid_columnconfigure(1, weight=1, minsize=115)
            self.pages[page], self.next_rows[page] = box, 0
            for field in fields:
                self.add_field(page, *field)
        for variable in self.variables.values():
            variable.trace_add("write", self.on_change)
        self.updating = False
        self.sync_codecs()
        self.availability()

    def add_field(self, page, key, label=None, kind=None):
        box = self.pages[page]
        row = self.next_rows[page]
        self.next_rows[page] += 1
        if label is None:
            ctk.CTkLabel(box, text=key, font=ctk.CTkFont(weight="bold")).grid(
                row=row, column=0, columnspan=3, sticky="w", pady=(12, 4))
            return
        var = self.variables[key]
        if isinstance(var, tk.BooleanVar):
            widget = ctk.CTkCheckBox(box, text=label, variable=var)
            widget.grid(row=row, column=0, columnspan=3, sticky="w", pady=5)
            self.widgets[key] = widget
            return
        caption = ctk.CTkLabel(box, text=label, justify="left", wraplength=170)
        caption.grid(row=row, column=0, sticky="w", padx=(0, 9), pady=4)
        if isinstance(kind, tuple):
            widget = ctk.CTkOptionMenu(box, variable=var, values=list(kind), width=115)
            if key == "codec":
                self.codecs = widget
            if key == "format":
                widget.configure(command=lambda _: self.sync_codecs())
        elif kind in {"fps", "speed"}:
            choices = FPS_VALUES if kind == "fps" else ("0.25", "0.5", "1", "1.5", "2", "4")
            widget = ctk.CTkComboBox(box, variable=var, values=list(choices), width=115)
        else:
            widget = ctk.CTkEntry(box, textvariable=var, width=115)
        widget.grid(row=row, column=1, sticky="ew", pady=4)
        self.widgets[key] = widget
        if kind == "color":
            ctk.CTkButton(box, width=38, text="…", command=lambda: self.pick_color(var)).grid(
                row=row, column=2, padx=(5, 0))
        elif kind in {"audio", "font"}:
            types = (("Audio", "*.mp3 *.wav *.aac *.m4a *.flac *.ogg *.opus *.wma"),)
            if kind == "font":
                types = (("Fonts", "*.ttf *.otf"),)
            ctk.CTkButton(box, width=38, text="…",
                          command=lambda: self.pick_file(var, types)).grid(
                row=row, column=2, padx=(5, 0))
        elif kind == "fps" and key == "fps":
            slider = ctk.CTkSlider(box, from_=1, to=120, number_of_steps=119,
                                  command=lambda value: var.set(str(round(value))))
            slider.grid(row=row + 1, column=1, sticky="ew", pady=(0, 6))
            slider.set(30)

            def synchronize(*_):
                try:
                    from .model import rate
                    slider.set(float(rate(var.get())))
                except ValueError:
                    pass

            var.trace_add("write", synchronize)
            synchronize()
            self.next_rows[page] += 1
        elif isinstance(kind, str) and kind != "speed":
            Tooltip(widget, kind)
        elif key in {"width", "height"}:
            Tooltip(widget, "Used when the resolution is Custom.")

    def pick_color(self, variable):
        _, value = colorchooser.askcolor(variable.get(), parent=self.tabs)
        if value:
            variable.set(value)

    def pick_file(self, variable, types):
        path = filedialog.askopenfilename(parent=self.tabs, filetypes=(*types, ("All files", "*")))
        if path:
            variable.set(path)

    def on_change(self, *_):
        if not self.updating:
            self.availability()
            self.changed()

    def availability(self):
        container = self.variables["format"].get()
        codec = self.variables["codec"].get()
        resolution = self.variables["resolution"].get()
        timing = self.variables["timing"].get()
        animation = container in ANIMATIONS
        h26x = codec in {"H.264", "H.265"}
        active = {
            "width": resolution == "Custom", "height": resolution == "Custom",
            "custom_aspect": self.variables["aspect"].get() == "Custom",
            "frame_delay": timing == "Frame delay", "total_duration": timing == "Target duration",
            "preset": h26x, "crf": h26x or codec in {"VP8", "VP9"}, "bitrate": not animation,
            "quality": codec in {"WebP", "MPEG-4", "Motion JPEG"},
            "compression": animation, "pixel_format": container != "gif", "loop_mode": animation,
            "loop_count": animation and self.variables["loop_mode"].get() == "Finite",
            "palette": container == "gif", "dither": container == "gif",
            "transparency": animation, "hardware": h26x,
        }
        for key, enabled in active.items():
            self.widgets[key].configure(state="normal" if enabled else "disabled")

    def sync_codecs(self):
        options = list(CODECS[self.variables["format"].get()])
        self.codecs.configure(values=options)
        if self.variables["codec"].get() not in options:
            self.variables["codec"].set(options[0])

    def read(self):
        return Settings.from_dict({key: value.get() for key, value in self.variables.items()})

    def load(self, settings):
        self.updating = True
        try:
            for key, value in asdict(settings).items():
                self.variables[key].set(value)
            self.sync_codecs()
        finally:
            self.updating = False
        self.availability()
        self.changed()
