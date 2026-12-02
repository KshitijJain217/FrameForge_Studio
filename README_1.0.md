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

- Add images, import a folder, or drop paths onto the queue. **Include subfolders** scans every accessible level and starts enabled. Turn it off to import only the selected folder's direct images. FrameForge remembers the setting.
- New roots append in the order they were supplied. Within each root, FrameForge plays the folder's direct images in natural filename order, then finishes each naturally sorted child branch in turn. A parent can contain only subfolders. This order comes from the file and folder names.
- Imports skip repeated paths and byte-identical files within the same source folder. Identical frames in different folders stay in each group's sequence. The status bar shows how many duplicates were skipped.
- **Cancel scan** discards the current import. The status bar reports the number of folders, images and skipped entries during a scan.
- Open **Folders** to see the tree. A count like `3/20` means 3 direct images and 20 in the entire branch. Select a folder to show its original path and select the branch's images. Expanding or collapsing a branch only changes the display.
- In **Folders**, use **Up** or **Down** to move whole branches, or sort roots and the selected folder's children by import order, natural name or alphabetical name. Disabling a folder excludes its entire branch from playback and export while remembering each child's state. Rename changes the display label. Remove drops the queue references and leaves the source files on disk. Use **Undo** and **Redo** for these edits.
- In **Image queue**, sort within each group by natural filename, alphabetical filename, date or size. Use **↑** and **↓** for manual image order. Choose **Global filename** and click **Sort** to deliberately interleave filenames across folders. Switching between **Image queue** and **Folders** leaves playback order intact.
- Select a row to inspect it. Use the position slider or previous and next buttons to navigate. **Play** follows the selected export timing while adapting preview updates to the interface's display rate.
- Open **Selected Image Duration Override** to see the selected values and counts. Apply a value to the selected rows or the whole queue. Clear the value to use segment or base timing. Undo restores the previous values in one step.
- Use **Timeline** to select or edit contiguous ranges, move segments, split before an image, merge adjoining ranges, reverse a range, or duplicate images by reference. Set **Total plays** to include the first play. For 300 images, select 151–300 and set two plays for a 450-image sequence or three plays for 600 images.
- The timeline slider seeks through encoded frames. **Go to time/frame** accepts seconds or a frame such as `#151`. **Preview Speed** changes preview playback alone. Use **Undo** and **Redo** in Timeline or Ctrl+Z and Ctrl+Y while the list has focus.

### Choose timing and output

- **Image rate** controls how fast the source sequence advances. **Encoded frames per second** determines the sampling rate of the output. At 30 images per second and 30 FPS, 3,000 images produce 100 seconds.
- Enter fractional values such as `23.976` or ratios such as `24000/1001`. Use **Frame delay** for slideshows or **Target duration** to divide a duration across the sequence. Per-image overrides take priority over segment values, then the base timing. The live estimate includes encoded frames, image occurrences and any frame drops.
- Segment repeats expand before global sampling, reverse, ping-pong and global repeats. The export speed scales each delay before cumulative frame rounding. Target duration divides across the resulting image occurrences, and overrides replace their allocated delays. Animation loop settings control replays of the completed file.
- If a selected rate leaves some images with no encoded frame, raise output FPS, slow down the source sequence, or explicitly allow dropped frames. **Keep every Nth image** is a separate source-sampling option.
- Choose the output container, codec, canvas and destination. **Original** uses the first displayed readable frame's dimensions as the common canvas. A selected aspect ratio keeps the canvas height and sets its width. Common video codecs use aligned dimensions.
- **Fit** and **Letterbox** keep the entire source with padding. **Fill** scales and center-crops to fill the canvas, **Crop** center-crops at the original scale with padding as needed, and **Stretch** independently scales both axes.
- GIF stores delays in centiseconds, and some viewers slow down very short delays. Use MP4 or animated WebP for long or high-frame-rate sequences. GIF loop counts represent extra repetitions and APNG/WebP loop counts represent total plays. GIF palette generation samples a downscaled, quantized copy of the sequence before the final encoding pass.
- Set transitions, image adjustments, text and fades in **Effects**. Crossfades and slides fit within the current image's duration. Use longer display durations to make these effects visible. The watermark field adds rendered text only when filled in.
- Add background music and narration in **Audio**. Each track has its own trim, offset, volume, fades, loop and mute controls. Offsets start from the beginning of the video. Looping a trimmed track may create one temporary compressed clip. The stereo mix uses fixed track weights and a peak limiter, then matches the encoded video duration. GIF, WebP and APNG export silently.
- **Audition mix from playhead** plays up to 15 seconds of the mix at 1× on Windows. **Suggest timing from music beats** analyzes up to the first three minutes of the trimmed clip and shows a proposed image duration before applying it as one undoable edit. Beat suggestions work best with a steady, distinct rhythm.
- Select **Eco** to limit encoding resources, **Balanced** for the default settings or **Performance** for more worker threads. **Automatic Low Resource** chooses Eco or Balanced from available memory, CPU and destination space at the start of each attempt. Manual thread and priority settings still apply. AMD acceleration applies to H.264 or H.265 with a compatible build and driver.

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
| Corrupt image | Open **Batch Export** and choose **Retry skipping unreadable images** for the failed job. To keep every image, repair or replace the named file and retry. |
| Memory or storage warning | Close memory-heavy applications, switch to Eco, use a smaller canvas, or select a destination with more free space. |
| Export is slower than expected | Disable motion and transitions, reduce resolution, or choose a faster preset. GIF reprocesses frames for its palette and final encode. |
| Existing file prompt | Pick a different name or explicitly confirm replacement. Outputs are verified while staged. |
| Leftover staging after a power loss | Close the application and inspect the destination for `.frameforge-*` folders from the interrupted job. Remove a folder only after identifying it as that job's staging folder. |

## Verification and benchmarking

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q -rs
.\.venv\Scripts\python.exe -m benchmarks.run --counts 100 300 1000 2000 3000 5000 --decode
.\.venv\Scripts\python.exe -m benchmarks.editor --count 10000 --export 300
.\.venv\Scripts\python.exe -m benchmarks.hierarchy
```

The benchmark generates JPEG fixtures and removes them with the working directory when it exits normally. Add `--ffmpeg "C:\path\to\ffmpeg.exe"` for a non-PATH installation. Add `--stream-only` to measure Pillow and the real subprocess pipe without an encoder. The local results and system constraints are in [TEST_REPORT.md](TEST_REPORT.md).

The hierarchy benchmark measures recursive discovery, folder indexing, sorting and desktop responsiveness on up to 25,000 synthetic PNGs. It also encodes and decodes a 9,000-image target-duration MP4.

## Build a portable Windows distribution

Install the development requirements into the project virtual environment. Check that `.venv\Scripts\python.exe -m PyInstaller --version` works, then run `.\build.bat` from the project directory. The script uses that interpreter automatically when present.

Double-click `Start_FrameForge_Studio.cmd` in the project root, or open `dist\FrameForge Studio\FrameForge Studio.exe` directly. Keep the executable and its sibling `_internal` folder together so Windows can load the bundled Python DLL. With the default build, use **Resources** to select an installed FFmpeg pair, put the pair on PATH, or add a `bin` directory next to the executable.

For a private offline build, put a matching Windows pair of `ffmpeg.exe` and `ffprobe.exe` in the project's `bin` directory and run `.\build.bat --with-local-ffmpeg`. The executable finds the bundled tools regardless of its working directory. Review the exact build's notices and source obligations before distributing FFmpeg. [THIRD_PARTY.md](THIRD_PARTY.md)

## Known limitations

- A single source image is limited to 48 million pixels to avoid large decode spikes. The queue has no fixed image-count limit. Animated input images supply their first frame.
- Preview renders the effects on a smaller canvas and may skip display updates under load. Live timing assumes the queued images are readable. Skipping corrupt images during export can change the final duration.
- Metadata preservation covers recognized descriptive tags from the first source when the output container supports them. Per-image EXIF profiles, profiles for mixed-color spaces and arbitrary animation metadata are outside the current implementation.
- For audio formats that omit duration metadata, the fade-out is scheduled against the configured export window. GIF file size depends on image content and is difficult to predict before encoding.
- Interrupted encodes restart from the beginning. Startup can clear recognized, app-owned staging that has aged for at least one day and has no live owner. See TEST_REPORT.md for current verification and remaining acceptance checks.

[Architecture](ARCHITECTURE.md) · [Requirements](REQUIREMENTS.md) · [Feature checklist](FEATURE_CHECKLIST.md)
