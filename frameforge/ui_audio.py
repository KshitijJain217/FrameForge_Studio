"""Background audio audition and beat suggestions for the desktop editor."""

from concurrent.futures import ThreadPoolExecutor
import math
from pathlib import Path
import sys
import tempfile
from tkinter import messagebox

import customtkinter as ctk

from .audio import analyze_beats, audition_clip, tracks_for
from .encoder import Cancelled, Control
from .ffmpeg import tool_pair
from .model import ANIMATIONS
from .sequence import selected_ranges


class AudioTools:
    def __init__(self, studio):
        self.studio = studio
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="preview-audio")
        self.future = self.control = self.task = self.directory = None
        self.playing = False

    def build(self, form):
        page = form.pages["Audio"]
        self.status = ctk.CTkLabel(page, text="Audition starts at the current frame at 1×.",
                                   justify="left", wraplength=270)
        row = form.next_rows["Audio"]
        self.status.grid(row=row + 3, column=0, columnspan=3, sticky="w")
        for index, (label, command) in enumerate((
                ("Audition mix from playhead", self.audition),
                ("Suggest timing from music beats", self.analyze), ("Cancel audio task", self.cancel))):
            button = ctk.CTkButton(page, text=label, command=command)
            button.grid(row=row + index, column=0, columnspan=3, sticky="ew", pady=3)

    def start(self, task, target, *args):
        self.task, self.control = task, Control()
        self.future = self.worker.submit(target, *args, self.control)

    def cancel(self):
        if self.control is not None:
            self.control.cancel()
        if self.playing:
            self.studio.pause()
        else:
            self.stop_audition()

    def stop_audition(self):
        if self.future is not None and self.task == "audition":
            self.control.cancel()
        if self.playing:
            import winsound

            winsound.PlaySound(None, 0)
            self.playing = False
        if self.directory is not None and self.future is None:
            self.directory.cleanup()
            self.directory = None

    def audition(self):
        studio = self.studio
        if sys.platform != "win32":
            self.status.configure(text="Audio audition requires Windows playback support.")
            return
        if self.future is not None:
            self.status.configure(text="An audio task is already running.")
            return
        settings = studio.form.read()
        if settings.format in ANIMATIONS or settings.audio_remove or not tracks_for(settings):
            self.status.configure(text="Select a video format and enable an audio track to audition.")
            return
        plan = studio.plan
        if studio.timer is not None or studio.estimate_pending or not plan or not plan.frames:
            self.status.configure(text="Add images and wait for the export timeline to update.")
            return
        tools = tool_pair(studio.ffmpeg_path.get())
        frame = studio.encoded_frame
        studio.pause()
        self.directory = tempfile.TemporaryDirectory(prefix="frameforge-audition-", dir=studio.data)
        self.start("audition", audition_clip, tools, settings, Path(self.directory.name),
                   plan.frames, frame, float(plan.fps))
        self.status.configure(text="Preparing up to 15 seconds of the mix.")

    def analyze(self):
        studio = self.studio
        if self.future is not None:
            self.status.configure(text="An audio task is already running.")
            return
        settings = studio.form.read()
        track = next((track for track in tracks_for(settings) if track.label == "Music"), None)
        if track is None:
            self.status.configure(text="Choose an unmuted background music file first.")
            return
        if studio.timer is not None or studio.estimate_pending or not studio.plan or not studio.plan.frames:
            self.status.configure(text="Add images and wait for the export timeline to update.")
            return
        selection = studio.queue.curselection() or studio.folder_index.active_indices
        self.selection = tuple(studio.items[index].identity for index in selection if index in studio.active_positions)
        if not self.selection:
            self.status.configure(text="Select enabled images to suggest beat timing.")
            return
        self.beat_plan = studio.plan
        self.beat_offset = float(track.offset)
        self.beat_speed = float(settings.speed)
        self.beat_track = track
        self.start("beats", analyze_beats, tool_pair(studio.ffmpeg_path.get()), track)
        self.status.configure(text="Analyzing the first three minutes of the trimmed music region.")

    def poll(self):
        if self.future is None or not self.future.done():
            return
        future, self.future = self.future, None
        task, self.task = self.task, None
        control, self.control = self.control, None
        try:
            result = future.result()
            control.check()
            if task == "beats":
                self.offer_beats(result)
            else:
                import winsound

                path, frame, end = result
                winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                self.playing = True
                self.studio.start_playback(frame, 1, limit=end)
                self.status.configure(text="Auditioning the mix at 1×. Pause or seek to stop.")
        except (Cancelled, OSError, RuntimeError, ValueError) as error:
            self.stop_audition()
            self.status.configure(text="Audio task cancelled." if isinstance(error, Cancelled) else str(error)[:290])

    def offer_beats(self, beats):
        studio = self.studio
        if studio.plan is not self.beat_plan:
            self.status.configure(text="Timing changed during analysis. Run beat analysis again.")
            return
        settings = studio.form.read()
        if self.beat_track not in tracks_for(settings):
            self.status.configure(text="Music settings changed during analysis. Run beat analysis again.")
            return
        selected = set(self.selection)
        indices = [index for index, item in enumerate(studio.active_items) if item.identity in selected]
        plan = studio.plan
        if beats.interval < 1 / float(plan.fps):
            self.status.configure(text="Raise encoded FPS to give every beat an output frame.")
            return
        first_beat = beats.first + self.beat_offset
        first_hold = beats.interval
        anchor = None
        if len(list(selected_ranges(indices))) == 1 and not settings.reverse:
            start = plan.first_frame_for(indices[0])
            if start is not None:
                position = start / float(plan.fps)
                next_beat = first_beat + max(0, math.ceil((position + 1 / float(plan.fps) - first_beat)
                                                         / beats.interval)) * beats.interval
                first_hold = next_beat - position
                if 0.001 <= first_hold * self.beat_speed <= 86400:
                    anchor = studio.active_items[indices[0]].identity
        hold = beats.interval * self.beat_speed
        if hold < 0.001:
            self.status.configure(text="Raise export speed to store this beat interval as an image override.")
            return
        details = (f"{beats.bpm:.1f} BPM · {beats.confidence:.0%} interval agreement\n"
                   f"First detected beat at {first_beat:.2f}s on the video timeline.\n"
                   f"Set {len(indices):,} selected images to {beats.interval:.3f}s per beat at the current export speed.")
        if anchor is not None:
            details += f"\nFirst image holds {first_hold:.3f}s to reach the next detected beat."
        if messagebox.askokcancel("Suggested image timing", details, parent=studio.root):
            studio.apply_beat_durations(f"{hold:.9f}", selected, anchor, f"{first_hold * self.beat_speed:.9f}")
            self.status.configure(text="Applied beat timing. Undo is available on the Timeline tab.")
        else:
            self.status.configure(text="Beat timing suggestion dismissed.")

    def close(self):
        self.cancel()
        if self.future is not None and self.directory is not None:
            directory, self.directory = self.directory, None
            self.future.add_done_callback(lambda _: directory.cleanup())
        self.worker.shutdown(wait=False, cancel_futures=True)
