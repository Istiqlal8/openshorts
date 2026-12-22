"""Gemini TTS: prebuilt voices, quota fallback across models."""
import base64
import shutil

import pytest

import gemini_tts

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


class _Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body
        self.text = str(body)

    def json(self):
        return self._body


def _audio(seconds=0.5):
    pcm = b"\x00\x00" * int(24000 * seconds)
    return {"candidates": [{"content": {"parts": [{"inlineData": {"data": base64.b64encode(pcm).decode()}}]}}]}


@pytest.fixture
def calls(monkeypatch):
    seen = []
    replies = []

    def post(url, params, json, timeout):
        seen.append((url, json["generationConfig"]["speechConfig"]["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"]))
        return replies.pop(0)

    monkeypatch.setattr(gemini_tts.httpx, "post", post)
    monkeypatch.setenv("GEMINI_TTS_MODELS", "m1,m2")
    return seen, replies


@needs_ffmpeg
def test_synthesize_writes_audio(calls, tmp_path):
    calls[1].append(_Resp(200, _audio()))
    gemini_tts.synthesize("Halo", "k", str(tmp_path / "v.wav"), "Puck")
    assert (tmp_path / "v.wav").stat().st_size > 1000 and calls[0][0][1] == "Puck"


@needs_ffmpeg
def test_quota_on_one_model_falls_through_to_the_next(calls, tmp_path):
    calls[1].extend([_Resp(429, {}), _Resp(200, _audio())])
    gemini_tts.synthesize("Halo", "k", str(tmp_path / "v.wav"))
    assert [u.split("/models/")[1].split(":")[0] for u, _ in calls[0]] == ["m1", "m2"]


def test_other_errors_stop_at_once(calls, tmp_path):
    calls[1].extend([_Resp(400, {}), _Resp(200, _audio())])
    with pytest.raises(gemini_tts.TTSError):
        gemini_tts.synthesize("Halo", "k", str(tmp_path / "v.wav"))


def test_unknown_voice_falls_back_to_kore():
    assert gemini_tts.voice_or_default("Rachel") == "Kore"


def test_voice_list_has_gender_labels():
    assert {v["labels"]["gender"] for v in gemini_tts.voice_list()} == {"female", "male"}


def test_member_voice_wins_over_the_server_default(monkeypatch):
    import tts_voice
    monkeypatch.setattr(tts_voice.member_keys, "for_request", lambda req, name: "Puck")
    monkeypatch.setenv("GEMINI_TTS_VOICE", "Charon")
    assert tts_voice.for_request(None) == "Puck"


def test_server_default_when_the_member_has_none(monkeypatch):
    import tts_voice
    monkeypatch.setattr(tts_voice.member_keys, "for_request", lambda req, name: None)
    monkeypatch.setenv("GEMINI_TTS_VOICE", "Charon")
    assert tts_voice.for_request(None) == "Charon"
