# Test and benchmark report

## README update verification

The archived README matched the original SHA-256 hash. Local links in both guides resolved and `git diff --check` passed. The system Python regression run on December 2, 2026 reported **83 passed, 1 skipped** in 26.01 seconds. The desktop test was skipped because CustomTkinter was unavailable in that interpreter. The project virtual environment did not have pytest. The earlier packaged release results remain below.

## Recursive hierarchy and standalone Windows verification

The pre-change workspace passed 71 tests. The completed workspace passed **84 tests with zero skips** in 35.14 seconds. Before the update, the scanner could reach deep directories when **Include subfolders** was enabled and imported each populated directory as a separate flat segment. This update preserves the ancestors, defaults recursive scanning on, and adds cancellable background progress.

The hierarchy checks cover recursion disabled with 100 direct images, nesting at depths 1, 3, 5 and 10, the 500-image mixed tree, numeric ordering and filename ties, duplicate paths and same-size content, inaccessible and missing paths, Unicode and spaces, cancellation, and shutdown during a scan. Junction creation is denied in the sandbox. The Windows junction regression feeds the real system compatibility junction's directory entry into an isolated fixture and verifies that the scanner skips it without traversing its target. A circular junction created by the test is used when the filesystem permits it.

The Tk integration checks disclosure without a timing change, branch selection, rename, moves, enable/disable, Undo/Redo, non-destructive removal and an export snapshot excluding a disabled branch. Media tests decode the six-frame repeated hierarchy in MP4, GIF and animated WebP. They check the frame markers across group boundaries and a 1.2-second runtime within 40 ms.

### Windows package

The actual release executable opened a responsive window and closed with exit code 0 from a separate working directory. The test used Windows 11, PyInstaller 6.22.3, Python 3.14.3 at build time, and only the Windows system directory on PATH at launch. The initial windowed build exposed a CustomTkinter font-fallback warning that assumes a standard error stream. The entry point now provides a stream for windowed startup, while exceptions go to the rotating log.

The separate frozen test executable uses the same spec and dependencies with a test entry point and console output. It loads the dark theme, icon and Windows TkDND support, traverses a nested drag-and-drop fixture, shows the hierarchy, plays the preview and exports through bundled FFmpeg and FFprobe 9.1. Its eight decoded MP4 frame markers were `31, 31, 80, 80, 160, 160, 224, 224`. It cancels a second encode after FFmpeg starts and then exits cleanly with no published partial output, remaining staging directory or orphaned encoder.

The private offline distribution is at `dist\FrameForge Studio\FrameForge Studio.exe`. Keep its sibling `_internal` directory. The runtime was tested with Python absent from PATH on this Windows machine. A separate Windows installation without Python was unavailable.

### Large-sequence benchmark

`python -m benchmarks.hierarchy --baseline-media <path-to-earlier-media.py>` creates distinct 24×24 PNGs in repeated chapter and scene layouts. Both scanners use the same warmed input files. The comparison uses the committed discovery module at the start of the task. The baseline scan and current scan both include reference creation. The folder index and grouped file sort are separate measurements.

| Images | Committed scanner | Updated scanner | Folder index | Grouped filename sort |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 1.080 s | 0.417 s | 1.2 ms | 2.6 ms |
| 5,000 | 5.438 s | 1.818 s | 4.9 ms | 11.2 ms |
| 9,000 | 10.373 s | 2.893 s | 8.1 ms | 20.7 ms |
| 10,000 | 12.184 s | 2.641 s | 9.4 ms | 23.7 ms |
| 25,000 | 29.159 s | 8.717 s | 27.3 ms | 69.3 ms |

At 9,000 images, the Tk event loop reached the first preview in 3.203 s. The import callback took 0.76 ms. The median callback interval during import was 16.78 ms and the longest was 182.28 ms, including queue publication. Opening and closing the measured branch took 11.1 ms and 5.1 ms. Previewing the last image took 193 ms. The benchmark process peaked at 165.1 MiB across the scan comparisons, desktop and small-frame export.

An actual MP4 export of the 9,000 images took 9.058 s at 24×24 pixels and 5 FPS. Independent decoding counted 10,000 frames over 2,000.000 seconds. This run exercises import scale, image decoding, timing and encoding at fixture resolution. Earlier Full HD runs are reported separately below.

### Files in this update

| Area | Files |
| --- | --- |
| Scan, timing integration and UI | `frameforge/media.py`, `frameforge/hierarchy.py`, `frameforge/sequence.py`, `frameforge/config.py`, `frameforge/ui.py`, `frameforge/ui_folders.py`, `frameforge/ui_audio.py` |
| Build and startup | `main.py`, `frameforge/ffmpeg.py`, `FrameForge.spec`, `build.bat` |
| Tests and benchmark | `tests/test_hierarchy.py`, `tests/test_gui.py`, `tests/packaged_smoke.py`, `benchmarks/hierarchy.py` |
| Documentation | `README.md`, `ARCHITECTURE.md`, `PROGRESS.md`, `FEATURE_CHECKLIST.md`, `CHANGELOG.md`, `TEST_REPORT.md` |

## Folder import groups

Discovery tests cover matching filenames, identical content across directories, recursive subfolder groups, and sorting files selected from different folders in one import. The Windows desktop test imports two WebP folders separately, confirms that the second import preserves the first group's manual order, then moves and sorts the groups in the Timeline. FFmpeg decodes the four exported MP4 frames in the resulting folder order. The full suite passed all 71 tests.

## Playhead stability during settings edits

On the default Windows desktop layout, adding a bitrate used to resize the preview and submit a new render. A partial bitrate removed the active timing plan. Changing from 30 to 60 FPS moved the playhead from frame index 85 to 120, the start of the selected image. After the fix, bitrate, CRF, resource mode and MP4-to-MKV edits preserved the same preview request, viewport dimensions and frame index. The same FPS change moved to frame index 170 and kept the same time and image.

The desktop regression covers incomplete entries, encoder and resource controls, a visual setting that needs one redraw, continued preview playback and repeated FPS changes. The full suite passed all 70 tests.

## Settings responsiveness and failed export recovery

The reported Balanced 1080p MP4 export stopped when Pillow encountered a JPEG with a broken data stream. The saved settings had unreadable-image skipping off. A separate earlier log entry showed an export rejected because the requested timing would drop images. Studio now reports blocked timing before queueing the export and displays the image error in the status bar and Batch Export.

Two exports used the Balanced 1080p MP4 preset at 30 FPS with generated Full HD JPEGs. The clean batch decoded to 750 frames and 25.000 seconds in 29.3 seconds including verification. The second batch failed on a deliberately truncated JPEG. Retrying with unreadable-image skipping decoded to 749 frames and 24.967 seconds in 51.6 seconds including verification. The damaged source remained byte identical and the job staging directories were cleaned.

The desktop regression exercises repeated encoder setting changes at a frame inside a repeated segment, format and codec synchronization, and queueing an export while its timing estimate is still updating. It also invokes the retry button after an unreadable image failure and verifies that the existing preset retains its original skip setting.

All **70 tests passed with zero skips**. The eight EXIF orientation cases also matched the previous decoder pixel for pixel.

The same 10,000-image editor benchmark recorded the following before and after this fix. Each column is a single run on the shared desktop. The desktop export completed and cleaned its staging directory in both runs.

| Measurement | Before this fix | After this fix |
| --- | ---: | ---: |
| Scrub 80 positions | 1,046.51 ms | 284.23 ms |
| Refresh through timing and preview update | 0.774 s | 0.224 s |
| Longest heartbeat interval during refresh | 317.38 ms | 47.62 ms |
| Import through first preview | 102.81 s | 120.58 s |
| 300-frame export time from the desktop | 18.71 s | 25.98 s |

## December 2026 upgrade verification

The unchanged baseline passed **54 tests** on Windows 11 with Python 3.14, the installed Tk dependencies, and FFmpeg/FFprobe 9.1. The baseline includes all eight video and animation containers. The targeted upgrade tests decode frame numbers across the segment boundaries in the 300-image example. At 30 FPS, the two configurations produced 13,500 frames in 450 seconds and 18,000 frames in 600 seconds. The MP4, AVI and WebM audio checks decoded both tones and tested offsets, fades, loops, silence and peak levels. They allow up to 80 ms for aggregate decoder and container padding and use 50 ms tone measurement windows. The audition WAV duration check allows 5 ms.

The source-run regression finished with **70 passed and zero skips**. The Windows desktop test exercised the TkDND drop callback, both duration override buttons, timeline and preset controls, light and dark modes, cancellation of an active export, and the Windows audio playback API using a silent audition fixture. The source entry point `main.py` also opened and closed cleanly using the project interpreter outside PyCharm. This verifies playback API behavior without requiring audible sound from the machine's speakers. The Ryzen's `h264_amf` encoder initialized and exported successfully. A separate test injected a real FFmpeg startup error on the AMF attempt and verified one software retry with the same duration and frame count.

The source-run benchmarks below used the AMD Ryzen 5 5625U, 12 logical CPUs, 7.35 GiB recognized RAM and FFmpeg 9.1. Each fixture sequence uses the same generated JPEGs at 1080p and 30 FPS. The reported time excludes fixture generation and post-export decoding. Staged disk includes the output in progress. All completed exports were decoded and counted separately.

| Build and mode | Images | Seconds to export | App peak MiB | FFmpeg peak MiB | Combined peak MiB | Mean system CPU | Staging peak MiB | Output duration | Output bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline Balanced | 100 | 6.580 | 68.3 | 234.5 | 295.5 | 43.19% | 0.15 | 3.333 s | 153,356 |
| Upgrade Balanced | 100 | 5.635 | 72.3 | 235.1 | 300.6 | 25.11% | 0.15 | 3.333 s | 153,356 |
| Baseline Balanced | 3,000 | 153.232 | 72.5 | 242.5 | 308.5 | 38.38% | 4.31 | 100.000 s | 4,518,754 |
| Upgrade Balanced | 3,000 | 146.465 | 72.1 | 245.4 | 311.6 | 30.37% | 4.31 | 100.000 s | 4,518,754 |
| Upgrade Balanced | 5,000 | 221.186 | 66.1 | 245.8 | 305.5 | 30.52% | 7.20 | 166.667 s | 7,550,964 |

The 3,000-image upgrade run was 6.8 seconds faster and used about 3.1 MiB more combined peak RAM than its baseline. These are individual measurements on a shared desktop. The 3,000- and 5,000-image results fall within the brief's 200–700 MB combined-memory target.

### Resource profiles on equivalent inputs

Each profile exported the same 100 Full HD images at 30 FPS and decoded all 100 frames. Each output measured 3.333 seconds. Auto responded like Balanced under the available resources during this run. The policy test separately verifies that memory pressure selects Eco and preserves manual thread limits.

| Mode | Export seconds | App peak MiB | FFmpeg peak MiB | Combined peak MiB | Mean system CPU | Output bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Eco | 11.170 | 62.5 | 219.4 | 273.3 | 32.14% | 153,461 |
| Balanced | 6.988 | 63.4 | 236.4 | 295.1 | 31.92% | 153,356 |
| Automatic Low Resource | 6.920 | 64.0 | 238.0 | 295.4 | 29.43% | 153,356 |

### 10,000-entry desktop workload

The editor benchmark imported 10,000 distinct PNGs, refreshed the list, scrubbed 80 positions and kept the same list open during a 300-frame 1080p export. The heartbeat measures the interval between Tk callbacks scheduled every 16 ms. Idle CPU is reported as a percentage of one logical CPU after startup. Each figure comes from one run on the shared desktop.

| Measurement | Baseline | Upgrade |
| --- | ---: | ---: |
| Warm idle application memory | 54.2 MiB | 59.1 MiB |
| Warm idle application CPU | 0.5% | 2.6% |
| Import through first preview | 75.96 s | 102.81 s |
| Longest heartbeat interval during import | 149.6 ms | 493.6 ms |
| Synchronous queue refresh | 154.36 ms | 15.12 ms |
| Refresh through timing and preview update | 0.419 s | 0.774 s |
| Scrub 80 positions | 399.56 ms | 1,046.51 ms |
| Longest heartbeat interval during export | 30.93 ms | 40.06 ms |
| 300-frame export time from the desktop | 14.55 s | 18.71 s |

The list refresh callback took about one-tenth as long. End-to-end import, refresh and scrubbing were slower in these runs. Both editor exports completed and cleaned their staging folders. An intermediate upgrade run cataloged 10,000 images in 115.66 seconds. The final run with directory-entry metadata reuse took 102.81 seconds, so large import latency remains an optimization target. CustomTkinter used its circle renderer during the benchmarks after its preferred drawing font could not load.

### Earlier packaging blocker

That executable build command stopped with `No module named PyInstaller`. The development dependency installation and the separate PyInstaller installation found no available distribution in that environment, and a direct check of PyPI failed with `No such host is known`. The recursive hierarchy update above records the first successful packaged launch and export. Git checkpoint creation remains unavailable in the managed workspace.

## Initial development measurements

### Automated verification

Final local run returned **43 passed, 11 skipped**. The 10 media tests require full FFmpeg and FFprobe. The desktop smoke test requires CustomTkinter. The Python files compiled successfully, and the application icon contains sizes from 16 through 256 pixels.

Verified behaviors include recursive and explicit imports, natural numeric sorting, byte-identical duplicate detection, mixed image decoding, fractional timing, the frame-drop policy, transform and overlay rendering, JSON preset round trips, subprocess cancellation while the pipe is blocked, serialized jobs and retry, progress parsing, resource sampling, source-byte preservation, and staged output cleanup after verification failure.

A separate diagnostic used the restricted FFmpeg recording binary included with Playwright. It encoded four mixed-format source images into a 934-byte VP8 WebM at 96×80, using a 10 FPS JPEG pipe. The binary decoded all four frames at the expected dimensions. This diagnostic exercised the Pillow renderer and the FFmpeg process controller with an alternate input transport. Production WebM export and FFprobe verification remain unverified.

### Full HD streaming benchmark

Measured on Windows-11-10.0.26300-SP0, Python 3.14.3, with 12 logical CPUs and 7.35 GiB recognized RAM. The benchmark ran the production Pillow frame generator and synchronous pipe against a child Python process that drained the bytes. The timer excludes JPEG fixture generation and cleanup. CPU is average system-wide utilization during the timed run. Memory is sampled resident set size, and combined peak comes from coincident samples. JPEG fixtures occupied 204.0 MB for the 5,000-image run and were cleaned up on exit.

| 1920×1080 images streamed | Seconds | Producer peak (MiB) | Sink peak (MiB) | Combined peak (MiB) | System CPU average | Peak staged disk (MiB) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 5.065 | 67.6 | 12.1 | 79.7 | 36.30% | 0.0 |
| 300 | 11.800 | 70.1 | 12.0 | 82.1 | 23.95% | 0.0 |
| 1,000 | 34.952 | 73.8 | 12.1 | 85.8 | 16.83% | 0.0 |
| 2,000 | 72.305 | 75.3 | 12.0 | 87.2 | 21.87% | 0.0 |
| 3,000 | 108.310 | 63.7 | 12.1 | 75.6 | 25.38% | 0.0 |
| 5,000 | 149.931 | 63.2 | 12.0 | 75.1 | 14.72% | 0.0 |

All six streaming runs completed. The 3,000-image run transferred 18.66 GB of raw RGB through the pipe. Its nominal timeline at 30 FPS is 100 seconds. The 5,000-image run transferred 31.10 GB. The sink produced no media, so these runs cannot establish encoded frame rate, output duration or size, FFmpeg memory, or encoder throughput. Raw observations are in [benchmarks/measured-streaming.json](benchmarks/measured-streaming.json).

### Blocked checks

- The project virtual environment could not install packages because the package index did not resolve. The available system Python supplied Pillow, psutil and pytest.
- A full FFmpeg/FFprobe installation is required for MP4, GIF and other production-format checks. The available Playwright binary lacks the rawvideo demuxer and does not ship with FFprobe.
- The desktop launch and drag-and-drop workflows require CustomTkinter and TkinterDnD2. Idle GUI RAM, responsiveness under encoding load and AMD AMF fallback could not be measured.
- The Windows build command ran and stopped because PyInstaller is unavailable in the available virtual environment. No executable was produced.

Use the complete-binary media suite and benchmark command in [README.md](README.md) on the installed Windows application.
