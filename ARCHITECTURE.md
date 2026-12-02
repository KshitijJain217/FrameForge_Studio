# Architecture

The Tk main thread owns widgets. One import worker scans each selection and one export worker runs queued jobs sequentially. The GUI polls bounded status snapshots and requests cancellation through a thread-safe process handle. Pillow decodes one source at a time. Adjacent-frame effects keep only neighboring output canvases. Raw RGB/RGBA frames stream directly to FFmpeg, with synchronous pipe backpressure. GIF uses two streaming passes and stores one temporary palette. FFprobe checks staged outputs before publication.

Use cumulative rational frame boundaries to preserve overall duration without accumulating per-image rounding error. A duration that yields zero encoded frames requires explicit frame-drop permission. Video dimensions are aligned for common chroma-subsampled codecs. Mixed-size sequences use the first readable image as the original-size canvas unless an explicit resolution is chosen.

Outputs are staged in their destination directory. A no-overwrite export uses an exclusive rename on Windows. Explicit overwrite uses atomic replacement after verification. Capability detection uses the installed binaries. AMD encoding can retry once in software. Settings live in a per-user application data folder during normal use.

The desktop UI groups related controls into tabs and uses a native listbox for thousands of image rows. A bounded thumbnail cache is used for navigation. OpenCV is unnecessary for the selected conversion and preview pipelines.

## Sequence and audio upgrade

Sequence entries have stable identities independent of their paths. Contiguous segment ranges carry immutable labels, duration overrides and repetition counts. Edits replace immutable entries, and undo stores at most 20 sequence snapshots. Jobs capture their own tuple and frozen settings. A deliberate duplicate creates an entry identity and references the original file. Grouped imports create a default segment for each source folder represented in the import. Discovery checks repeated paths across the queue and compares image content within each source folder.

The timing plan represents repeated segment runs as sampled cycles and rational prefix sums. Segment repeats come first, then global sampling, reversal, ping-pong and global repetition. Frame boundaries use cumulative rounding after applying export speed. The delay precedence is image override, segment override, then base timing. Target-duration allocation still divides by the full occurrence count before substituting overrides. Crossfades and slides can span segment and repetition boundaries, using the next encoded occurrence. Previews seek by encoded frame on the same plan and use the same effects renderer on smaller canvases. A cancellable worker computes timing warnings, and only the latest preview request updates the GUI.

Music and narration are probed independently. The bounded FFmpeg graph trims, loops, fades, delays and pads tracks before a fixed-weight stereo mix and limiter. Video frames determine audio duration. Trimmed loop material uses at most one staged FLAC clip per enabled track. Windows audition uses the same graph and a temporary WAV. Beat analysis streams a trimmed region of up to three minutes to a small energy envelope on the audio worker.

Auto selects Eco or Balanced once per export attempt from RAM, CPU and destination space. Explicit thread and priority settings still apply. Folder imports reuse directory-entry metadata, and the editor replaces list rows in a single native operation and restores selection by entry identity. Staging records its owner and encoder process identity. Cleanup considers only recognized, aged, app-owned staging beneath the selected output directory and leaves folders with active or unknown ownership alone.

## Nested folder imports

The scanner walks directory entries depth-first with an explicit stack. It publishes a complete discovery result through the import worker and checks a cancellation event during enumeration and duplicate checks. The main thread applies the result as one Undo step. A duplicate candidate must match the source folder and size. For larger same-sized files, the scanner compares small samples before calculating a full digest.

Each image keeps its original path, existing segment and stable identity. An optional folder reference carries the display settings, original directory and parent. `FolderIndex` derives branch membership, counts and the active source indices from the live queue. Folder operations edit the same queue snapshots as Timeline operations. Preview, estimates and newly queued exports use the same active image tuple. Folder expansion updates only native tree rows.

The one-directory Windows build includes Tcl/Tk, CustomTkinter, TkDND and the application icon. A private offline build places the matching multimedia executables under the PyInstaller runtime directory. The embedded search path is absolute at runtime and independent from the process working directory.
