"""FrameForge Studio desktop window."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import logging
import os
from pathlib import Path
import random
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk

from .config import Config, read_json, write_json
from .ffmpeg import tool_pair
from .forms import Form, Tooltip
from .jobs import Job, Jobs
from .media import IMAGE_EXTENSIONS, discover, move_selection, sort_sources
from .model import (PRESETS, Settings, check_destination, estimate, number, rate,
                    sequence_order, timeline, valid_name, warnings_for)
from .preview import Preview
from .resources import MIB, sample


class DropRoot(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.dnd = False
        try:
            from tkinterdnd2 import TkinterDnD
            TkinterDnD._require(self)
            self.dnd = True
        except Exception as error:
            logging.warning("Drag and drop unavailable: %s", error)


class Studio:
    def __init__(self, data):
        self.data = data
        self.config = Config(data / "settings.json")
        ctk.set_appearance_mode(self.config.theme)
        ctk.set_default_color_theme("blue")
        self.root = DropRoot()
        self.root.title("FrameForge Studio")
        self.root.geometry("1370x840")
        self.root.minsize(990, 660)
        icon = Path(__file__).resolve().parents[1] / "assets" / "frameforge.ico"
        if icon.is_file() and sys.platform == "win32":
            self.root.iconbitmap(str(icon))
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.report_callback_exception = self.callback_error
        self.items, self.folders = [], []
        self.importer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="image-import")
        self.import_pending = None
        self.import_kind = None
        self.jobs = Jobs()
        self.preview = Preview()
        self.timer = self.resize_timer = None
        self.playback = None
        self.paused_playback = None
        self.shutting_down = False
        self.job_rows = None
        self.reported_running = False
        self.position = 0
        self.last_metric = 0
        self.directory = tk.StringVar(value=self.config.directory or str(Path.home()))
        self.filename = tk.StringVar(value="frameforge")
        self.batch_pattern = tk.StringVar(value="{folder}")
        self.recursive = tk.BooleanVar(value=False)
        self.sort_method = tk.StringVar(value="Natural filename")
        self.descending = tk.BooleanVar(value=False)
        self.ffmpeg_path = tk.StringVar(value=self.config.ffmpeg)
        self.preview_speed = tk.StringVar(value="1")
        self.preset_name = tk.StringVar(value="Balanced 1080p MP4")
        self.build()
        self.style_native()
        self.refresh_queue()
        self.root.after(60, self.poll)

    def callback_error(self, error_type, error, traceback):
        logging.error("Interface error", exc_info=(error_type, error, traceback))
        self.error(error)

    def run(self):
        self.root.mainloop()

    def error(self, error):
        messagebox.showerror("FrameForge Studio", str(error)[:3600], parent=self.root)

    @staticmethod
    def button(parent, text, command, width=75):
        return ctk.CTkButton(parent, text=text, width=width, command=command)

    @staticmethod
    def pack_row(parent, pady=4):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=pady)
        return row

    @staticmethod
    def heading(parent, text):
        ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=17, weight="bold")).pack(
            anchor="w", padx=12, pady=(8, 4))

    def native_list(self, parent, selection="extended"):
        row = self.pack_row(parent)
        row.pack_configure(fill="both", expand=True)
        box = tk.Listbox(row, selectmode=selection, exportselection=False,
                         highlightthickness=0, relief="flat", activestyle="none",
                         height=6, font=("Segoe UI", 10))
        bar = ctk.CTkScrollbar(row, command=box.yview, width=13)
        box.configure(yscrollcommand=bar.set)
        box.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        return box

    def build(self):
        header = self.pack_row(self.root, 8)
        ctk.CTkLabel(header, text="FrameForge Studio", font=ctk.CTkFont(
            family="Segoe UI", size=26, weight="bold")).pack(side="left")
        self.button(header, "Diagnostics", self.open_log, 95).pack(side="right", padx=(6, 0))
        ctk.CTkOptionMenu(header, values=["Dark", "Light"], width=90,
                          command=self.theme, variable=tk.StringVar(value=self.config.theme)).pack(
            side="right")
        main = ctk.CTkTabview(self.root)
        main.pack(fill="both", expand=True, padx=10, pady=(0, 5))
        editor = main.add("Studio")
        batch = main.add("Batch Export")
        self.build_editor(editor)
        self.build_batch(batch)
        status = self.pack_row(self.root, 5)
        self.status = ctk.CTkLabel(status, text="Ready", anchor="w")
        self.status.pack(side="left", fill="x", expand=True)
        self.resources = ctk.CTkLabel(status, text="Reading system resources…")
        self.resources.pack(side="right")
        self.root.bind("<Control-o>", lambda _: self.pick_images())
        self.root.bind("<Control-Shift-O>", lambda _: self.pick_folder())
        self.root.bind("<Control-Return>", lambda _: self.enqueue_current())
        self.root.bind("<Escape>", lambda _: self.pause())

    def build_editor(self, parent):
        parent.grid_columnconfigure(0, weight=2, minsize=250)
        parent.grid_columnconfigure(1, weight=3, minsize=300)
        parent.grid_columnconfigure(2, weight=3, minsize=370)
        parent.grid_rowconfigure(0, weight=1)
        queue, view, settings = [ctk.CTkFrame(parent) for _ in range(3)]
        for col, box in enumerate((queue, view, settings)):
            box.grid(row=0, column=col, sticky="nsew", padx=4, pady=4)

        self.heading(queue, "Image queue")
        row = self.pack_row(queue)
        self.button(row, "Add files", self.pick_images).pack(side="left")
        self.button(row, "Add folder", self.pick_folder).pack(side="left", padx=5)
        ctk.CTkCheckBox(self.pack_row(queue), text="Include subfolders",
                        variable=self.recursive).pack(side="left")
        row = self.pack_row(queue)
        ctk.CTkOptionMenu(row, variable=self.sort_method, width=137, values=[
            "Natural filename", "Alphabetical", "Created", "Modified", "File size"
        ], command=lambda _: self.sort_queue()).pack(side="left", fill="x", expand=True)
        ctk.CTkCheckBox(row, text="Desc", width=52, variable=self.descending,
                        command=self.sort_queue).pack(side="right", padx=(5, 0))
        self.queue = self.native_list(queue)
        self.queue.bind("<<ListboxSelect>>", self.queue_select)
        self.queue.bind("<Double-Button-1>", lambda _: self.set_duration())
        self.queue.bind("<Control-a>", lambda _: self.select_all())
        self.queue.bind("<Delete>", lambda _: self.remove_selected())
        self.queue.bind("<Alt-Up>", lambda _: self.move(-1))
        self.queue.bind("<Alt-Down>", lambda _: self.move(1))
        if self.root.dnd:
            from tkinterdnd2 import DND_FILES
            self.queue.drop_target_register(DND_FILES)
            self.queue.dnd_bind("<<Drop>>", self.drop_files)
        row = self.pack_row(queue)
        for text, action in (("↑", lambda: self.move(-1)), ("↓", lambda: self.move(1)),
                             ("All", self.select_all), ("None", self.deselect),
                             ("Remove", self.remove_selected)):
            self.button(row, text, action, 39).pack(side="left", fill="x", expand=True, padx=1)
        row = self.pack_row(queue)
        for text, action in (("Reverse", self.reverse_queue), ("Shuffle", self.shuffle_queue),
                             ("Duration", self.set_duration), ("Clear", self.clear_queue)):
            self.button(row, text, action, 45).pack(side="left", fill="x", expand=True, padx=1)
        self.count = ctk.CTkLabel(self.pack_row(queue), text="", anchor="w")
        self.count.pack(fill="x")
        Tooltip(self.queue, "Drop files and folders here. Double-click a row to edit its duration."
                if self.root.dnd else "Double-click a row to edit its duration.")

        self.heading(view, "Preview")
        self.view_panel = ctk.CTkFrame(view, fg_color=("#dce2eb", "#121821"))
        self.view_panel.pack(fill="both", expand=True, padx=10, pady=(4, 6))
        self.view_panel.pack_propagate(False)
        self.canvas = tk.Label(self.view_panel, text="Import images to preview", relief="flat",
                               highlightthickness=0, font=("Segoe UI", 12))
        self.canvas.pack(fill="both", expand=True)
        self.view_panel.bind("<Configure>", self.preview_resize)
        filmstrip = ctk.CTkFrame(view, fg_color="transparent", height=44)
        filmstrip.pack(fill="x", padx=10, pady=(0, 4))
        filmstrip.pack_propagate(False)
        self.thumbnails = [tk.Label(filmstrip, borderwidth=0, highlightthickness=0)
                           for _ in range(3)]
        for thumbnail in self.thumbnails:
            thumbnail.pack(side="left", padx=(0, 5))
        self.metadata = ctk.CTkLabel(view, text="", wraplength=310)
        self.metadata.pack(fill="x", padx=9)
        controls = self.pack_row(view)
        self.button(controls, "Previous", lambda: self.navigate(-1), 65).pack(side="left")
        self.play = self.button(controls, "Play", self.toggle_play, 55)
        self.play.pack(side="left", padx=4)
        self.button(controls, "Next", lambda: self.navigate(1), 50).pack(side="left")
        ctk.CTkComboBox(controls, variable=self.preview_speed, width=68,
                        values=["0.25", "0.5", "1", "1.5", "2", "4"]).pack(side="right")
        Tooltip(controls, "Preview playback multiplier")
        row = self.pack_row(view)
        self.slider = ctk.CTkSlider(row, from_=1, to=2, command=self.seek)
        self.slider.pack(side="left", expand=True, fill="x")
        self.frame_label = ctk.CTkLabel(row, text="—", width=80)
        self.frame_label.pack(side="right")
        self.estimate = ctk.CTkLabel(view, text="", wraplength=350, justify="left")
        self.estimate.pack(fill="x", padx=10, pady=(0, 6))

        self.heading(settings, "Export settings")
        row = self.pack_row(settings)
        self.preset_menu = ctk.CTkOptionMenu(row, variable=self.preset_name, width=160,
                                             command=self.load_preset, values=self.preset_names())
        self.preset_menu.pack(side="left", expand=True, fill="x")
        self.button(row, "Manage", self.preset_dialog, 64).pack(side="right", padx=(5, 0))
        form_panel = ctk.CTkFrame(settings, fg_color="transparent")
        form_panel.pack(fill="both", expand=True, padx=7)
        self.form = Form(form_panel, self.config.settings, self.schedule_update)
        resource = self.form.pages["Resources"]
        row = self.form.next_rows["Resources"]
        ctk.CTkEntry(resource, textvariable=self.ffmpeg_path, placeholder_text="FFmpeg path").grid(
            row=row, column=0, columnspan=2, sticky="ew", pady=8)
        self.button(resource, "Browse", self.pick_ffmpeg, 55).grid(row=row, column=2, padx=4)
        self.ffmpeg_status = ctk.CTkLabel(resource, text="", wraplength=270, justify="left")
        self.ffmpeg_status.grid(row=row + 1, column=0, columnspan=3, sticky="w")
        row = self.pack_row(settings)
        ctk.CTkEntry(row, textvariable=self.directory).pack(side="left", expand=True, fill="x")
        self.button(row, "Folder", self.pick_destination, 60).pack(side="right", padx=(5, 0))
        row = self.pack_row(settings)
        ctk.CTkEntry(row, textvariable=self.filename, placeholder_text="Output filename").pack(
            side="left", expand=True, fill="x")
        self.button(row, "Queue export", self.enqueue_current, 100).pack(
            side="right", padx=(5, 0))
        self.show_tool_status()

    def build_batch(self, parent):
        parent.grid_columnconfigure(0, weight=1, minsize=310)
        parent.grid_columnconfigure(1, weight=2)
        parent.grid_rowconfigure(0, weight=1)
        folders, jobs = ctk.CTkFrame(parent), ctk.CTkFrame(parent)
        folders.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        jobs.grid(row=0, column=1, sticky="nsew", padx=4, pady=4)
        self.heading(folders, "Source folders")
        row = self.pack_row(folders)
        self.button(row, "Add folder", self.add_batch_folder).pack(side="left")
        self.button(row, "Add subfolders", self.add_batch_children, 106).pack(side="left", padx=5)
        self.button(row, "Remove", self.remove_batch_folders).pack(side="right")
        self.batch_list = self.native_list(folders)
        ctk.CTkLabel(folders, text="Output name pattern", anchor="w").pack(fill="x", padx=10)
        ctk.CTkEntry(self.pack_row(folders), textvariable=self.batch_pattern).pack(fill="x")
        ctk.CTkLabel(folders, text="Use {folder} or {index}. Exports use the settings from Studio.",
                     wraplength=270, justify="left").pack(anchor="w", padx=10, pady=5)
        row = self.pack_row(folders)
        self.button(row, "Queue folder exports", self.enqueue_batch, 155).pack(side="left")
        self.heading(jobs, "Conversion jobs")
        self.job_list = self.native_list(jobs, selection="browse")
        self.job_list.bind("<<ListboxSelect>>", lambda _: self.update_jobs(self.jobs.snapshot()))
        row = self.pack_row(jobs)
        for text, callback in (("Cancel job", self.cancel_job), ("Cancel all", self.jobs.cancel),
                               ("Retry job", self.retry_job)):
            self.button(row, text, callback, 90).pack(side="left", padx=(0, 5))
        self.job_detail = ctk.CTkLabel(jobs, text="No queued exports", justify="left",
                                      wraplength=520, anchor="w")
        self.job_detail.pack(fill="x", padx=12, pady=4)
        self.progress = ctk.CTkProgressBar(self.pack_row(jobs))
        self.progress.pack(fill="x")
        self.progress.set(0)
        self.batch_progress = ctk.CTkProgressBar(self.pack_row(jobs))
        self.batch_progress.pack(fill="x")
        self.batch_progress.set(0)
        self.batch_summary = ctk.CTkLabel(jobs, text="", anchor="w")
        self.batch_summary.pack(fill="x", padx=12, pady=(3, 10))

    def style_native(self):
        dark = self.config.theme == "Dark"
        foreground = "#e8eef7" if dark else "#182234"
        panel = "#18202c" if dark else "#f3f6fa"
        for widget in (self.queue, self.batch_list, self.job_list):
            widget.configure(bg=panel, fg=foreground,
                             selectbackground="#225d9c", selectforeground="#ffffff")
        self.canvas.configure(bg="#121821" if dark else "#dce2eb", fg=foreground)
        for thumbnail in self.thumbnails:
            thumbnail.configure(bg=panel)

    def theme(self, theme):
        self.config.theme = theme
        ctk.set_appearance_mode(theme)
        self.style_native()
        self.save()

    def open_log(self):
        path = self.data / "frameforge.log"
        if not path.exists():
            path.touch()
        if sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", str(path)], stdin=subprocess.DEVNULL)

    def pick_images(self):
        pattern = " ".join(f"*{ext}" for ext in sorted(IMAGE_EXTENSIONS))
        paths = filedialog.askopenfilenames(parent=self.root,
                                           filetypes=(("Image files", pattern), ("All files", "*")))
        self.import_files(paths)

    def pick_folder(self):
        path = filedialog.askdirectory(parent=self.root)
        if path:
            self.import_files((path,))

    def drop_files(self, event):
        self.import_files(self.root.tk.splitlist(event.data))

    def import_files(self, paths):
        if not paths:
            return
        if self.import_pending is not None:
            self.error("An import is already running.")
            return
        self.import_kind = "images"
        self.import_pending = self.importer.submit(discover, paths,
                                                   self.recursive.get(), tuple(self.items))
        self.status.configure(text="Scanning images…")

    def queue_select(self, _):
        selection = self.queue.curselection()
        if selection:
            self.pause()
            self.show_position(self.queue.index(tk.ACTIVE) if len(selection) > 1 else selection[0])

    def refresh_queue(self, selection=()):
        self.pause()
        self.queue.delete(0, tk.END)
        labels = [item.path.name + (f"  [{item.duration}s]" if item.duration else "")
                  for item in self.items]
        for start in range(0, len(labels), 500):
            self.queue.insert(tk.END, *labels[start:start + 500])
        if self.items:
            index = min(self.position, len(self.items) - 1)
            indices = selection or (index,)
            for selected in indices:
                self.queue.selection_set(selected)
            self.queue.activate(indices[0])
            self.queue.see(indices[0])
            self.show_position(indices[0])
        else:
            self.canvas.configure(image="", text="Import images to preview")
            self.preview.sequence += 1
            self.preview.pending = None
            self.preview.picture = None
            self.preview.thumbnail_pictures = []
            for thumbnail in self.thumbnails:
                thumbnail.configure(image="")
            self.metadata.configure(text="")
            self.frame_label.configure(text="—")
        self.slider.configure(to=max(2, len(self.items)), number_of_steps=max(1, len(self.items)-1))
        self.slider.set(self.position + 1 if self.items else 1)
        total = sum(item.size for item in self.items)
        self.count.configure(text=f"{len(self.items):,} images  ·  {total / MIB:,.1f} MiB")
        self.schedule_update()

    def sort_queue(self):
        self.items = sort_sources(self.items, self.sort_method.get(), self.descending.get())
        self.refresh_queue()

    def move(self, direction):
        selection = move_selection(self.items, self.queue.curselection(), direction)
        self.refresh_queue(selection)
        return "break"

    def select_all(self):
        self.queue.selection_set(0, tk.END)
        return "break"

    def deselect(self):
        self.queue.selection_clear(0, tk.END)

    def remove_selected(self):
        removed = set(self.queue.curselection())
        self.items = [item for index, item in enumerate(self.items) if index not in removed]
        self.refresh_queue()

    def clear_queue(self):
        self.items.clear()
        self.position = 0
        self.refresh_queue()

    def reverse_queue(self):
        self.items.reverse()
        self.refresh_queue()

    def shuffle_queue(self):
        random.shuffle(self.items)
        self.refresh_queue()

    def set_duration(self):
        indices = self.queue.curselection()
        if not indices:
            self.error("Select one or more images first.")
            return
        value = simpledialog.askstring("Image duration",
                                       "Seconds per image (blank uses the sequence settings)",
                                       initialvalue=self.items[indices[0]].duration,
                                       parent=self.root)
        if value is not None:
            value = value.strip()
            if value:
                number(value, "Image duration", 0.001, 86400)
            for index in indices:
                self.items[index] = replace(self.items[index], duration=value)
            self.refresh_queue(indices)

    def preview_resize(self, _):
        if self.resize_timer:
            self.root.after_cancel(self.resize_timer)
        self.resize_timer = self.root.after(130, self.resize_preview)

    def resize_preview(self):
        self.resize_timer = None
        self.show_position(self.position)

    def show_position(self, index, elapsed=0):
        if not self.items:
            return
        self.position = min(max(0, index), len(self.items) - 1)
        self.slider.set(self.position + 1)
        self.frame_label.configure(text=f"{self.position + 1:,} / {len(self.items):,}")
        try:
            settings = self.form.read()
        except ValueError:
            settings = self.config.settings
        cap = 320 if settings.mode == "Eco" or any(
            row[1] == "Running" for row in self.jobs.snapshot()) else 680
        width = min(cap, max(80, self.view_panel.winfo_width() - 10))
        height = min(cap, max(80, self.view_panel.winfo_height() - 10))
        primary = self.items[-1] if settings.reverse else self.items[0]
        start = max(0, self.position - 1)
        neighbors = self.items[start:start + 3] if self.playback is None else ()
        self.preview.request(self.items[self.position], settings, (width, height),
                             self.position, elapsed, primary, neighbors)

    def navigate(self, delta):
        self.pause()
        self.show_position(self.position + delta)
        self.queue.selection_clear(0, tk.END)
        self.queue.selection_set(self.position)
        self.queue.see(self.position)

    def seek(self, value):
        self.pause()
        self.show_position(round(value) - 1)

    def toggle_play(self):
        if self.playback is not None:
            self.pause(remember=True)
            return
        if not self.items:
            return
        if self.paused_playback is not None:
            elapsed, fps, speed, frames, current, last_end = self.paused_playback
            self.playback = time.monotonic() - elapsed, fps, speed, frames, current, last_end
            self.paused_playback = None
            self.play.configure(text="Pause")
            return
        settings = self.form.read()
        speed = number(self.preview_speed.get(), "Preview speed", 0.01, 100)
        frames = ((index, start, end) for index, start, end in timeline(tuple(self.items), settings)
                  if end > start)
        fps = float(rate(settings.fps))
        self.playback = time.monotonic(), fps, speed, frames, next(frames, None), 0
        self.play.configure(text="Pause")

    def pause(self, remember=False):
        if remember and self.playback is not None:
            started, *tail = self.playback
            self.paused_playback = (time.monotonic() - started, *tail)
        else:
            self.paused_playback = None
        self.playback = None
        self.play.configure(text="Play")

    def tick_preview(self):
        if self.playback is None:
            return
        started, fps, speed, frames, current, last_end = self.playback
        target = int((time.monotonic() - started) * fps * speed)
        last = None
        # Bound work per tick when preview falls behind on a very fast sequence.
        for _ in range(240):
            if current is None or current[1] > target:
                break
            last = current
            current = next(frames, None)
        if last:
            self.show_position(last[0], last[1] / fps)
            last_end = last[2]
        if current is None and target >= last_end:
            self.pause()
        else:
            self.playback = started, fps, speed, frames, current, last_end

    def schedule_update(self):
        self.paused_playback = None
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.timer = self.root.after(220, self.update_estimate)

    def update_estimate(self):
        self.timer = None
        try:
            settings = self.form.read()
            if not self.items:
                self.estimate.configure(text="Import images to estimate the output duration.")
                return
            frames, dropped = estimate(self.items, settings)
            seconds = frames / float(rate(settings.fps))
            summary = f"{seconds:,.2f} s  ·  {frames:,} encoded frames"
            if dropped:
                summary += f"  ·  {dropped:,} dropped"
            if settings.bitrate:
                summary += f"  ·  ~{seconds * int(settings.bitrate) * 125 / MIB:,.1f} MiB"
            if settings.format == "gif" and rate(settings.fps) > 20:
                summary += "\nHigh-FPS GIF playback varies by viewer."
            self.estimate.configure(text=summary)
            if self.playback is None:
                self.show_position(self.position)
        except ValueError as error:
            self.estimate.configure(text=str(error))

    def preset_names(self):
        return list(PRESETS) + list(self.config.presets)

    def load_preset(self, name):
        self.form.load(self.config.presets.get(name) or PRESETS[name])

    def preset_dialog(self):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Manage presets")
        dialog.geometry("360x245")
        dialog.transient(self.root)
        dialog.grab_set()
        ctk.CTkLabel(dialog, text=self.preset_name.get(),
                     font=ctk.CTkFont(weight="bold")).pack(pady=12)
        actions = (("Save as…", self.save_preset), ("Rename", self.rename_preset),
                   ("Delete", self.delete_preset), ("Import JSON…", self.import_preset),
                   ("Export JSON…", self.export_preset), ("Restore defaults", self.restore_defaults))
        for index, (name, action) in enumerate(actions):
            if index % 2 == 0:
                row = self.pack_row(dialog)

            def run(callback=action):
                dialog.destroy()
                callback()

            button = self.button(row, name, run, 130)
            button.pack(side="left", fill="x", expand=True, padx=4)
            if name in {"Rename", "Delete"} and self.preset_name.get() not in self.config.presets:
                button.configure(state="disabled")

    def preset_input(self, title, proposed=""):
        value = simpledialog.askstring(title, "Preset name", initialvalue=proposed,
                                       parent=self.root)
        if value is None:
            return None
        value = value.strip()
        if not value or value in PRESETS or (value in self.config.presets and value != proposed):
            raise ValueError("Choose a unique preset name.")
        return value

    def update_presets(self, name):
        self.preset_menu.configure(values=self.preset_names())
        self.preset_name.set(name)
        self.save()

    def save_preset(self):
        name = self.preset_input("Save export preset")
        if name:
            self.config.presets[name] = self.form.read()
            self.update_presets(name)

    def rename_preset(self):
        old = self.preset_name.get()
        name = self.preset_input("Rename preset", old)
        if name and name != old:
            self.config.presets[name] = self.config.presets.pop(old)
            self.update_presets(name)

    def delete_preset(self):
        name = self.preset_name.get()
        if messagebox.askyesno("Delete preset", f"Delete {name}?", parent=self.root):
            del self.config.presets[name]
            self.update_presets("Balanced 1080p MP4")
            self.load_preset(self.preset_name.get())

    def import_preset(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=(("JSON", "*.json"),))
        if path:
            data = read_json(Path(path))
            settings = Settings.from_dict(data["settings"])
            name = self.preset_input("Import preset", str(data.get("name", Path(path).stem)))
            if name:
                if name in self.config.presets:
                    raise ValueError("Choose a unique preset name.")
                self.config.presets[name] = settings
                self.form.load(settings)
                self.update_presets(name)

    def export_preset(self):
        settings = self.form.read()
        path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json",
                                            filetypes=(("JSON", "*.json"),),
                                            initialfile=self.preset_name.get() + ".json")
        if path:
            write_json(Path(path), {"name": self.preset_name.get(), "settings": asdict(settings)})

    def restore_defaults(self):
        self.form.load(Settings())
        self.update_presets("Balanced 1080p MP4")

    def pick_ffmpeg(self):
        path = filedialog.askopenfilename(parent=self.root, filetypes=(
            ("FFmpeg", "ffmpeg.exe"), ("All files", "*")))
        if path:
            self.ffmpeg_path.set(path)
            self.show_tool_status()
            self.save()

    def show_tool_status(self):
        try:
            tools = tool_pair(self.ffmpeg_path.get())
            self.ffmpeg_status.configure(text="FFmpeg and FFprobe found")
            Tooltip(self.ffmpeg_status, tools.ffmpeg)
        except FileNotFoundError:
            self.ffmpeg_status.configure(text="FFmpeg and FFprobe are required for exports.")

    def pick_destination(self):
        path = filedialog.askdirectory(parent=self.root, initialdir=self.directory.get())
        if path:
            self.directory.set(path)
            self.save()

    def confirm_warnings(self, sources, settings):
        messages = warnings_for(sources, settings)
        if messages:
            return messagebox.askokcancel("Export settings", "\n\n".join(messages),
                                          parent=self.root)
        return True

    def create_job(self, items, settings, basename, tools, directory):
        name = valid_name(basename)
        if not name.lower().endswith("." + settings.format):
            name += "." + settings.format
        output = directory / name
        check_destination(items, output)
        if any(file == output and state in {"Queued", "Running"}
               for file, state, *_ in self.jobs.snapshot()):
            raise ValueError(f"{output.name} already has an active job.")
        overwrite = output.exists()
        if overwrite and not messagebox.askyesno("Replace output", f"Replace {output.name}?",
                                                  parent=self.root):
            return None
        return Job(tuple(items), settings, output, tools, overwrite)

    def enqueue_current(self):
        if not self.items:
            self.error("Import at least one image.")
            return "break"
        settings = self.form.read()
        tools = tool_pair(self.ffmpeg_path.get())
        if not self.confirm_warnings(self.items, settings):
            return "break"
        job = self.create_job(self.items, settings, self.filename.get(), tools,
                              Path(self.directory.get()).expanduser().absolute())
        if job:
            self.jobs.add([job])
            self.status.configure(text=f"Queued {job.output.name}")
            self.save()
        return "break"

    def add_batch_folder(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.add_folders([Path(folder)])

    def add_batch_children(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.add_folders(sorted(path for path in Path(folder).iterdir() if path.is_dir()))

    def add_folders(self, folders):
        for path in folders:
            resolved = path.resolve()
            if resolved not in self.folders:
                self.folders.append(resolved)
                self.batch_list.insert(tk.END, str(resolved))

    def remove_batch_folders(self):
        for index in reversed(self.batch_list.curselection()):
            self.batch_list.delete(index)
            self.folders.pop(index)

    def enqueue_batch(self):
        if not self.folders:
            self.error("Add at least one batch source folder.")
            return
        if self.import_pending is not None:
            self.error("An import is already running.")
            return
        settings = self.form.read()
        tools = tool_pair(self.ffmpeg_path.get())
        directory = Path(self.directory.get()).expanduser().absolute()
        pattern = self.batch_pattern.get()
        sort_method, descending = self.sort_method.get(), self.descending.get()
        recursive, folders = self.recursive.get(), tuple(self.folders)

        def scan():
            output, errors = [], []
            for index, folder in enumerate(folders, 1):
                name = valid_name(pattern.format(folder=folder.name, index=index))
                files, _, scan_errors = discover([folder], recursive)
                errors += scan_errors
                if files:
                    result = sort_sources(files, sort_method, descending)
                    output.append((name, result, warnings_for(result, settings)))
                else:
                    errors.append(f"No supported images in {folder.name}")
            return output, errors, settings, tools, directory

        self.import_kind = "batch"
        self.import_pending = self.importer.submit(scan)
        self.status.configure(text="Scanning batch folders…")

    def complete_import(self):
        future, self.import_pending = self.import_pending, None
        result = future.result()
        if self.import_kind == "images":
            images, duplicates, errors = result
            self.items.extend(images)
            if images:
                self.sort_queue()
            self.status.configure(text=f"Added {len(images):,} images · {duplicates:,} duplicates")
        else:
            specs, errors, settings, tools, directory = result
            keys = set()
            jobs = []
            for name, sources, warnings in specs:
                stem = name.casefold().removesuffix("." + settings.format)
                if stem in keys:
                    raise ValueError("Batch names repeat. Include {folder} or {index} in the pattern.")
                keys.add(stem)
                if warnings and not messagebox.askokcancel("Batch export warnings",
                        f"{name}\n\n" + "\n".join(warnings), parent=self.root):
                    continue
                job = self.create_job(sources, settings, name, tools, directory)
                if job:
                    jobs.append(job)
            if jobs:
                self.jobs.add(jobs)
                self.save()
            self.status.configure(text=f"Queued {len(jobs):,} folder exports.")
        if errors:
            self.error("\n".join(errors[:12]))

    def cancel_job(self):
        selection = self.job_list.curselection()
        if selection:
            self.jobs.cancel(selection[0])

    def retry_job(self):
        selection = self.job_list.curselection()
        if selection:
            self.jobs.retry(selection[0])

    def update_jobs(self, rows):
        if not rows:
            return
        labels = tuple(f"{path.name}   ·   {state}" for path, state, *_ in rows)
        selection = self.job_list.curselection()
        running = next((index for index, row in enumerate(rows) if row[1] == "Running"), None)
        if labels != self.job_rows:
            self.job_rows = labels
            self.job_list.delete(0, tk.END)
            self.job_list.insert(tk.END, *labels)
            if selection:
                self.job_list.selection_set(selection[0])
        index = selection[0] if selection else running if running is not None else len(rows) - 1
        output, state, detail, status, _ = rows[index]
        fraction = 1 if state == "Completed" else 0
        if status and state == "Running":
            fraction = status.fraction
            eta = f"{status.elapsed * (1 / fraction - 1):.1f}s left" if fraction > 0.02 else "estimating"
            detail = (f"{status.stage}  ·  {status.images:,}/{status.total_images:,} positions\n"
                      f"{status.elapsed:.1f}s elapsed  ·  {eta}  ·  "
                      f"{status.speed or '—'}  ·  {status.fps or '—'} FPS  ·  "
                      f"{status.bytes_written / MIB:.1f} MiB\n{status.detail}")
        self.job_detail.configure(text=f"{output.name}  ·  {state}\n{detail[:900]}")
        self.progress.set(fraction)
        completed = sum(row[1] == "Completed" for row in rows)
        failed = sum(row[1] == "Failed" for row in rows)
        cancelled = sum(row[1] == "Cancelled" for row in rows)
        terminal = completed + failed + cancelled
        active_progress = rows[running][3] if running is not None else None
        self.batch_progress.set((terminal + (active_progress.fraction if active_progress else 0))
                                / len(rows))
        self.batch_summary.configure(text=(f"{completed} completed  ·  {failed} failed  ·  "
                                           f"{cancelled} cancelled  ·  {len(rows)} total"))
        if running is not None:
            self.reported_running = True
            path, _, _, progress, _ = rows[running]
            if progress:
                self.status.configure(text=f"{path.name} · {progress.stage} · "
                                           f"{progress.fraction:.0%}")
        elif self.reported_running:
            self.reported_running = False
            self.status.configure(text=f"Exports · {completed} complete · "
                                       f"{failed} failed · {cancelled} cancelled")

    def poll(self):
        if self.shutting_down:
            if self.jobs.thread.is_alive():
                self.root.after(60, self.poll)
            else:
                self.root.destroy()
            return
        try:
            if self.import_pending and self.import_pending.done():
                self.complete_import()
            self.tick_preview()
            if self.items:
                information = self.preview.poll(self.canvas, self.thumbnails)
                if information:
                    self.metadata.configure(text=information)
            rows = self.jobs.snapshot()
            self.update_jobs(rows)
            now = time.monotonic()
            if now - self.last_metric > 1:
                self.last_metric = now
                pid = next((row[4] for row in rows if row[4]), None)
                directory = Path(self.directory.get())
                usage = sample(directory if directory.is_dir() else Path.cwd(), pid)
                cpu = f"{usage.cpu:.0f}%" if usage.cpu is not None else "—"
                ram = f"{usage.ram:.0f}%" if usage.ram is not None else "—"
                process_ram = ""
                if usage.app_rss is not None:
                    process_ram = f" · App {usage.app_rss / MIB:.0f} MiB"
                if usage.encoder_rss:
                    process_ram += f" · FFmpeg {usage.encoder_rss / MIB:.0f} MiB"
                self.resources.configure(text=(f"CPU {cpu}  ·  RAM {ram}  ·  "
                                               f"Free disk {usage.disk / 1024**3:.1f} GiB"
                                               f"{process_ram}"))
        except Exception as error:
            logging.exception("Interface background operation failed")
            self.status.configure(text=str(error)[:140])
        finally:
            if not self.shutting_down:
                self.root.after(60, self.poll)

    def save(self):
        try:
            self.config.settings = self.form.read()
        except ValueError:
            pass
        self.config.directory = self.directory.get()
        self.config.ffmpeg = self.ffmpeg_path.get()
        self.config.save()

    def close(self):
        if self.shutting_down:
            return
        if any(row[1] in {"Queued", "Running"} for row in self.jobs.snapshot()):
            if not messagebox.askyesno("Exit FrameForge Studio",
                                       "Cancel queued and active exports before exiting?",
                                       parent=self.root):
                return
        self.shutting_down = True
        try:
            self.save()
        except OSError as error:
            logging.warning("Unable to save settings: %s", error)
        self.jobs.close()
        self.importer.shutdown(wait=False, cancel_futures=True)
        self.preview.close()
        self.status.configure(text="Closing and cleaning up temporary output…")
        self.root.after(60, self.poll)
