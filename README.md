# FrameForge Studio

FrameForge Studio is a Windows desktop application for converting image sequences into video and animated images. It reads local files, renders frames one at a time and streams them to FFmpeg. A sequential batch queue keeps only one encoder active by default.

## Set up on Windows

Install a supported 64-bit Python with Tcl/Tk. Open PowerShell in the project directory and run:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If you already have a working virtual environment, use its interpreter. Python 3.14 was used for the local core tests. If `py` cannot find your Python installation, run `python -m venv .venv` using the installed interpreter.

Download a full matching Windows build of FFmpeg and FFprobe through the [FFmpeg download page](https://ffmpeg.org/download.html). Place both executables in this project's `bin` folder, add their directory to PATH, or select `ffmpeg.exe` under **Resources** after launch. Use a full build with rawvideo, the desired video encoders and GIF palette filters.

Launch the desktop application:

```powershell
.\.venv\Scripts\python.exe main.py
```

For an offline installation, download the Python wheels for the target Python and Windows architecture on a connected machine with `python -m pip download -r requirements.txt -d wheels`. Transfer the wheels and both FFmpeg binaries with the source folder. Install with `python -m pip install --no-index --find-links wheels -r requirements.txt`. Conversion runs locally after installation.

### PyCharm

1. Extract the source archive and open the extracted `FrameForge_Studio` folder via **File → Open**.
2. Set the project interpreter to `.venv\Scripts\python.exe`.
3. Run `main.py` with the project folder as the working directory.
4. Put FFmpeg and FFprobe in `bin`, or point **Resources → Browse** at the matching full build.

## User guide

### Assemble a sequence

- Add images, import a folder, or drop paths onto the queue. Toggle **Include subfolders** for a recursive scan.
- Imports skip repeated paths and byte-identical files. The status bar shows how many duplicates were skipped.
- Choose natural filename order, alphabetical order, creation time, modification time or file size. Use **↑** and **↓** to reorder selected entries manually.
- Select a row to inspect it. Use the position slider or previous and next buttons to navigate. **Play** follows the selected export timing while adapting preview updates to the interface's display rate.
- Use **Duration** with selected rows to override the timing of individual images. Leave the field empty to restore the common timing.

### Choose timing and output

- **Image rate** controls how fast the source sequence advances. **Encoded frames per second** determines the sampling rate of the output. At 30 images per second and 30 FPS, 3,000 images produce 100 seconds.
- Enter fractional values such as `23.976` or ratios such as `24000/1001`. Use **Frame delay** for slideshows or **Target duration** to divide a duration across the sequence. Individual image overrides and the playback multiplier can change the result.
- If a selected rate leaves some images with no encoded frame, raise output FPS, slow down the source sequence, or explicitly allow dropped frames. **Keep every Nth image** is a separate source-sampling option.
- Choose the output container, codec, canvas and destination. **Original** uses the first displayed readable frame's dimensions as the common canvas. A selected aspect ratio keeps the canvas height and sets its width. Common video codecs use aligned dimensions.
- **Fit** and **Letterbox** keep the entire source with padding. **Fill** scales and center-crops to fill the canvas, **Crop** center-crops at the original scale with padding as needed, and **Stretch** independently scales both axes.
- GIF stores delays in centiseconds, and some viewers slow down very short delays. Use MP4 or animated WebP for long or high-frame-rate sequences. GIF loop counts represent extra repetitions and APNG/WebP loop counts represent total plays. GIF palette generation samples a downscaled, quantized copy of the sequence before the final encoding pass.
- Set transitions, image adjustments, text and fades in **Effects**. Crossfades and slides fit within the current image's duration. Use longer display durations to make these effects visible. The watermark field adds rendered text only when filled in.
- Add background audio in **Audio**. Trim values are in seconds. Looping a trimmed clip may create one compressed temporary audio file. The exported sound is padded or trimmed to the video duration.
- Select **Eco** to limit encoding resources, **Balanced** for the default settings or **Performance** for more worker threads. Thread fields and process priority provide explicit overrides. AMD acceleration applies to H.264 or H.265 with a compatible build and driver.

### Export, batch and presets

- **Queue export** snapshots the active images and settings. Open **Batch Export** to view progress, cancel an export, cancel all jobs or retry a failed job.
- Add individual folders or a parent folder's immediate subfolders under **Batch Export**. Each folder yields one output. Include `{folder}` or `{index}` in the name pattern. Batch jobs use the current Studio settings, including the selected export preset.
- **Manage** saves or renames custom presets, deletes a preset, imports or exports a JSON preset, or restores export defaults.
- **Diagnostics** opens the rotating log. App settings and logs are kept under `%LOCALAPPDATA%\FrameForge Studio` during normal use. For a portable configuration, point `FRAMEFORGE_DATA_DIR` at a writable folder.
- **Ctrl+O** opens files, **Ctrl+Shift+O** opens a folder and **Ctrl+Enter** queues the active sequence. In the image list, use **Ctrl+A**, **Delete**, and **Alt+Up/Down** to manage the selection. **Esc** pauses preview playback.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Startup reports a missing module | Install the requirements in the same interpreter used to launch the app. |
| FFmpeg and FFprobe missing | Check `ffmpeg -version` and `ffprobe -version`, or put both files from one build in `bin`. A browser-bundled FFmpeg may have only recording codecs. |
| Failed encoding or unsupported codec | Inspect the job details and diagnostic log. Try the software H.264 preset or a build with the requested encoder. |
| Corrupt image | Remove it from the queue or enable **Skip unreadable images** before exporting. |
| Memory or storage warning | Close memory-heavy applications, switch to Eco, use a smaller canvas, or select a destination with more free space. |
| Export is slower than expected | Disable motion and transitions, reduce resolution, or choose a faster preset. GIF reprocesses frames for its palette and final encode. |
| Existing file prompt | Pick a different name or explicitly confirm replacement. Outputs are verified while staged. |
| Leftover staging after a power loss | Close the application and inspect the destination for `.frameforge-*` folders from the interrupted job. Remove a folder only after identifying it as that job's staging folder. |

## Verification and benchmarking

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q -rs
.\.venv\Scripts\python.exe -m benchmarks.run --counts 100 300 1000 2000 3000 5000 --decode
```

The benchmark generates JPEG fixtures and removes them with the working directory when it exits normally. Add `--ffmpeg "C:\path\to\ffmpeg.exe"` for a non-PATH installation. Add `--stream-only` to measure Pillow and the real subprocess pipe without an encoder. The local results and system constraints are in [TEST_REPORT.md](TEST_REPORT.md).

## Build a portable Windows distribution

Install development dependencies, then run `build.bat`. The expected folder is `dist\FrameForge Studio`; distribute its complete contents. FFmpeg is an external dependency. Place a compatible binary pair in the distribution's `bin` directory for private offline use, or document how to install it separately. Review [THIRD_PARTY.md](THIRD_PARTY.md) if redistributing binaries.

## Known limitations

- A single source image is limited to 48 million pixels to avoid large decode spikes. The queue has no fixed image-count limit. Animated input images supply their first frame.
- Preview is a visual sequence and composition check. Audio, fades, motion and transitions are evaluated during rendering. Preview timing can skip display updates on slow hardware.
- Metadata preservation covers recognized descriptive tags from the first source when the output container supports them. Per-image EXIF profiles, profiles for mixed-color spaces and arbitrary animation metadata are outside the current implementation.
- For audio formats that omit duration metadata, the fade-out is scheduled against the configured export window. GIF file size depends on image content and is difficult to predict before encoding.
- Forced termination can leave incomplete staging data. Recovery across hard crashes, richer media previews, and encoder-specific presets are possible future additions.
- Full format exports, drag and drop, hardware encoding, measured encoder RAM, responsiveness with other applications open, and the packaged executable require a local verification pass with the missing dependencies.

[Architecture](ARCHITECTURE.md) · [Requirements](REQUIREMENTS.md) · [Feature checklist](FEATURE_CHECKLIST.md)
