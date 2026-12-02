"""Measure a real 1080p export or isolate the production streaming pipeline."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from threading import Event, Thread
import time

from PIL import Image, ImageDraw
import psutil

from frameforge.encoder import Control, execute, export, stream_frames
from frameforge.ffmpeg import capture, probe, tool_pair
from frameforge.media import Source
from frameforge.model import AUTO_MODE, Settings


SINK = """import sys
while sys.stdin.buffer.read(1 << 20):
    pass
"""


def fixture_images(folder, count, size):
    paths = []
    for index in range(count):
        name = folder / f"frame {index:05d}.jpg"
        with Image.new("RGB", size, ((index * 7) % 256, (index * 17) % 256, 84)) as image:
            draw = ImageDraw.Draw(image)
            draw.rectangle((2, 2, size[0] // 2, size[1] // 2), fill="#071933")
            draw.text((12, 12), str(index), fill="white")
            image.save(name, quality=82)
        paths.append(Source.read(name))
    return paths


class Measurements:
    def __init__(self, directory, control):
        self.directory = directory
        self.control = control
        self.stop = Event()
        self.peak_app = self.peak_child = self.peak_total = self.peak_disk = 0
        self.cpu = []
        self.thread = Thread(target=self.collect, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()

    def collect(self):
        app = psutil.Process()
        psutil.cpu_percent()
        while not self.stop.is_set():
            app_rss = app.memory_info().rss
            child_rss = 0
            if self.control.pid:
                try:
                    child_rss = psutil.Process(self.control.pid).memory_info().rss
                except (psutil.NoSuchProcess, psutil.AccessDenied, TypeError):
                    pass
            self.peak_app = max(self.peak_app, app_rss)
            self.peak_child = max(self.peak_child, child_rss)
            self.peak_total = max(self.peak_total, app_rss + child_rss)
            self.cpu.append(psutil.cpu_percent())
            total = 0
            for entry in self.directory.glob(".frameforge-*/*"):
                try:
                    total += entry.stat().st_size
                except OSError:
                    pass
            self.peak_disk = max(self.peak_disk, total)
            self.stop.wait(0.15)

    def report(self):
        return {
            "peak_app_bytes": self.peak_app, "peak_child_bytes": self.peak_child,
            "peak_combined_bytes": self.peak_total, "peak_staged_disk_bytes": self.peak_disk,
            "mean_system_cpu_pct": round(sum(self.cpu[1:]) / max(1, len(self.cpu) - 1), 2),
        }


def benchmark(root, count, width, height, args, tools, sources):
    control = Control()
    settings = Settings(resolution="Custom", width=str(width), height=str(height),
                        mode=args.mode)
    inputs = sources[:count]
    target = root / f"benchmark-{count}.mp4"
    result = {"count": count, "width": width, "height": height,
              "mode": args.mode, "input_bytes": sum(item.size for item in inputs),
              "path": "python-pipe-sink" if args.stream_only else "ffmpeg-mp4"}
    started = time.perf_counter()
    with Measurements(root, control) as statistics:
        try:
            if args.stream_only:
                execute([sys.executable, "-c", SINK], settings, control,
                        lambda pipe, state: stream_frames(
                            pipe, state, settings, inputs, (width, height), count, "Streaming",
                            lambda *a, **k: None, control, target, 0, 1))
                result.update(ok=True, staged_output_bytes=0, streamed_frames=count,
                              streamed_bytes=count * width * height * 3)
            else:
                converted = export(tools, inputs, settings, target, control=control)
                data = converted.probe_data
                stream = next(entry for entry in data["streams"] if entry["codec_type"] == "video")
                result.update(ok=True, encoder=converted.encoder, output_frames=converted.frames,
                              output_fps=stream["avg_frame_rate"], output_bytes=target.stat().st_size,
                              output_duration=float(data["format"]["duration"]))
        except Exception as error:
            result.update(ok=False, error=str(error))
    result.update(statistics.report(), elapsed_seconds=round(time.perf_counter() - started, 3))
    if target.exists() and result["ok"] and args.decode:
        data = probe(tools, target, count_frames=True)
        frames = next(stream.get("nb_read_frames") for stream in data["streams"]
                      if stream["codec_type"] == "video")
        capture([tools.ffmpeg, "-v", "error", "-xerror", "-i", str(target), "-f", "null", "-"],
                timeout=1800)
        result["decoded_frames"] = int(frames)
        result["ok"] = result["ok"] and int(frames) == count
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", nargs="+", type=int, default=[100, 300, 1000, 2000, 3000])
    parser.add_argument("--size", nargs=2, type=int, default=[1920, 1080])
    parser.add_argument("--mode", choices=["Eco", "Balanced", "Performance", AUTO_MODE], default="Balanced")
    parser.add_argument("--ffmpeg", default="")
    parser.add_argument("--stream-only", action="store_true",
                        help="Measure frame streaming to a Python sink, without media encoding.")
    parser.add_argument("--decode", action="store_true",
                        help="Decode and count all finished MP4 frames as a separate check.")
    parser.add_argument("--json", type=Path, default=Path("benchmarks/results.json"))
    args = parser.parse_args()
    if min(args.counts) <= 0 or any(not 2 <= side <= 8192 or side % 2 for side in args.size):
        parser.error("Counts must be positive and dimensions must be even values from 2 through 8192.")
    tools = None if args.stream_only else tool_pair(args.ffmpeg)
    metadata = {
        "python": platform.python_version(), "os": platform.platform(),
        "logical_cpus": psutil.cpu_count(), "system_ram_bytes": psutil.virtual_memory().total,
        "encoder_settings": asdict(Settings(mode=args.mode)), "results": [],
    }
    if tools:
        metadata["ffmpeg"] = capture([tools.ffmpeg, "-version"]).splitlines()[0]
    args.json.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="benchmark-work-", dir=Path.cwd()) as work:
        root = Path(work)
        sources = fixture_images(root, max(args.counts), args.size)
        for count in args.counts:
            result = benchmark(root, count, *args.size, args, tools, sources)
            metadata["results"].append(result)
            args.json.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
            print(json.dumps(result), flush=True)
    return 0 if all(entry["ok"] for entry in metadata["results"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
