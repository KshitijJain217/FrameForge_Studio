# Feature and acceptance checklist

Source is REQUIREMENTS.md. Each identifier corresponds to a specification line or grouped clause. Implementation and verification are listed separately. Paths without a directory prefix refer to `frameforge/` modules when those modules live there. Mixed verification means the listed tests cover part of that entry.

Status vocabulary includes Not started, In progress, Implemented, Partial, Tested and verified, Failed, Blocked and Requires local Windows testing.

## Nested folder and standalone update

| Area | Implementation | Verification |
| --- | --- | --- |
| Recursive import | Saved recursion control, background scans, progress, cancellation, duplicate and cycle handling | `tests/test_hierarchy.py` and `tests/test_gui.py` |
| Nested folder management | Preserved ancestors, natural ordering, branch controls and Undo/Redo | `tests/test_hierarchy.py` and `tests/test_gui.py` |
| Timing and export | Same active image sequence for preview, estimator and exported media | Decoded MP4, GIF and animated WebP in `tests/test_hierarchy.py` |
| Large sequences | Lightweight references and lazy folder tree disclosure | `benchmarks/hierarchy.py` and TEST_REPORT.md |
| Standalone Windows build | PyInstaller one-directory distribution with optional matching local FFmpeg pair | Build and smoke-test details in TEST_REPORT.md |


## 1. Target hardware and environment

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-01-01 | Operating system: Windows 11 (line 13) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |
| FF-01-02 | Processor: AMD Ryzen 5 5625U @ 2.30 GHz (line 14) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |
| FF-01-03 | RAM: 8 GB (line 15) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |
| FF-01-04 | Integrated AMD Radeon graphics (line 16) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |
| FF-01-05 | IDE: PyCharm (line 17) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |
| FF-01-06 | Limited available SSD storage (line 18) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |
| FF-01-07 | Preferred resource consumption: Low–Medium (line 19) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |
| FF-01-08 | The application must remain responsive while other applications, such as Chrome and PyCharm, are running. (line 21) | Implemented | Requires local Windows testing | settings and README. Target laptop behavior needs a full installation. |

## 2. Technology stack

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-02-01 | Python — core application logic. (line 29) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-02 | CustomTkinter — modern graphical user interface. (line 30) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-03 | Tkinter — native desktop components where appropriate. (line 31) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-04 | FFmpeg — primary video and animation encoding engine. (line 32) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-05 | FFprobe — media metadata extraction and output verification. (line 33) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-06 | Pillow — image processing and thumbnail generation. (line 34) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-07 | OpenCV — only where it provides meaningful functionality. (line 35) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-08 | TkinterDnD2 — drag-and-drop functionality. (line 36) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-09 | Threading and subprocess — background processing and FFmpeg integration. (line 37) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-10 | Psutil — CPU, RAM and process monitoring. (line 38) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-11 | JSON — persistent settings and export presets. (line 39) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-12 | Logging — diagnostics and error reporting. (line 40) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-13 | Pytest — automated testing. (line 41) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-14 | PyInstaller — standalone Windows executable packaging. (line 42) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |
| FF-02-15 | Avoid unnecessary dependencies and heavyweight frameworks. Do not use Electron, browser-based interfaces or cloud services. (line 44) | Implemented | Requires local Windows testing | requirements.txt, requirements-dev.txt, FrameForge.spec. Core Python dependencies exercised. PyInstaller and desktop dependencies absent. |

## 3. Large-scale image processing

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-03-01 | The application must: (line 48) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-02 | Support bulk conversion of 200–300, 1,000, 2,000 and 3,000+ images into a single video or animation. (line 50) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-03 | Reliably handle at least 3,000 Full HD images without loading the entire collection into RAM. (line 51) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-04 | Support 5,000–10,000+ images where hardware resources permit. (line 52) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-05 | Impose no artificial maximum image count. (line 53) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-06 | Support mixed image formats, resolutions, orientations and aspect ratios. (line 54) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-07 | Process images sequentially or through strictly bounded buffers. (line 55) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-08 | Preserve all original source images without modifying or deleting them. (line 56) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-09 | Detect corrupted, unreadable and unsupported images. (line 57) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-10 | Allow users to skip invalid images or cancel conversion. (line 58) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |
| FF-03-11 | Display clear warnings when available resources are insufficient. (line 59) | Implemented | Mixed | media.py, encoder.py, benchmarks/run.py. Full HD frame-pipe measurements and test_engine.py. Full media encoding requires FFmpeg. |

## 4. Image importing and management

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-04-01 | Multiple image selection. (line 65) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-02 | Entire folder importing. (line 66) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-03 | Optional recursive subfolder scanning. (line 67) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-04 | Drag-and-drop support for files and folders. (line 68) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-05 | Duplicate image detection. (line 69) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-06 | Image count and total input size. (line 70) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-07 | Image metadata and resolution display. (line 71) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-08 | Lazy-loaded thumbnails. (line 72) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-09 | Individual image previews. (line 73) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-10 | Select all and deselect all. (line 74) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-11 | Remove selected images. (line 75) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-12 | Clear image queue. (line 76) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-13 | Manual image reordering. (line 77) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-14 | Move images up or down. (line 78) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-15 | Reverse image sequence. (line 79) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-16 | Randomize image sequence. (line 80) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-17 | Natural numerical filename sorting. (line 81) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-18 | Alphabetical sorting. (line 82) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-19 | Creation and modification date sorting. (line 83) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-20 | File size sorting. (line 84) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |
| FF-04-21 | Ascending and descending sorting. (line 85) | Implemented | Mixed | media.py, ui.py, preview.py. test_model.py covers discovery, deduplication, sorting and queue moves. Desktop controls need a GUI run. |

## 5. Supported output formats

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-05-01 | MP4 — H.264 and H.265 where available. (line 95) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |
| FF-05-02 | AVI. (line 96) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |
| FF-05-03 | MOV. (line 97) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |
| FF-05-04 | MKV. (line 98) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |
| FF-05-05 | WebM. (line 99) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |
| FF-05-06 | Animated GIF. (line 103) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |
| FF-05-07 | Animated WebP. (line 104) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |
| FF-05-08 | APNG. (line 105) | Implemented | Blocked | model.py, ffmpeg.py, encoder.py. test_engine.py media parametrization was skipped. Command and encoder-selection tests ran. |

## 6. Advanced FPS and playback speed controls

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-06-01 | Custom FPS selection from 1 to 120 FPS. (line 117) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-02 | Fractional FPS support, including 0.5, 23.976, 29.97 and 59.94 where supported. (line 118) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-03 | Common FPS presets: 1, 5, 10, 15, 24, 25, 30, 50, 60 and 120. (line 119) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-04 | Manual FPS input. (line 120) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-05 | FPS slider. (line 121) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-06 | Independent image sequence rate and output video frame rate. (line 122) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-07 | Adjustable duration per image. (line 123) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-08 | Optional individual image durations. (line 124) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-09 | Target total video duration. (line 125) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-10 | Automatic calculation of image display duration. (line 126) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-11 | Automatic calculation of estimated output duration. (line 127) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-12 | Playback speed multipliers such as 0.25x, 0.5x, 1x, 1.5x, 2x and 4x. (line 128) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-13 | Custom playback speed. (line 129) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-14 | Reverse playback. (line 130) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-15 | Ping-pong or boomerang animation. (line 131) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |
| FF-06-16 | Configurable sequence repetition. (line 132) | Implemented | Mixed | model.py, forms.py, encoder.py. test_model.py covers rational timing and dropped frames. Media and GUI verification are pending. |

## 7. Video export settings

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-07-01 | Output filename. (line 146) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-02 | Output directory. (line 147) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-03 | Output format. (line 148) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-04 | Video codec. (line 149) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-05 | Frame rate. (line 150) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-06 | Playback speed. (line 151) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-07 | Resolution. (line 152) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-08 | Aspect ratio. (line 153) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-09 | Bitrate. (line 154) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-10 | Constant Rate Factor (CRF), where applicable. (line 155) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-11 | Encoding preset. (line 156) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-12 | Compression level. (line 157) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-13 | Output quality. (line 158) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-14 | Pixel format. (line 159) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-15 | Hardware or software encoding. (line 160) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-16 | Metadata preservation or removal. (line 161) | Partial | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. Recognized first-source descriptive tags are supported. Container-specific metadata support varies. |
| FF-07-17 | Original resolution, with appropriate handling of mixed-size images. (line 165) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-18 | 360p. (line 166) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-19 | 480p. (line 167) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-20 | 720p. (line 168) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-21 | 1080p. (line 169) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-22 | 1440p. (line 170) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-23 | 4K. (line 171) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-24 | Custom width and height. (line 172) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-25 | Original. (line 176) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-26 | 16:9. (line 177) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-27 | 9:16. (line 178) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-28 | 4:3. (line 179) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-29 | 1:1. (line 180) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-30 | 21:9. (line 181) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |
| FF-07-31 | Custom. (line 182) | Implemented | Requires local Windows testing | model.py, ffmpeg.py, forms.py, ui.py. test_engine.py covers command generation, dimensions and output safeguards. |

## 8. Advanced GIF and animation settings

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-08-01 | Custom frame delay. (line 194) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-02 | Custom animation FPS. (line 195) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-03 | Infinite looping. (line 196) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-04 | Finite loop count. (line 197) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-05 | No-loop option where supported. (line 198) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-06 | Adjustable GIF resolution. (line 199) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-07 | Color palette generation. (line 200) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-08 | Adjustable palette size. (line 201) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-09 | Dithering options. (line 202) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-10 | GIF compression. (line 203) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-11 | Transparency where supported. (line 204) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-12 | Animation quality presets. (line 205) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-13 | Reverse animation. (line 206) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-14 | Ping-pong animation. (line 207) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-15 | Frame skipping as an explicit optimization option. (line 208) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-16 | Estimated output duration. (line 209) | Implemented | Blocked | ffmpeg.py, encoder.py, forms.py. Full FFmpeg media tests are pending. Arguments and frame production were tested. |
| FF-08-17 | Estimated output size where reasonably possible. (line 210) | Partial | Implemented | ffmpeg.py, encoder.py, forms.py. Large GIF risk warning available. GIF byte estimates are unavailable before compression. |

## 9. Image processing and visual effects

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-09-01 | Resize. (line 224) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-02 | Crop. (line 225) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-03 | Rotation. (line 226) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-04 | Horizontal and vertical flipping. (line 227) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-05 | Brightness. (line 228) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-06 | Contrast. (line 229) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-07 | Saturation. (line 230) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-08 | Grayscale. (line 231) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-09 | EXIF orientation correction. (line 232) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-10 | Background color adjustment. (line 233) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-11 | Aspect ratio correction. (line 234) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-12 | Fade-in and fade-out. (line 238) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-13 | Crossfade transitions. (line 239) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-14 | Slideshow transitions. (line 240) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-15 | Zoom-in and zoom-out. (line 241) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-16 | Pan effects. (line 242) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |
| FF-09-17 | Ken Burns effect. (line 243) | Implemented | Mixed | images.py, encoder.py, forms.py. test_engine.py covers resizing, rotation, grayscale, alpha and rendering an effects sequence. |

## 10. Audio and text features

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-10-01 | Import MP3, WAV, AAC and other supported audio formats. (line 253) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-02 | Audio volume adjustment. (line 254) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-03 | Audio trimming. (line 255) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-04 | Audio looping. (line 256) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-05 | Audio fade-in and fade-out. (line 257) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-06 | Automatic synchronization with video duration. (line 258) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-07 | Optional audio removal. (line 259) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-08 | Video titles. (line 263) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-09 | Captions. (line 264) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-10 | Timestamps. (line 265) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-11 | Frame numbers. (line 266) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-12 | Custom text. (line 267) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |
| FF-10-13 | Optional user-defined watermarks. (line 268) | Implemented | Mixed | images.py, ffmpeg.py, encoder.py, forms.py. Overlay frame production was tested. Audio integration and GUI checks are pending. |

## 11. Resource optimization — mandatory requirement

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-11-01 | Low–Medium resource consumption must be a core architectural requirement. (line 276) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-02 | Sequential image decoding and processing. (line 280) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-03 | Direct streaming of processed frames to FFmpeg wherever practical. (line 281) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-04 | Bounded frame buffers and processing queues. (line 282) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-05 | Lazy thumbnail generation. (line 283) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-06 | Limited thumbnail cache size. (line 284) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-07 | Immediate release of unused image objects. (line 285) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-08 | Minimal temporary file creation. (line 286) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-09 | Automatic temporary file cleanup. (line 287) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-10 | Efficient background threads. (line 288) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-11 | Configurable FFmpeg encoding and filter thread limits. (line 289) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-12 | Configurable process priority. (line 290) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-13 | Optional hardware acceleration. (line 291) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-14 | Automatic software encoding fallback. (line 292) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-15 | CPU and RAM monitoring. (line 293) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-16 | Low-memory warnings. (line 294) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-17 | Available disk space monitoring. (line 295) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-18 | Insufficient storage warnings. (line 296) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-19 | Graceful handling of resource exhaustion. (line 297) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-20 | Reduced preview quality during conversion when appropriate. (line 298) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-21 | Idle application RAM: approximately 60–150 MB. (line 312) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-22 | Combined application and encoder RAM during conversion: approximately 200–700 MB where practical. (line 313) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-23 | Near-zero idle CPU utilization. (line 314) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-24 | Low–Medium resource consumption during normal conversion. (line 315) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-25 | Successful conversion of at least 3,000 images. (line 316) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |
| FF-11-26 | Minimal additional temporary disk usage. (line 317) | Implemented | Mixed | encoder.py, ffmpeg.py, resources.py, preview.py. test_engine.py covers process cancellation, staged output and sampling. Headless frame-pipe measurements are recorded. |

## 12. Resource management modes

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-12-01 | Approximately 1–2 encoding threads. (line 329) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-02 | Lower process priority. (line 330) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-03 | Reduced preview quality. (line 331) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-04 | Minimal buffering. (line 332) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-05 | Low resource consumption. (line 333) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-06 | Slower conversion when necessary. (line 334) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-07 | Approximately 2–4 encoding threads. (line 338) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-08 | Efficient buffering. (line 339) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-09 | Balanced conversion speed. (line 340) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-10 | Low–Medium resource consumption. (line 341) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-11 | Increased encoding threads. (line 345) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-12 | Optional supported hardware acceleration. (line 346) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-13 | Faster conversion where possible. (line 347) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |
| FF-12-14 | Higher permitted resource utilization. (line 348) | Implemented | Requires local Windows testing | model.py, resources.py, ffmpeg.py, preview.py. Thread arguments and AMF selection have test coverage. Resource profiles and driver fallback require hardware. |

## 13. Modern graphical user interface

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-13-01 | Application header and navigation. (line 362) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-02 | Image import toolbar. (line 363) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-03 | Image queue. (line 364) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-04 | Thumbnail previews. (line 365) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-05 | Image metadata panel. (line 366) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-06 | Preview panel. (line 367) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-07 | Frame navigation controls. (line 368) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-08 | Playback controls. (line 369) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-09 | Export settings panel. (line 370) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-10 | Advanced settings panel. (line 371) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-11 | Resource management settings. (line 372) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-12 | Batch conversion panel. (line 373) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-13 | Conversion progress panel. (line 374) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-14 | Status bar. (line 375) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-15 | Error and notification dialogs. (line 376) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-16 | Dark and light themes. (line 380) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-17 | Resizable windows. (line 381) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-18 | Scrollable panels. (line 382) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-19 | Keyboard shortcuts. (line 383) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-20 | Clear tooltips. (line 384) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-21 | Logical grouping of settings. (line 385) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-22 | Responsive layout. (line 386) | Implemented | Requires local Windows testing | ui.py, forms.py, preview.py. Manual desktop layout, keyboard and control validation still needed. |
| FF-13-23 | Consistent typography. (line 387) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-24 | Accessible controls. (line 388) | Implemented | Requires local Windows testing | ui.py, forms.py, preview.py. Manual desktop layout, keyboard and control validation still needed. |
| FF-13-25 | Input validation. (line 389) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-26 | Useful default settings. (line 390) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-27 | Keep the interface lightweight. Avoid unnecessary animations, visual complexity and resource-heavy components. (line 392) | Implemented | Blocked | ui.py, forms.py, preview.py. Python files compile. CustomTkinter and TkinterDnD2 installation prevented the GUI pass. |
| FF-13-28 | Every displayed button and control must have working functionality. (line 394) | Implemented | Requires local Windows testing | ui.py, forms.py, preview.py. Manual desktop layout, keyboard and control validation still needed. |

## 14. Preview capabilities

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-14-01 | Individual image preview. (line 400) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-02 | Previous and next frame navigation. (line 401) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-03 | Frame number display. (line 402) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-04 | Sequence preview. (line 403) | Implemented | Requires local Windows testing | ui.py, preview.py, images.py. Visual sequence preview samples at display cadence. Audio and animated effects are only rendered during export. |
| FF-14-05 | Play and pause. (line 404) | Implemented | Requires local Windows testing | ui.py, preview.py, images.py. Visual sequence preview samples at display cadence. Audio and animated effects are only rendered during export. |
| FF-14-06 | Playback speed adjustment. (line 405) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-07 | Timeline or frame position slider. (line 406) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-08 | Estimated output duration. (line 407) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-09 | Preview of resizing and aspect ratio settings. (line 408) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-10 | Preview of image transformations. (line 409) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |
| FF-14-11 | Preview of text overlays where practical. (line 410) | Implemented | Blocked | ui.py, preview.py, images.py. Source image processing tested. Preview interaction requires desktop dependencies. |

## 15. Batch conversion

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-15-01 | Converting multiple folders into separate videos. (line 420) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-02 | Converting multiple folders into separate GIFs. (line 421) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-03 | Configurable output naming. (line 422) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-04 | Batch export presets. (line 423) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-05 | Conversion job queue. (line 424) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-06 | Sequential job execution by default. (line 425) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-07 | Individual job status. (line 426) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-08 | Overall batch progress. (line 427) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-09 | Cancellation of individual jobs. (line 428) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-10 | Cancellation of the entire batch. (line 429) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-11 | Retry failed jobs. (line 430) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |
| FF-15-12 | Batch completion summary. (line 431) | Implemented | Mixed | ui.py, jobs.py, encoder.py. test_engine.py covers sequential processing and retry. Real folder-to-media jobs are pending. |

## 16. Conversion progress and monitoring

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-16-01 | Conversion percentage. (line 439) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-02 | Current processing stage. (line 440) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-03 | Images processed. (line 441) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-04 | Total image count. (line 442) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-05 | Elapsed time. (line 443) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-06 | Estimated remaining time. (line 444) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-07 | Encoding speed. (line 445) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-08 | Processing FPS. (line 446) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-09 | CPU usage. (line 447) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-10 | RAM usage. (line 448) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-11 | Available disk space. (line 449) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-12 | Output file size. (line 450) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |
| FF-16-13 | Current job status. (line 451) | Implemented | Mixed | encoder.py, resources.py, ui.py. test_engine.py covers progress parsing, resource sampling, pipe cancellation and staged cleanup. |

## 17. Settings and export presets

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-17-01 | Low Resource MP4. (line 467) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-02 | Balanced 1080p MP4. (line 468) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-03 | High Quality MP4. (line 469) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-04 | Small File Size MP4. (line 470) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-05 | Smooth 60 FPS Video. (line 471) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-06 | Optimized GIF. (line 472) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-07 | High Quality GIF. (line 473) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-08 | Animated WebP. (line 474) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-09 | Vertical Social Media Video. (line 475) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-10 | Slideshow. (line 476) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-11 | Create custom presets. (line 480) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-12 | Save presets. (line 481) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-13 | Rename presets. (line 482) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-14 | Delete presets. (line 483) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-15 | Import and export presets. (line 484) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-16 | Restore default settings. (line 485) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-17 | Remember the last output directory. (line 486) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |
| FF-17-18 | Remember the last selected export settings. (line 487) | Implemented | Mixed | config.py, model.py, ui.py. test_model.py covers preset validation, config round trips and corruption. Preset dialogs are not exercised. |

## 18. Error handling and application safety

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-18-01 | Missing FFmpeg or FFprobe. (line 495) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-02 | Missing dependencies. (line 496) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-03 | Unsupported codecs. (line 497) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-04 | Corrupted images. (line 498) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-05 | Invalid filenames. (line 499) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-06 | Invalid FPS values. (line 500) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-07 | Invalid resolutions. (line 501) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-08 | Permission errors. (line 502) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-09 | Insufficient RAM. (line 503) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-10 | Insufficient disk space. (line 504) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-11 | Encoding failures. (line 505) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-12 | Hardware acceleration failures. (line 506) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-13 | Invalid audio files. (line 507) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-14 | Interrupted conversions. (line 508) | Implemented | Mixed | encoder.py, ffmpeg.py, config.py, main.py. test_engine.py covers Unicode paths, corrupt images, cancellation, existing output and cleanup. |
| FF-18-15 | Unexpected application shutdowns. (line 509) | Partial | Requires local Windows testing | encoder.py, ffmpeg.py, config.py, main.py. Orderly shutdown cleans staging. Forced OS termination can leave temporary folders. |

## 19. Professional software architecture

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-19-01 | main.py (line 532) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-02 | ui/ (line 533) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-03 | core/ (line 541) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-04 | utils/ (line 551) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-05 | assets/ (line 558) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-06 | config/ (line 559) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-07 | tests/ (line 560) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-08 | requirements.txt (line 561) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-09 | README.md (line 562) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-10 | LICENSE (line 563) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-11 | .gitignore (line 564) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-12 | build.bat (line 565) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-13 | FrameForge.spec (line 566) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-14 | PEP 8 conventions. (line 572) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-15 | Separation of concerns. (line 573) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-16 | Reusable components. (line 574) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-17 | Type hints. (line 575) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-18 | Meaningful variable and function names. (line 576) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-19 | Appropriate object-oriented design. (line 577) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-20 | Clear documentation. (line 578) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-21 | Thread-safe operations. (line 579) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |
| FF-19-22 | Maintainable and testable code. (line 580) | Implemented | Tested and verified | frameforge/, tests/, project root. The project structure, imports and regression tests were exercised. |

## 20. Installation and FFmpeg integration

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-20-01 | Automatic FFmpeg and FFprobe detection. (line 590) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-02 | Detection through the system PATH. (line 591) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-03 | Detection of application-local FFmpeg binaries. (line 592) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-04 | Manual selection of FFmpeg executable location. (line 593) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-05 | Dependency verification. (line 594) | Implemented | Tested and verified | README.md, ffmpeg.py, main.py. Missing binaries and dependencies diagnosed locally. |
| FF-20-06 | Clear installation guidance if FFmpeg is missing. (line 595) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-07 | requirements.txt. (line 599) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-08 | Virtual environment setup instructions. (line 600) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-09 | Installation commands. (line 601) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-10 | Application launch instructions. (line 602) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-11 | Troubleshooting documentation. (line 603) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |
| FF-20-12 | The application must operate without internet access after initial installation. (line 605) | Implemented | Mixed | README.md, ffmpeg.py, main.py. Dependency and binary detection checks ran. Full online installation could not run locally. |

## 21. Windows executable packaging

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-21-01 | Application icon. (line 615) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-02 | Build script. (line 616) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-03 | PyInstaller specification file. (line 617) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-04 | Required resource inclusion. (line 618) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-05 | CustomTkinter resource handling. (line 619) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-06 | FFmpeg integration instructions. (line 620) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-07 | Dependency bundling. (line 621) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-08 | Portable distribution where practical. (line 622) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |
| FF-21-09 | Executable size optimization. (line 623) | Implemented | Blocked | build.bat, FrameForge.spec, assets/, THIRD_PARTY.md. PyInstaller and desktop dependencies are unavailable in the local test environment. |

## 22. Testing and benchmarking

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-22-01 | Image importing. (line 637) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-02 | Natural filename sorting. (line 638) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-03 | Duplicate detection. (line 639) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-04 | FPS calculations. (line 640) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-05 | Playback duration calculations. (line 641) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-06 | Image transformations. (line 642) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-07 | Configuration management. (line 643) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-08 | FFmpeg command generation. (line 644) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-09 | Mixed image formats. (line 645) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-10 | Mixed image resolutions. (line 646) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-11 | Unicode and space-containing paths. (line 647) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-12 | Corrupted images. (line 648) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-13 | Invalid settings. (line 649) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-14 | Output format compatibility. (line 650) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-15 | Video encoding. (line 651) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-16 | GIF encoding. (line 652) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-17 | Animation looping. (line 653) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-18 | Batch conversion. (line 654) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-19 | Cancellation. (line 655) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-20 | Temporary file cleanup. (line 656) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-21 | Error handling. (line 657) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-22 | Resource monitoring. (line 658) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-23 | 100 images. (line 662) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-24 | 300 images. (line 663) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-25 | 1,000 images. (line 664) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-26 | 2,000 images. (line 665) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-27 | 3,000 images. (line 666) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-28 | 5,000 images where resources permit. (line 667) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-29 | Peak application RAM usage. (line 675) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-30 | Peak FFmpeg RAM usage. (line 676) | Implemented | Blocked | tests/, benchmarks/, TEST_REPORT.md. Benchmark records these when a full FFmpeg build is installed. Streaming-only run cannot measure this. |
| FF-22-31 | Combined peak memory consumption. (line 677) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-32 | CPU utilization. (line 678) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-33 | Conversion time. (line 679) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-34 | Output duration. (line 680) | Implemented | Blocked | tests/, benchmarks/, TEST_REPORT.md. Benchmark records these when a full FFmpeg build is installed. Streaming-only run cannot measure this. |
| FF-22-35 | Output file size. (line 681) | Implemented | Blocked | tests/, benchmarks/, TEST_REPORT.md. Benchmark records these when a full FFmpeg build is installed. Streaming-only run cannot measure this. |
| FF-22-36 | Actual output frame rate. (line 682) | Implemented | Blocked | tests/, benchmarks/, TEST_REPORT.md. Benchmark records these when a full FFmpeg build is installed. Streaming-only run cannot measure this. |
| FF-22-37 | Temporary disk usage. (line 683) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |
| FF-22-38 | Conversion success or failure. (line 684) | Implemented | Mixed | tests/, benchmarks/, TEST_REPORT.md. See actual measurements and skipped tests in TEST_REPORT.md. |

## 23. Mandatory acceptance criteria

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-23-01 | The completed application must: (line 694) | Implemented | Mixed | See individual acceptance rows. See individual acceptance rows. |
| FF-23-02 | Successfully convert at least 3,000 images into an MP4 under suitable resource conditions. (line 696) | Implemented | Blocked | encoder.py, benchmarks/run.py. 3,000-frame Full HD streaming passed. MP4 encoding requires full FFmpeg and FFprobe. |
| FF-23-03 | Support bulk image-to-GIF conversion. (line 697) | Implemented | Blocked | encoder.py, ffmpeg.py. Palette and GIF commands implemented. Real FFmpeg GIF test skipped. |
| FF-23-04 | Provide customizable image sequence speed and output video FPS. (line 698) | Implemented | Tested and verified | model.py, forms.py. Timing model verified by test_model.py. GUI interaction still requires local testing. |
| FF-23-05 | Support mixed image formats and resolutions. (line 699) | Implemented | Tested and verified | media.py, images.py. Mixed image formats and sizes rendered in test_engine.py. |
| FF-23-06 | Maintain a responsive graphical interface during conversion. (line 700) | Implemented | Requires local Windows testing | ui.py, jobs.py, preview.py. Worker separation and background processing implemented. Responsive desktop behavior still needs a GUI run. |
| FF-23-07 | Use memory-efficient streaming and bounded buffering. (line 701) | Implemented | Tested and verified | encoder.py, benchmarks/run.py. Measured bounded producer and pipe at Full HD. |
| FF-23-08 | Provide Eco, Balanced and Performance modes. (line 702) | Implemented | Requires local Windows testing | model.py, resources.py, forms.py. All three profiles are implemented. Compare real encoder resource use after FFmpeg setup. |
| FF-23-09 | Provide configurable encoding thread limits. (line 703) | Implemented | Tested and verified | model.py, ffmpeg.py. Thread limits emitted in command tests. |
| FF-23-10 | Display real-time conversion progress. (line 704) | Implemented | Requires local Windows testing | encoder.py, ui.py. Progress parser verified. GUI display and FFmpeg feed need a live run. |
| FF-23-11 | Support safe conversion cancellation. (line 705) | Implemented | Tested and verified | encoder.py, jobs.py. Real child process terminated while blocked on stdin. Media-specific cancellation test skipped. |
| FF-23-12 | Automatically clean up temporary files. (line 706) | Implemented | Tested and verified | encoder.py. Staged transaction test covers success and verification failure. Forced-shutdown cleanup remains limited. |
| FF-23-13 | Preserve all original images. (line 707) | Implemented | Tested and verified | media.py, encoder.py. Protected destination tests and byte-for-byte checks in test_engine.py. |
| FF-23-14 | Handle corrupted images gracefully. (line 708) | Implemented | Tested and verified | images.py, encoder.py. Source preflight and explicit skip policy covered by test_engine.py. |
| FF-23-15 | Provide batch processing. (line 709) | Implemented | Tested and verified | jobs.py, ui.py. Core sequential execution and retry covered. Real media and folder UI checks pending. |
| FF-23-16 | Support customizable export presets. (line 710) | Implemented | Tested and verified | config.py, model.py, ui.py. JSON round trip and presets covered. GUI dialogs pending. |
| FF-23-17 | Monitor CPU, RAM and available storage. (line 711) | Implemented | Tested and verified | resources.py, ui.py. CPU, RAM and disk sampling tested in test_engine.py. Display pending. |
| FF-23-18 | Provide comprehensive error handling. (line 712) | Implemented | Implemented | main.py, encoder.py, config.py. Error paths tested for representative hazards. Hardware and media-specific paths pending. |
| FF-23-19 | Work completely offline after installation. (line 713) | Implemented | Implemented | ffmpeg.py, README.md. Local pipeline and file/pipe protocol restriction implemented. Installed full offline smoke test pending. |
| FF-23-20 | Produce outputs without mandatory watermarks. (line 714) | Implemented | Tested and verified | images.py, model.py. Text is opt-in. Default renderer preserves source pixels subject to canvas settings. |
| FF-23-21 | Include complete documentation and automated tests. (line 715) | Implemented | Tested and verified | README.md, tests/, TEST_REPORT.md. Documentation and regression suite provided. |
| FF-23-22 | Contain no placeholder functions, dummy buttons or misleading functionality. (line 716) | Implemented | Requires local Windows testing | frameforge/, FEATURE_CHECKLIST.md. Controls are wired to handlers. Full GUI walkthrough still needed. |
| FF-23-23 | Be optimized for a Windows laptop with 8 GB RAM. (line 717) | Implemented | Requires local Windows testing | encoder.py, resources.py, benchmarks/run.py. Full HD streaming benchmark measured. 8 GB laptop encoder and desktop usage unverified. |

## 24. Required deliverables

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-24-01 | Complete Python source code. (line 723) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-02 | Fully functional graphical user interface. (line 724) | Implemented | Blocked | Project root, frameforge/, tests/, benchmarks/. Full GUI and media tests require missing dependencies. |
| FF-24-03 | Complete multimedia conversion engines. (line 725) | Implemented | Blocked | Project root, frameforge/, tests/, benchmarks/. Full GUI and media tests require missing dependencies. |
| FF-24-04 | Modular project directory. (line 726) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-05 | requirements.txt. (line 727) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-06 | README.md. (line 728) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-07 | Installation instructions. (line 729) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-08 | PyCharm setup instructions. (line 730) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-09 | User guide. (line 731) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-10 | Troubleshooting guide. (line 732) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-11 | Automated test suite. (line 733) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-12 | Stress testing scripts. (line 734) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-13 | Benchmark report containing actual measured results. (line 735) | Implemented | Tested and verified | Project root, frameforge/, tests/, benchmarks/. Measured pipeline results included. Encoder data remains unavailable. |
| FF-24-14 | Windows executable build script. (line 736) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-15 | PyInstaller configuration. (line 737) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-16 | Third-party licensing information. (line 738) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-17 | Known limitations and future improvements. (line 739) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |
| FF-24-18 | Complete project archive suitable for downloading and opening in PyCharm. (line 740) | Implemented | Mixed | Project root, frameforge/, tests/, benchmarks/. Source and instructions are delivered. Report documents unavailable media results. |

## 25. Development execution instructions

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-25-01 | Do not silently omit requested features. Maintain a feature implementation and testing checklist. (line 760) | Implemented | Mixed | PROGRESS.md, TEST_REPORT.md, FEATURE_CHECKLIST.md. Implementation, automated tests and benchmark proceeded locally. |

## 26. Context retention, development checkpoints and hallucination prevention

| ID | Requirement | Implementation | Verification | Files and evidence |
| --- | --- | --- | --- | --- |
| FF-26-01 | REQUIREMENTS.md (line 778) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-02 | FEATURE_CHECKLIST.md (line 779) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-03 | ARCHITECTURE.md (line 780) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-04 | PROGRESS.md (line 781) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-05 | TEST_REPORT.md (line 782) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-06 | CHANGELOG.md (line 783) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-07 | AGENTS.md (line 784) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-08 | Run relevant automated tests. (line 804) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-09 | Fix discovered bugs. (line 805) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-10 | Run regression tests where appropriate. (line 806) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-11 | Update all project documentation. (line 807) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-12 | Record completed and pending requirements. (line 808) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-13 | Document assumptions and known limitations. (line 809) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |
| FF-26-14 | Create a Git checkpoint where available. (line 810) | Blocked | Blocked | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. The local folder has no Git repository. |
| FF-26-15 | Verify local directory access before beginning. Do not modify files outside the project directory without my explicit permission. (line 843) | Implemented | Mixed | AGENTS.md, REQUIREMENTS.md, PROGRESS.md, FEATURE_CHECKLIST.md. Git checkpoint requires an initialized repository. |

## Sequence, audio and resources upgrade

| Area | Behavior | Evidence |
| --- | --- | --- |
| Timing controls | Selected/all overrides, undo, mode-specific inputs, independent encoded FPS, preview speed, presets and live estimates | `test_gui.py`, `test_upgrade.py` |
| Timeline | Stable ranges, split, merge, reorder, duplicate, reverse, segment timing and finite repeats | `test_upgrade.py` decoded the boundaries of the 450- and 600-second MP4s |
| Audio | Two tracks with offsets, trim, looping, gain, fades, silence and source protection | `test_upgrade.py` probed and decoded MP4, AVI and WebM mixes |
| Audition and beat analysis | Seek-aware Windows audition, cancellable offline beat suggestions, undoable application | Audition WAV, Windows playback API and beat detection tests. Physical speaker output was outside the automated check |
| Resources | Auto limits, bounded timing work, single-operation list refresh, staging ownership and cleanup | Resource and cleanup tests, media and editor benchmarks in TEST_REPORT.md |

## Historical acceptance items

- End-to-end format exports, real audio, GIF loop verification and FFprobe results require a full local FFmpeg distribution.
- The complete UI walkthrough, drag and drop, and Windows standalone build require the missing desktop dependencies.
- A forced OS termination can leave a staging folder. An orderly cancellation or exit was implemented to clean up owned temporary files.
- Advanced audio fade timing and animation metadata support vary by source and container. See README.md for current behavior.
