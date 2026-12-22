"""/api/tts/voices: the Gemini voices a member can pick in Settings."""
from fastapi import APIRouter, Request

import gemini_tts
import tts_voice

router = APIRouter()


@router.get("/api/tts/voices")
async def voices(request: Request):
    return {"voices": gemini_tts.voice_list(), "current": tts_voice.for_request(request)}
