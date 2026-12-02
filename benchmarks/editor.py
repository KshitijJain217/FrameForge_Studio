"""Measure list refresh, real imports and GUI event responsiveness during export."""

import argparse
import json
from pathlib import Path
from statistics import median
import sys
import tempfile
import time

from PIL import Image
import psutil


def pump(root, until, timeout=240):
    deadline = time.perf_counter() + timeout
    while not until():
        root.update()
        if time.perf_counter() > deadline:
            raise TimeoutError("The Studio event loop did not finish the benchmark phase.")
        time.sleep(0.005)


def measure(root, action, finished, heartbeat):
    heartbeat.clear()
    started = time.perf_counter()
    action()
    callback_ms = (time.perf_counter() - started) * 1000
    pump(root, finished)
    return {"elapsed_seconds": round(time.perf_counter() - started, 3),
            "callback_ms": round(callback_ms, 2),
            "max_heartbeat_ms": round(max(heartbeat, default=0), 2),
            "median_heartbeat_ms": round(median(heartbeat) if heartbeat else 0, 2)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=10000)
    parser.add_argument("--export", type=int, default=300)
    parser.add_argument("--idle-only", action="store_true", help="Measure the normal Tk main loop without fixtures.")
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--json", type=Path, default=Path("benchmarks/results-editor.json"))
    args = parser.parse_args()
    if args.source_root:
        import benchmarks

        source_root = args.source_root.resolve()
        sys.path.insert(0, str(source_root))
        benchmarks.__path__.insert(0, str(source_root / "benchmarks"))

    from benchmarks.run import fixture_images
    from frameforge.ffmpeg import tool_pair
    from frameforge.jobs import Job
    from frameforge.model import Settings
    from frameforge.ui import Studio

    with tempfile.TemporaryDirectory(prefix="benchmark-work-editor-", dir=Path.cwd()) as work:
        folder = Path(work)
        inputs, exports = folder / "imports", folder / "export-fixtures"
        inputs.mkdir()
        exports.mkdir()
        for index in range(0 if args.idle_only else args.count):
            with Image.new("RGB", (24, 24), (index % 256, index // 256 % 256, index // 65536)) as image:
                image.save(inputs / f"image{index}.png")
        sources = fixture_images(exports, 0 if args.idle_only else args.export, (1920, 1080))
        app = Studio(folder)
        events = []
        previous = time.perf_counter()

        def pulse():
            nonlocal previous
            now = time.perf_counter()
            events.append((now - previous) * 1000)
            previous = now
            if not app.shutting_down:
                app.root.after(16, pulse)

        try:
            app.root.after(1500, app.root.quit)
            app.root.mainloop()
            process = psutil.Process()
            process.cpu_percent()
            app.root.after(3000, app.root.quit)
            app.root.mainloop()
            results = {"count": args.count, "idle_app_bytes": process.memory_info().rss,
                       "idle_cpu_percent": process.cpu_percent()}
            if args.idle_only:
                print(json.dumps(results), flush=True)
                return
            previous = time.perf_counter()
            app.root.after(16, pulse)
            results["import"] = measure(app.root, lambda: app.import_files((inputs,)),
                                        lambda: len(app.items) == args.count and app.preview.picture is not None, events)
            results["refresh"] = measure(app.root, lambda: app.refresh_queue(),
                                         lambda: app.timer is None and app.preview.current is None and
                                         getattr(app, "estimate_pending", None) is None, events)
            start = time.perf_counter()
            for index in range(0, args.count, max(1, args.count // 80)):
                app.show_position(index)
                app.root.update()
            pump(app.root, lambda: app.preview.current is None)
            results["scrub_ms"] = round((time.perf_counter() - start) * 1000, 2)
            tools = tool_pair(str(Path.cwd() / "bin"))
            job = Job(tuple(sources), Settings(), folder / "editor-test.mp4", tools)
            results["export"] = measure(app.root, lambda: app.jobs.add([job]),
                                        lambda: job.state in {"Completed", "Failed"}, events)
            results["export"].update(state=job.state, frames=job.result.frames if job.result else None)
            results["staging_clean"] = not list(folder.glob(".frameforge-*"))
            args.json.write_text(json.dumps(results, indent=2), encoding="utf-8")
            print(json.dumps(results), flush=True)
            if job.state != "Completed":
                raise RuntimeError(job.detail)
        except TimeoutError as error:
            raise TimeoutError(f"{error} {len(app.items):,} queue entries. Status: {app.status.cget('text')}") from error
        finally:
            app.close()
            app.jobs.thread.join(5)
            app.root.update()


if __name__ == "__main__":
    main()
