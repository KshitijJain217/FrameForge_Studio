import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

project = Path(SPECPATH)
data = collect_data_files("customtkinter") + collect_data_files("tkinterdnd2")
data.append((str(project / "assets" / "frameforge.ico"), "assets"))
data.extend((str(project / name), ".") for name in ("LICENSE", "THIRD_PARTY.md"))
if os.environ.get("FRAMEFORGE_BUILD_LOCAL_FFMPEG") == "1":
    for name in ("ffmpeg.exe", "ffprobe.exe"):
        path = project / "bin" / name
        if not path.is_file():
            raise FileNotFoundError(f"Place {name} in the project's bin folder for a private offline build.")
        data.append((str(path), "bin"))

analysis = Analysis(
    [str(project / "main.py")],
    pathex=[str(project)],
    datas=data,
    hiddenimports=["PIL._tkinter_finder", "tkinterdnd2", "psutil"],
    excludes=["PyInstaller", "pytest", "numpy", "scipy", "pandas", "matplotlib", "cv2"],
)
archive = PYZ(analysis.pure)
executable = EXE(
    archive, analysis.scripts, [], exclude_binaries=True,
    name="FrameForge Studio", console=False, upx=False,
    icon=str(project / "assets" / "frameforge.ico"),
)
distribution = COLLECT(
    executable, analysis.binaries, analysis.datas, strip=False, upx=False,
    name="FrameForge Studio",
)
