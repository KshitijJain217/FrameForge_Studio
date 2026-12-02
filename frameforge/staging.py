"""Identify abandoned export staging without touching unowned files."""

import json
import logging
import re
import time

from .resources import psutil


MARKER = ".owner.json"
SIGNATURE = "frameforge-export-v1"
OWNED = re.compile(r"(?:output\.(?:mp4|avi|mov|mkv|webm|gif|webp|apng)|palette\.png|loop-[01]\.mka)")


def process_identity(pid=None):
    if psutil is None:
        return None
    try:
        process = psutil.Process(pid)
        return [process.pid, process.create_time()]
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        return None


def write_owner(folder, parent, child=None):
    (folder / MARKER).write_text(json.dumps({"signature": SIGNATURE, "folder": folder.name,
                                              "parent": parent, "child": child}), encoding="utf-8")


def owner_gone(identity):
    if not isinstance(identity, list) or len(identity) != 2:
        return False
    pid, started = identity
    if not isinstance(pid, int) or pid <= 0 or not isinstance(started, (int, float)):
        return False
    try:
        return psutil.Process(pid).create_time() != started
    except psutil.NoSuchProcess:
        return True
    except (psutil.AccessDenied, OSError):
        return False


def cleanup_abandoned(destination, minimum_age=86400):
    if psutil is None or not destination.is_dir():
        return 0
    destination = destination.resolve()
    count = 0
    for folder in destination.glob(".frameforge-*"):
        try:
            if (not folder.is_dir() or folder.is_symlink() or folder.is_junction() or
                    folder.resolve().parent != destination or
                    not re.fullmatch(r"\.frameforge-[a-z0-9_]{8}", folder.name)):
                continue
            marker = folder / MARKER
            if (marker.is_symlink() or not marker.is_file() or marker.stat().st_size > 4096 or
                    time.time() - marker.stat().st_mtime < minimum_age):
                continue
            data = json.loads(marker.read_text(encoding="utf-8"))
            if (not isinstance(data, dict) or data.get("signature") != SIGNATURE or
                    data.get("folder") != folder.name or not owner_gone(data.get("parent")) or
                    (data.get("child") is not None and not owner_gone(data["child"]))):
                continue
            files = [path for path in folder.iterdir() if path.name != MARKER]
            if any(not OWNED.fullmatch(path.name) or path.is_symlink() or not path.is_file()
                   or path.stat().st_nlink != 1 for path in files):
                continue
            for path in files:
                path.unlink()
            marker.unlink()
            folder.rmdir()
            count += 1
        except (OSError, ValueError):
            logging.debug("Staging cleanup left %s intact or partially cleaned", folder, exc_info=True)
    return count
