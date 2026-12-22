"""/api/me/keys: the signed-in member's own API keys (self-host team login)."""
import os
from typing import Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

import member_keys
import team_identity

router = APIRouter()


class KeysUpdate(BaseModel):
    gemini: Optional[str] = None
    zernio: Optional[str] = None
    zernio_profile: Optional[str] = None
    groq: Optional[str] = None
    tts_voice: Optional[str] = None


def _member(request):
    """The caller's email, or None when keys stay in the browser."""
    if os.environ.get("BILLING_ENABLED", "").lower() in ("1", "true", "yes"):
        raise HTTPException(status_code=404, detail="Not found")
    if not (team_identity.enabled() and member_keys.enabled()):
        return None
    email = team_identity.member_email(request)
    if not email:
        raise HTTPException(status_code=401, detail="Sign in through the team login first.")
    return email


def _view(email, stored_keys):
    stored, keys = stored_keys
    return {"enabled": True, "email": email, "stored": stored, "keys": keys}


@router.get("/api/me/keys")
async def my_keys(request: Request):
    email = _member(request)
    if email is None:
        return {"enabled": False}
    return _view(email, member_keys.get(email))


@router.put("/api/me/keys")
async def save_my_keys(body: KeysUpdate, request: Request):
    email = _member(request)
    if email is None:
        raise HTTPException(status_code=409, detail="Keys are kept in the browser on this server.")
    return _view(email, member_keys.put(email, body.model_dump(exclude_none=True)))
