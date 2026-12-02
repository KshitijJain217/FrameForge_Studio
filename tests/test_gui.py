"""Optional desktop check through the real Tk event loop."""

import sys
import time
import tkinter as tk
from types import SimpleNamespace
import wave

from PIL import Image
import pytest


def tick(root, predicate, timeout=5):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        root.update()
        if predicate():
            return
        time.sleep(0.01)
    pytest.fail("The desktop event loop did not reach the expected state.")


def test_studio_import_preview_and_settings(tmp_path, monkeypatch):
    pytest.importorskip("customtkinter")
    from frameforge.ui import Studio

    try:
        app = Studio(tmp_path)
    except tk.TclError as error:
        if "display" in str(error).lower():
            pytest.skip(str(error))
        raise
    try:
        first = tmp_path / "image2.png"
        second = tmp_path / "image10.png"
        with Image.new("RGB", (48, 64), "blue") as image:
            image.save(second)
        with Image.new("RGB", (64, 48), "red") as image:
            image.save(first)
        app.import_files((second, first))
        tick(app.root, lambda: len(app.items) == 2)
        assert app.items[0].path == first
        tick(app.root, lambda: app.preview.picture is not None)
        app.navigate(1)
        assert app.position == 1
        app.load_preset("Optimized GIF")
        assert app.form.read().format == "gif"
        app.theme("Light")
        assert app.config.theme == "Light"
        assert app.data.joinpath("settings.json").is_file()
        timeline_controls_batch_snapshot_and_cancel(app, tmp_path, monkeypatch)
        folder_import_keeps_groups(app, tmp_path)
        nested_folder_actions(app, tmp_path, monkeypatch)
    finally:
        app.close()
        app.jobs.thread.join(5)
        try:
            app.root.update()
        except tk.TclError:
            pass


def timeline_controls_batch_snapshot_and_cancel(app, tmp_path, monkeypatch):
    import customtkinter as ctk

    from frameforge.ffmpeg import tool_pair
    from frameforge.ui import messagebox

    try:
        tools = tool_pair()
    except FileNotFoundError as error:
        pytest.skip(str(error))
    try:
        app.clear_queue()
        app.load_preset("Balanced 1080p MP4")
        app.root.geometry("990x660")
        signed = tmp_path / "images with spaces"
        signed.mkdir()
        for index in range(3):
            with Image.new("RGB", (48, 40), (index * 80, 0, 20)) as image:
                image.save(signed / f"image {index + 1}.png")
        assert app.root.dnd
        if sys.platform == "win32":
            app.root.update()
            queue = app.queue
            x, y = queue.winfo_rootx() + 4, queue.winfo_rooty() + 4
            queue.tk.call("::tkdnd::olednd::HandleDragEnter", str(queue), ("CF_HDROP",), ("copy",),
                          (), x, y, ("15",))
            action = queue.tk.call("::tkdnd::olednd::HandleDrop", str(queue), (), x, y, "CF_HDROP", (str(signed),))
            assert action == "copy"
        else:
            app.drop_files(SimpleNamespace(data="{" + str(signed) + "}"))
        tick(app.root, lambda: len(app.items) == 3 and app.plan is not None)
        assert app.preview_speed.get() == "1×"
        fields = app.form.widgets
        values = app.form.variables
        assert fields["frame_delay"].cget("state") == "disabled"
        assert fields["total_duration"].cget("state") == "disabled"
        values["image_rate"].set("incomplete")
        values["timing"].set("Frame delay")
        values["frame_delay"].set("0.2")
        assert fields["image_rate"].cget("state") == "disabled"
        assert fields["frame_delay"].cget("state") == "normal"
        assert fields["fps"].cget("state") == "normal"
        assert app.form.read().image_rate == "incomplete"
        values["bitrate"].set("750")
        assert fields["crf"].cget("state") == "disabled"
        values["bitrate"].set("")
        assert fields["crf"].cget("state") == "normal"
        app.set_list_selection(app.queue, [1, 2])
        selected = {app.items[index].identity for index in (1, 2)}

        def apply_override(value, button):
            app.set_duration()
            app.root.update_idletasks()
            dialog = next(widget for widget in app.root.winfo_children() if isinstance(widget, ctk.CTkToplevel))
            assert dialog.title() == "Selected Image Duration Override"
            widgets = [widget for row in dialog.winfo_children() for widget in row.winfo_children()]
            entry = next(widget for widget in widgets if isinstance(widget, ctk.CTkEntry))
            entry.delete(0, tk.END)
            entry.insert(0, value)
            action = next(widget for widget in widgets if isinstance(widget, ctk.CTkButton)
                          and widget.cget("text") == button)
            action.invoke()

        apply_override("0.4", "Apply to Selected")
        assert [item.duration for item in app.items] == ["", "0.4", "0.4"]
        apply_override("", "Apply to All")
        assert not any(item.duration for item in app.items)
        app.restore_edit()
        assert [item.duration for item in app.items] == ["", "0.4", "0.4"]
        app.restore_edit(redo=True)
        assert not any(item.duration for item in app.items)
        app.apply_beat_durations("0.5", selected, app.items[1].identity, "0.2")
        assert [item.duration for item in app.items] == ["", "0.2", "0.5"]
        app.restore_edit()
        from frameforge.sequence import edit_segments

        app.replace_items(edit_segments(app.items, [1, 2], "segment", label="Closing", repeat=3))
        tick(app.root, lambda: app.plan is not None and app.plan.count == 7)
        assert "Closing" in app.segment_list.get(1)
        app.seek(21)
        assert app.position == app.plan.at_frame(21)[0] == 1
        assert "42 frames" in app.estimate_text
        settings_keep_preview_stable(app, values)
        values["format"].set("webm")
        assert values["codec"].get() == "VP9"
        app.load_preset("Optimized GIF")
        assert "128 colors" in app.preset_description.cget("text")
        assert fields["narration"].cget("state") == "disabled"
        app.load_preset("Balanced 1080p MP4")
        assert fields["narration"].cget("state") == "normal"
        if sys.platform == "win32":
            sound = tmp_path / "audition silence.wav"
            with wave.open(str(sound), "wb") as handle:
                handle.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
                handle.writeframes(b"\0\0" * 8000)
            values["audio"].set(str(sound))
            values["frame_delay"].set("0.2")
            values["timing"].set("Frame delay")
            tick(app.root, lambda: app.timer is None and app.estimate_pending is None and app.plan is not None)
            app.seek(2)
            app.audio_tools.audition()
            tick(app.root, lambda: app.audio_tools.future is None)
            assert app.audio_tools.playing, app.audio_tools.status.cget("text")
            assert app.playback[1] == 2
            app.pause()
            assert not app.audio_tools.playing
            assert not list(tmp_path.glob("frameforge-audition-*"))
        app.theme("Light")
        app.theme("Dark")
        settings = app.form.read()
        settings = type(settings).from_dict({"fps": "30", "timing": "Frame delay", "frame_delay": "10"})
        captured = tuple(app.items)
        job = app.create_job(app.items, settings, "snapshot", tools, tmp_path)
        app.jobs.add([job])
        app.clear_queue()
        assert job.sources == captured
        tick(app.root, lambda: job.state == "Running" and job.control.pid is not None)
        app.jobs.cancel(0)
        tick(app.root, lambda: job.state == "Cancelled")
        assert not job.output.exists()
        assert not list(tmp_path.glob(".frameforge-*"))

        from frameforge.media import Source

        damaged = tmp_path / "damaged image.jpg"
        damaged.write_bytes(b"invalid JPEG")
        app.directory.set(str(tmp_path))
        app.filename.set("recovered")
        app.load_preset("Balanced 1080p MP4")
        app.replace_items([captured[0], Source.read(damaged)])
        # Clicking while the estimate is pending should queue once the settings are ready.
        app.enqueue_current()
        app.filename.set("next-export")
        tick(app.root, lambda: app.skip_retry.cget("state") == "normal")
        assert len(app.jobs.items) == 2 and app.jobs.items[-1].state == "Failed"
        recovered = app.jobs.items[-1]
        assert recovered.output.name == "recovered.mp4"
        assert "damaged image.jpg" in app.status.cget("text")
        assert app.skip_retry.cget("state") == "normal"
        assert not recovered.output.exists()
        app.skip_retry.invoke()
        tick(app.root, lambda: recovered.state == "Completed")
        assert recovered.result.frames == 1 and len(recovered.result.skipped) == 1
        assert recovered.output.is_file() and damaged.read_bytes() == b"invalid JPEG"
        assert not app.form.read().skip_invalid
    finally:
        monkeypatch.setattr(messagebox, "askyesno", lambda *args, **kwargs: True)


def settings_keep_preview_stable(app, values):
    def settled():
        return (app.timer is None and app.estimate_pending is None and app.resize_timer is None
                and app.preview.current is None and app.playhead_timer is None)

    tick(app.root, settled)
    previous_plan, previous_preview = app.plan, app.preview.sequence
    previous_picture = app.preview.picture
    viewport = app.view_panel.winfo_width(), app.view_panel.winfo_height()
    for field, value in (("crf", ""), ("crf", "24"), ("bitrate", "1"), ("bitrate", "750"),
                         ("preset", "slow"), ("codec", "H.265"), ("hardware", True),
                         ("mode", "Eco"), ("threads", "2"), ("bitrate", ""),
                         ("format", "mkv"), ("font_size", "40")):
        values[field].set(value)
        tick(app.root, settled)
        assert app.plan is previous_plan
        assert app.encoded_frame == 21
        assert app.preview.sequence == previous_preview, field
        assert app.preview.picture is previous_picture
        assert (app.view_panel.winfo_width(), app.view_panel.winfo_height()) == viewport

    playhead_time = app.playhead_time
    values["fps"].set("")
    tick(app.root, settled)
    assert app.plan is previous_plan and app.preview.picture is previous_picture
    values["fps"].set("60")
    tick(app.root, settled)
    assert app.encoded_frame == 42 and app.playhead_time == playhead_time
    values["fps"].set("24")
    tick(app.root, settled)
    values["fps"].set("30")
    tick(app.root, settled)
    assert app.encoded_frame == 21 and app.playhead_time == playhead_time

    previous_preview = app.preview.sequence
    values["background"].set("#222222")
    tick(app.root, settled)
    assert app.encoded_frame == 21
    assert app.preview.sequence == previous_preview + 1

    app.start_playback(21, 0.1)
    playback_start = app.playback[0]
    values["bitrate"].set("1")
    tick(app.root, settled)
    values["bitrate"].set("750")
    tick(app.root, settled)
    values["brightness"].set("0.8")
    tick(app.root, settled)
    assert app.playback[0] == playback_start
    app.pause()


def folder_import_keeps_groups(app, tmp_path):
    import subprocess

    from frameforge.ffmpeg import WINDOW_FLAGS, tool_pair
    from frameforge.model import Settings

    folders = [tmp_path / "Folder A", tmp_path / "Folder B"]
    for folder, levels in zip(folders, ((32, 80), (160, 224))):
        folder.mkdir()
        for index, level in enumerate(levels, 1):
            with Image.new("RGB", (32, 24), (level,) * 3) as image:
                image.save(folder / f"{index:08}.webp", lossless=True)

    app.clear_queue()
    app.form.load(Settings(resolution="Original"))
    app.import_files((folders[0],))
    tick(app.root, lambda: len(app.items) == 2)
    app.set_list_selection(app.queue, [1])
    app.move(-1)
    first_order = [item.path for item in app.items]
    app.import_files((folders[1],))
    tick(app.root, lambda: len(app.items) == 4 and app.plan is not None)
    assert [item.path for item in app.items[:2]] == first_order
    assert [item.path.parent for item in app.items] == [folders[0]] * 2 + [folders[1]] * 2
    assert "Folder A" in app.queue.get(0) and "Folder B" in app.queue.get(2)
    labels = app.segment_list.get(0, tk.END)
    assert len(labels) == 2 and labels[0].startswith("Folder A") and labels[1].startswith("Folder B")

    app.set_list_selection(app.segment_list, [1])
    app.segment_select(None)
    app.edit_timeline("up")
    app.sort_queue()
    tick(app.root, lambda: app.plan is not None)
    assert [item.path.parent for item in app.items] == [folders[1]] * 2 + [folders[0]] * 2
    app.filename.set("grouped export")
    app.enqueue_current()
    job = app.jobs.items[-1]
    tick(app.root, lambda: job.state == "Completed")
    assert job.result.frames == 4
    tools = tool_pair()
    video = subprocess.run([tools.ffmpeg, "-v", "error", "-i", str(job.output), "-pix_fmt", "gray",
                            "-f", "rawvideo", "pipe:1"], capture_output=True, check=True,
                           creationflags=WINDOW_FLAGS, timeout=10).stdout
    assert len(video) == 4 * 32 * 24
    assert tuple(video[::32 * 24]) == pytest.approx((160, 224, 32, 80), abs=3)


def nested_folder_actions(app, tmp_path, monkeypatch):
    from threading import Event

    from frameforge.media import ImportCancelled, ScanProgress
    from frameforge.model import Settings
    from frameforge import ui

    root = tmp_path / "Volume café"
    paths = [root / "Chapter 2" / "Scene 2" / "1.png", root / "Chapter 10" / "1.png"]
    extra = tmp_path / "Another volume" / "1.png"
    for path, color in zip([*paths, extra], ("red", "blue", "green")):
        path.parent.mkdir(parents=True)
        with Image.new("RGB", (32, 24), color) as image:
            image.save(path)
    app.clear_queue()
    app.form.load(Settings(resolution="Original"))
    assert app.recursive.get()
    app.import_files((root, extra.parent))
    tick(app.root, lambda: len(app.items) == 3 and app.plan is not None)
    assert [item.path for item in app.items] == [*paths, extra]
    app.queue_tabs.set("Folders")
    app.root.update()
    tree, view = app.folder_view.tree, app.folder_view
    first, second = tree.get_children()
    assert tree.item(first, "text") == root.name
    assert tree.item(first, "values") == ("0/2",)
    plan = app.plan
    tree.focus(first)
    tree.event_generate("<<TreeviewOpen>>")
    tree.item(first, open=True)
    tick(app.root, lambda: len(tree.get_children(first)) == 2)
    assert [tree.item(child, "text") for child in tree.get_children(first)] == ["Chapter 2", "Chapter 10"]
    tree.item(first, open=False)
    assert app.plan is plan
    tree.selection_set(first)
    tick(app.root, lambda: app.queue.curselection() == (0, 1))
    assert view.path.cget("text") == str(root)
    monkeypatch.setattr("frameforge.ui_folders.simpledialog.askstring", lambda *args, **kwargs: "Volume title")
    view.rename()
    assert tree.item(first, "text") == "Volume title"
    view.move(1)
    assert tree.get_children() == (second, first)
    assert [item.path for item in app.items] == [extra, *paths]
    view.toggle()
    tick(app.root, lambda: app.plan is not None and app.plan.count == 1)
    app.filename.set("nested filtered export")
    count = len(app.jobs.items)
    app.enqueue_current()
    tick(app.root, lambda: len(app.jobs.items) == count + 1 and app.jobs.items[-1].state in {"Completed", "Failed"},
         timeout=20)
    assert app.jobs.items[-1].state == "Completed", app.jobs.items[-1].detail
    assert [item.path for item in app.jobs.items[-1].sources] == [extra]
    app.restore_edit()
    tick(app.root, lambda: app.plan is not None and app.plan.count == 3)
    app.restore_edit(redo=True)
    tick(app.root, lambda: app.plan is not None and app.plan.count == 1)
    view.remove()
    assert [item.path for item in app.items] == [extra]
    assert all(path.is_file() for path in paths)
    app.restore_edit()
    assert len(app.items) == 3

    started = Event()

    def slow_scan(*args, cancelled, progress, **kwargs):
        progress(ScanProgress(7, 11, 3))
        started.set()
        assert cancelled.wait(5)
        raise ImportCancelled()

    monkeypatch.setattr(ui, "discover", slow_scan)
    original = tuple(app.items)
    app.import_files((root,))
    tick(app.root, lambda: started.is_set() and "11 images" in app.status.cget("text"))
    app.cancel_import_button.invoke()
    tick(app.root, lambda: app.import_pending is None)
    assert tuple(app.items) == original
    assert app.status.cget("text") == "Import cancelled."

    started.clear()
    app.import_files((root,))
    future = app.import_pending
    tick(app.root, started.is_set)
    app.close()
    with pytest.raises(ImportCancelled):
        future.result(timeout=5)
