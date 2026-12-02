"""CustomTkinter settings form shared by export, effects and resource tabs."""

from dataclasses import asdict
import tkinter as tk
from tkinter import colorchooser, filedialog

import customtkinter as ctk

from .model import (ANIMATIONS, ASPECTS, AUTO_MODE, CODECS, ENCODING_PRESETS, RESOLUTIONS, TIMING_FIELDS, Settings,
                    encoding_controls)


FPS_VALUES = ("0.5", "1", "5", "10", "15", "23.976", "24", "25", "29.97", "30",
              "50", "59.94", "60", "120")
AVAILABILITY_FIELDS = {"format", "codec", "resolution", "timing", "bitrate", "hardware",
                       "audio_remove", "aspect", "loop_mode", "audio", "narration",
                       "audio_muted", "narration_muted"}


PAGE_FIELDS = {
    "Export": [
        ("Container and encoding",),
        ("format", "Output format", tuple(CODECS)),
        ("codec", "Video or animation codec", tuple(CODECS["mp4"])),
        ("preset", "Encoding preset", ENCODING_PRESETS),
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
        ("fps", "Encoded FPS", "fps"),
        ("frame_delay", "Seconds per image"),
        ("total_duration", "Target duration (seconds)"),
        ("speed", "Export speed multiplier", "speed"),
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
    "Audio": [("audio_remove", "Export without audio")],
    "Resources": [
        ("mode", "Resource mode", ("Eco", "Balanced", "Performance", AUTO_MODE)),
        ("threads", "Encoder threads (blank for auto)"),
        ("filter_threads", "Filter threads (blank for auto)"),
        ("priority", "Encoder priority", ("Auto", "Low", "Normal", "Above normal")),
        ("hardware", "Try AMD hardware encoding with software fallback"),
    ],
}

for track, title in (("audio", "Background music"), ("narration", "Narration")):
    PAGE_FIELDS["Audio"].extend([
        (title,), (track, "Audio file", "audio"), (f"{track}_muted", "Mute track"),
        (f"{track}_offset", "Timeline start (seconds)"), (f"{track}_volume", "Volume multiplier"),
        (f"{track}_start", "Trim start (seconds)"), (f"{track}_end", "Trim end (seconds)"),
        (f"{track}_loop", "Loop the trimmed clip"), (f"{track}_fade_in", "Fade in (seconds)"),
        (f"{track}_fade_out", "Fade out (seconds)"),
    ])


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
        self.widgets, self.browse, self.help = {}, {}, {}
        self.field_states, self.notes = {}, {}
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
            if page == "Audio":
                self.add_note(page, "audio")
            for field in fields:
                self.add_field(page, *field)
                if field[0] in {"preset", "crf", "bitrate", "quality", "compression", "timing"}:
                    self.add_note(page, field[0])
        for key, variable in self.variables.items():
            variable.trace_add("write", lambda *_, field=key: self.on_change(field))
        self.sync_codecs()
        self.updating = False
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
            button = ctk.CTkButton(box, width=52, text="Browse",
                                   command=lambda: self.pick_file(var, types))
            button.grid(row=row, column=2, padx=(5, 0))
            self.browse[key] = button
        elif kind == "fps" and key == "fps":
            slider = ctk.CTkSlider(box, from_=1, to=120, number_of_steps=119,
                                  command=lambda value: var.set(str(round(value))))
            slider.grid(row=row + 1, column=1, sticky="ew", pady=(0, 6))
            slider.set(30)

            def synchronize(*_):
                try:
                    from .model import rate
                    value = max(1, round(float(rate(var.get()))))
                    if slider.get() != value:
                        slider.set(value)
                except ValueError:
                    pass

            var.trace_add("write", synchronize)
            synchronize()
            self.next_rows[page] += 1
        elif isinstance(kind, str) and kind != "speed":
            Tooltip(widget, kind)
        elif key in {"width", "height"}:
            Tooltip(widget, "Used when the resolution is Custom.")

    def add_note(self, page, key):
        row = self.next_rows[page]
        self.next_rows[page] += 1
        self.help[key] = ctk.CTkLabel(self.pages[page], text="", wraplength=280, justify="left",
                                      anchor="w", text_color=("#4a5768", "#b8c5d4"))
        self.help[key].grid(row=row, column=0, columnspan=3, sticky="ew", pady=(0, 5))

    def pick_color(self, variable):
        _, value = colorchooser.askcolor(variable.get(), parent=self.tabs)
        if value:
            variable.set(value)

    def pick_file(self, variable, types):
        path = filedialog.askopenfilename(parent=self.tabs, filetypes=(*types, ("All files", "*")))
        if path:
            variable.set(path)

    def on_change(self, field):
        if self.updating:
            return
        if field == "format":
            self.updating = True
            try:
                self.sync_codecs()
            finally:
                self.updating = False
        if field in AVAILABILITY_FIELDS:
            self.availability()
        self.changed(field)

    def availability(self):
        container = self.variables["format"].get()
        codec = self.variables["codec"].get()
        resolution = self.variables["resolution"].get()
        timing = self.variables["timing"].get()
        animation = container in ANIMATIONS
        h26x = codec in {"H.264", "H.265"}
        bitrate = bool(self.variables["bitrate"].get()) and not animation
        hardware = h26x and self.variables["hardware"].get()
        audio = not animation and not self.variables["audio_remove"].get()
        active = {
            "width": resolution == "Custom", "height": resolution == "Custom",
            "custom_aspect": self.variables["aspect"].get() == "Custom",
            **{field: timing == mode for mode, field in TIMING_FIELDS.items()},
            **encoding_controls(container, codec, bitrate),
            "pixel_format": container != "gif", "loop_mode": animation,
            "loop_count": animation and self.variables["loop_mode"].get() == "Finite",
            "palette": container == "gif", "dither": container == "gif",
            "transparency": animation, "hardware": h26x, "audio_remove": not animation,
        }
        for key in ("audio", "narration"):
            active[key] = audio
            active[f"{key}_muted"] = audio and bool(self.variables[key].get())
            options_enabled = active[f"{key}_muted"] and not self.variables[f"{key}_muted"].get()
            for suffix in ("offset", "volume", "start", "end", "loop", "fade_in", "fade_out"):
                active[f"{key}_{suffix}"] = options_enabled
        for key, enabled in active.items():
            if self.field_states.get(key) != enabled:
                state = "normal" if enabled else "disabled"
                self.widgets[key].configure(state=state)
                if key in {"audio", "narration"}:
                    self.browse[key].configure(state=state)
                self.field_states[key] = enabled
        notes = {
            "timing": "Image overrides take priority over segment timing and this base setting. "
                      "Repetitions and export speed affect duration. Encoded FPS rounds frame boundaries.",
            "audio": ("This format exports silently. Your track settings are saved." if animation else
                      "Music and narration use the video timeline. Clear a path to remove its track."),
            "preset": ("Software fallback uses this preset. AMF speed follows the resource mode."
                       if hardware else "Faster presets save encoding time. Slower presets can use fewer bits."
                       if h26x else "This codec uses a fixed encoder speed preset."),
            "crf": ("Target bitrate takes priority." if bitrate else
                    "0–51 effective. AMF uses this as its fixed quantizer. Lower preserves more detail."
                    if hardware else "0–51 effective. Lower preserves more detail." if h26x else
                    "0–63. Lower preserves more detail." if active["crf"] else "This codec does not use CRF."),
            "bitrate": ("Target video data rate. File size also depends on audio and container overhead."
                        if not animation else "Animation size depends on the images and animation settings."),
            "quality": ("Higher values retain more detail and can increase file size."
                        if active["quality"] else "The active encoder or bitrate controls quality."),
            "compression": {"webp": "0–6 effective. Higher levels spend more time compressing each frame.",
                            "apng": "0–9. Higher levels compress more slowly with the same image quality.",
                            "gif": "Values 2–9 enable GIF frame optimization. Values 0–1 disable it."
                            }.get(container, "The video encoder handles compression."),
        }
        for key, note in notes.items():
            if self.notes.get(key) != note:
                self.help[key].configure(text=note)
                self.notes[key] = note

    def sync_codecs(self):
        options = list(CODECS[self.variables["format"].get()])
        if self.codecs.cget("values") != options:
            self.codecs.configure(values=options)
        if self.variables["codec"].get() not in options:
            self.variables["codec"].set(options[0])

    def read(self):
        return Settings.from_dict({key: value.get() for key, value in self.variables.items()})

    def load(self, settings):
        self.updating = True
        try:
            for key, value in asdict(settings).items():
                if self.variables[key].get() != value:
                    self.variables[key].set(value)
            self.sync_codecs()
        finally:
            self.updating = False
        self.availability()
        self.changed()
