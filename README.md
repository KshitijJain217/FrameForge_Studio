# FrameForge Studio

FrameForge Studio is an offline Windows desktop application for turning image sequences into videos and animated images. Arrange folders and timeline segments, set timing, add music or narration, then preview and export the result. The app streams frames to FFmpeg and processes batch jobs sequentially to keep memory use manageable.

## Run on Windows

1. Open `dist\FrameForge Studio\FrameForge Studio.exe`. From the project root, you can also double-click `Start_FrameForge_Studio.cmd`, which checks for the packaged runtime and launches the same executable.
2. Keep the entire `dist\FrameForge Studio` folder together, including `_internal`. To launch from your desktop, create a shortcut to the executable.
3. The private offline build includes FFmpeg and FFprobe. With a build that omits them, install a matching Windows pair and select `ffmpeg.exe` under **Resources**, put both binaries on `PATH`, or place them in a `bin` folder next to the executable.

The packaged app runs without PyCharm or a Python installation on `PATH`. If the `dist` folder is missing, build it using the steps below.

## What’s new

| Area | Improvement |
| --- | --- |
| Standalone Windows app | A packaged executable with a bundled Python runtime, a double-click launcher, and an offline build option that bundles FFmpeg and FFprobe. |
| Nested folders | Cancellable recursive scans, natural ordering within folder branches, and a **Folders** tab for moving, sorting, renaming, enabling, disabling, or removing branches. Disabling a branch excludes it from preview and export. |
| Timeline editing | Split and merge ranges, move or reverse segments, repeat part of a sequence, and duplicate images by reference. Undo and redo cover sequence edits. Seek by time or encoded frame. |
| Timing and export guidance | Apply image duration overrides to selected images or the whole queue. Live estimates show duration, image occurrences, and frame drops. Preset descriptions and GIF warnings explain common trade-offs. |
| Preview | The playhead stays in place while encoder settings change. Preview updates reuse existing renders when possible, and **Preview Speed** controls playback in the editor. |
| Audio and music | Music and narration have separate trim, start offset, volume, fade, loop, and mute controls. Audition the mix on Windows or preview an undoable timing suggestion based on music beats. |
| Resource management | **Automatic Low Resource** chooses Eco or Balanced for each export attempt using available RAM, CPU, and destination space. Manual thread and priority settings remain available. |
| Export recovery | Failed exports identify unreadable images. You can explicitly retry while skipping them. The app validates staged output before publishing it. |

## First export

1. Add images or drag a folder onto the queue. **Include subfolders** starts enabled. Use **Folders** to check branch order and **Image queue** to inspect individual images.
2. Choose **Image rate**, **Frame delay**, or **Target duration**. Set **Encoded frames per second** separately. For example, 3,000 images at 30 images per second and 30 encoded FPS produce 100 seconds. Image overrides take precedence over segment timing, which takes precedence over base timing. Overrides can change the final duration in **Target duration** mode.
3. To repeat a section, select it in **Timeline** and set **Total plays**, including the first play. With 300 images, playing images 151–300 three times gives 600 image occurrences. The animation loop setting controls replay of the finished animation.
4. Choose a preset, format, canvas size, and destination. **Balanced 1080p MP4** is a starting preset for H.264 video. Use **Audio** to add music or narration to video. GIF, animated WebP, and APNG export silently.
5. Click **Queue export**. Use **Batch Export** to monitor, cancel, or retry jobs. Each job captures its sequence and settings when queued. For an unreadable image, repair the named file and retry, or use **Retry skipping unreadable images** if omitting it is acceptable.

### Output formats

| Container | Video or animation codecs |
| --- | --- |
| MP4, MOV | H.264, H.265, MPEG-4 |
| MKV | H.264, H.265, MPEG-4, VP9 |
| AVI | MPEG-4, Motion JPEG |
| WebM | VP8, VP9 |
| GIF, animated WebP, APNG | Native animation encoding |

Codec availability depends on the FFmpeg build. Compatible AMD systems can use AMF for H.264 or H.265 with a software fallback. GIF timing is stored in centiseconds, and viewers may slow down short delays. For long or high-frame-rate sequences, consider MP4 or animated WebP.

## Run from source or build the app

The current Windows build was tested with 64-bit Python 3.14.3, PyInstaller 6.22.3, and FFmpeg and FFprobe 9.1. Use Python with Tcl/Tk and a full FFmpeg build that supports the desired encoders and filters. From the project root in PowerShell, set up the environment and launch:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

For source runs, place the matching multimedia tools in the project’s `bin` folder, add them to `PATH`, or select the pair through **Resources**. In PyCharm, select `.venv\Scripts\python.exe` as the interpreter and run `main.py` with the project folder as the working directory.

To build the portable Windows folder, install the development dependencies and run the build script:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\build.bat
```

For a private offline build, put a matching `ffmpeg.exe` and `ffprobe.exe` in the project’s `bin` folder and run `.\build.bat --with-local-ffmpeg`. The result is in `dist\FrameForge Studio`. Review the multimedia binaries’ licenses and distribution obligations before sharing a bundled build. [Third-party notices](THIRD_PARTY.md)

## Technical details

- **Desktop and processing** use Python, CustomTkinter, TkinterDnD2, Pillow, FFmpeg, FFprobe, and psutil. Background workers handle scanning, preview rendering, and sequential exports. Repeated sections use a compact timing plan shared by preview and export.
- **File safety** keeps original images and audio intact. Exports use temporary staging under the destination and publish after validation. Replacing an existing output requires explicit confirmation. Interrupted jobs restart from the beginning.
- **Settings and diagnostics** are stored under `%LOCALAPPDATA%\FrameForge Studio` by default. Set `FRAMEFORGE_DATA_DIR` to use another writable location. Open **Diagnostics** to view the rotating log. Use **Manage** to import or export JSON presets.
- **Limits** include 48 million pixels per source image, with no fixed queue count. Animated sources contribute their first frame. Preview is downscaled and may skip display updates under load. Skipping unreadable images can change final duration, and estimates for compressed file sizes vary with content.

## Verification

The standalone Windows release verification passed **84 tests with zero skips**. The packaged app launched on Windows 11 with Python absent from `PATH`. A separate frozen smoke test exercised nested imports, preview, MP4 export through the bundled tools, and cancellation. Launch on a separate Windows installation without Python remains unverified.

The Full HD source-run benchmark independently decoded a 3,000-image MP4 at 30 FPS and 100 seconds, with a combined app and encoder peak of 311.6 MiB. A separate 5,000-image Full HD export also completed. The hierarchy benchmark scanned up to 25,000 small synthetic images and verified a 9,000-image export at fixture resolution. These are measured workloads. [Test and benchmark report](TEST_REPORT.md)

Run the suite and benchmarks from the project root after installing the development dependencies:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
.\.venv\Scripts\python.exe -m benchmarks.run --counts 100 300 1000 2000 3000 5000 --decode
.\.venv\Scripts\python.exe -m benchmarks.editor --count 10000 --export 300
.\.venv\Scripts\python.exe -m benchmarks.hierarchy
```

## Project references

[Previous README](README_1.0.md) · [Changelog](CHANGELOG.md) · [Architecture](ARCHITECTURE.md) · [Requirements](REQUIREMENTS.md) · [Feature checklist](FEATURE_CHECKLIST.md) · [MIT license](LICENSE)
