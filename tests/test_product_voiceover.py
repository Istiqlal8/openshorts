"""Product voice-over: one synthesis per (script, voice), subtitles in its rhythm."""
import pytest

import product_videos
import product_voiceover as pvo


@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.setattr(product_videos, "PRODUCTS_DIR", str(tmp_path))
    return tmp_path


def test_voice_is_synthesized_once_per_script_and_voice(library, monkeypatch):
    calls = []

    def synth(text, key, out, voice):
        calls.append(voice)
        open(out, "wb").write(b"x")

    monkeypatch.setattr(pvo.gemini_tts, "synthesize", synth)
    product = {"id": "p1", "script": "Beli sekarang"}
    pvo.voice_file(product, "Kore", "k")
    pvo.voice_file(product, "Kore", "k")
    pvo.voice_file(product, "Puck", "k")
    assert calls == ["Kore", "Puck"]


def test_subtitle_lines_cover_the_whole_voice(tmp_path):
    path = pvo.subtitles("satu dua tiga empat lima enam", 6, 1080, 1920, str(tmp_path / "s.ass"))
    events = [line for line in open(path).read().splitlines() if line.startswith("Dialogue")]
    assert (len(events), events[-1].split(",")[2]) == (2, "0:00:06.00")


def test_braces_cannot_inject_ass_overrides(tmp_path):
    path = pvo.subtitles("diskon {\\b1} besar", 2, 1080, 1920, str(tmp_path / "s.ass"))
    assert "{" not in open(path).read().split("[Events]")[1]
