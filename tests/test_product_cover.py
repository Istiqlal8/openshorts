"""The "cover" product layout: product over the picture, clip audio, captions on top."""
import os
import shutil
import subprocess

import pytest

import product_cover
import product_videos as pv

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def _solid(path, colour, seconds, audio):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=360x640:r=30:d={seconds}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=f=440:d={seconds}", "-c:a", "aac"]
    subprocess.run(cmd + ["-c:v", "libx264", "-preset", "ultrafast", str(path)], check=True)
    return str(path)


@pytest.fixture
def media(tmp_path, monkeypatch):
    monkeypatch.setattr(pv, "PRODUCTS_DIR", str(tmp_path / "products"))
    monkeypatch.setenv("X264_PRESET", "ultrafast")
    product = pv.add_product("Buku", _solid(tmp_path / "up.mp4", "blue", 1, audio=False))
    return _solid(tmp_path / "clip.mp4", "red", 3, audio=True), product, tmp_path


def _pixel(path, second):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", path, "-frames:v", "1",
                          "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return "red" if raw[0] > raw[2] else "blue"


@needs_ffmpeg
def test_product_covers_the_picture_from_a_third_to_the_end(media):
    clip, product, tmp = media
    out = pv.render(clip, product, "cover", str(tmp / "out.mp4"))
    assert [_pixel(out, s) for s in (0.5, 1.2, 2.8)] == ["red", "blue", "blue"]


@needs_ffmpeg
def test_cover_keeps_the_clip_length_and_audio(media):
    clip, product, tmp = media
    info = pv.probe(pv.render(clip, product, "cover", str(tmp / "out.mp4")))
    assert (round(info["duration"]), info["has_audio"]) == (3, True)


@needs_ffmpeg
def test_render_captioned_delivers_the_captioned_file(media):
    clip, product, tmp = media

    def recaption(path, duration):
        return shutil.copy(path, tmp / "subtitled.mp4")
    out = product_cover.render_captioned(clip, product, str(tmp / "out.mp4"), recaption)
    assert os.path.exists(out) and not list(tmp.glob("cover_*"))


@needs_ffmpeg
def test_render_captioned_without_captions_is_none(media):
    clip, product, tmp = media
    out = product_cover.render_captioned(clip, product, str(tmp / "out.mp4"), lambda p, d: None)
    assert out is None and not list(tmp.glob("cover_*"))


def test_visible_layout_drops_what_the_product_hides():
    ranges = [{"start": 0, "end": 20, "layout": "split"}, {"start": 20, "end": 30, "layout": "split"}]
    assert product_cover.visible_layout(ranges, 30) == [{"start": 0.0, "end": 10.0, "layout": "split"}]
