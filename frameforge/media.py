"""Source discovery and file metadata."""

from dataclasses import dataclass
from hashlib import file_digest
import os
from pathlib import Path
import re


IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".jfif", ".png", ".bmp", ".webp", ".tif", ".tiff",
    ".gif", ".apng", ".ico", ".ppm", ".pgm", ".pbm", ".tga", ".avif",
    ".dib", ".pcx", ".dds", ".jp2", ".j2k", ".qoi",
}


@dataclass(frozen=True)
class Source:
    path: Path
    size: int
    created: float
    modified: float
    duration: str = ""

    @classmethod
    def read(cls, path):
        stat = path.stat()
        return cls(path, stat.st_size, getattr(stat, "st_birthtime", stat.st_ctime),
                   stat.st_mtime)


def path_key(path):
    return os.path.normcase(str(path.resolve()))


def discover(paths, recursive=False, existing=()):
    """Return images, duplicate count and inaccessible entries without decoding."""
    seen = {path_key(item.path) for item in existing}
    images, errors = [], []
    duplicates = 0
    by_size = {}
    digests_by_size = {}
    for item in existing:
        by_size.setdefault(item.size, []).append(item.path)

    def checksum(path):
        try:
            with path.open("rb") as handle:
                return file_digest(handle, "sha256").digest()
        except OSError:
            return None

    def add(path):
        nonlocal duplicates
        if path.suffix.casefold() not in IMAGE_EXTENSIONS:
            return
        try:
            key = path_key(path)
            if key in seen:
                duplicates += 1
                return
            if path.is_file():
                item = Source.read(path.resolve())
                same_size = by_size.setdefault(item.size, [])
                seen.add(key)
                if same_size:
                    if item.size not in digests_by_size:
                        digests_by_size[item.size] = {checksum(other) for other in same_size}
                    known = digests_by_size[item.size]
                    digest = checksum(item.path)
                    if digest is not None and digest in known:
                        duplicates += 1
                        return
                    known.add(digest)
                same_size.append(item.path)
                images.append(item)
        except (OSError, RuntimeError) as error:
            errors.append(str(error))

    for value in paths:
        path = Path(value)
        try:
            if path.is_dir():
                for root, folders, filenames in os.walk(path, onerror=lambda e: errors.append(str(e))):
                    folders.sort(key=natural_key)
                    for name in sorted(filenames, key=natural_key):
                        add(Path(root, name))
                    if not recursive:
                        break
            elif path.is_file():
                if path.suffix.casefold() not in IMAGE_EXTENSIONS:
                    errors.append(f"Unsupported image extension: {path.name}")
                else:
                    add(path)
            else:
                errors.append(f"Unable to open {path}")
        except OSError as error:
            errors.append(str(error))
    return images, duplicates, errors


def natural_key(name):
    return tuple(int(part) if index % 2 else part.casefold()
                 for index, part in enumerate(re.split(r"([0-9]+)", name)))


def sort_sources(items, method="Natural filename", descending=False):
    keys = {
        "Natural filename": lambda x: natural_key(x.path.name),
        "Alphabetical": lambda x: x.path.name.casefold(),
        "Created": lambda x: x.created,
        "Modified": lambda x: x.modified,
        "File size": lambda x: x.size,
    }
    return sorted(items, key=keys[method], reverse=descending)


def move_selection(items, selection, direction):
    selected = set(selection)
    indices = sorted(selected, reverse=direction > 0)
    for index in indices:
        neighbor = index + direction
        if 0 <= neighbor < len(items) and neighbor not in selected:
            items[index], items[neighbor] = items[neighbor], items[index]
            selected.remove(index)
            selected.add(neighbor)
    return sorted(selected)
