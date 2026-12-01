"""Optional desktop check through the real Tk event loop."""

import time
import tkinter as tk

from PIL import Image
import pytest


def tick(root, predicate):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        root.update()
        if predicate():
            return
        time.sleep(0.01)
    pytest.fail("The desktop event loop did not reach the expected state.")


def test_studio_import_preview_and_settings(tmp_path):
    pytest.importorskip("customtkinter")
    from frameforge.ui import Studio

    try:
        app = Studio(tmp_path)
    except tk.TclError as error:
        if "display" in str(error).lower():
            pytest.skip(str(error))
        raise
    try:
        first = tmp_path / "image2.png"
        second = tmp_path / "image10.png"
        with Image.new("RGB", (48, 64), "blue") as image:
            image.save(second)
        with Image.new("RGB", (64, 48), "red") as image:
            image.save(first)
        app.import_files((second, first))
        tick(app.root, lambda: len(app.items) == 2)
        assert app.items[0].path == first
        tick(app.root, lambda: app.preview.picture is not None)
        app.navigate(1)
        assert app.position == 1
        app.load_preset("Optimized GIF")
        assert app.form.read().format == "gif"
        app.theme("Light")
        assert app.config.theme == "Light"
        assert app.data.joinpath("settings.json").is_file()
    finally:
        app.close()
        app.jobs.thread.join(5)
        try:
            app.root.update()
        except tk.TclError:
            pass
