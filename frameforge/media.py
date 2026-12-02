"""Source discovery and file metadata."""

from dataclasses import dataclass, field, replace
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISREG
from time import monotonic, monotonic_ns
from uuid import uuid4


IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".jfif", ".png", ".bmp", ".webp", ".tif", ".tiff",
    ".gif", ".apng", ".ico", ".ppm", ".pgm", ".pbm", ".tga", ".avif",
    ".dib", ".pcx", ".dds", ".jp2", ".j2k", ".qoi",
}
FINGERPRINT_BYTES = 4096


@dataclass(frozen=True)
class Segment:
    label: str
    duration: str = ""
    repeat: int = 1
    identity: str = field(default_factory=lambda: uuid4().hex)


@dataclass(frozen=True, eq=False, slots=True)
class Folder:
    path: Path
    parent: "Folder | None" = None
    label: str = ""
    enabled: bool = True
    identity: str = field(default_factory=lambda: uuid4().hex)
    order: int = field(default_factory=monotonic_ns)

    @property
    def name(self):
        return self.label or self.path.name or str(self.path)


@dataclass(frozen=True)
class Source:
    path: Path
    size: int
    created: float
    modified: float
    duration: str = ""
    segment: Segment | None = None
    identity: str = field(default_factory=lambda: uuid4().hex, compare=False)
    folder: Folder | None = None

    @classmethod
    def read(cls, path, info=None):
        info = path.stat() if info is None else info
        return cls(path, info.st_size, getattr(info, "st_birthtime", info.st_ctime),
                   info.st_mtime)


def path_key(path):
    return os.path.normcase(str(path.resolve()))


class ImportCancelled(Exception):
    pass


@dataclass(frozen=True)
class ScanProgress:
    folders: int = 0
    images: int = 0
    skipped: int = 0


def discover(paths, recursive=False, existing=(), *, group_by_folder=False, cancelled=None, progress=None):
    """Return image references, optionally in one timeline segment per source folder."""
    seen = set()
    images, errors = [], []
    duplicates = 0
    by_size = {}
    fingerprints_by_size = {}
    digests = {}
    folders = {}
    scanned = set()
    folder_count = image_count = ignored = 0
    last_update = 0

    def check():
        if cancelled is not None and cancelled.is_set():
            raise ImportCancelled()

    def report(force=False):
        nonlocal last_update
        if progress is not None:
            now = monotonic()
            if force or now - last_update >= 0.1:
                last_update = now
                progress(ScanProgress(folder_count + len(file_folders), image_count,
                                      ignored + duplicates + len(errors)))

    def content_key(item):
        return (item.path.parent, item.size) if group_by_folder else item.size

    for path, item in {item.path: item for item in existing}.items():
        check()
        # Sources produced by discover already have canonical paths.
        key = os.path.normcase(str(path)) if item.folder else path_key(path)
        if key not in seen:
            seen.add(key)
            by_size.setdefault(content_key(item), []).append(path)

    def fingerprint(path, size):
        check()
        try:
            with path.open("rb") as handle:
                if size <= 4 * FINGERPRINT_BYTES:
                    data = handle.read(size + 1)
                    return sha256(data).digest() if len(data) == size else None
                sampled = sha256()
                for offset in (0, (size - FINGERPRINT_BYTES) // 2, size - FINGERPRINT_BYTES):
                    handle.seek(offset)
                    sampled.update(handle.read(FINGERPRINT_BYTES))
                return sampled.digest()
        except OSError:
            return None

    def checksum(path):
        if path not in digests:
            digest = sha256()
            try:
                with path.open("rb") as handle:
                    while True:
                        check()
                        chunk = handle.read(256 * 1024)
                        if not chunk:
                            break
                        digest.update(chunk)
                digests[path] = digest.digest()
            except OSError:
                return None
        return digests[path]

    def identical(item, bucket, same_size):
        if bucket not in fingerprints_by_size:
            fingerprints = fingerprints_by_size[bucket] = {}
            for other in same_size:
                signature = fingerprint(other, item.size)
                fingerprints.setdefault(signature, []).append(other)
        signature = fingerprint(item.path, item.size)
        matches = fingerprints_by_size[bucket].setdefault(signature, [])
        if signature is not None and matches:
            if item.size <= 4 * FINGERPRINT_BYTES:
                return True
            digest = checksum(item.path)
            if digest is not None and any(checksum(other) == digest for other in matches):
                return True
        matches.append(item.path)
        return False

    def add(path, info=None, folder=None):
        nonlocal duplicates, image_count, ignored
        check()
        if path.suffix.casefold() not in IMAGE_EXTENSIONS:
            ignored += 1
            return
        try:
            resolved = path.resolve() if info is None else path
            key = os.path.normcase(str(resolved))
            if key in seen:
                duplicates += 1
                return
            info = resolved.stat() if info is None else info
            if S_ISREG(info.st_mode):
                item = Source.read(resolved, info)
                bucket = content_key(item)
                same_size = by_size.setdefault(bucket, [])
                seen.add(key)
                if same_size and identical(item, bucket, same_size):
                    duplicates += 1
                    return
                same_size.append(item.path)
                if group_by_folder:
                    if folder is None:
                        folder = file_folders.get(item.path.parent)
                        if folder is None:
                            folder = file_folders[item.path.parent] = Folder(item.path.parent)
                    folders.setdefault(folder, []).append(item)
                else:
                    images.append(item)
                image_count += 1
        except (OSError, RuntimeError) as error:
            errors.append(str(error))

    def scan(root):
        nonlocal folder_count, ignored
        pending = [(root.resolve(), None)]
        while pending:
            check()
            folder, parent = pending.pop()
            key = os.path.normcase(str(folder))
            if key in scanned:
                continue
            scanned.add(key)
            node = Folder(folder, parent) if group_by_folder else None
            folder_count += 1
            try:
                with os.scandir(folder) as listing:
                    entries = []
                    for entry in listing:
                        check()
                        entries.append(entry)
                entries.sort(key=lambda entry: name_key(entry.name))
            except OSError as error:
                errors.append(str(error))
                report()
                continue
            children = []
            for entry in entries:
                check()
                try:
                    if entry.is_dir(follow_symlinks=False):
                        if recursive:
                            junction = os.name == "nt" and (
                                entry.stat(follow_symlinks=False).st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT)
                            if junction:
                                ignored += 1
                            else:
                                children.append((Path(entry.path), node))
                    elif os.path.splitext(entry.name)[1].casefold() in IMAGE_EXTENSIONS:
                        info = entry.stat(follow_symlinks=False)
                        reparse = getattr(info, "st_file_attributes", 0) & FILE_ATTRIBUTE_REPARSE_POINT
                        add(Path(entry.path), None if entry.is_symlink() or reparse else info, node)
                    else:
                        ignored += 1
                except OSError as error:
                    errors.append(str(error))
                report()
            pending.extend(reversed(children))

    file_folders = {}
    for value in paths:
        check()
        path = Path(value)
        try:
            if path.is_dir():
                scan(path)
            elif path.is_file():
                if path.suffix.casefold() not in IMAGE_EXTENSIONS:
                    errors.append(f"Unsupported image extension: {path.name}")
                else:
                    add(path)
            else:
                errors.append(f"Unable to open {path}")
        except (OSError, RuntimeError) as error:
            errors.append(str(error))
        report()
    for folder, members in folders.items():
        segment = Segment(folder.name)
        for item in members:
            check()
            images.append(replace(item, segment=segment, folder=folder))
    check()
    report(force=True)
    return images, duplicates, errors


def natural_key(name):
    return tuple(int(part) if index % 2 else part.casefold()
                 for index, part in enumerate(re.split(r"([0-9]+)", name)))


def name_key(name, natural=True):
    folded = name.casefold()
    return (natural_key(name) if natural else folded, folded, name)


def sort_sources(items, method="Natural filename", descending=False):
    keys = {
        "Natural filename": lambda x: name_key(x.path.name),
        "Alphabetical": lambda x: name_key(x.path.name, natural=False),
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
