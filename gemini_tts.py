"""Text to speech with Gemini's prebuilt voices (Kore, Puck, ...).

Replaces ElevenLabs on self-host: one Gemini key does clip detection and the
voice. The free tier allows only a few requests per model per day, so a 429
on one model falls through to the next in GEMINI_TTS_MODELS.
"""
import base64
import os
import subprocess
import tempfile

import httpx

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODELS = "gemini-3.8-flash-tts,gemini-3.8-flash-lite-tts,gemini-2.5-flash-preview-tts"
DEFAULT_VOICE = "Kore"
MAX_CHARS = 4000

# name -> (gender, character), from Google's voice list.
VOICES = {
    "Kore": ("female", "firm"), "Zephyr": ("female", "bright"), "Leda": ("female", "youthful"),
    "Aoede": ("female", "breezy"), "Callirrhoe": ("female", "easy-going"), "Autonoe": ("female", "bright"),
    "Despina": ("female", "smooth"), "Erinome": ("female", "clear"), "Laomedeia": ("female", "upbeat"),
    "Achernar": ("female", "soft"), "Gacrux": ("female", "mature"), "Pulcherrima": ("female", "forward"),
    "Vindemiatrix": ("female", "gentle"), "Sulafat": ("female", "warm"),
    "Puck": ("male", "upbeat"), "Charon": ("male", "informative"), "Fenrir": ("male", "excitable"),
    "Orus": ("male", "firm"), "Enceladus": ("male", "breathy"), "Iapetus": ("male", "clear"),
    "Umbriel": ("male", "easy-going"), "Algieba": ("male", "smooth"), "Algenib": ("male", "gravelly"),
    "Rasalgethi": ("male", "informative"), "Alnilam": ("male", "firm"), "Schedar": ("male", "even"),
    "Achird": ("male", "friendly"), "Zubenelgenubi": ("male", "casual"), "Sadachbia": ("male", "lively"),
    "Sadaltager": ("male", "knowledgeable"),
}


class TTSError(Exception):
    pass


def voice_or_default(name):
    return name if name in VOICES else DEFAULT_VOICE


def voice_list():
    """[{voice_id, name, labels: {gender, description}}], the shape AI Shorts lists."""
    return [{"voice_id": n, "name": n, "labels": {"gender": g, "description": d}}
            for n, (g, d) in VOICES.items()]


def _models():
    return [m.strip() for m in os.environ.get("GEMINI_TTS_MODELS", DEFAULT_MODELS).split(",") if m.strip()]


def _request(model, text, voice, api_key):
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    resp = httpx.post(API.format(model=model), params={"key": api_key}, json=body, timeout=180)
    if resp.status_code != 200:
        return resp.status_code, resp.text[:300]
    try:
        part = resp.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
        return 200, base64.b64decode(part["data"])
    except (KeyError, IndexError, ValueError):
        return 502, "Gemini returned no audio."


def _pcm(text, voice, api_key):
    """Raw 24 kHz mono s16le PCM, trying each model until one has quota."""
    last = "no TTS model configured"
    for model in _models():
        status, result = _request(model, text, voice, api_key)
        if status == 200:
            return result
        last = f"{model}: {status} {result}"
        if status not in (429, 404, 503):
            break
    raise TTSError(f"Gemini voice failed ({last}).")


def synthesize(text, api_key, out_path, voice=DEFAULT_VOICE):
    """Write ``text`` spoken by ``voice`` to ``out_path`` (format from its extension)."""
    text = (text or "").strip()
    if not text:
        raise TTSError("Nothing to say.")
    if not api_key:
        raise TTSError("A Gemini API key is needed for the voice.")
    pcm = _pcm(text[:MAX_CHARS], voice_or_default(voice), api_key)
    with tempfile.NamedTemporaryFile(suffix=".pcm", delete=False) as raw:
        raw.write(pcm)
    try:
        result = subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", "24000", "-ac", "1",
             "-i", raw.name, out_path], capture_output=True, text=True, timeout=120)
    finally:
        os.remove(raw.name)
    if result.returncode != 0:
        raise TTSError(f"Could not encode the voice: {result.stderr[-200:]}")
    return out_path
