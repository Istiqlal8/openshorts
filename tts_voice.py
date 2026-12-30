"""Which Gemini voice speaks for the caller: their Settings choice, else the server's."""
import os

import gemini_tts
import member_keys


def _voice(chosen):
    return gemini_tts.voice_or_default(chosen or os.environ.get("GEMINI_TTS_VOICE"))


def for_request(request):
    return _voice(member_keys.for_request(request, "tts_voice"))


def for_member(email):
    """The same choice outside a request: a job rendering for its owner."""
    return _voice(member_keys.get(email)[1].get("tts_voice") if email else None)
