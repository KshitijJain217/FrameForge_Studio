# Development checkpoint

## Current README and archive

- Archived the previous guide as `README_1.0.md` and published a current guide for launching, exporting, building and verifying FrameForge Studio. The archive filename does not change the application version.

## Recursive ordering and Windows packaging

- Recursive discovery now preserves the folder tree and has background progress and cancellation. The Folders tab operates on existing queue and timeline references.
- PyInstaller 6.22.3 is available in the project virtual environment. The standalone Windows distribution is built under `dist\FrameForge Studio`. See TEST_REPORT.md for the validation scope and benchmark results.

## Folder import groups

- Studio imports and recursive batch exports group images by source folder. Queue sorting stays within groups, and new imports append without reordering earlier groups.
- Verified matching WebP filenames and group reordering through a Windows desktop export. See TEST_REPORT.md for coverage.

## Settings responsiveness and export recovery

- Traced the failed 750-image export to a JPEG with a broken data stream in the application log.
- Reduced settings redraws, reused an unchanged timing plan and preview, and preserved the current frame while editing encoder settings.
- Added an explicit retry for unreadable images and verified the clean and damaged 750-image cases using generated media. See TEST_REPORT.md for results.

## December 2026 upgrade

- Baseline on this Windows workspace was 54 passing tests with the project Tk dependencies and full FFmpeg/FFprobe available.
- Implemented stable timeline segments, compact repeats, bounded undo and redo, non-destructive range edits and frame/time navigation. Reused the timing plan for preview, preflight and streaming export.
- Added per-track music and narration, offset-aware mixing, audition rendering, beat suggestions, automatic resource selection and ownership-checked staging cleanup.
- Added live timing, GIF and preset guidance. See the current results and outstanding acceptance checks in TEST_REPORT.md. The initial development notes below describe the earlier environment.
- The final source suite passed all 70 tests. The 3,000- and 5,000-image Full HD exports and the 10,000-entry editor benchmark completed. Packaged executable verification remains open because PyInstaller could not be installed.
- Git checkpoint creation is blocked in this workspace. Git could read the repository, but creating `.git/index.lock` for the upgrade returned `Permission denied`.

## Specification and project layout

The complete 847-line brief is preserved in REQUIREMENTS.md. Feature and acceptance IDs are indexed in FEATURE_CHECKLIST.md. The local source directory was confirmed writable. Git is installed, but the source directory is outside a Git repository, so Git checkpoints were unavailable.

## Pipeline

Built source discovery, natural sorting, byte-level duplicate detection, rational timing, Pillow rendering, resource monitoring, streaming FFmpeg commands, GIF palette passes, staged publication, and the sequential job worker. Verified timing, mixed image decoding, rendering, original-file preservation, no-overwrite semantics, cancellation of a blocked child process, and sequential job retry. Benchmarked the Full HD producer and pipe separately from media encoding.

## Desktop and packaging

Connected the CustomTkinter editor, preview and thumbnail worker, drag-and-drop setup, presets, and batch controls. Added the icon, PyInstaller configuration, Windows build command, installation and PyCharm guides, and an optional GUI smoke test. The current environment has Tk, Pillow, psutil and pytest. CustomTkinter, TkinterDnD2, PyInstaller, full FFmpeg and FFprobe are unavailable. Package installation was blocked by DNS resolution. The restricted recording executable shipped with Playwright lacks the required export features.

## Next verification checkpoint

Install the runtime/testing requirements and a full FFmpeg/FFprobe pair. Run the skipped integration tests, the GUI walkthrough, a 3,000-image MP4 with decoding verification, and the Windows standalone build. Measure combined encoder and GUI memory on the target 8 GB laptop and check AMF failure/fallback using its driver. See TEST_REPORT.md and FEATURE_CHECKLIST.md for observed results and remaining gaps.
