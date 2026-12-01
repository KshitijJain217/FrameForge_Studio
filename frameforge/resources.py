"""Resource sampling and process priorities."""

from dataclasses import dataclass
import os
import shutil

try:
    import psutil
except ImportError:
    psutil = None


MIB = 1024 * 1024


@dataclass(frozen=True)
class Usage:
    cpu: float | None
    ram: float | None
    app_rss: int | None
    encoder_rss: int | None
    available: int | None
    disk: int


def sample(directory, pid=None):
    disk = shutil.disk_usage(directory).free
    if psutil is None:
        return Usage(None, None, None, None, None, disk)
    memory = psutil.virtual_memory()
    encoder = 0
    if pid is not None:
        try:
            encoder = psutil.Process(pid).memory_info().rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return Usage(psutil.cpu_percent(), memory.percent, psutil.Process().memory_info().rss,
                 encoder, memory.available, disk)


def set_priority(pid, priority, mode):
    if psutil is None:
        return
    if priority == "Auto":
        priority = "Low" if mode == "Eco" else "Normal"
    if os.name == "nt":
        nice = {"Low": psutil.BELOW_NORMAL_PRIORITY_CLASS,
                "Normal": psutil.NORMAL_PRIORITY_CLASS,
                "Above normal": psutil.ABOVE_NORMAL_PRIORITY_CLASS}[priority]
    else:
        nice = {"Low": 10, "Normal": 0, "Above normal": -5}[priority]
    try:
        psutil.Process(pid).nice(nice)
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        pass
