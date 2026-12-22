"""Translate a clip's speech with Gemini: listen, translate, re-voice, mix.

The self-host replacement for ElevenLabs dubbing. Two Gemini calls per clip
(one hears the audio and writes the translation, one speaks it), so the
free-tier TTS quota goes to clips, not to sentences. There is no voice
separation: the original track stays underneath at a low level, keeping music
and room sound, and the new voice is time-stretched (within limits) to the
clip's length.
"""
import os
import subprocess
import tempfile

from google import genai
from google.genai import types as genai_types

import gemini_tts
from product_videos import probe

DUCK = 0.12             # original track under the new voice
TEMPO_RANGE = (0.8, 1.35)

PROMPT = (
    "Listen to the speech in this audio. Translate what is said into {language}. "
    "Write only the words a voice actor will speak: natural, spoken {language}, "
    "short enough to say in about {seconds:.0f} seconds. No notes, labels, or quotes."
)


class DubError(Exception):
    pass


def _speech_mp3(video_path, out_path):
    result = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video_path, "-vn", "-ac", "1",
                             "-ar", "16000", "-b:a", "48k", out_path], capture_output=True, text=True)
    if result.returncode != 0:
        raise DubError("This clip has no sound to translate.")
    return out_path


def translate_speech(audio_path, language, seconds, api_key):
    """What the clip says, translated into ``language`` (its English name)."""
    client = genai.Client(api_key=api_key)
    with open(audio_path, "rb") as f:
        audio = genai_types.Part.from_bytes(data=f.read(), mime_type="audio/mpeg")
    response = client.models.generate_content(
        model=os.environ.get("GEMINI_MODEL") or "gemini-3.1-flash-lite",
        contents=[audio, PROMPT.format(language=language, seconds=seconds)])
    text = (response.text or "").strip()
    if not text:
        raise DubError("Gemini heard no speech in this clip.")
    return text


def tempo_for(voice_seconds, clip_seconds):
    """atempo that fits the voice into the clip, bounded so it still sounds human."""
    if clip_seconds <= 0:
        return 1.0
    low, high = TEMPO_RANGE
    return min(high, max(low, voice_seconds / clip_seconds))


def _mix(video_path, voice_path, tempo, out_path):
    graph = (f"[0:a]volume={DUCK}[bed];[1:a]atempo={tempo:.3f},apad[vo];"
             "[bed][vo]amix=inputs=2:duration=first:normalize=0[a]")
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", video_path, "-i", voice_path, "-filter_complex", graph,
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", out_path], capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise DubError(f"Could not mix the new voice: {result.stderr[-300:]}")


def dub(video_path, out_path, language, api_key, voice):
    """Write ``video_path`` re-voiced in ``language`` to ``out_path``."""
    info = probe(video_path)
    if not info:
        raise DubError("The clip could not be read.")
    if not info["has_audio"]:
        raise DubError("This clip has no sound to translate.")
    with tempfile.TemporaryDirectory() as tmp:
        speech = _speech_mp3(video_path, os.path.join(tmp, "speech.mp3"))
        text = translate_speech(speech, language, info["duration"], api_key)
        voice_path = gemini_tts.synthesize(text, api_key, os.path.join(tmp, "voice.wav"), voice)
        tempo = tempo_for(probe_audio_seconds(voice_path), info["duration"])
        _mix(video_path, voice_path, tempo, out_path)
    return out_path


def probe_audio_seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0
