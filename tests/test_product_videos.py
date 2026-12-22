"""Product-video library and clip + product rendering (product_videos.py)."""
import os
import shutil
import subprocess

import pytest

import product_videos as pv

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def _make_video(path, size, seconds, audio):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={size}:r=30:d={seconds}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=f=440:d={seconds}", "-shortest", "-c:a", "aac"]
    subprocess.run(cmd + ["-c:v", "libx264", "-preset", "ultrafast", str(path)], check=True)
    return str(path)


@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.setattr(pv, "PRODUCTS_DIR", str(tmp_path / "products"))
    monkeypatch.setenv("X264_PRESET", "ultrafast")
    return tmp_path


@pytest.fixture
def clip(library):
    return _make_video(library / "clip.mp4", "360x640", 2, audio=True)


@pytest.fixture
def product(library):
    return pv.add_product("Buku", _make_video(library / "up.mp4", "320x180", 1, audio=False))


@needs_ffmpeg
def test_add_product_moves_the_upload_into_the_library(library, product):
    assert os.path.exists(pv.video_path(product)) and not os.path.exists(library / "up.mp4")


@needs_ffmpeg
def test_list_products_returns_the_added_product(product):
    assert [p["id"] for p in pv.list_products()] == [product["id"]]


def test_add_product_refuses_a_file_that_is_not_a_video(library):
    junk = library / "junk.mp4"
    junk.write_text("not a video")
    with pytest.raises(pv.ProductError):
        pv.add_product("x", str(junk))


@needs_ffmpeg
def test_delete_product_removes_the_row_and_the_file(product):
    assert pv.delete_product(product["id"]) and not os.path.exists(pv.video_path(product))


def test_delete_unknown_product_is_false(library):
    assert pv.delete_product("nope") is False


@needs_ffmpeg
def test_end_layout_appends_the_product_after_the_clip(library, clip, product):
    out = pv.render(clip, product, "end", str(library / "end.mp4"))
    info = pv.probe(out)
    assert (info["width"], info["height"], round(info["duration"])) == (360, 640, 3)


@needs_ffmpeg
def test_stack_layout_keeps_the_clip_duration_and_size(library, clip, product):
    out = pv.render(clip, product, "stack", str(library / "stack.mp4"))
    info = pv.probe(out)
    assert (info["width"], info["height"], round(info["duration"])) == (360, 640, 2)


@needs_ffmpeg
def test_render_reuses_a_file_newer_than_both_inputs(library, clip, product):
    out = pv.render(clip, product, "end", str(library / "end.mp4"))
    before = os.path.getmtime(out)
    pv.render(clip, product, "end", out)
    assert os.path.getmtime(out) == before


@needs_ffmpeg
def test_render_refuses_an_unknown_layout(library, clip, product):
    with pytest.raises(pv.ProductError, match="layout"):
        pv.render(clip, product, "side", str(library / "x.mp4"))


@needs_ffmpeg
def test_render_refuses_a_product_whose_file_is_gone(library, clip, product):
    os.remove(pv.video_path(product))
    with pytest.raises(pv.ProductError, match="missing"):
        pv.render(clip, product, "end", str(library / "x.mp4"))


def _graph_order(graph):
    return graph.split("vstack")[0][-6:]


def test_top_layout_puts_the_product_above_the_clip():
    info = {"width": 360, "height": 640, "fps": 30, "has_audio": True, "duration": 2}
    assert (_graph_order(pv._stack_graph(info, True)), _graph_order(pv._stack_graph(info))) == ("[p][c]", "[c][p]")


def test_choice_rejects_a_missing_product(library):
    with pytest.raises(pv.ProductError):
        pv.choice("nope", "end")


def test_choice_rejects_an_unknown_layout(library):
    with pytest.raises(pv.ProductError):
        pv.choice("nope", "sideways")


@needs_ffmpeg
def test_top_layout_keeps_the_clip_duration_and_size(library, clip, product):
    info = pv.probe(pv.render(clip, product, "top", str(library / "top.mp4")))
    assert (info["width"], info["height"], round(info["duration"])) == (360, 640, 2)


def _has_libass():
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return " subtitles " in out


@needs_ffmpeg
def test_update_product_sets_the_script(product):
    pv.update_product(product["id"], script="  Beli sekarang  ")
    assert pv.get_product(product["id"])["script"] == "Beli sekarang"


def test_update_unknown_product_is_none(library):
    assert pv.update_product("nope", name="x") is None


@needs_ffmpeg
@pytest.mark.skipif(shutil.which("ffmpeg") and not _has_libass(), reason="ffmpeg without libass")
def test_voiceover_stretches_the_product_segment_to_the_voice(library, clip, product):
    import product_voiceover
    voice = str(library / "vo.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=3", voice], check=True)
    subs = product_voiceover.subtitles("Beli buku ini sekarang juga ya", 3, 360, 640, str(library / "s.ass"))
    out = pv.render(clip, product, "end", str(library / "vo.mp4"),
                    {"audio": voice, "subs": subs, "seconds": 3})
    assert round(pv.probe(out)["duration"]) == 6   # 2 s clip + 3 s voice + 0.5 s tail
