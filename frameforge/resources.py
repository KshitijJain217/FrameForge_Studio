"""Resource sampling and process priorities."""

from dataclasses import dataclass, replace
import os
import shutil

try:
    import psutil
except ImportError:
    psutil = None


MIB = 1024 * 1024


def resource_profile(settings, usage, cpu_count=None):
    from .model import AUTO_MODE

    if settings.mode != AUTO_MODE:
        return settings, ""
    capacity = cpu_count or os.cpu_count() or 1
    reasons = []
    if usage.available is None or usage.available < 1536 * MIB:
        reasons.append("limited or unknown available RAM")
    if capacity < 4 or (usage.cpu is not None and usage.cpu >= 75):
        reasons.append("limited CPU capacity")
    if usage.disk < 1024 * MIB:
        reasons.append("less than 1 GiB free at the destination")
    mode = "Eco" if reasons else "Balanced"
    effective = replace(settings, mode=mode)
    reason = ", ".join(reasons) or "RAM, CPU and destination space are available"
    priority = effective.priority if effective.priority != "Auto" else (
        "Low" if mode == "Eco" else "Normal")
    return effective, (f"Auto chose {mode}: {effective.encoding_threads} encoder / "
                       f"{effective.filtering_threads} filter threads, {priority.lower()} priority. {reason}.")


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
