"""Run against a frozen test executable with the production PyInstaller options."""

import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, sleep
import traceback

from PIL import Image
import psutil

from frameforge.ffmpeg import WINDOW_FLAGS, probe, tool_pair
from frameforge.model import Settings
from frameforge.ui import Studio


def until(app, condition, seconds=20):
    deadline = monotonic() + seconds
    while not condition():
        app.root.update()
        if monotonic() >= deadline:
            raise TimeoutError(f"{app.status.cget('text')}\n{app.jobs.snapshot()}")
        sleep(0.01)


def smoke(work):
    assert sys.frozen
    tools = tool_pair()
    assert Path(tools.ffmpeg).parent == Path(sys._MEIPASS) / "bin"
    assert Path(tools.ffprobe).parent == Path(tools.ffmpeg).parent
    assert (Path(sys._MEIPASS) / "assets" / "frameforge.ico").is_file()
    folder = work / "Smoke inputs"
    output = work / "exports"
    output.mkdir()
    for chapter, levels in ((2, (32, 80)), (10, (160, 224))):
        branch = folder / f"Chapter {chapter}" / "Scene 1"
        branch.mkdir(parents=True)
        for number, level in zip((2, 10), levels):
            with Image.new("RGB", (32, 24), (level,) * 3) as image:
                image.save(branch / f"image{number}.png")

    app = Studio(work / "smoke-settings")
    children = set()
    try:
        assert app.root.dnd
        assert app.config.theme == "Dark"
        app.root.update()
        app.form.load(Settings(resolution="Original", fps="5", timing="Frame delay", frame_delay="0.4"))
        queue = app.queue
        x, y = queue.winfo_rootx() + 4, queue.winfo_rooty() + 4
        queue.tk.call("::tkdnd::olednd::HandleDragEnter", str(queue), ("CF_HDROP",), ("copy",), (), x, y, ("15",))
        action = queue.tk.call("::tkdnd::olednd::HandleDrop", str(queue), (), x, y, "CF_HDROP", (str(folder),))
        assert action == "copy"
        until(app, lambda: len(app.items) == 4 and app.plan is not None and app.preview.picture is not None)
        assert [item.path.name for item in app.items] == ["image2.png", "image10.png"] * 2
        app.queue_tabs.set("Folders")
        app.root.update()
        tree = app.folder_view.tree
        root, = tree.get_children()
        tree.focus(root)
        tree.event_generate("<<TreeviewOpen>>")
        tree.item(root, open=True)
        assert [tree.item(item, "text") for item in tree.get_children(root)] == ["Chapter 2", "Chapter 10"]
        app.toggle_play()
        until(app, lambda: app.encoded_frame > 0)
        app.pause()

        app.directory.set(str(output))
        app.filename.set("frozen-nested-sort")
        app.enqueue_current()
        until(app, lambda: app.jobs.items and app.jobs.items[-1].state in {"Completed", "Failed"})
        job = app.jobs.items[-1]
        assert job.state == "Completed", job.detail
        info = probe(tools, job.output, count_frames=True)
        assert info["streams"][0]["nb_read_frames"] == "8"
        raw = subprocess.run([tools.ffmpeg, "-v", "error", "-i", str(job.output), "-pix_fmt", "gray",
                              "-f", "rawvideo", "pipe:1"], capture_output=True, check=True,
                             creationflags=WINDOW_FLAGS, timeout=20).stdout
        levels = tuple(raw[::32 * 24])
        assert len(levels) == 8 and all(abs(a - b) <= 3 for a, b in zip(levels, (32, 32, 80, 80, 160, 160, 224, 224)))

        settings = Settings(fps="30", timing="Frame delay", frame_delay="60")
        cancelled = app.create_job(app.active_items, settings, "frozen-cancelled", tools, output)
        app.jobs.add([cancelled])
        until(app, lambda: cancelled.control.pid is not None)
        children = set(psutil.Process().children(recursive=True))
        assert cancelled.control.pid in {child.pid for child in children}
        app.jobs.cancel(1)
        until(app, lambda: cancelled.state == "Cancelled")
        assert not cancelled.output.exists()
        assert not list(cancelled.output.parent.glob(".frameforge-*"))
    finally:
        app.jobs.cancel()
        until(app, lambda: all(row[1] not in {"Queued", "Running"} for row in app.jobs.snapshot()))
        app.close()
        app.jobs.thread.join(5)
        app.root.mainloop()
    assert not [child.pid for child in children if child.is_running()]
    return {"frozen": sys.frozen, "tkdnd": True, "hierarchy": True, "preview": True,
            "decoded_levels": levels, "export_cancelled": True, "orphaned_processes": 0, "ffmpeg": tools.ffmpeg}


if __name__ == "__main__":
    work = Path(os.environ["FRAMEFORGE_SMOKE_WORK"])
    report = work / "package-smoke.json"
    try:
        report.write_text(json.dumps(smoke(work), indent=2), encoding="utf-8")
    except Exception:
        report.write_text(traceback.format_exc(), encoding="utf-8")
        raise SystemExit(1)
