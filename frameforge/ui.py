"""FrameForge Studio desktop window."""

from bisect import bisect_left, bisect_right
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import logging
import os
from pathlib import Path
import random
import subprocess
import sys
from threading import Event
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import customtkinter as ctk

from .audio import estimated_audio_kbps, protect_audio
from .config import Config, read_json, write_json
from .ffmpeg import tool_pair
from .forms import Form, Tooltip
from .hierarchy import FolderIndex, global_filename_order
from .images import source_dimensions
from .jobs import Job, Jobs
from .media import IMAGE_EXTENSIONS, ImportCancelled, ScanProgress, discover, move_selection, name_key
from .model import (ANIMATIONS, AUTO_MODE, CODECS, PRESETS, PRESET_DESCRIPTIONS, TIMING_FIELDS, Settings, TimingPlan,
                    check_destination, integer, number, valid_name, warnings_for)
from .preview import PREVIEW_FIELDS, Preview, preview_key
from .resources import MIB, resource_profile, sample
from .sequence import History, edit_segments, segment_ranges, selected_ranges, sort_queue
from .staging import cleanup_abandoned
from .ui_audio import AudioTools
from .ui_folders import FolderView


TIMELINE_FIELDS = {"fps", "timing", "speed", "repeat", "skip_stride", "reverse", "ping_pong",
                   *TIMING_FIELDS.values()}
ESTIMATE_FIELDS = TIMELINE_FIELDS | set(PREVIEW_FIELDS) | {
    "bitrate", "loop_mode", "audio", "audio_remove", "audio_muted", "narration", "narration_muted",
}


def format_clock(seconds):
    minutes, hundredths = divmod(round(seconds * 100), 6000)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:d}:{minutes:02d}:{hundredths / 100:05.2f}"


def timing_key(settings):
    return (settings.fps, settings.timing, getattr(settings, TIMING_FIELDS[settings.timing]),
            settings.speed, settings.repeat, settings.skip_stride, settings.reverse, settings.ping_pong)


def editor_estimate(items, settings, cancelled, plan=None):
    plan = TimingPlan(items, settings) if plan is None else plan
    plan.count_drops(cancelled.is_set)
    dimensions = None
    if plan.frames and settings.format == "gif" and settings.resolution == "Original":
        try:
            path = items[plan.at_frame(0)[0]].path
            dimensions = settings.dimensions(source_dimensions(path, settings.exif))
        except ValueError:
            pass
    return plan, warnings_for(items, settings, plan, dimensions)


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
        self.history = History()
        self.groups = []
        self.group_starts = []
        self.folder_index = FolderIndex(())
        self.active_items = ()
        self.active_positions = {}
        self.plan = None
        self.plan_settings = self.config.settings
        self.estimate_error = None
        self.estimate_text = ""
        self.estimate_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="timeline-estimate")
        self.estimate_pending = None
        self.estimate_cancelled = Event()
        self.encoded_frame = 0
        self.playhead_time = None
        self.playhead_timer = None
        self.playhead = None
        self.export_when_ready = None
        self.importer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="image-import")
        self.import_pending = None
        self.import_kind = None
        self.import_cancelled = Event()
        self.import_progress = ScanProgress()
        self.shown_import_progress = None
        self.jobs = Jobs()
        self.preview = Preview()
        self.audio_tools = AudioTools(self)
        self.timer = self.resize_timer = None
        self.playback = None
        self.shutting_down = False
        self.job_rows = None
        self.job_view = None
        self.job_index = None
        self.job_status = None
        self.reported_running = False
        self.position = 0
        self.last_metric = 0
        self.directory = tk.StringVar(value=self.config.directory or str(Path.home()))
        self.filename = tk.StringVar(value="frameforge")
        self.batch_pattern = tk.StringVar(value="{folder}")
        self.recursive = tk.BooleanVar(value=self.config.recursive)
        self.sort_method = tk.StringVar(value="Natural filename")
        self.descending = tk.BooleanVar(value=False)
        self.ffmpeg_path = tk.StringVar(value=self.config.ffmpeg)
        self.preview_speed = tk.StringVar(value="1×")
        self.preset_name = tk.StringVar(value=next(
            (name for name, settings in (PRESETS | self.config.presets).items()
             if settings == self.config.settings), "Current settings"))
        self.build()
        self.style_native()
        self.refresh_queue()
        self.importer.submit(cleanup_abandoned, Path(self.directory.get()))
        self.poll_timer = self.root.after(60, self.poll)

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

        self.queue_tabs = queue_tabs = ctk.CTkTabview(queue)
        queue_tabs.pack(fill="both", expand=True, padx=4, pady=(0, 3))
        queue = queue_tabs.add("Image queue")
        segments = queue_tabs.add("Timeline")
        self.folder_view = FolderView(queue_tabs.add("Folders"), self)
        row = self.pack_row(queue)
        self.button(row, "Add files", self.pick_images).pack(side="left")
        self.button(row, "Add folder", self.pick_folder).pack(side="left", padx=5)
        row = self.pack_row(queue)
        recursive = ctk.CTkCheckBox(row, text="Include subfolders", variable=self.recursive)
        recursive.pack(side="left")
        Tooltip(recursive, "On: include all nested folders. Off: import only direct images.")
        self.cancel_import_button = self.button(row, "Cancel scan", self.cancel_import, 73)
        self.cancel_import_button.configure(state="disabled")
        self.cancel_import_button.pack(side="right")
        row = self.pack_row(queue)
        sort_menu = ctk.CTkOptionMenu(row, variable=self.sort_method, width=137, values=[
            "Natural filename", "Alphabetical", "Created", "Modified", "File size", "Global filename"
        ], command=lambda _: self.sort_queue())
        sort_menu.pack(side="left", fill="x", expand=True)
        Tooltip(sort_menu, "Sort within folders. Global filename can interleave folders when you select it.")
        ctk.CTkCheckBox(row, text="Desc", width=52, variable=self.descending,
                        command=self.sort_queue).pack(side="right", padx=(5, 0))
        self.queue = self.native_list(queue)
        self.queue_labels = tk.StringVar(value=())
        self.queue.configure(listvariable=self.queue_labels)
        self.queue.bind("<<ListboxSelect>>", self.queue_select)
        self.queue.bind("<Double-Button-1>", lambda _: self.set_duration())
        self.queue.bind("<Control-a>", lambda _: self.select_all())
        self.queue.bind("<Delete>", lambda _: self.remove_selected())
        self.queue.bind("<Alt-Up>", lambda _: self.move(-1))
        self.queue.bind("<Alt-Down>", lambda _: self.move(1))
        self.queue.bind("<Control-z>", lambda _: self.restore_edit())
        self.queue.bind("<Control-y>", lambda _: self.restore_edit(redo=True))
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
                             ("Clear", self.clear_queue)):
            self.button(row, text, action, 45).pack(side="left", fill="x", expand=True, padx=1)
        self.button(self.pack_row(queue), "Selected Image Duration Override", self.set_duration).pack(fill="x")
        self.count = ctk.CTkLabel(self.pack_row(queue), text="", anchor="w")
        self.count.pack(fill="x")
        Tooltip(self.queue, "Drop files and folders here. Double-click a row to edit its duration."
                if self.root.dnd else "Double-click a row to edit its duration.")
        self.build_timeline(segments)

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
        details = ctk.CTkFrame(view, fg_color="transparent", height=38)
        details.pack(fill="x", padx=9)
        details.pack_propagate(False)
        self.metadata = ctk.CTkLabel(details, text="", wraplength=310)
        self.metadata.pack(fill="both", expand=True)
        controls = self.pack_row(view)
        self.button(controls, "Previous", lambda: self.navigate(-1), 65).pack(side="left")
        self.play = self.button(controls, "Play", self.toggle_play, 55)
        self.play.pack(side="left", padx=4)
        self.button(controls, "Next", lambda: self.navigate(1), 50).pack(side="left")
        preview_options = self.pack_row(view)
        ctk.CTkLabel(preview_options, text="Preview Speed").pack(side="left")
        ctk.CTkComboBox(preview_options, variable=self.preview_speed, width=76,
                        values=["0.25×", "0.5×", "1×", "1.5×", "2×", "4×"],
                        command=lambda _: self.pause()).pack(side="left", padx=6)
        self.button(preview_options, "Go to time/frame", self.go_to_time, 99).pack(side="right")
        row = self.pack_row(view)
        self.slider = ctk.CTkSlider(row, from_=0, to=1, command=self.seek)
        self.slider.pack(side="left", expand=True, fill="x")
        self.frame_label = ctk.CTkLabel(row, text="—", width=80)
        self.frame_label.pack(side="right")
        self.estimate = ctk.CTkTextbox(view, height=86, width=120, wrap="word", state="disabled")
        self.estimate.pack(fill="x", padx=10, pady=(0, 6))

        self.heading(settings, "Export settings")
        row = self.pack_row(settings)
        self.preset_menu = ctk.CTkOptionMenu(row, variable=self.preset_name, width=160,
                                             command=self.load_preset, values=self.preset_names())
        self.preset_menu.pack(side="left", expand=True, fill="x")
        self.button(row, "Manage", self.preset_dialog, 64).pack(side="right", padx=(5, 0))
        self.preset_description = ctk.CTkLabel(self.pack_row(settings, 0), text="", wraplength=320,
                                               justify="left", anchor="w")
        self.preset_description.pack(fill="x")
        self.describe_preset()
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
        self.auto_status = ctk.CTkLabel(resource, text="", wraplength=280, justify="left")
        self.auto_status.grid(row=row + 2, column=0, columnspan=3, sticky="w")
        self.audio_tools.build(self.form)
        row = self.pack_row(settings)
        ctk.CTkEntry(row, textvariable=self.directory).pack(side="left", expand=True, fill="x")
        self.button(row, "Folder", self.pick_destination, 60).pack(side="right", padx=(5, 0))
        row = self.pack_row(settings)
        ctk.CTkEntry(row, textvariable=self.filename, placeholder_text="Output filename").pack(
            side="left", expand=True, fill="x")
        self.button(row, "Queue export", self.enqueue_current, 100).pack(
            side="right", padx=(5, 0))
        self.show_tool_status()

    def build_timeline(self, parent):
        self.segment_list = self.native_list(parent)
        self.segment_labels = tk.StringVar(value=())
        self.segment_list.configure(listvariable=self.segment_labels)
        self.segment_list.bind("<<ListboxSelect>>", self.segment_select)
        self.segment_list.bind("<Control-z>", lambda _: self.restore_edit())
        self.segment_list.bind("<Control-y>", lambda _: self.restore_edit(redo=True))
        self.segment_list.bind("<Alt-Up>", lambda _: self.edit_timeline("up"))
        self.segment_list.bind("<Alt-Down>", lambda _: self.edit_timeline("down"))
        self.segment_summary = ctk.CTkLabel(self.pack_row(parent), text="", anchor="w",
                                           justify="left", wraplength=225)
        self.segment_summary.pack(fill="x")
        actions = (
            ("Edit / merge", self.edit_segment_settings, "Select image ranges or timeline rows."),
            ("Select ranges", self.select_ranges, "Select ranges such as 1-150, 201-219."),
            ("Split before", lambda: self.edit_timeline("split"), "Split before the start of each selected image range."),
            ("Duplicate", lambda: self.edit_timeline("duplicate"), "Reuse the original image files."),
            ("Reverse range", lambda: self.edit_timeline("reverse"), "Reverse each selected range."),
            ("Undo", self.restore_edit, "Undo the last sequence edit."),
            ("Move up", lambda: self.edit_timeline("up"), "Move selected segments up."),
            ("Move down", lambda: self.edit_timeline("down"), "Move selected segments down."),
            ("Redo", lambda: self.restore_edit(redo=True), "Redo the last undone edit."),
        )
        for index in range(0, len(actions), 2):
            row = self.pack_row(parent, 2)
            for label, command, note in actions[index:index + 2]:
                button = self.button(row, label, command, 94)
                button.pack(side="left", padx=2, fill="x", expand=True)
                Tooltip(button, note)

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
        self.cancel_batch_scan = self.button(row, "Cancel scan", self.cancel_import, 85)
        self.cancel_batch_scan.configure(state="disabled")
        self.cancel_batch_scan.pack(side="right")
        self.heading(jobs, "Conversion jobs")
        self.job_list = self.native_list(jobs, selection="browse")
        self.job_list.bind("<<ListboxSelect>>", lambda _: self.update_jobs(self.jobs.snapshot()))
        row = self.pack_row(jobs)
        for text, callback in (("Cancel job", self.cancel_job), ("Cancel all", self.jobs.cancel),
                               ("Retry job", self.retry_job)):
            self.button(row, text, callback, 90).pack(side="left", padx=(0, 5))
        self.skip_retry = self.button(self.pack_row(jobs), "Retry skipping unreadable images",
                                      self.retry_skipping_unreadable, 220)
        self.skip_retry.configure(state="disabled")
        self.skip_retry.pack(side="left")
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
        for widget in (self.queue, self.segment_list, self.batch_list, self.job_list):
            widget.configure(bg=panel, fg=foreground,
                             selectbackground="#225d9c", selectforeground="#ffffff")
        self.folder_view.style(panel, foreground)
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
        self.begin_import()
        self.import_pending = self.importer.submit(
            discover, paths, self.recursive.get(), tuple(self.items), group_by_folder=True,
            cancelled=self.import_cancelled, progress=self.record_import_progress,
        )

    def begin_import(self):
        self.import_cancelled = Event()
        self.import_progress = ScanProgress()
        self.shown_import_progress = None
        self.cancel_import_button.configure(state="normal")
        self.cancel_batch_scan.configure(state="normal")
        self.status.configure(text="Scanning folders and images.")

    def record_import_progress(self, progress):
        self.import_progress = progress

    def cancel_import(self):
        if self.import_pending is not None:
            self.import_cancelled.set()
            self.status.configure(text="Cancelling import.")

    def show_import_progress(self):
        if self.import_pending is None or self.import_cancelled.is_set():
            return
        progress = self.import_progress
        if progress != self.shown_import_progress:
            self.shown_import_progress = progress
            self.status.configure(text=f"Scanning · {progress.folders:,} folders · {progress.images:,} images · "
                                       f"{progress.skipped:,} skipped")

    def queue_select(self, _):
        selection = self.queue.curselection()
        self.sync_segment_selection(selection)
        if selection:
            self.pause()
            active = self.queue.index(tk.ACTIVE)
            self.show_position(active if active in selection else selection[0])

    @staticmethod
    def set_list_selection(widget, indices):
        if widget.curselection() == tuple(indices):
            return
        widget.selection_clear(0, tk.END)
        for start, end in selected_ranges(indices):
            widget.selection_set(start, end - 1)
        if indices:
            widget.activate(indices[0])
            widget.see(indices[0])

    def sync_segment_selection(self, indices):
        groups = sorted({bisect_right(self.group_starts, index) - 1 for index in indices})
        self.set_list_selection(self.segment_list, groups)

    def segment_select(self, _):
        selected = [index for row in self.segment_list.curselection()
                    for index in range(*self.groups[row][1:])]
        self.set_list_selection(self.queue, selected)
        if selected:
            self.pause()
            self.show_position(selected[0])

    def select_ranges(self):
        value = simpledialog.askstring("Select image ranges", "Use queue numbers, for example 1-150, 201-219.",
                                       parent=self.root)
        if value is None:
            return
        indices = set()
        for part in value.split(","):
            left, dash, right = part.strip().partition("-")
            start = integer(left, "First image", 1, len(self.items))
            end = integer(right, "Last image", start, len(self.items)) if dash else start
            indices.update(range(start - 1, end))
        self.set_list_selection(self.queue, sorted(indices))
        self.queue_select(None)

    def edit_timeline(self, action):
        indices = self.queue.curselection()
        self.replace_items(edit_segments(self.items, indices, action))
        return "break"

    def edit_segment_settings(self):
        indices = self.queue.curselection()
        if not indices:
            self.error("Select a range of images or one or more adjacent segments.")
            return
        runs = list(selected_ranges(indices))
        if self.segment_list.curselection() and len(runs) > 1:
            self.status.configure(text="Applying the segment settings to each selected range.")
        first = self.items[indices[0]].segment
        shared = first if all(self.items[index].segment == first for index in indices) else None
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Segment settings")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.minsize(340, 245)
        ctk.CTkLabel(self.pack_row(dialog), text=f"{len(indices):,} images in {len(runs)} selected range(s)").pack()
        fields = []
        for label, default in (("Label", shared.label if shared else "Segment"),
                               ("Seconds per image (blank uses base)", shared.duration if shared else ""),
                               ("Total plays", str(shared.repeat) if shared else "1")):
            row = self.pack_row(dialog)
            ctk.CTkLabel(row, text=label).pack(side="left", padx=(0, 6))
            entry = ctk.CTkEntry(row, width=112)
            entry.insert(0, default)
            entry.pack(side="right", fill="x", expand=True)
            fields.append(entry)
        identities = {self.items[index].identity for index in indices}

        def apply(_=None):
            try:
                label, duration, repeat = (entry.get().strip() for entry in fields)
                if duration:
                    number(duration, "Seconds per image", 0.001, 86400)
                repeat = integer(repeat, "Total plays", 1, 1000)
                current = [index for index, item in enumerate(self.items) if item.identity in identities]
                self.replace_items(edit_segments(self.items, current, "segment", label=label[:70],
                                                 duration=duration, repeat=repeat))
                dialog.destroy()
            except ValueError as error:
                messagebox.showerror("Segment settings", str(error), parent=dialog)

        self.button(self.pack_row(dialog), "Apply to ranges", apply, 122).pack(side="right")
        dialog.bind("<Return>", apply)
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        dialog.after_idle(fields[0].focus_set)

    def refresh_queue(self, selection=()):
        self.pause()
        self.plan = None
        self.encoded_frame = 0
        self.playhead_time = None
        self.folder_index = FolderIndex(self.items)
        self.active_items = tuple(self.items[index] for index in self.folder_index.active_indices)
        self.active_positions = {position: index for index, position in enumerate(self.folder_index.active_indices)}
        self.folder_view.refresh()
        self.queue_labels.set(tuple(("" if index in self.active_positions else "[Off] ")
                                    + f"{item.path.name}  ·  "
                                    + self.folder_index.breadcrumbs.get(item.folder, item.path.parent.name)
                                    + (f"  [{item.duration}s]" if item.duration else "")
                                    for index, item in enumerate(self.items)))
        self.groups = list(segment_ranges(self.items))
        self.group_starts = [start for _, start, _ in self.groups]
        self.segment_labels.set(tuple(
            f"{segment.label if segment else 'Queue images'}  ·  {start + 1:,}–{end:,}"
            + (f"  ·  {segment.repeat}×" if segment else "")
            + (f"  ·  {segment.duration}s/image" if segment and segment.duration else "")
            for segment, start, end in self.groups))
        if self.items:
            index = min(self.position, len(self.items) - 1)
            indices = selection or (index,)
            self.set_list_selection(self.queue, indices)
            self.sync_segment_selection(indices)
            self.show_position(indices[0])
        else:
            self.canvas.configure(image="", text="Import images to preview")
            self.preview.sequence += 1
            self.preview.pending = None
            self.preview.request_key = None
            self.preview.picture = None
            self.preview.displayed_source = None
            self.preview.thumbnail_pictures = []
            for thumbnail in self.thumbnails:
                thumbnail.configure(image="")
            self.metadata.configure(text="")
            self.set_playhead(0, "-")
        total = sum(item.size for item in self.items)
        enabled = f" · {len(self.active_items):,} enabled" if len(self.active_items) != len(self.items) else ""
        self.count.configure(text=f"{len(self.items):,} images{enabled}  ·  {total / MIB:,.1f} MiB")
        self.schedule_update()

    def sort_queue(self):
        method, descending = self.sort_method.get(), self.descending.get()
        order = global_filename_order(self.items, descending) if method == "Global filename" else (
            sort_queue(self.items, method, descending))
        self.replace_items(order)

    def replace_items(self, items, selection_ids=None):
        selection = self.queue.curselection()
        if selection_ids is None:
            selection_ids = {self.items[index].identity for index in selection}
        if len(items) == len(self.items) and all(new.identity == old.identity and new == old
                                                for new, old in zip(items, self.items)):
            return
        self.history.record(self.items, selection)
        self.items = list(items)
        self.refresh_queue(tuple(index for index, item in enumerate(self.items) if item.identity in selection_ids))

    def restore_edit(self, redo=False):
        restored = self.history.restore(self.items, self.queue.curselection(), redo)
        if restored:
            items, selection = restored
            self.items = list(items)
            self.refresh_queue(selection)
        return "break"

    def move(self, direction):
        indices = set(self.queue.curselection())
        items = list(self.items)
        for _, start, end in self.groups:
            block = items[start:end]
            move_selection(block, [index - start for index in range(start, end) if index in indices], direction)
            items[start:end] = block
        self.replace_items(items)
        return "break"

    def select_all(self):
        self.queue.selection_set(0, tk.END)
        self.sync_segment_selection(self.queue.curselection())
        return "break"

    def deselect(self):
        self.queue.selection_clear(0, tk.END)
        self.sync_segment_selection(())

    def remove_selected(self):
        removed = set(self.queue.curselection())
        self.replace_items([item for index, item in enumerate(self.items) if index not in removed])

    def clear_queue(self):
        self.position = 0
        self.replace_items([])

    def reverse_queue(self):
        self.replace_items(self.items[::-1])

    def shuffle_queue(self):
        blocks = [self.items[start:end] for _, start, end in self.groups]
        for block in blocks:
            random.shuffle(block)
        random.shuffle(blocks)
        self.replace_items([item for block in blocks for item in block])

    def set_duration(self):
        indices = self.queue.curselection()
        if not self.items:
            self.error("Import images to apply a duration override.")
            return
        choices = {self.items[index].duration for index in indices}
        selected = {self.items[index].identity for index in indices}
        all_at_open = {item.identity for item in self.items}
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Selected Image Duration Override")
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.minsize(380, 165)
        state = (next(iter(choices)) + " s" if len(choices) == 1 and "" not in choices else
                 "Mixed values" if len(choices) > 1 else "No override")
        ctk.CTkLabel(self.pack_row(dialog), text=f"{state} · {len(indices):,} selected / {len(self.items):,} total").pack()
        ctk.CTkLabel(self.pack_row(dialog), text="Seconds per image. Clear to use segment or base timing.").pack()
        entry = ctk.CTkEntry(self.pack_row(dialog), placeholder_text="Enter seconds or leave blank")
        entry.pack(fill="x")
        if len(choices) == 1:
            entry.insert(0, next(iter(choices)))

        def apply(all_images=False):
            try:
                self.apply_duration(entry.get(), all_at_open if all_images else selected)
                dialog.destroy()
            except ValueError as error:
                messagebox.showerror("Duration override", str(error), parent=dialog)

        row = self.pack_row(dialog)
        self.button(row, "Apply to Selected", apply, 135).pack(side="left")
        if not selected:
            row.winfo_children()[0].configure(state="disabled")
        self.button(row, "Apply to All", lambda: apply(True), 110).pack(side="right")
        dialog.bind("<Return>", lambda _: apply() if selected else None)
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        dialog.after_idle(entry.focus_set)

    def apply_duration(self, value, identities):
        value = value.strip()
        if value:
            number(value, "Image duration", 0.001, 86400)
        self.replace_items([replace(item, duration=value) if identities is None or item.identity in identities
                            else item for item in self.items])

    def apply_beat_durations(self, interval, identities, anchor, first_hold):
        self.replace_items([replace(item, duration=first_hold if item.identity == anchor else interval)
                            if item.identity in identities else item for item in self.items])

    def preview_resize(self, _):
        if self.resize_timer:
            self.root.after_cancel(self.resize_timer)
        self.resize_timer = self.root.after(130, self.resize_preview)

    def resize_preview(self):
        self.resize_timer = None
        if self.plan and self.plan.frames and self.playhead_time is not None:
            self.show_encoded(self.encoded_frame, render=True, preserve_time=True)
        else:
            self.render_preview()

    def show_position(self, index):
        if not self.items:
            return
        self.position = min(max(0, index), len(self.items) - 1)
        active_position = self.active_positions.get(self.position)
        if self.plan and active_position is not None:
            frame = self.plan.first_frame_for(active_position)
            if frame is not None:
                self.show_encoded(frame, render=True)
                return
        self.playhead_time = None
        self.set_playhead(self.encoded_frame, f"Image {self.position + 1:,} / {len(self.items):,}")
        self.render_preview()

    def render_preview(self, elapsed=0, timing=None):
        if not self.items:
            return
        settings = self.plan_settings
        mode = self.form.variables["mode"].get()
        cap = 320 if self.reported_running or mode in {"Eco", AUTO_MODE} else 680
        width = min(cap, max(80, self.view_panel.winfo_width() - 10))
        height = min(cap, max(80, self.view_panel.winfo_height() - 10))
        primary = self.active_items[self.plan.at_frame(0)[0]] if self.plan and self.plan.frames else self.items[0]
        start = max(0, self.position - 1)
        neighbors = self.items[start:start + 3] if self.playback is None else ()
        self.preview.request(self.items[self.position], settings, (width, height),
                             self.position, elapsed, primary, neighbors, timing)

    def navigate(self, delta):
        self.pause()
        active = self.folder_index.active_indices
        if active:
            index = bisect_right(active, self.position) if delta > 0 else bisect_left(active, self.position) - 1
            self.show_position(active[min(max(0, index), len(active) - 1)])
        else:
            self.show_position(self.position + delta)
        self.set_list_selection(self.queue, [self.position])
        self.sync_segment_selection([self.position])

    def seek(self, value):
        if not self.plan or not self.plan.frames:
            return
        self.pause()
        self.show_encoded(round(value), render=True)
        self.set_list_selection(self.queue, [self.position])
        self.sync_segment_selection([self.position])

    def go_to_time(self):
        if not self.plan or not self.plan.frames:
            return
        value = simpledialog.askstring("Go to time or frame", "Enter seconds or a frame, for example #150.",
                                       parent=self.root)
        if value is not None:
            if value.strip().startswith("#"):
                frame = integer(value.strip()[1:], "Frame", 1, self.plan.frames) - 1
            else:
                seconds = number(value, "Time", 0, self.plan.frames / float(self.plan.fps))
                frame = int(seconds * self.plan.fps)
            self.seek(frame)

    def show_encoded(self, frame, render=False, entry=None, preserve_time=False):
        plan = self.plan
        self.encoded_frame = min(max(0, frame), plan.frames - 1)
        frame = self.encoded_frame
        fps = float(plan.fps)
        if not preserve_time:
            self.playhead_time = frame / plan.fps
        self.set_playhead(frame, f"{format_clock(frame / fps)} · frame {frame + 1:,}")
        index, start, end = entry if entry is not None else plan.at_frame(frame)
        self.position = self.folder_index.active_indices[index]
        if render:
            next_source = self.active_items[plan.at_frame(end)[0]] if (
                self.plan_settings.transition != "None" and end < plan.frames and end - start > 1) else None
            self.render_preview(frame / fps, (start, end, frame, fps, plan.frames, next_source))

    def set_playhead(self, frame, label):
        self.playhead = frame, label
        if self.playhead_timer is None:
            self.playhead_timer = self.root.after(16, self.draw_playhead)

    def draw_playhead(self):
        self.playhead_timer = None
        frame, label = self.playhead
        if self.slider.get() != frame:
            self.slider.set(frame)
        if self.frame_label.cget("text") != label:
            self.frame_label.configure(text=label)

    def toggle_play(self):
        if self.playback is not None:
            self.pause()
            return
        if self.timer is not None or self.estimate_pending or not self.plan or not self.plan.frames:
            return
        speed = number(self.preview_speed.get().removesuffix("×"), "Preview speed", 0.01, 100)
        if self.encoded_frame >= self.plan.frames - 1:
            self.encoded_frame = 0
        self.start_playback(self.encoded_frame, speed)

    def start_playback(self, frame, speed, limit=None):
        end = limit if limit is not None else self.plan.frames
        self.playback = time.monotonic(), frame, speed, end, None
        self.play.configure(text="Pause")

    def pause(self):
        if self.playback is not None:
            self.playback = None
            self.play.configure(text="Play")
        self.audio_tools.stop_audition()

    def tick_preview(self):
        if self.playback is None:
            return
        started, first, speed, end, visual = self.playback
        target = first + int((time.monotonic() - started) * float(self.plan.fps) * speed)
        frame = min(target, end - 1)
        entry = self.plan.at_frame(frame)
        settings = self.plan_settings
        dynamic = (settings.motion != "None" or settings.transition != "None" or
                   settings.overlay_mode != "Text" or float(settings.fade_in) or float(settings.fade_out))
        key = frame if dynamic else entry[0]
        render = key != visual and self.preview.current is None
        self.show_encoded(frame, render=render, entry=entry)
        if target >= end:
            self.pause()
        else:
            self.playback = started, first, speed, end, key if render else visual

    def schedule_update(self, field=None):
        if self.export_when_ready:
            self.export_when_ready = None
            self.status.configure(text="Settings changed. Queue the export when ready.")
        if field is None or field in TIMELINE_FIELDS or field.startswith(("audio", "narration")):
            if self.audio_tools.playing:
                self.pause()
            else:
                self.audio_tools.stop_audition()
        if field is not None and field not in ESTIMATE_FIELDS:
            return
        self.estimate_cancelled.set()
        if self.estimate_pending:
            self.estimate_pending.cancel()
            self.estimate_pending = None
        if self.timer is not None:
            self.root.after_cancel(self.timer)
        self.timer = self.root.after(140, self.update_estimate)

    def update_estimate(self):
        self.timer = None
        self.estimate_error = None
        if not self.active_items:
            self.set_estimate("Enable a folder to estimate the output duration." if self.items else
                              "Import images to estimate the output duration.")
            self.segment_summary.configure(text="Select or import images to build a sequence.")
            return
        try:
            values = {name: self.form.variables[name].get() for name in ESTIMATE_FIELDS}
            values["codec"] = next(iter(CODECS[values["format"]]))
            if values["resolution"] != "Custom":
                del values["width"], values["height"]
            if values["aspect"] != "Custom":
                del values["custom_aspect"]
            if values["transition"] == "None":
                del values["transition_duration"]
            if values["overlay_mode"] == "Text" and not (values["overlay"] or values["watermark"]):
                for name in ("font", "font_size", "font_color", "opacity", "position", "alignment"):
                    del values[name]
            # An unfinished bitrate only removes the size estimate while the field is being edited.
            if values["bitrate"]:
                try:
                    values["bitrate"] = str(integer(values["bitrate"], "Bitrate", 16, 500000))
                except ValueError:
                    values["bitrate"] = ""
            settings = Settings.from_dict(values)
            existing_plan = self.plan if self.plan and timing_key(settings) == timing_key(self.plan_settings) else None
            self.estimate_cancelled = Event()
            self.estimate_pending = self.estimate_pool.submit(editor_estimate, self.active_items, settings,
                                                              self.estimate_cancelled, existing_plan)
            self.estimate_settings = settings
        except ValueError as error:
            self.show_estimate_error(error)

    def set_estimate(self, text):
        if self.estimate_text != text:
            self.estimate_text = text
            self.estimate.configure(state="normal")
            self.estimate.delete("1.0", tk.END)
            self.estimate.insert("1.0", text)
            self.estimate.configure(state="disabled")

    def show_estimate_error(self, error):
        self.estimate_error = str(error)
        self.export_when_ready = None
        self.set_estimate(self.estimate_error)

    def complete_estimate(self):
        future, self.estimate_pending = self.estimate_pending, None
        try:
            plan, notices = future.result()
        except (InterruptedError, ValueError) as error:
            self.show_estimate_error(error)
            return
        timeline_changed = plan is not self.plan
        visual_changed = preview_key(self.estimate_settings) != preview_key(self.plan_settings)
        self.plan = plan
        self.plan_warnings = notices
        self.plan_settings = settings = self.estimate_settings
        frames, dropped = plan.frames, plan.drops
        seconds = frames / float(plan.fps)
        slider_end = max(1, frames - 1)
        if frames and self.slider.cget("to") != slider_end:
            self.slider.configure(to=slider_end)
        summary = f"{format_clock(seconds)} · {frames:,} frames · {plan.count:,} image occurrences"
        if dropped:
            summary += f" · {dropped:,} dropped"
        if settings.bitrate and settings.format not in ANIMATIONS:
            kbps = int(settings.bitrate) + estimated_audio_kbps(settings)
            summary += f"\nApprox. {seconds * kbps * 125 / MIB:,.1f} MiB before container overhead"
        if notices:
            summary += "\n" + "\n".join(notices[:3])
        self.set_estimate(summary)
        segment_summary = (f"{len(self.groups):,} groups · {plan.count:,} image occurrences\n"
                           f"{format_clock(seconds)} at {float(plan.fps):g} FPS")
        if self.segment_summary.cget("text") != segment_summary:
            self.segment_summary.configure(text=segment_summary)
        if timeline_changed and not frames:
            self.pause()
        if not frames and visual_changed:
            self.render_preview()
        if frames and (timeline_changed or visual_changed):
            if self.playhead_time is None:
                self.show_position(self.position)
            else:
                frame = min(int(self.playhead_time * plan.fps), frames - 1)
                self.show_encoded(frame, render=True, preserve_time=True)
                if timeline_changed and self.playback is not None:
                    speed = self.playback[2]
                    if frame < frames - 1:
                        self.playback = time.monotonic(), frame, speed, frames, None
                    else:
                        self.pause()
        if self.export_when_ready:
            destination, self.export_when_ready = self.export_when_ready, None
            self.queue_current(self.form.read(), *destination)

    def preset_names(self):
        return list(PRESETS) + list(self.config.presets)

    def load_preset(self, name):
        self.form.load(self.config.presets.get(name) or PRESETS[name])
        self.preset_name.set(name)
        self.describe_preset()

    def describe_preset(self):
        name = self.preset_name.get()
        settings = self.config.presets.get(name)
        summary = PRESET_DESCRIPTIONS.get(name, "Current export settings from your last session.")
        if settings:
            summary = f"Custom {settings.format.upper()} · {settings.resolution} · {settings.fps} FPS"
        self.preset_description.configure(text=summary)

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
        self.describe_preset()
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
            self.importer.submit(cleanup_abandoned, Path(path))
            self.save()

    def confirm_warnings(self, sources, settings):
        messages = self.plan_warnings if sources is self.active_items and self.plan else warnings_for(sources, settings)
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
        protect_audio(settings, output)
        if any(file == output and state in {"Queued", "Running"}
               for file, state, *_ in self.jobs.snapshot()):
            raise ValueError(f"{output.name} already has an active job.")
        overwrite = output.exists()
        if overwrite and not messagebox.askyesno("Replace output", f"Replace {output.name}?",
                                                  parent=self.root):
            return None
        return Job(tuple(items), settings, output, tools, overwrite)

    def enqueue_current(self):
        if not self.active_items:
            self.error("Enable at least one image folder." if self.items else "Import at least one image.")
            return "break"
        settings = self.form.read()
        destination = (self.filename.get(), self.directory.get(), self.ffmpeg_path.get())
        if self.timer is not None or self.estimate_pending is not None:
            self.export_when_ready = destination
            self.status.configure(text="The export will queue after the timeline updates.")
        else:
            self.queue_current(settings, *destination)
        return "break"

    def queue_current(self, settings, basename, directory, ffmpeg_path):
        if self.plan is None or self.estimate_error:
            self.error(self.estimate_error or self.estimate_text)
            return
        if not self.plan.frames or (self.plan.drops and not settings.allow_drops and not settings.skip_invalid):
            self.error(next((warning for warning in self.plan_warnings if "receive zero frames" in warning),
                            "The selected timing produces no frames."))
            return
        tools = tool_pair(ffmpeg_path)
        if not self.confirm_warnings(self.active_items, settings):
            return
        job = self.create_job(self.active_items, settings, basename, tools, Path(directory).expanduser().absolute())
        if job:
            self.jobs.add([job])
            self.status.configure(text=f"Queued {job.output.name}")
            self.save()

    def add_batch_folder(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.add_folders([Path(folder)])

    def add_batch_children(self):
        folder = filedialog.askdirectory(parent=self.root)
        if folder:
            self.add_folders(sorted((path for path in Path(folder).iterdir() if path.is_dir()),
                                    key=lambda path: name_key(path.name)))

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

        self.begin_import()
        cancelled = self.import_cancelled

        def scan():
            output, errors = [], []
            totals = ScanProgress()

            def report(current):
                self.record_import_progress(ScanProgress(totals.folders + current.folders,
                                                         totals.images + current.images,
                                                         totals.skipped + current.skipped))

            for index, folder in enumerate(folders, 1):
                name = valid_name(pattern.format(folder=folder.name, index=index))
                files, _, scan_errors = discover([folder], recursive, group_by_folder=True,
                                                 cancelled=cancelled, progress=report)
                totals = self.import_progress
                errors += scan_errors
                if files:
                    result = self.order_import(files, sort_method, descending)
                    output.append((name, result, warnings_for(result, settings)))
                else:
                    errors.append(f"No supported images in {folder.name}")
            return output, errors, settings, tools, directory

        self.import_kind = "batch"
        self.import_pending = self.importer.submit(scan)

    @staticmethod
    def order_import(items, method, descending):
        # Importing new folders keeps their boundaries. Global sort is a separate action.
        return sort_queue(items, "Natural filename" if method == "Global filename" else method, descending)

    def complete_import(self):
        future, self.import_pending = self.import_pending, None
        self.cancel_import_button.configure(state="disabled")
        self.cancel_batch_scan.configure(state="disabled")
        try:
            result = future.result()
            if self.import_cancelled.is_set():
                raise ImportCancelled()
        except ImportCancelled:
            self.status.configure(text="Import cancelled.")
            return
        if self.import_kind == "images":
            images, duplicates, errors = result
            if images:
                ordered = self.order_import(images, self.sort_method.get(), self.descending.get())
                self.replace_items([*self.items, *ordered])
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

    def retry_skipping_unreadable(self):
        if self.job_index is not None and self.jobs.can_skip_unreadable(self.job_index):
            self.jobs.retry(self.job_index, skip_unreadable=True)

    def update_jobs(self, rows):
        if not rows:
            return
        selection = self.job_list.curselection()
        view = rows, selection
        if self.job_view == view:
            return
        self.job_view = view
        labels = tuple(f"{path.name}   ·   {state}" for path, state, *_ in rows)
        running = next((index for index, row in enumerate(rows) if row[1] == "Running"), None)
        if labels != self.job_rows:
            self.job_rows = labels
            self.job_list.delete(0, tk.END)
            self.job_list.insert(tk.END, *labels)
            if selection:
                self.job_list.selection_set(selection[0])
        index = selection[0] if selection else running if running is not None else len(rows) - 1
        self.job_index = index
        can_skip = self.jobs.can_skip_unreadable(index)
        skip_state = "normal" if can_skip else "disabled"
        if self.skip_retry.cget("state") != skip_state:
            self.skip_retry.configure(state=skip_state)
        output, state, detail, status, _ = rows[index]
        fraction = 1 if state == "Completed" else 0
        if status and state == "Running":
            fraction = status.fraction
            eta = f"{status.elapsed * (1 / fraction - 1):.1f}s left" if fraction > 0.02 else "estimating"
            detail = (f"{status.stage}  ·  {status.images:,}/{status.total_images:,} positions\n"
                      f"{status.elapsed:.1f}s elapsed  ·  {eta}  ·  "
                      f"{status.speed or '—'}  ·  {status.fps or '—'} FPS  ·  "
                      f"{status.bytes_written / MIB:.1f} MiB\n{status.detail}")
        job_detail = f"{output.name}  ·  {state}\n{detail[:900]}"
        if self.job_detail.cget("text") != job_detail:
            self.job_detail.configure(text=job_detail)
        if self.progress.get() != fraction:
            self.progress.set(fraction)
        completed = sum(row[1] == "Completed" for row in rows)
        failed = sum(row[1] == "Failed" for row in rows)
        cancelled = sum(row[1] == "Cancelled" for row in rows)
        terminal = completed + failed + cancelled
        active_progress = rows[running][3] if running is not None else None
        batch_fraction = (terminal + (active_progress.fraction if active_progress else 0)) / len(rows)
        if self.batch_progress.get() != batch_fraction:
            self.batch_progress.set(batch_fraction)
        batch_summary = (f"{completed} completed  ·  {failed} failed  ·  "
                         f"{cancelled} cancelled  ·  {len(rows)} total")
        if self.batch_summary.cget("text") != batch_summary:
            self.batch_summary.configure(text=batch_summary)
        if running is not None:
            self.reported_running = True
            path, _, _, progress, _ = rows[running]
            if progress:
                amount = (f"{progress.images:,}/{progress.total_images:,}" if progress.stage == "Checking images"
                          else f"{progress.fraction:.0%}")
                job_status = f"{path.name} · {progress.stage} · {amount}"
            else:
                job_status = f"{path.name} · Starting export"
        else:
            self.reported_running = False
            job_status = f"Exports · {completed} complete · {failed} failed · {cancelled} cancelled"
            if rows[-1][1] == "Failed":
                error_line = rows[-1][2].split("\n", 1)[0]
                job_status = f"Export failed. {error_line[:105]} · See Batch Export"
        if self.job_status != job_status:
            self.job_status = job_status
            self.status.configure(text=job_status)

    def poll(self):
        self.poll_timer = None
        if self.shutting_down:
            if self.jobs.thread.is_alive():
                self.poll_timer = self.root.after(60, self.poll)
            else:
                self.root.destroy()
            return
        try:
            self.audio_tools.poll()
            if self.import_pending and self.import_pending.done():
                self.complete_import()
            if self.estimate_pending and self.estimate_pending.done():
                self.complete_estimate()
            if self.items:
                information = self.preview.poll(self.canvas, self.thumbnails)
                if information and self.metadata.cget("text") != information:
                    self.metadata.configure(text=information)
            self.tick_preview()
            rows = self.jobs.snapshot()
            self.update_jobs(rows)
            self.show_import_progress()
            now = time.monotonic()
            if now - self.last_metric > 1:
                self.last_metric = now
                pid = next((row[4] for row in rows if row[4]), None)
                directory = Path(self.directory.get())
                usage = sample(directory if directory.is_dir() else Path.cwd(), pid)
                if self.form.variables["mode"].get() == AUTO_MODE:
                    try:
                        _, detail = resource_profile(self.form.read(), usage)
                        self.auto_status.configure(text=f"Next export estimate. {detail}")
                    except ValueError:
                        self.auto_status.configure(text="Choose valid settings to preview Auto limits.")
                else:
                    self.auto_status.configure(text="")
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
            if not self.shutting_down and self.poll_timer is None:
                self.poll_timer = self.root.after(60, self.poll)

    def save(self):
        try:
            self.config.settings = self.form.read()
        except ValueError:
            pass
        self.config.directory = self.directory.get()
        self.config.ffmpeg = self.ffmpeg_path.get()
        self.config.recursive = self.recursive.get()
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
        for timer in (self.timer, self.resize_timer, self.playhead_timer):
            if timer is not None:
                self.root.after_cancel(timer)
        try:
            self.save()
        except OSError as error:
            logging.warning("Unable to save settings: %s", error)
        self.jobs.close()
        self.audio_tools.close()
        self.import_cancelled.set()
        self.importer.shutdown(wait=False, cancel_futures=True)
        self.estimate_cancelled.set()
        self.estimate_pool.shutdown(wait=False, cancel_futures=True)
        self.preview.close()
        self.status.configure(text="Closing and cleaning up temporary output…")
        if self.poll_timer is None:
            self.poll_timer = self.root.after(60, self.poll)
