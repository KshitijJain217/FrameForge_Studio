# Test and benchmark report

## Automated verification

Final local run returned **43 passed, 11 skipped**. The 10 media tests require full FFmpeg and FFprobe. The desktop smoke test requires CustomTkinter. The Python files compiled successfully, and the application icon contains sizes from 16 through 256 pixels.

Verified behaviors include recursive and explicit imports, natural numeric sorting, byte-identical duplicate detection, mixed image decoding, fractional timing, the frame-drop policy, transform and overlay rendering, JSON preset round trips, subprocess cancellation while the pipe is blocked, serialized jobs and retry, progress parsing, resource sampling, source-byte preservation, and staged output cleanup after verification failure.

A separate diagnostic used the restricted FFmpeg recording binary included with Playwright. It encoded four mixed-format source images into a 934-byte VP8 WebM at 96×80, using a 10 FPS JPEG pipe. The binary decoded all four frames at the expected dimensions. This diagnostic exercised the Pillow renderer and the FFmpeg process controller with an alternate input transport. Production WebM export and FFprobe verification remain unverified.

## Full HD streaming benchmark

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

## Blocked checks

- The project virtual environment could not install packages because the package index did not resolve. The available system Python supplied Pillow, psutil and pytest.
- A full FFmpeg/FFprobe installation is required for MP4, GIF and other production-format checks. The available Playwright binary lacks the rawvideo demuxer and does not ship with FFprobe.
- The desktop launch and drag-and-drop workflows require CustomTkinter and TkinterDnD2. Idle GUI RAM, responsiveness under encoding load and AMD AMF fallback could not be measured.
- The Windows build command ran and stopped because PyInstaller is unavailable in the available virtual environment. No executable was produced.

Use the complete-binary media suite and benchmark command in [README.md](README.md) on the installed Windows application.
