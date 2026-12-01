from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files

project = Path(SPECPATH)
data = collect_data_files("customtkinter") + collect_data_files("tkinterdnd2")
data.append((str(project / "assets" / "frameforge.ico"), "assets"))

analysis = Analysis(
    [str(project / "main.py")],
    pathex=[str(project)],
    datas=data,
    hiddenimports=["PIL._tkinter_finder", "tkinterdnd2", "psutil"],
    excludes=["pytest", "numpy", "scipy", "pandas", "matplotlib", "cv2"],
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
