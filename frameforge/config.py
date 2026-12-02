"""Atomic JSON settings and portable export presets."""

from dataclasses import asdict
import json
import logging
import os
from pathlib import Path
import tempfile

from .model import Settings


def app_directory():
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / "FrameForge Studio"


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     suffix=".tmp", delete=False) as handle:
        temporary = Path(handle.name)
        try:
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            handle.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def read_json(path):
    with path.open(encoding="utf-8-sig") as handle:
        result = json.load(handle)
    if not isinstance(result, dict):
        raise ValueError("Expected a JSON object.")
    return result


class Config:
    def __init__(self, path):
        self.path = path
        self.settings = Settings()
        self.presets = {}
        self.theme = "Dark"
        self.directory = ""
        self.ffmpeg = ""
        self.recursive = True
        raw = {}
        try:
            raw = read_json(path)
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as error:
            logging.warning("Ignoring unreadable settings: %s", error)
        if isinstance(raw.get("recursive"), bool):
            self.recursive = raw["recursive"]
        for key in ("directory", "ffmpeg", "theme"):
            if isinstance(raw.get(key), str):
                setattr(self, key, raw[key])
        if self.theme not in {"Dark", "Light"}:
            self.theme = "Dark"
        try:
            self.settings = Settings.from_dict(raw.get("settings", {}))
        except (ValueError, AttributeError) as error:
            logging.warning("Ignoring invalid export settings: %s", error)
        presets = raw.get("presets", {})
        if isinstance(presets, dict):
            for name, data in presets.items():
                try:
                    self.presets[name] = Settings.from_dict(data)
                except (ValueError, AttributeError):
                    logging.warning("Ignoring invalid preset: %s", name)

    def save(self):
        write_json(self.path, {
            "settings": asdict(self.settings), "theme": self.theme,
            "directory": self.directory, "ffmpeg": self.ffmpeg,
            "recursive": self.recursive,
            "presets": {name: asdict(settings) for name, settings in self.presets.items()},
        })
