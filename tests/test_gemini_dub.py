"""Gemini dubbing: translate the speech, re-voice it, mix over the original."""
import shutil
import subprocess

import pytest

import gemini_dub

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def test_tempo_fits_the_voice_into_the_clip():
    assert gemini_dub.tempo_for(12, 10) == pytest.approx(1.2)


def test_tempo_is_bounded_so_it_stays_human():
    assert (gemini_dub.tempo_for(30, 10), gemini_dub.tempo_for(2, 10)) == (1.35, 0.8)


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "clip.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=10:d=2",
                    "-f", "lavfi", "-i", "sine=f=440:d=2", "-c:v", "libx264", "-preset", "ultrafast",
                    "-c:a", "aac", "-shortest", str(path)], check=True)
    return str(path)


@needs_ffmpeg
def test_dub_keeps_the_clip_length_with_the_new_voice(clip, tmp_path, monkeypatch):
    seen = {}

    def fake_translate(audio, language, seconds, key):
        seen["language"] = language
        return "Hello there"

    def fake_tts(text, key, out, voice):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=3", out], check=True)
        return out

    monkeypatch.setattr(gemini_dub, "translate_speech", fake_translate)
    monkeypatch.setattr(gemini_dub.gemini_tts, "synthesize", fake_tts)
    out = gemini_dub.dub(clip, str(tmp_path / "out.mp4"), "English", "k", "Kore")
    assert (seen["language"], round(gemini_dub.probe(out)["duration"])) == ("English", 2)


@needs_ffmpeg
def test_silent_clip_is_refused(tmp_path):
    path = tmp_path / "silent.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=10:d=1",
                    "-c:v", "libx264", "-preset", "ultrafast", str(path)], check=True)
    with pytest.raises(gemini_dub.DubError):
        gemini_dub.dub(str(path), str(tmp_path / "o.mp4"), "English", "k", "Kore")
