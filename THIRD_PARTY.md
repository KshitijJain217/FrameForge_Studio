# Third-party licensing

| Component | License or license location |
| --- | --- |
| Python | Python Software Foundation License |
| Tcl/Tk | Tcl/Tk license included with the Python runtime |
| CustomTkinter | MIT |
| tkinterdnd2 | MIT; bundled TkDND uses its own upstream license |
| Pillow | Historical Permission Notice and Disclaimer; bundled native libraries carry their own licenses |
| psutil | BSD 3-Clause |
| pytest | MIT |
| PyInstaller | GPL with an exception for bundled applications |
| FFmpeg and FFprobe | Depends on the exact build and enabled libraries |

Python package builds can include transitive libraries and notices. Keep their license files with distributed packages and review the actual files in the chosen versions before publishing a binary release. The project archive contains Python source and an application icon. It ships without FFmpeg binaries.

For a private offline setup, use FFmpeg and FFprobe from the same Windows build. For redistribution, review the exact build configuration from `ffmpeg -version` and review the applicable notices, corresponding source obligations, and licenses before bundling. GPL-enabled builds can carry different obligations from LGPL builds. FFmpeg's own guidance is at [FFmpeg legal information](https://ffmpeg.org/legal.html).
