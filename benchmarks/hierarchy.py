"""Benchmark nested imports, folder disclosure, and a 9,000-source MP4 export."""

import argparse
import importlib.util
from inspect import signature
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread
from time import perf_counter

from PIL import Image
import psutil

from benchmarks.editor import measure
from frameforge.encoder import export
from frameforge.ffmpeg import probe, tool_pair
from frameforge.hierarchy import FolderIndex
from frameforge.media import discover
from frameforge.model import Settings
from frameforge.sequence import sort_queue
from frameforge.ui import Studio


def fixtures(work, count):
    roots = []
    for start in range(0, count, 1000):
        root = work / f"Volume {start // 1000 + 1}"
        roots.append(root)
        for offset in range(min(1000, count - start)):
            folder = root / f"Chapter {offset // 200 + 1}" / f"Scene {offset // 50 + 1}"
            if offset % 50 == 0:
                folder.mkdir(parents=True)
            index = start + offset
            with Image.new("RGB", (24, 24), (index % 256, index // 256 % 256, 90)) as image:
                image.save(folder / f"{offset % 50 + 1}.png")
    return roots


def timed(action):
    start = perf_counter()
    result = action()
    return result, round(perf_counter() - start, 4)


def earlier_discovery(path):
    spec = importlib.util.spec_from_file_location("frameforge_baseline_media", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    grouped = "group_by_folder" in signature(module.discover).parameters
    return lambda roots: module.discover(roots, True, **({"group_by_folder": True} if grouped else {}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-media", type=Path)
    parser.add_argument("--counts", type=int, nargs="+", default=(1000, 5000, 9000, 10000, 25000))
    args = parser.parse_args()
    if any(count < 1000 or count % 1000 for count in args.counts):
        parser.error("counts must be positive multiples of 1,000")
    baseline = earlier_discovery(args.baseline_media) if args.baseline_media else None
    process = psutil.Process()
    peak = [process.memory_info().rss]
    done = Event()

    def sample_memory():
        while not done.wait(0.05):
            peak[0] = max(peak[0], process.memory_info().rss)

    Thread(target=sample_memory, daemon=True).start()
    try:
        with TemporaryDirectory(prefix="benchmark-work-hierarchy-", dir=Path.cwd()) as name:
            work = Path(name)
            roots, seconds = timed(lambda: fixtures(work, max(args.counts)))
            print(json.dumps({"fixture_seconds": seconds}), flush=True)
            # Warm the same files for both scanners before comparing metadata work.
            discover(roots, True, group_by_folder=True)
            for count in args.counts:
                selected = roots[:count // 1000]
                (sources, duplicates, errors), scan = timed(lambda: discover(selected, True, group_by_folder=True))
                assert len(sources) == count and not (duplicates or errors)
                index, grouping = timed(lambda: FolderIndex(sources))
                _, sorting = timed(lambda: sort_queue(sources, "Natural filename", False))
                report = dict(images=count, scan_seconds=scan, grouping_seconds=grouping, sorting_seconds=sorting,
                              folders=len(index.nodes), app_rss_mib=round(process.memory_info().rss / 2**20, 1))
                if baseline:
                    previous, scan = timed(lambda: baseline(selected))
                    assert len(previous[0]) == count
                    report["baseline_scan_seconds"] = scan
                print(json.dumps(report), flush=True)
            if 9000 not in args.counts:
                return

            app = Studio(work / "settings")
            events = []
            previous_tick = perf_counter()

            def pulse():
                nonlocal previous_tick
                now = perf_counter()
                events.append((now - previous_tick) * 1000)
                previous_tick = now
                app.root.after(16, pulse)

            try:
                app.root.update()
                previous_tick = perf_counter()
                app.root.after(16, pulse)
                imported = measure(app.root, lambda: app.import_files(roots[:9]),
                                   lambda: len(app.items) == 9000 and app.preview.picture is not None, events)
                app.queue_tabs.set("Folders")
                app.root.update()
                tree = app.folder_view.tree
                branch = tree.get_children()[0]
                tree.focus(branch)
                start = perf_counter()
                tree.event_generate("<<TreeviewOpen>>")
                tree.item(branch, open=True)
                app.root.update()
                expand = (perf_counter() - start) * 1000
                start = perf_counter()
                tree.item(branch, open=False)
                app.root.update()
                collapse = (perf_counter() - start) * 1000
                request = app.preview.sequence
                preview = measure(app.root, lambda: app.show_position(8999),
                                  lambda: app.preview.sequence > request and app.preview.current is None, events)
                print(json.dumps(dict(gui_import=imported, expand_ms=round(expand, 2),
                                      collapse_ms=round(collapse, 2), last_preview=preview)), flush=True)
                sources = tuple(app.active_items)
            finally:
                app.close()
                app.jobs.thread.join(5)

            tools = tool_pair()
            settings = Settings(resolution="Original", fps="5", timing="Target duration", total_duration="2000")
            output = work / "9000-images.mp4"
            result, seconds = timed(lambda: export(tools, sources, settings, output))
            metadata = probe(tools, output, count_frames=True)
            video = metadata["streams"][0]
            assert result.frames == int(video["nb_read_frames"]) == 10000
            assert float(metadata["format"]["duration"]) == 2000
            print(json.dumps(dict(export_seconds=seconds, encoded_frames=result.frames,
                                  target_seconds=2000, resolution=[video["width"], video["height"]], bytes=output.stat().st_size)),
                  flush=True)
    finally:
        done.set()
        print(json.dumps({"peak_app_rss_mib": round(peak[0] / 2**20, 1)}), flush=True)


if __name__ == "__main__":
    main()
