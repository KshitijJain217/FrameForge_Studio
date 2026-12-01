# Architecture

The Tk main thread owns widgets. One import worker scans each selection and one export worker runs queued jobs sequentially. The GUI polls bounded status snapshots and requests cancellation through a thread-safe process handle. Pillow decodes one source at a time. Adjacent-frame effects keep only neighboring output canvases. Raw RGB/RGBA frames stream directly to FFmpeg, with synchronous pipe backpressure. GIF uses two streaming passes and stores one temporary palette. FFprobe checks staged outputs before publication.

Use cumulative rational frame boundaries to preserve overall duration without accumulating per-image rounding error. A duration that yields zero encoded frames requires explicit frame-drop permission. Video dimensions are aligned for common chroma-subsampled codecs. Mixed-size sequences use the first readable image as the original-size canvas unless an explicit resolution is chosen.

Outputs are staged in their destination directory. A no-overwrite export uses an exclusive rename on Windows. Explicit overwrite uses atomic replacement after verification. Capability detection uses the installed binaries. AMD encoding can retry once in software. Settings live in a per-user application data folder during normal use.

The desktop UI groups related controls into tabs and uses a native listbox for thousands of image rows. A bounded thumbnail cache is used for navigation. OpenCV is unnecessary for the selected conversion and preview pipelines.
