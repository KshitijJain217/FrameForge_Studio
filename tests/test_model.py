from dataclasses import asdict, replace
from fractions import Fraction
import json
from pathlib import Path

import pytest

from frameforge.config import Config, write_json
from frameforge.media import Source, discover, move_selection, sort_sources
from frameforge.model import (PRESETS, Settings, check_destination, estimate,
                              rate, sequence_indices, timeline, valid_name, warnings_for)


def sources(count):
    return [Source(Path(f"frame{index}.png"), 0, 0, 0) for index in range(count)]


def test_discovery_natural_sort_recursion_and_duplicates(tmp_path):
    nested = tmp_path / "sub folder"
    nested.mkdir()
    for index, path in enumerate((tmp_path / "image10.JPG", tmp_path / "image2.png",
                                 nested / "image1.webp", tmp_path / "notes.txt")):
        path.write_bytes(bytes([index]))
    (tmp_path / "image10_copy.JPG").write_bytes(b"\0")
    items, duplicate, errors = discover([tmp_path, tmp_path / "image2.png"], recursive=True)
    assert not errors
    assert duplicate == 2
    assert [item.path.name for item in sort_sources(items)] == [
        "image1.webp", "image2.png", "image10.JPG"
    ]
    assert len(discover([tmp_path])[0]) == 2
    assert len(discover([tmp_path / "notes.txt"])[2]) == 1


def test_sequence_and_non_contiguous_moves():
    settings = Settings(reverse=True, ping_pong=True, repeat="2", skip_stride="2")
    assert list(sequence_indices(5, settings)) == [4, 2, 0, 2, 4, 2, 0, 2]
    queue = list("ABCDE")
    assert move_selection(queue, [1, 2, 4], -1) == [0, 1, 3]
    assert queue == list("BCAED")


@pytest.mark.parametrize("count", [100, 300, 1000, 2000, 3000, 5000, 10000])
def test_exact_30fps_sequence(count):
    assert estimate(sources(count), Settings()) == (count, 0)
    last = list(timeline(sources(count), Settings()))[-1]
    assert last == (count - 1, count - 1, count)


def test_frame_conversion_and_durations():
    source = sources(3000)
    assert estimate(source, Settings(fps="60")) == (6000, 0)
    assert estimate(source, Settings(fps="24")) == (2400, 600)
    assert rate("24000/1001") == Fraction(24000, 1001)
    assert rate("0.5") == Fraction(1, 2)
    assert estimate(sources(4), Settings(timing="Target duration", total_duration="8",
                                         fps="29.97", speed="2")) == (120, 0)
    timed = sources(2)
    timed[1] = replace(timed[1], duration="2")
    assert estimate(timed, Settings(fps="30")) == (61, 0)
    assert warnings_for(source, Settings(fps="24"))


@pytest.mark.parametrize("value", ["NaN", "1/0", "0", "120.1", "bogus"])
def test_invalid_fps(value):
    with pytest.raises(ValueError):
        Settings(fps=value).validate()


@pytest.mark.parametrize("value", ["CON.mp4", "folder/file", "frame.", "COM1", "foo:bar", ""])
def test_windows_names(value):
    with pytest.raises(ValueError):
        valid_name(value)


def test_destination_protects_input(tmp_path):
    path = tmp_path / "image.png"
    path.write_bytes(b"x")
    with pytest.raises(ValueError, match="source images"):
        check_destination([Source.read(path)], path)


def test_configuration_roundtrip_and_corruption(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("{ invalid", encoding="utf-8")
    config = Config(path)
    assert config.settings == Settings()
    config.settings = Settings(fps="23.976")
    config.presets["My GIF"] = PRESETS["Optimized GIF"]
    config.directory = "C:/example with spaces"
    config.save()
    result = Config(path)
    assert result.settings == config.settings
    assert result.presets == config.presets
    assert result.directory == config.directory
    write_json(path, {"settings": {"fps": "bad"}, "presets": {
        "good": asdict(Settings()), "bad": None}})
    assert list(Config(path).presets) == ["good"]
    assert not list(tmp_path.glob("*.tmp"))
    assert json.loads(path.read_text(encoding="utf-8"))["settings"]["fps"] == "bad"


@pytest.mark.parametrize("preset", PRESETS.values())
def test_builtin_presets_validate(preset):
    preset.validate()
