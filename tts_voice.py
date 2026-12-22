"""Which Gemini voice speaks for the caller: their Settings choice, else the server's."""
import os

import gemini_tts
import member_keys


def for_request(request):
    chosen = member_keys.for_request(request, "tts_voice") or os.environ.get("GEMINI_TTS_VOICE")
    return gemini_tts.voice_or_default(chosen)
