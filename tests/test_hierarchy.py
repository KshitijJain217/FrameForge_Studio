from contextlib import nullcontext
from dataclasses import replace
import os
from pathlib import Path
import subprocess
import sys
from threading import Event

from PIL import Image
import pytest

from frameforge.config import Config
from frameforge.encoder import export
from frameforge.ffmpeg import WINDOW_FLAGS, probe, tool_pair
from frameforge.hierarchy import FolderIndex, global_filename_order
from frameforge.media import ImportCancelled, discover, name_key
from frameforge.model import Settings, TimingPlan
from frameforge.sequence import sort_queue


def write_images(folder, count):
    folder.mkdir(parents=True, exist_ok=True)
    for i in range(1, count + 1):
        (folder / f"image{i}.PNG").write_bytes(str(i).encode())


def test_recursive_import_preference_persists(tmp_path):
    path = tmp_path / "settings.json"
    config = Config(path)
    assert config.recursive
    config.recursive = False
    config.save()
    assert not Config(path).recursive


@pytest.mark.parametrize("depth", (1, 3, 5, 10))
def test_recursive_depth_and_parent_identity(tmp_path, depth):
    root = tmp_path / "Main Folder"
    leaf = root.joinpath(*(f"Scene {i} 日本語" for i in range(depth)))
    write_images(root, 100)
    write_images(leaf, 2)
    direct, _, errors = discover([root], group_by_folder=True)
    assert len(direct) == 100 and not errors
    items, duplicates, errors = discover([root, leaf], True, group_by_folder=True)
    assert len(items) == 102 and not duplicates and not errors
    index = FolderIndex(items)
    assert len(index.nodes) == depth + 1
    assert len(index.members[items[0].folder]) == 102
    assert items[-1].path.relative_to(root).parent == leaf.relative_to(root)


def test_mixed_hierarchy_sort_and_branch_state(tmp_path):
    root = tmp_path / "Main Folder"
    early, late = root / "Chapter 2", root / "Chapter 10"
    for folder, count in ((root, 50), (early, 100), (late, 150), (late / "Scene 2", 200)):
        write_images(folder, count)
    items, _, _ = discover([root], True, group_by_folder=True)
    assert len(items) == 500
    assert [items[i].path.parent for i in (0, 50, 150, 300)] == [root, early, late, late / "Scene 2"]
    index = FolderIndex(items)
    chapter, child = items[150].folder, items[-1].folder
    assert child.parent is chapter
    moved = index.sorted_siblings(items, chapter.parent, "Natural folder name", descending=True)
    assert [moved[i].path.parent for i in (50, 200, 400)] == [late, late / "Scene 2", early]
    disabled_child = index.update(items, child, enabled=False)
    index = FolderIndex(disabled_child)
    disabled = index.update(disabled_child, chapter, enabled=False)
    index = FolderIndex(disabled)
    assert len(index.active_indices) == 150
    restored = index.update(disabled, index.nodes[chapter.identity], enabled=True, label="Final chapter")
    active = FolderIndex(restored)
    assert len(active.active_indices) == 300
    assert active.nodes[child.identity].parent.name == "Final chapter"
    assert not active.nodes[child.identity].enabled
    assert all(a.identity == b.identity and a.path == b.path for a, b in zip(items, restored))
    assert all(item.path.exists() for item in items)


def test_natural_ties_and_explicit_global_sort(tmp_path):
    names = ["Chapter 100", "Chapter 11", "Chapter 1", "Chapter 10", "Chapter 2", "Chapter 3"]
    assert sorted(names, key=name_key) == [f"Chapter {i}" for i in (1, 2, 3, 10, 11, 100)]
    image_names = ["Scene2_img10.webp", "scene02_img1.webp", "scene2_IMG1.webp", "scene2_img3.webp"]
    assert sorted(image_names, key=name_key) == [image_names[i] for i in (1, 2, 3, 0)]
    for folder in names[:2]:
        write_images(tmp_path / folder, 2)
    items, _, _ = discover([tmp_path], True, group_by_folder=True)
    globally = global_filename_order(items, False)
    assert [item.path.name for item in globally] == ["image1.PNG"] * 2 + ["image2.PNG"] * 2
    assert [item.path.parent for item in globally][:2] == [item.path.parent for item in items[::2]]
    repeated = replace(items[0].segment, repeat=2)
    items[:2] = [replace(item, segment=repeated) for item in items[:2]]
    with pytest.raises(ValueError, match="repeating segment"):
        global_filename_order(items, False)


def test_cancellation_and_scan_errors(tmp_path, monkeypatch):
    from frameforge import media

    write_images(tmp_path / "Accessible", 2)
    write_images(tmp_path / "Blocked", 2)
    (tmp_path / "Empty").mkdir()
    (tmp_path / "notes.txt").write_text("Unsupported", encoding="utf-8")
    scandir = media.os.scandir

    def controlled(path):
        if Path(path).name == "Blocked":
            raise PermissionError("Directory access denied")
        return scandir(path)

    monkeypatch.setattr(media.os, "scandir", controlled)
    updates = []
    items, duplicates, errors = discover([tmp_path, tmp_path / "missing"], True, group_by_folder=True,
                                         progress=updates.append)
    assert len(items) == 2 and not duplicates and len(errors) == 2
    assert updates[-1].folders == 4 and updates[-1].images == 2 and updates[-1].skipped == 3
    cancelled = Event()

    def stop(_):
        cancelled.set()

    with pytest.raises(ImportCancelled):
        discover([tmp_path], True, group_by_folder=True, cancelled=cancelled, progress=stop)


def test_large_same_size_images_require_an_exact_match(tmp_path):
    first = b"x" * (1 << 16)
    different = first[:5000] + b"y" + first[5001:]
    for number, content in ((1, first), (2, different), (3, first), (4, different)):
        (tmp_path / f"{number}.png").write_bytes(content)
    items, duplicates, errors = discover([tmp_path], group_by_folder=True)
    assert [item.path.name for item in items] == ["1.png", "2.png"]
    assert duplicates == 2 and not errors


@pytest.mark.skipif(sys.platform != "win32", reason="Windows directory junction")
def test_scan_skips_windows_junction(tmp_path, monkeypatch):
    from _winapi import CreateJunction

    root = tmp_path / "Volume"
    child = root / "Chapter 2"
    write_images(child, 2)
    junction = child / "Parent again"
    try:
        CreateJunction(str(root), str(junction))
    except PermissionError:
        if junction.is_dir():
            junction.rmdir()
        # Sandboxed Windows can read junction metadata but cannot create a
        # junction. Present the existing compatibility junction without
        # visiting any directory outside this fixture.
        scandir = os.scandir
        with scandir(Path(os.environ["SystemRoot"]).anchor) as entries:
            compatibility = next(entry for entry in entries if entry.name == "Documents and Settings")

        def with_junction(path):
            if path == child:
                with scandir(path) as entries:
                    return nullcontext([*entries, compatibility])
            assert path == root, f"Unexpected traversal outside the fixture: {path}"
            return scandir(path)

        monkeypatch.setattr(os, "scandir", with_junction)
    try:
        updates = []
        items, duplicates, errors = discover([root], True, group_by_folder=True, progress=updates.append)
        assert len(items) == 2 and not duplicates and not errors
        assert len(FolderIndex(items).nodes) == 2
        assert updates[-1].skipped == 1
    finally:
        if junction.exists():
            junction.rmdir()


@pytest.mark.parametrize(("container", "codec"), (("mp4", "H.264"), ("gif", "GIF"), ("webp", "WebP")))
def test_hierarchical_media_order_and_repetition(tmp_path, container, codec):
    root = tmp_path / "input"
    for folder, levels in ((root / "Chapter 2" / "Scene 1", (32, 80)), (root / "Chapter 10", (160, 224))):
        folder.mkdir(parents=True)
        for number, level in zip((2, 10), levels):
            with Image.new("RGB", (32, 24), (level,) * 3) as image:
                image.save(folder / f"frame{number}.png")
    items, _, _ = discover([root], True, group_by_folder=True)
    repeated = replace(items[0].segment, repeat=2)
    items[:2] = [replace(item, segment=repeated) for item in items[:2]]
    items = sort_queue(items, "Natural filename", False)
    settings = Settings(format=container, codec=codec, resolution="Original", fps="5", image_rate="5")
    assert TimingPlan(items, settings).frames == 6
    tools = tool_pair()
    output = tmp_path / f"nested.{container}"
    result = export(tools, items, settings, output)
    if container == "mp4":
        raw = subprocess.run([tools.ffmpeg, "-v", "error", "-i", str(output), "-pix_fmt", "gray", "-f", "rawvideo",
                              "pipe:1"], check=True, capture_output=True, creationflags=WINDOW_FLAGS, timeout=10).stdout
        frames = tuple(raw[::32 * 24])
        seconds = float(probe(tools, output)["format"]["duration"])
    else:
        frames, duration = [], 0
        with Image.open(output) as animation:
            for index in range(animation.n_frames):
                animation.seek(index)
                with animation.convert("L") as frame:
                    frames.append(frame.getpixel((16, 12)))
                duration += animation.info["duration"]
        seconds = duration / 1000
    assert result.frames == 6 and frames == pytest.approx((32, 80, 32, 80, 160, 224), abs=10)
    assert seconds == pytest.approx(1.2, abs=0.04)
