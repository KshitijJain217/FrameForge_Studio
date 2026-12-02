"""FrameForge Studio entry point."""

import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import tempfile


def main():
    from frameforge.config import app_directory

    # Windowed PyInstaller builds have no standard streams. CustomTkinter writes
    # a font fallback message to stderr during import.
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if sys.stdout is None:
        sys.stdout = sys.stderr

    data = Path(os.environ.get("FRAMEFORGE_DATA_DIR", app_directory()))
    try:
        data.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(data / "frameforge.log", maxBytes=1024 * 1024,
                                      backupCount=2, encoding="utf-8")
    except OSError:
        data = Path(tempfile.mkdtemp(prefix="frameforge-config-"))
        handler = RotatingFileHandler(data / "frameforge.log", encoding="utf-8")
    logging.basicConfig(handlers=[handler], level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(threadName)s %(message)s")
    try:
        from frameforge.ui import Studio
        Studio(data).run()
    except Exception as error:
        logging.exception("FrameForge Studio could not start")
        message = ("Install the project dependencies with "
                   "python -m pip install -r requirements.txt, then try again.\n\n"
                   f"{error}") if isinstance(error, ModuleNotFoundError) else str(error)
        print(message, file=sys.stderr)
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("FrameForge Studio", message, parent=root)
            root.destroy()
        except Exception:
            pass
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
