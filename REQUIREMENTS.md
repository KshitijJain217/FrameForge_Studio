# FrameForge Studio — Complete Software Development Specification

Act as a senior Python software engineer, desktop application developer, multimedia processing specialist, UI/UX designer and software testing engineer.

Build a complete, production-quality desktop application named **FrameForge Studio**, designed to convert large collections of images into high-quality videos and animated GIFs.

The application must be professional, modular, lightweight, memory-efficient, completely offline, free to use and optimized for Windows.

## 1. Target hardware and environment

Optimize the application specifically for the following system:

- Operating system: Windows 11
- Processor: AMD Ryzen 5 5625U @ 2.30 GHz
- RAM: 8 GB
- Integrated AMD Radeon graphics
- IDE: PyCharm
- Limited available SSD storage
- Preferred resource consumption: Low–Medium

The application must remain responsive while other applications, such as Chrome and PyCharm, are running.

Prioritize memory efficiency, stability, reasonable conversion speed and minimal temporary storage consumption over unnecessary visual effects or excessive resource utilization.

## 2. Technology stack

Use the following technologies:

- Python — core application logic.
- CustomTkinter — modern graphical user interface.
- Tkinter — native desktop components where appropriate.
- FFmpeg — primary video and animation encoding engine.
- FFprobe — media metadata extraction and output verification.
- Pillow — image processing and thumbnail generation.
- OpenCV — only where it provides meaningful functionality.
- TkinterDnD2 — drag-and-drop functionality.
- Threading and subprocess — background processing and FFmpeg integration.
- Psutil — CPU, RAM and process monitoring.
- JSON — persistent settings and export presets.
- Logging — diagnostics and error reporting.
- Pytest — automated testing.
- PyInstaller — standalone Windows executable packaging.

Avoid unnecessary dependencies and heavyweight frameworks. Do not use Electron, browser-based interfaces or cloud services.

## 3. Large-scale image processing

The application must:

- Support bulk conversion of 200–300, 1,000, 2,000 and 3,000+ images into a single video or animation.
- Reliably handle at least 3,000 Full HD images without loading the entire collection into RAM.
- Support 5,000–10,000+ images where hardware resources permit.
- Impose no artificial maximum image count.
- Support mixed image formats, resolutions, orientations and aspect ratios.
- Process images sequentially or through strictly bounded buffers.
- Preserve all original source images without modifying or deleting them.
- Detect corrupted, unreadable and unsupported images.
- Allow users to skip invalid images or cancel conversion.
- Display clear warnings when available resources are insufficient.

## 4. Image importing and management

Implement:

- Multiple image selection.
- Entire folder importing.
- Optional recursive subfolder scanning.
- Drag-and-drop support for files and folders.
- Duplicate image detection.
- Image count and total input size.
- Image metadata and resolution display.
- Lazy-loaded thumbnails.
- Individual image previews.
- Select all and deselect all.
- Remove selected images.
- Clear image queue.
- Manual image reordering.
- Move images up or down.
- Reverse image sequence.
- Randomize image sequence.
- Natural numerical filename sorting.
- Alphabetical sorting.
- Creation and modification date sorting.
- File size sorting.
- Ascending and descending sorting.

Support JPG, JPEG, PNG, BMP, WebP, TIFF and other commonly supported static image formats.

Ensure that natural sorting correctly orders filenames such as image1, image2, image10 and image100.

## 5. Supported output formats

Video formats:

- MP4 — H.264 and H.265 where available.
- AVI.
- MOV.
- MKV.
- WebM.

Animation formats:

- Animated GIF.
- Animated WebP.
- APNG.

Provide appropriate codec, quality, compression and compatibility settings for each output format.

Detect unsupported encoders and provide a compatible software encoding fallback.

## 6. Advanced FPS and playback speed controls

Provide complete control over image sequence speed and encoded video frame rate.

Implement:

- Custom FPS selection from 1 to 120 FPS.
- Fractional FPS support, including 0.5, 23.976, 29.97 and 59.94 where supported.
- Common FPS presets: 1, 5, 10, 15, 24, 25, 30, 50, 60 and 120.
- Manual FPS input.
- FPS slider.
- Independent image sequence rate and output video frame rate.
- Adjustable duration per image.
- Optional individual image durations.
- Target total video duration.
- Automatic calculation of image display duration.
- Automatic calculation of estimated output duration.
- Playback speed multipliers such as 0.25x, 0.5x, 1x, 1.5x, 2x and 4x.
- Custom playback speed.
- Reverse playback.
- Ping-pong or boomerang animation.
- Configurable sequence repetition.

Correctly handle frame duplication, timing and frame-rate conversion when image sequence speed differs from the encoded video frame rate.

Avoid silently dropping source images. Warn users when their selected settings require frame dropping or are incompatible with the requested output format.

For example, 3,000 images displayed at 30 images per second should produce a video approximately 100 seconds long.

Warn users about GIF timing limitations and unreliable high-FPS GIF playback.

## 7. Video export settings

Provide customizable options for:

- Output filename.
- Output directory.
- Output format.
- Video codec.
- Frame rate.
- Playback speed.
- Resolution.
- Aspect ratio.
- Bitrate.
- Constant Rate Factor (CRF), where applicable.
- Encoding preset.
- Compression level.
- Output quality.
- Pixel format.
- Hardware or software encoding.
- Metadata preservation or removal.

Include resolution presets:

- Original resolution, with appropriate handling of mixed-size images.
- 360p.
- 480p.
- 720p.
- 1080p.
- 1440p.
- 4K.
- Custom width and height.

Include aspect ratio presets:

- Original.
- 16:9.
- 9:16.
- 4:3.
- 1:1.
- 21:9.
- Custom.

Support fit, fill, crop, stretch and letterbox/padding resize modes.

Allow users to choose background colors when padding images.

Handle encoder-specific resolution constraints automatically and transparently.

## 8. Advanced GIF and animation settings

Implement:

- Custom frame delay.
- Custom animation FPS.
- Infinite looping.
- Finite loop count.
- No-loop option where supported.
- Adjustable GIF resolution.
- Color palette generation.
- Adjustable palette size.
- Dithering options.
- GIF compression.
- Transparency where supported.
- Animation quality presets.
- Reverse animation.
- Ping-pong animation.
- Frame skipping as an explicit optimization option.
- Estimated output duration.
- Estimated output size where reasonably possible.

Use memory-efficient FFmpeg palette generation and encoding workflows.

Avoid buffering thousands of full-resolution frames in memory.

Display warnings when the selected settings may produce excessively large GIF files.

Recommend MP4 or animated WebP when they offer substantially better compression or playback quality.

## 9. Image processing and visual effects

Provide optional, non-destructive image transformations:

- Resize.
- Crop.
- Rotation.
- Horizontal and vertical flipping.
- Brightness.
- Contrast.
- Saturation.
- Grayscale.
- EXIF orientation correction.
- Background color adjustment.
- Aspect ratio correction.

Implement optional visual effects:

- Fade-in and fade-out.
- Crossfade transitions.
- Slideshow transitions.
- Zoom-in and zoom-out.
- Pan effects.
- Ken Burns effect.

Allow users to disable all effects for maximum performance.

Implement effects using bounded-memory processing. Clearly explain the additional resource requirements of expensive effects.

## 10. Audio and text features

Support optional background audio for video formats:

- Import MP3, WAV, AAC and other supported audio formats.
- Audio volume adjustment.
- Audio trimming.
- Audio looping.
- Audio fade-in and fade-out.
- Automatic synchronization with video duration.
- Optional audio removal.

Support optional text overlays:

- Video titles.
- Captions.
- Timestamps.
- Frame numbers.
- Custom text.
- Optional user-defined watermarks.

Provide font size, color, position, opacity and alignment controls.

Never add application branding or watermarks to exported files by default.

## 11. Resource optimization — mandatory requirement

Low–Medium resource consumption must be a core architectural requirement.

Implement the following optimizations:

- Sequential image decoding and processing.
- Direct streaming of processed frames to FFmpeg wherever practical.
- Bounded frame buffers and processing queues.
- Lazy thumbnail generation.
- Limited thumbnail cache size.
- Immediate release of unused image objects.
- Minimal temporary file creation.
- Automatic temporary file cleanup.
- Efficient background threads.
- Configurable FFmpeg encoding and filter thread limits.
- Configurable process priority.
- Optional hardware acceleration.
- Automatic software encoding fallback.
- CPU and RAM monitoring.
- Low-memory warnings.
- Available disk space monitoring.
- Insufficient storage warnings.
- Graceful handling of resource exhaustion.
- Reduced preview quality during conversion when appropriate.

Do not load thousands of full-resolution images into RAM simultaneously.

Do not create thousands of unnecessary temporary image copies.

Do not allow background conversion to freeze the graphical interface.

Use bounded queues and avoid uncontrolled parallel processing.

### Performance targets

For ordinary 1080p MP4 conversion without expensive effects, aim for:

- Idle application RAM: approximately 60–150 MB.
- Combined application and encoder RAM during conversion: approximately 200–700 MB where practical.
- Near-zero idle CPU utilization.
- Low–Medium resource consumption during normal conversion.
- Successful conversion of at least 3,000 images.
- Minimal additional temporary disk usage.

Treat these figures as engineering targets rather than guaranteed limits.

Measure actual resource usage during testing and report deviations honestly.

## 12. Resource management modes

Implement three resource usage modes.

### Eco Mode

- Approximately 1–2 encoding threads.
- Lower process priority.
- Reduced preview quality.
- Minimal buffering.
- Low resource consumption.
- Slower conversion when necessary.

### Balanced Mode — default

- Approximately 2–4 encoding threads.
- Efficient buffering.
- Balanced conversion speed.
- Low–Medium resource consumption.

### Performance Mode

- Increased encoding threads.
- Optional supported hardware acceleration.
- Faster conversion where possible.
- Higher permitted resource utilization.

Also provide manual thread configuration.

Detect available AMD hardware encoders where supported by the installed FFmpeg build and graphics drivers.

Never assume hardware acceleration is available. Automatically fall back to software encoding if initialization fails.

## 13. Modern graphical user interface

Create a professional, responsive dark-themed interface using CustomTkinter.

Include:

- Application header and navigation.
- Image import toolbar.
- Image queue.
- Thumbnail previews.
- Image metadata panel.
- Preview panel.
- Frame navigation controls.
- Playback controls.
- Export settings panel.
- Advanced settings panel.
- Resource management settings.
- Batch conversion panel.
- Conversion progress panel.
- Status bar.
- Error and notification dialogs.

The interface should provide:

- Dark and light themes.
- Resizable windows.
- Scrollable panels.
- Keyboard shortcuts.
- Clear tooltips.
- Logical grouping of settings.
- Responsive layout.
- Consistent typography.
- Accessible controls.
- Input validation.
- Useful default settings.

Keep the interface lightweight. Avoid unnecessary animations, visual complexity and resource-heavy components.

Every displayed button and control must have working functionality.

## 14. Preview capabilities

Implement:

- Individual image preview.
- Previous and next frame navigation.
- Frame number display.
- Sequence preview.
- Play and pause.
- Playback speed adjustment.
- Timeline or frame position slider.
- Estimated output duration.
- Preview of resizing and aspect ratio settings.
- Preview of image transformations.
- Preview of text overlays where practical.

Use downscaled previews and lazy loading to prevent excessive memory consumption.

Do not preload every source image or require full-resolution rendering for ordinary previews.

## 15. Batch conversion

Support:

- Converting multiple folders into separate videos.
- Converting multiple folders into separate GIFs.
- Configurable output naming.
- Batch export presets.
- Conversion job queue.
- Sequential job execution by default.
- Individual job status.
- Overall batch progress.
- Cancellation of individual jobs.
- Cancellation of the entire batch.
- Retry failed jobs.
- Batch completion summary.

Avoid running multiple resource-intensive encoders simultaneously by default.

## 16. Conversion progress and monitoring

Display real-time information where available:

- Conversion percentage.
- Current processing stage.
- Images processed.
- Total image count.
- Elapsed time.
- Estimated remaining time.
- Encoding speed.
- Processing FPS.
- CPU usage.
- RAM usage.
- Available disk space.
- Output file size.
- Current job status.

Parse FFmpeg progress output reliably.

Distinguish image preparation, palette generation and final encoding stages.

Implement thread-safe communication between background workers and the GUI.

Provide cancellation that safely terminates FFmpeg and removes incomplete temporary output files without deleting source images or existing user files.

## 17. Settings and export presets

Implement persistent settings using JSON or another lightweight local format.

Include built-in presets:

- Low Resource MP4.
- Balanced 1080p MP4.
- High Quality MP4.
- Small File Size MP4.
- Smooth 60 FPS Video.
- Optimized GIF.
- High Quality GIF.
- Animated WebP.
- Vertical Social Media Video.
- Slideshow.

Allow users to:

- Create custom presets.
- Save presets.
- Rename presets.
- Delete presets.
- Import and export presets.
- Restore default settings.
- Remember the last output directory.
- Remember the last selected export settings.

Handle missing or corrupted configuration files gracefully.

## 18. Error handling and application safety

Implement comprehensive error handling for:

- Missing FFmpeg or FFprobe.
- Missing dependencies.
- Unsupported codecs.
- Corrupted images.
- Invalid filenames.
- Invalid FPS values.
- Invalid resolutions.
- Permission errors.
- Insufficient RAM.
- Insufficient disk space.
- Encoding failures.
- Hardware acceleration failures.
- Invalid audio files.
- Interrupted conversions.
- Unexpected application shutdowns.

Provide understandable error messages with actionable solutions.

Implement structured logging and an accessible diagnostic log.

Use safe subprocess invocation without unnecessary shell execution.

Handle Windows paths containing spaces, Unicode characters and special characters.

Do not overwrite existing output files without explicit user confirmation.

Where practical, encode to a temporary output filename and rename it only after successful validation.

Never delete, overwrite or modify original input images.

## 19. Professional software architecture

Use a clean, modular and maintainable project structure.

Suggested structure:

FrameForge/
- main.py
- ui/
  - main_window.py
  - image_queue.py
  - preview_panel.py
  - export_settings.py
  - resource_settings.py
  - batch_panel.py
  - progress_panel.py
- core/
  - video_encoder.py
  - gif_encoder.py
  - animation_encoder.py
  - image_processor.py
  - audio_processor.py
  - effects_processor.py
  - batch_processor.py
  - resource_manager.py
  - job_manager.py
- utils/
  - ffmpeg_utils.py
  - file_utils.py
  - validation.py
  - sorting.py
  - logger.py
  - config_manager.py
- assets/
- config/
- tests/
- requirements.txt
- README.md
- LICENSE
- .gitignore
- build.bat
- FrameForge.spec

You may improve the architecture where necessary, but explain significant design decisions.

Follow:

- PEP 8 conventions.
- Separation of concerns.
- Reusable components.
- Type hints.
- Meaningful variable and function names.
- Appropriate object-oriented design.
- Clear documentation.
- Thread-safe operations.
- Maintainable and testable code.

Avoid unnecessary architectural complexity and overengineering.

## 20. Installation and FFmpeg integration

Provide complete setup instructions for Windows and PyCharm.

Implement:

- Automatic FFmpeg and FFprobe detection.
- Detection through the system PATH.
- Detection of application-local FFmpeg binaries.
- Manual selection of FFmpeg executable location.
- Dependency verification.
- Clear installation guidance if FFmpeg is missing.

Provide:

- requirements.txt.
- Virtual environment setup instructions.
- Installation commands.
- Application launch instructions.
- Troubleshooting documentation.

The application must operate without internet access after initial installation.

Do not require paid APIs, cloud hosting, online authentication, subscriptions or external processing services.

## 21. Windows executable packaging

Provide instructions and build configuration for packaging FrameForge Studio as a standalone Windows application using PyInstaller.

Include:

- Application icon.
- Build script.
- PyInstaller specification file.
- Required resource inclusion.
- CustomTkinter resource handling.
- FFmpeg integration instructions.
- Dependency bundling.
- Portable distribution where practical.
- Executable size optimization.

Prefer a reliable, lightweight distribution approach over unnecessarily large packaging.

Document third-party licenses and FFmpeg redistribution requirements.

Do not claim that a Windows executable has been successfully built or tested unless it has actually been verified in a suitable Windows environment.

## 22. Testing and benchmarking

Create automated unit tests, integration tests and stress tests.

Test:

- Image importing.
- Natural filename sorting.
- Duplicate detection.
- FPS calculations.
- Playback duration calculations.
- Image transformations.
- Configuration management.
- FFmpeg command generation.
- Mixed image formats.
- Mixed image resolutions.
- Unicode and space-containing paths.
- Corrupted images.
- Invalid settings.
- Output format compatibility.
- Video encoding.
- GIF encoding.
- Animation looping.
- Batch conversion.
- Cancellation.
- Temporary file cleanup.
- Error handling.
- Resource monitoring.

Perform scalability tests with:

- 100 images.
- 300 images.
- 1,000 images.
- 2,000 images.
- 3,000 images.
- 5,000 images where resources permit.

Use generated test images where necessary.

Include at least one stress test using 3,000 Full HD images if the execution environment permits.

Record:

- Peak application RAM usage.
- Peak FFmpeg RAM usage.
- Combined peak memory consumption.
- CPU utilization.
- Conversion time.
- Output duration.
- Output file size.
- Actual output frame rate.
- Temporary disk usage.
- Conversion success or failure.

Verify generated media using FFprobe and appropriate decoding checks.

Do not fabricate test results or performance benchmarks.

Clearly distinguish verified functionality from functionality that requires testing on my Windows laptop.

## 23. Mandatory acceptance criteria

The completed application must:

1. Successfully convert at least 3,000 images into an MP4 under suitable resource conditions.
2. Support bulk image-to-GIF conversion.
3. Provide customizable image sequence speed and output video FPS.
4. Support mixed image formats and resolutions.
5. Maintain a responsive graphical interface during conversion.
6. Use memory-efficient streaming and bounded buffering.
7. Provide Eco, Balanced and Performance modes.
8. Provide configurable encoding thread limits.
9. Display real-time conversion progress.
10. Support safe conversion cancellation.
11. Automatically clean up temporary files.
12. Preserve all original images.
13. Handle corrupted images gracefully.
14. Provide batch processing.
15. Support customizable export presets.
16. Monitor CPU, RAM and available storage.
17. Provide comprehensive error handling.
18. Work completely offline after installation.
19. Produce outputs without mandatory watermarks.
20. Include complete documentation and automated tests.
21. Contain no placeholder functions, dummy buttons or misleading functionality.
22. Be optimized for a Windows laptop with 8 GB RAM.

## 24. Required deliverables

Provide:

- Complete Python source code.
- Fully functional graphical user interface.
- Complete multimedia conversion engines.
- Modular project directory.
- requirements.txt.
- README.md.
- Installation instructions.
- PyCharm setup instructions.
- User guide.
- Troubleshooting guide.
- Automated test suite.
- Stress testing scripts.
- Benchmark report containing actual measured results.
- Windows executable build script.
- PyInstaller configuration.
- Third-party licensing information.
- Known limitations and future improvements.
- Complete project archive suitable for downloading and opening in PyCharm.

## 25. Development execution instructions

Do not simply provide a conceptual explanation, pseudocode, project plan or isolated code snippets.

Actually create the project files and implement the application.

Begin by establishing the architecture and dependency requirements. Then implement the conversion engines, image processing, resource management, graphical interface, batch processing, settings, tests and packaging configuration.

Develop incrementally and verify each major component before proceeding.

Run the available automated tests and actual media conversion tests wherever possible.

Identify and fix discovered bugs.

Prioritize correctness, resource efficiency and reliability over unnecessary complexity.

If a requested feature cannot be implemented or verified in the available environment, clearly disclose the limitation rather than pretending it works.

Do not silently omit requested features. Maintain a feature implementation and testing checklist.

Make reasonable technical decisions independently when they do not conflict with the requirements. Explain significant assumptions, compromises and architectural decisions.

Do not stop after creating a development plan. Continue with the actual implementation.

At completion, provide the complete project files, instructions to run the application, testing results, performance measurements and a clear summary of implemented and unverified features.

The final goal is a reliable, professional, lightweight, completely offline image-to-video and image-to-animation desktop application capable of handling thousands of images efficiently on a Windows laptop with 8 GB RAM.

## 26. Context retention, development checkpoints and hallucination prevention

Treat this complete specification as the authoritative source of project requirements.

Before implementing the application, preserve the full specification in REQUIREMENTS.md.

Create and continuously maintain the following project files:

- REQUIREMENTS.md
- FEATURE_CHECKLIST.md
- ARCHITECTURE.md
- PROGRESS.md
- TEST_REPORT.md
- CHANGELOG.md
- AGENTS.md

Assign unique requirement identifiers to all mandatory features and acceptance criteria. Map each requirement to its implementation files and corresponding tests.

Maintain separate statuses for every requirement:

- Not started
- In progress
- Implemented
- Tested and verified
- Failed
- Blocked
- Requires local Windows testing

Develop incrementally in logical phases.

Before starting each phase, review the requirements, architecture, current implementation and previous test results.

After completing each phase:

1. Run relevant automated tests.
2. Fix discovered bugs.
3. Run regression tests where appropriate.
4. Update all project documentation.
5. Record completed and pending requirements.
6. Document assumptions and known limitations.
7. Create a Git checkpoint where available.

Verify library APIs, dependencies and FFmpeg command-line options against reliable documentation or actual execution.

Never invent APIs, test results, performance measurements, file contents or implementation status.

Never claim a feature works solely because code has been written.

Do not silently remove or simplify requested functionality.

If requirements conflict, explain the conflict and resolve it transparently.

If context becomes limited, execution is interrupted or session limits are reached, preserve the current development state in PROGRESS.md so that implementation can resume accurately in another session.

Prioritize the reliability of the image conversion engine, support for at least 3,000 images, configurable FPS, source image safety and Low–Medium resource usage.

Continue implementing subsequent phases rather than stopping after the initial prototype, subject to available execution resources and permissions.

Before final delivery, audit the entire implementation against every original requirement and provide a complete compliance report identifying implemented, tested, unverified and missing functionality.




Use the local source folder already connected to this project:

C:\Users\kshit\test codes\FrameForge_Studio

Create all application source files, documentation, configuration files and tests directly inside this directory if local write access is available.

Before implementation, create AGENTS.md containing persistent development instructions and REQUIREMENTS.md containing the complete project specification.

Treat these files as the authoritative source of project context for subsequent development sessions.

Verify local directory access before beginning. Do not modify files outside the project directory without my explicit permission.

If local execution or write access is unavailable, inform me rather than silently switching to a cloud-only implementation.

Proceed with actual development, testing and implementation as specified above.
