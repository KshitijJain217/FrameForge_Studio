"""Sequential export queue and synchronized GUI snapshots."""

from dataclasses import dataclass, field
from pathlib import Path
from threading import Condition, Thread
import logging

from .encoder import Cancelled, Control, Progress, Result, export
from .ffmpeg import Tools
from .media import Source
from .model import Settings


@dataclass
class Job:
    sources: tuple[Source, ...]
    settings: Settings
    output: Path
    tools: Tools
    overwrite: bool = False
    state: str = "Queued"
    detail: str = ""
    progress: Progress | None = None
    result: Result | None = None
    control: Control = field(default_factory=Control)


class Jobs:
    def __init__(self, runner=export):
        self.items = []
        self.condition = Condition()
        self.closing = False
        self.runner = runner
        self.thread = Thread(target=self.run, daemon=True, name="export-worker")
        self.thread.start()

    def add(self, jobs):
        with self.condition:
            if self.closing:
                raise RuntimeError("The export queue is closing.")
            self.items.extend(jobs)
            self.condition.notify()

    def snapshot(self):
        with self.condition:
            return [(job.output, job.state, job.detail, job.progress, job.control.pid)
                    for job in self.items]

    def cancel(self, index=None):
        with self.condition:
            items = self.items if index is None else [self.items[index]]
            for job in items:
                if job.state == "Queued":
                    job.state = "Cancelled"
                elif job.state == "Running":
                    job.control.cancel()

    def retry(self, index):
        with self.condition:
            job = self.items[index]
            if job.state not in {"Failed", "Cancelled"}:
                raise ValueError("Select a failed or cancelled job.")
            job.state, job.detail, job.progress = "Queued", "", None
            job.control = Control()
            self.condition.notify()

    def close(self):
        with self.condition:
            self.closing = True
            self.cancel()
            self.condition.notify()

    def run(self):
        while True:
            with self.condition:
                self.condition.wait_for(lambda: self.closing or any(
                    job.state == "Queued" for job in self.items))
                if self.closing:
                    return
                job = next(job for job in self.items if job.state == "Queued")
                job.state = "Running"

            def update(progress):
                with self.condition:
                    job.progress = progress

            state, detail, result = "Completed", "", None
            try:
                result = self.runner(job.tools, job.sources, job.settings, job.output,
                                     progress=update, control=job.control, overwrite=job.overwrite)
                detail = f"{result.frames:,} frames · {result.seconds:.2f}s · {result.encoder}"
                if result.skipped:
                    detail += f" · {len(result.skipped)} invalid images skipped (see log)"
            except Cancelled as error:
                state, detail = "Cancelled", str(error)
            except Exception as error:
                logging.exception("Export failed for %s", job.output)
                state, detail = "Failed", str(error)
            with self.condition:
                job.state, job.detail, job.result = state, detail, result
