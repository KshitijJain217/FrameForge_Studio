# Changelog

## Unreleased

- Published a current Windows quick start, feature summary, build guide and verification overview. Archived the previous guide as `README_1.0.md`.
- Import nested folders in natural depth-first order, keep identical filenames in their own branches and cancel a scan without changing the queue.
- Added the Folders tab for branch selection, scoped sorting, reordering, renaming, enabling, disabling and removal.
- Built a standalone Windows package with optional local FFmpeg and FFprobe bundling for offline use.
- Kept the preview and playback active while editing encoder settings. Timing edits now preserve the current point in the video, and estimate text has a fixed space below the preview.
- Reduced redraws while changing settings, retained the current preview frame, and reused previews when only encoder settings change.
- Show the unreadable filename when an export fails and allow an explicit retry that skips unreadable images.
- Added timeline segments, finite repetition, range edits, undo and redo, and frame-accurate seeking.
- Added bulk image duration overrides, timing mode guidance, live duration and GIF warnings, preset descriptions and encoding help.
- Added music and narration tracks, synchronized mix audition on Windows, and offline beat timing suggestions.
- Added automatic resource selection, background timing estimates, atomic list refresh, and guarded cleanup of abandoned export staging.

## 0.1.0

- Preserved the full project specification and documented the streaming architecture.
- Added image discovery, deduplication, rational frame timing, bounded processing and source-safe staging.
- Implemented FFmpeg command builders, encoder fallback, palette-based GIF export, audio, overlays and resource modes.
- Added the desktop editor, previews, preset storage, batch jobs and progress reporting.
- Added regression tests, opt-in media and desktop tests, Full HD streaming benchmarks, packaging files and user documentation.
