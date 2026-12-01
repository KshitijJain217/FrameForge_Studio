from dataclasses import replace
import io
import os
from pathlib import Path
import sys
from threading import Event, Thread
import time
import wave

from PIL import Image
import pytest

from frameforge.encoder import (Cancelled, Control, Result, execute, export,
                                prepare_sources, read_progress, stream_frames)
from frameforge.ffmpeg import (Tools, audio_arguments, capture, encoder_candidates, encoders, output_command,
                               palette_command, probe, tool_pair, webp_structure)
from frameforge.images import InvalidImage, render_source
from frameforge.jobs import Job, Jobs
from frameforge.media import Source
from frameforge.model import Settings, estimate
from frameforge.resources import sample


@pytest.fixture
def frames(tmp_path):
    paths = []
    for index, (mode, extension, size, color) in enumerate([
        ("RGB", "png", (96, 48), "red"), ("RGB", "jpg", (48, 80), "blue"),
        ("RGBA", "webp", (65, 65), (0, 255, 0, 128)), ("RGB", "bmp", (50, 50), "white"),
    ]):
        path = tmp_path / f"画面 {index}.{extension}"
        with Image.new(mode, size, color) as image:
            image.save(path)
        paths.append(Source.read(path))
    return paths


def test_transform_rotation_letterbox_and_transparency(frames):
    settings = Settings(resize="Fit", background="#ff00ff", rotation="90")
    with render_source(frames[0], settings, (80, 80)) as image:
        assert image.size == (80, 80)
        assert image.getpixel((0, 0)) == (255, 0, 255)
        assert image.getpixel((40, 40)) == (255, 0, 0)
    with render_source(frames[2], replace(settings, transparency=True), (80, 80)) as image:
        assert image.mode == "RGBA"
    with render_source(frames[0], replace(settings, grayscale=True), (80, 80)) as image:
        red, green, blue = image.getpixel((40, 40))
        assert red == green == blue


def test_bad_images_and_explicit_skipping(frames, tmp_path):
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"invalid")
    items = [Source.read(broken), *frames]
    with pytest.raises(InvalidImage):
        prepare_sources(items, Settings(), Control(), lambda *args: None)
    valid, skipped, size, index = prepare_sources(items, Settings(skip_invalid=True),
                                                  Control(), lambda *args: None)
    assert valid == frames
    assert len(skipped) == 1 and index == 0 and size == (1920, 1080)


def test_command_generation_and_fallback(tmp_path):
    tools = Tools("ffmpeg.exe", "ffprobe.exe")
    settings = Settings(hardware=True, fps="30000/1001")
    assert encoder_candidates(settings, {"h264_amf", "libx264"}) == ["h264_amf", "libx264"]
    assert encoder_candidates(settings, {"mpeg4"}) == ["mpeg4"]
    with pytest.raises(RuntimeError):
        encoder_candidates(settings, {"gif"})
    args = output_command(tools, settings, (96, 96), tmp_path / "画面 name.mp4",
                          "libx264", 2.0)
    assert "30000/1001" in args and "pipe:0" in args and args[-1].endswith("画面 name.mp4")
    assert args[args.index("-threads:v") + 1] == "3"
    gif = Settings(format="gif", codec="GIF", loop_mode="No loop")
    args = output_command(tools, gif, (96, 96), tmp_path / "a.gif", "gif", 1,
                          palette=tmp_path / "palette.png")
    assert args[args.index("-loop") + 1] == "-1"
    assert any("paletteuse" in arg for arg in args)
    assert any("palettegen" in arg for arg in palette_command(
        tools, gif, (96, 96), tmp_path / "palette.png", 1000))
    with pytest.raises(ValueError):
        Settings(format="gif", codec="H.264").validate()


def test_frame_streaming_and_progress(frames, tmp_path):
    settings = Settings(
        fps="10", image_rate="5", motion="Ken Burns", transition="Crossfade",
        overlay_mode="Frame number", fade_out="0.1")
    count, _ = estimate(frames, settings)
    sink = io.BytesIO()
    stages = []
    stream_frames(sink, {}, settings, frames, (64, 64), count, "Encoding",
                  lambda *args, **kwargs: stages.append(args), Control(), tmp_path / "test", 0, 1)
    assert len(sink.getvalue()) == 64 * 64 * 3 * count
    assert stages[-1][:4] == ("Encoding", 1, 4, 4)


def test_audio_short_source_fades_before_padding(tmp_path):
    audio_in, audio_out = audio_arguments(Settings(audio_fade_out="0.5"),
                                          tmp_path / "background.wav", 5, False, 1.25)
    assert "-protocol_whitelist" in audio_in
    chain = audio_out[audio_out.index("-af") + 1]
    assert "afade=t=out:st=0.750000000:d=0.500000000" in chain
    assert chain.endswith("apad,atrim=duration=5.000000000")


def test_process_cancel_while_pipe_is_blocked():
    control = Control()
    feeding = Event()
    errors = []

    def write_forever(pipe, _state):
        feeding.set()
        while True:
            pipe.write(b"x" * (256 * 1024))

    def work():
        try:
            execute([sys.executable, "-c", "import time; time.sleep(30)"],
                    Settings(), control, write_forever)
        except Exception as error:
            errors.append(error)

    thread = Thread(target=work, daemon=True)
    thread.start()
    assert feeding.wait(5)
    control.cancel()
    thread.join(8)
    assert not thread.is_alive()
    assert len(errors) == 1 and isinstance(errors[0], Cancelled)
    assert control.pid is None


def test_progress_parser_and_resource_monitor(tmp_path):
    data = {}
    read_progress(io.BytesIO(b"fps=12.5\nspeed=0.95x\nframe=5\nprogress=continue\n"), data)
    assert data == {"fps": "12.5", "speed": "0.95x", "frame": "5"}
    usage = sample(tmp_path)
    assert usage.disk > 0
    assert usage.app_rss is None or usage.app_rss > 0


def test_no_overwrite_and_cancelled_publication(tmp_path):
    source, output = tmp_path / "stage.mp4", tmp_path / "user.mp4"
    source.write_bytes(b"new")
    output.write_bytes(b"old")
    control = Control()
    with pytest.raises(FileExistsError):
        control.publish(source, output, overwrite=False)
    control.cancel()
    with pytest.raises(Cancelled):
        control.publish(source, output, overwrite=True)
    assert output.read_bytes() == b"old"
    assert source.read_bytes() == b"new"


def test_batch_retry_and_cancel(tmp_path):
    counts = {}

    def runner(tools, sources, settings, path, **kwargs):
        counts[path] = counts.get(path, 0) + 1
        if path.name == "fail.mp4" and counts[path] < 2:
            raise RuntimeError("Temporary failure")
        return Result(path, "test", 1, 1 / 30, (), {})

    def wait_for(queue, states):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            if [row[1] for row in queue.snapshot()] == states:
                return
            time.sleep(0.01)
        pytest.fail(str(queue.snapshot()))

    queue = Jobs(runner)
    try:
        queue.add([Job((), Settings(), tmp_path / name, Tools("", ""))
                   for name in ("fail.mp4", "success.mp4")])
        wait_for(queue, ["Failed", "Completed"])
        queue.retry(0)
        wait_for(queue, ["Completed", "Completed"])
    finally:
        queue.close()
        queue.thread.join(5)


def test_staged_export_with_a_real_subprocess(monkeypatch, frames, tmp_path):
    from frameforge import encoder

    saved_bytes = [item.path.read_bytes() for item in frames]
    mock_program = (
        "import pathlib,sys; data=sys.stdin.buffer.read(); "
        "pathlib.Path(sys.argv[1]).write_bytes(b'test-mux-' + str(len(data)).encode())"
    )
    monkeypatch.setattr(encoder, "encoders", lambda *_: {"libx264"})
    monkeypatch.setattr(encoder, "output_command", lambda *args, **kwargs: [
        sys.executable, "-c", mock_program, str(args[3])])
    monkeypatch.setattr(encoder, "verify", lambda _, path, *args: {"data": path.read_bytes()})
    settings = Settings(resolution="Custom", width="24", height="24")
    tools = Tools(sys.executable, sys.executable)
    output = tmp_path / "unicode 名称.mp4"
    result = export(tools, frames, settings, output)
    assert output.read_bytes() == b"test-mux-6912"
    assert result.frames == 4

    def reject(*_):
        raise RuntimeError("Invalid staged file")

    monkeypatch.setattr(encoder, "verify", reject)
    with pytest.raises(RuntimeError, match="Invalid staged file"):
        export(tools, frames, settings, output, overwrite=True)
    assert output.read_bytes() == b"test-mux-6912"
    assert [item.path.read_bytes() for item in frames] == saved_bytes
    assert not list(tmp_path.glob(".frameforge-*"))


@pytest.fixture
def full_ffmpeg():
    try:
        return tool_pair(os.environ.get("FRAMEFORGE_FFMPEG", ""))
    except FileNotFoundError as error:
        pytest.skip(str(error))


@pytest.mark.parametrize(("format_name", "codec"), [
    ("mp4", "H.264"), ("mp4", "H.265"), ("avi", "MPEG-4"), ("mov", "H.264"),
    ("mkv", "H.264"), ("webm", "VP9"), ("gif", "GIF"), ("webp", "WebP"),
    ("apng", "APNG"),
])
def test_real_media(full_ffmpeg, frames, tmp_path, format_name, codec):
    settings = Settings(format=format_name, codec=codec, fps="10", image_rate="5",
                        resolution="Custom", width="96", height="80",
                        loop_mode="Finite", loop_count="3", mode="Eco")
    try:
        encoder_candidates(settings, encoders(full_ffmpeg.ffmpeg))
    except RuntimeError as error:
        pytest.skip(str(error))
    output = tmp_path / f"结果 & media.{format_name}"
    result = export(full_ffmpeg, frames, settings, output)
    assert result.frames == 8
    assert output.stat().st_size > 0
    assert not list(tmp_path.glob(".frameforge-*"))
    if format_name in {"gif", "webp", "apng"}:
        with Image.open(output) as image:
            assert image.is_animated and image.info.get("loop") == 3
            image.seek(image.n_frames - 1)
            image.load()
        if format_name == "webp":
            assert webp_structure(output)["duration"] == pytest.approx(0.8, abs=0.11)
    else:
        data = probe(full_ffmpeg, output, count_frames=True)
        stream = next(stream for stream in data["streams"] if stream["codec_type"] == "video")
        assert stream["nb_read_frames"] == "8"
        assert float(data["format"]["duration"]) == pytest.approx(0.8, abs=0.1)
        capture([full_ffmpeg.ffmpeg, "-v", "error", "-xerror", "-i", str(output),
                 "-f", "null", "-"])


def test_real_audio_loop_and_cancel_cleanup(full_ffmpeg, frames, tmp_path):
    sound = tmp_path / "audio source.wav"
    with wave.open(str(sound), "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(b"\x00\x00" * 3200)
    settings = Settings(resolution="360p", audio=str(sound), audio_loop=True,
                        audio_start="0.025", audio_end="0.12", frame_delay="0.2",
                        timing="Frame delay")
    output = tmp_path / "with audio.mp4"
    result = export(full_ffmpeg, frames, settings, output)
    assert any(stream["codec_type"] == "audio" for stream in result.probe_data["streams"])
    existing = output.read_bytes()
    control = Control()

    def cancel(progress):
        if progress.stage == "Verifying output":
            control.cancel()

    with pytest.raises(Cancelled):
        export(full_ffmpeg, frames, settings, output, progress=cancel,
               control=control, overwrite=True)
    assert output.read_bytes() == existing
    assert not list(tmp_path.glob(".frameforge-*"))
