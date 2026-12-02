"""Regression and real-media checks for the sequence, audio and resources upgrade."""

from array import array
from dataclasses import replace
from fractions import Fraction
import math
from pathlib import Path
import subprocess
import wave

from PIL import Image, ImageDraw
import pytest

from frameforge.audio import analyze_beats, audition_clip, tracks_for
from frameforge.encoder import Cancelled, Control, export
from frameforge.ffmpeg import WINDOW_FLAGS, encoders, probe, tool_pair
from frameforge.media import Segment, Source, discover
from frameforge.model import AUTO_MODE, Settings, TimingPlan, display_duration, warnings_for
from frameforge.preview import Preview
from frameforge.resources import MIB, Usage, resource_profile
from frameforge.sequence import History, edit_segments, segment_ranges, sort_queue
from frameforge.staging import cleanup_abandoned, process_identity, write_owner


def items(count):
    return [Source(Path(f"image{index}.png"), index, 0, 0) for index in range(count)]


@pytest.mark.parametrize("reverse,ping_pong,stride", [(False, True, 1), (True, True, 2), (False, False, 3)])
def test_compact_timing_matches_expanded_oracle(reverse, ping_pong, stride):
    sources = edit_segments(items(8), [0, 1, 2], "segment", label="A", repeat=4, duration="0.17")
    sources = edit_segments(sources, [4, 5], "segment", label="B", repeat=2, duration="0.031")
    sources[5] = replace(sources[5], duration="0.2")
    settings = Settings(fps="24000/1001", timing="Target duration", total_duration="2.7",
                        speed="1.5", repeat="2", reverse=reverse, ping_pong=ping_pong,
                        skip_stride=str(stride))
    raw = [index for segment, left, right in segment_ranges(sources)
           for _ in range(segment.repeat if segment else 1) for index in range(left, right)]
    order = raw[::stride]
    if reverse:
        order.reverse()
    if ping_pong:
        order += order[-2:0:-1]
    order *= 2
    plan = TimingPlan(sources, settings)
    expected, elapsed, start = [], Fraction(0), 0
    for index in order:
        elapsed += display_duration(sources[index], settings, len(order)) * plan.fps
        end = math.floor(elapsed + Fraction(1, 2))
        expected.append((index, start, end))
        start = end
    assert list(plan) == expected
    assert plan.drops == sum(start == end for _, start, end in expected)
    for index, start, end in expected:
        for frame in range(start, end):
            assert plan.at_frame(frame) == (index, start, end)


def test_bounded_large_repeats_and_old_timing_values():
    segment = Segment("Repeated", "1", 1000)
    sources = [replace(item, segment=segment) for item in items(200)]
    settings = Settings.from_dict({"frame_delay": "unfinished", "total_duration": "unused",
                                   "repeat": "1000", "image_rate": "30"})
    plan = TimingPlan(sources, settings)
    assert plan.count == 200_000_000
    assert sum(len(run.ticks) for run in plan.runs) <= 200
    assert plan.frames == 6_000_000_000
    assert plan.at_frame(plan.frames - 1)[0] == 199
    assert plan.drops == 0
    with pytest.raises(ValueError, match="Seconds per image"):
        replace(settings, timing="Frame delay").validate()


def test_sequence_edits_history_and_reference_import(tmp_path):
    paths = [tmp_path / f"image{index}.png" for index in range(5)]
    for index, path in enumerate(paths):
        path.write_bytes(bytes([index]))
    sources = [Source.read(path) for path in paths]
    original = tuple(sources)
    history = History(limit=2)
    history.record(sources, (1, 2, 3))
    first = edit_segments(sources, (1, 2, 3), "segment", label="Middle", repeat=2)
    split = edit_segments(first, (3,), "split")
    assert [group.repeat for group, _, _ in segment_ranges(split) if group] == [2, 2]
    duplicated = edit_segments(split, (1, 3), "duplicate")
    assert len(duplicated) == 7
    assert len({item.identity for item in duplicated}) == 7
    assert {item.path for item in duplicated} == {item.path for item in original}
    assert discover(paths, existing=duplicated)[:2] == ([], 5)
    reversed_range = edit_segments(split, (0, 1, 2, 3), "reverse")
    assert [item.path for item in reversed_range[:4]] == paths[:4][::-1]
    moved = edit_segments(split, (1, 2), "up")
    assert moved[:2] == split[1:3]
    merged = edit_segments(split, (1, 2, 3), "segment", label="Merged")
    assert len([group for group, _, _ in segment_ranges(merged) if group]) == 1
    sorted_sources = sort_queue(first, "Natural filename", descending=True)
    assert [item.path for item in sorted_sources] == [paths[index] for index in (0, 3, 2, 1, 4)]
    assert history.restore(duplicated, (1,)) == (original, (1, 2, 3))
    assert history.restore(original, (1, 2, 3), redo=True)[0] == tuple(duplicated)


def test_auto_resources_and_animation_warnings():
    settings = Settings(mode=AUTO_MODE, threads="2")
    roomy = Usage(20, 30, 0, 0, 4096 * MIB, 4096 * MIB)
    effective, explanation = resource_profile(settings, roomy, cpu_count=8)
    assert effective.mode == "Balanced" and effective.encoding_threads == 2
    assert "Auto chose Balanced" in explanation
    effective, explanation = resource_profile(settings, replace(roomy, available=500 * MIB), cpu_count=8)
    assert effective.mode == "Eco" and "available RAM" in explanation
    assert effective.encoding_threads == 2 and effective.filtering_threads == 1
    gif = Settings(format="gif", codec="GIF", resolution="4K", fps="29.97")
    warnings = warnings_for(items(1000), gif)
    assert any("0.01 seconds" in warning for warning in warnings)
    assert any("frame GIF may be large" in warning for warning in warnings)


def test_abandoned_stage_cleanup_protects_live_and_unknown_files(tmp_path):
    live, dead, unknown = [tmp_path / f".frameforge-{name}" for name in ("live1234", "dead1234", "user1234")]
    for folder in (live, dead, unknown):
        folder.mkdir()
        (folder / "output.mp4").write_bytes(b"partial")
    # The current PID with a different creation timestamp represents a recycled owner.
    pid, started = process_identity()
    write_owner(live, [pid, started - 1], [pid, started])
    write_owner(dead, [pid, started - 1])
    write_owner(unknown, [pid, started - 1])
    (unknown / "my-photo.png").write_bytes(b"original")
    assert cleanup_abandoned(tmp_path, minimum_age=0) == 1
    assert not dead.exists()
    assert (live / "output.mp4").read_bytes() == b"partial"
    assert (unknown / "my-photo.png").read_bytes() == b"original"


@pytest.fixture(scope="module")
def tools():
    try:
        return tool_pair()
    except FileNotFoundError as error:
        pytest.skip(str(error))


@pytest.fixture(scope="module")
def numbered_images(tmp_path_factory):
    folder = tmp_path_factory.mktemp("segment-images")
    sources = []
    for index in range(1, 301):
        path = folder / f"image {index:03}.png"
        with Image.new("RGB", (24, 24), "black") as image:
            draw = ImageDraw.Draw(image)
            for bit in range(9):
                x, y = (bit % 3) * 8, (bit // 3) * 8
                if index & (1 << bit):
                    draw.rectangle((x, y, x + 7, y + 7), fill="white")
            image.save(path)
        sources.append(Source.read(path))
    return sources


def decode(tools, path, args):
    return subprocess.run([tools.ffmpeg, "-v", "error", "-nostdin", "-i", str(path), *args, "pipe:1"],
                          check=True, capture_output=True, timeout=60, creationflags=WINDOW_FLAGS).stdout


@pytest.mark.parametrize("plays,seconds", [(2, 450), (3, 600)])
def test_300_image_finite_repeat_mp4(tools, numbered_images, tmp_path, plays, seconds):
    sequence = edit_segments(numbered_images, range(150, 300), "segment", label="Repeat", repeat=plays)
    settings = Settings(resolution="Original", image_rate="1", fps="30", preset="ultrafast", crf="0")
    output = tmp_path / "segments.mp4"
    converted = export(tools, tuple(sequence), settings, output)
    video = next(item for item in probe(tools, output, count_frames=True)["streams"] if item["codec_type"] == "video")
    assert int(video["nb_read_frames"]) == seconds * 30 == converted.frames
    assert float(video["duration"]) == seconds == converted.seconds
    selected = [0, 4499, 4500, 8999, 9000, converted.frames - 1]
    expr = "+".join(f"eq(n\\,{frame})" for frame in selected)
    pixels = decode(tools, output, ["-vf", f"select={expr}", "-fps_mode", "passthrough",
                                    "-an", "-f", "rawvideo", "-pix_fmt", "gray", "-threads:v", "1"])
    size = 24 * 24
    numbers = [sum((pixels[offset + (bit // 3 * 8 + 4) * 24 + bit % 3 * 8 + 4] > 128) << bit
                   for bit in range(9)) for offset in range(0, len(pixels), size)]
    assert numbers == [1, 150, 151, 300, 151, 300]
    assert not list(tmp_path.glob(".frameforge-*"))


def tone(path, frequency, duration=0.8, pulse=False):
    samples = array("h", (int(26000 * math.sin(2 * math.pi * frequency * index / 8000))
                          if not pulse or 1000 <= index % 4000 < 1500 else 0
                          for index in range(round(duration * 8000))))
    with wave.open(str(path), "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        audio.writeframes(samples.tobytes())


def component(samples, frequency, start, duration=0.05):
    offset, count = int(start * 8000), int(duration * 8000)
    window = samples[offset:offset + count]
    real = sum(value * math.cos(2 * math.pi * frequency * index / 8000) for index, value in enumerate(window))
    imaginary = sum(value * math.sin(2 * math.pi * frequency * index / 8000)
                    for index, value in enumerate(window))
    return math.hypot(real, imaginary) * 2 / count


@pytest.mark.parametrize("container,codec,audio_codec", [("mp4", "H.264", "aac"),
                                                          ("webm", "VP9", "opus"),
                                                          ("avi", "MPEG-4", "pcm_s16le")])
def test_real_two_track_alignment_and_headroom(tools, numbered_images, tmp_path, container, codec, audio_codec):
    music, narration = tmp_path / "music ü.wav", tmp_path / "narration.wav"
    tone(music, 440)
    tone(narration, 880)
    originals = music.read_bytes(), narration.read_bytes()
    out = tmp_path / f"mixed tracks.{container}"
    settings = Settings(format=container, codec=codec, resolution="Original", image_rate="1", fps="10",
                        audio=str(music), audio_start="0.1", audio_end="0.45", audio_loop=True,
                        audio_offset="0.2", audio_fade_in="0.2", audio_fade_out="0.3",
                        narration=str(narration), narration_offset="0.6", narration_start="0.08",
                        narration_end="0.40", narration_volume="3")
    converted = export(tools, numbered_images[:2], settings, out)
    audio = next(item for item in converted.probe_data["streams"] if item["codec_type"] == "audio")
    assert audio["codec_name"] == audio_codec
    assert converted.frames == 20
    samples = array("h", decode(tools, out, ["-vn", "-ac", "1", "-ar", "8000", "-f", "s16le"]))
    assert abs(len(samples) / 8000 - 2) < 0.08
    assert component(samples, 440, 0.05) < 500
    assert component(samples, 440, 0.23) < component(samples, 440, 0.45) * 0.6
    assert component(samples, 880, 0.46) < 500
    assert component(samples, 880, 0.69) > 2500
    assert component(samples, 880, 1.05) < 500
    assert component(samples, 440, 1.30) > 3000
    assert component(samples, 440, 1.92) < component(samples, 440, 1.30) * 0.6
    assert max(abs(value) for value in samples) < 32767
    assert (music.read_bytes(), narration.read_bytes()) == originals


def test_silent_animation_audio_protection_beats_and_audition(tools, numbered_images, tmp_path):
    music = tmp_path / "music.wav"
    tone(music, 440, duration=5, pulse=True)
    settings = Settings(audio=str(music), resolution="Original", fps="10", image_rate="1")
    beats = analyze_beats(tools, tracks_for(settings)[0], Control())
    assert beats.bpm == pytest.approx(120, abs=1)
    assert beats.confidence > 0.95
    stopped = Control()
    stopped.cancel()
    with pytest.raises(Cancelled):
        analyze_beats(tools, tracks_for(settings)[0], stopped)
    audition, start, end = audition_clip(tools, settings, tmp_path, 20, 5, 10, Control())
    assert (start, end) == (5, 20)
    with wave.open(str(audition), "rb") as clip:
        assert clip.getnframes() / clip.getframerate() == pytest.approx(1.5, abs=0.005)
    gif = tmp_path / "silent.gif"
    animation = replace(settings, format="gif", codec="GIF", narration=str(tmp_path / "missing.wav"))
    result = export(tools, numbered_images[:2], animation, gif)
    assert all(item["codec_type"] != "audio" for item in result.probe_data["streams"])
    with pytest.raises(ValueError, match="Narration file is missing"):
        export(tools, numbered_images[:2], replace(settings, narration=animation.narration), tmp_path / "a.mp4")
    with pytest.raises(ValueError, match="audio input"):
        export(tools, numbered_images[:2], replace(animation, narration=str(gif)), gif, overwrite=True)


def test_real_hardware_request_and_bounded_fallback(tools, numbered_images, tmp_path, monkeypatch):
    from frameforge import encoder as engine

    statuses = []
    output = tmp_path / "automatic.mp4"
    result = export(tools, numbered_images[:4], Settings(hardware=True, resolution="360p"), output,
                    progress=statuses.append)
    assert result.frames == 4
    assert result.encoder in {"h264_amf", "libx264"}
    if "h264_amf" in encoders(tools.ffmpeg):
        original = engine.output_command
        attempts = []

        def inject_failure(tools, settings, dimensions, output, codec, duration, **options):
            attempts.append(codec)
            command = original(tools, settings, dimensions, output, codec, duration, **options)
            if codec == "h264_amf":
                command[command.index("-c:v") + 1] = "frameforge_unavailable_test_encoder"
            return command

        monkeypatch.setattr(engine, "output_command", inject_failure)
        statuses.clear()
        fallback = export(tools, numbered_images[:4], Settings(hardware=True, resolution="360p"),
                          tmp_path / "fallback.mp4", progress=statuses.append)
        assert attempts == ["h264_amf", "libx264"]
        assert fallback.frames == result.frames and fallback.seconds == result.seconds
        assert any("h264_amf failed. Retrying in software with libx264" in item.detail for item in statuses)
    assert not list(tmp_path.glob(".frameforge-*"))


def test_crossfade_preview_matches_export_across_segment_boundary(tools, tmp_path):
    black, white = (tmp_path / name for name in ("black.png", "white.png"))
    for path, color in ((black, "black"), (white, "white")):
        with Image.new("RGB", (24, 24), color) as image:
            image.save(path)
    first = replace(Source.read(black), segment=Segment("Intro", "0.4", 2))
    second = Source.read(white)
    sources = (first, second)
    settings = Settings(resolution="Original", fps="10", timing="Frame delay", frame_delay="0.4",
                        transition="Crossfade", transition_duration="0.2", crf="0")
    plan = TimingPlan(sources, settings)
    frame = 6
    index, start, end = plan.at_frame(frame)
    assert (index, start, end) == (0, 4, 8)
    preview = Preview()
    try:
        _, image, error, _ = preview.render((0, first, settings, (24, 24), 0, 0.6, first, (),
                                            (start, end, frame, 10, plan.frames, second)))
        assert image is not None, error
        with image:
            sample = image.getpixel((12, 12))[0]
    finally:
        preview.close()
    output = tmp_path / "crossfade.mp4"
    export(tools, sources, settings, output)
    pixels = decode(tools, output, ["-vf", "select=eq(n\\,6)", "-frames:v", "1", "-an",
                                    "-f", "rawvideo", "-pix_fmt", "gray", "-threads:v", "1"])
    assert sample == pytest.approx(85, abs=1)
    assert pixels[12 * 24 + 12] == pytest.approx(sample, abs=2)


def test_skipped_image_replans_repeat_and_keeps_animation_loop_separate(tools, numbered_images, tmp_path):
    broken = tmp_path / "unreadable.png"
    broken.write_bytes(b"unreadable fixture")
    sources = edit_segments([*numbered_images[:3], Source.read(broken), numbered_images[3]],
                            (2, 3, 4), "segment", label="Repeat", repeat=2)
    settings = Settings(format="gif", codec="GIF", resolution="Original", fps="10", image_rate="10",
                        skip_invalid=True, loop_mode="Finite", loop_count="3")
    assert TimingPlan(sources, settings).count == 8
    statuses = []
    output = tmp_path / "replanned.gif"
    result = export(tools, sources, settings, output, progress=statuses.append)
    assert result.frames == 6
    assert len(result.skipped) == 1
    assert any("6 image occurrences" in status.detail for status in statuses)
    with Image.open(output) as animation:
        assert animation.n_frames == 6
        assert animation.info["loop"] == 3
    assert broken.read_bytes() == b"unreadable fixture"
