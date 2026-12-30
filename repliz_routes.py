"""/api/repliz: connect the team's Repliz account (self-host team login)."""
import asyncio
import os
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

import member_keys
import repliz_social
import team_identity

router = APIRouter()


class Keys(BaseModel):
    access_key: str = Field(min_length=1, max_length=member_keys.MAX_LEN)
    secret_key: str = Field(min_length=1, max_length=member_keys.MAX_LEN)


class NewAccount(BaseModel):
    platform: Literal["tiktok", "instagram", "youtube"]


def _require_member(request):
    if os.environ.get("BILLING_ENABLED", "").lower() in ("1", "true", "yes"):
        raise HTTPException(status_code=404, detail="Not found")
    if not (team_identity.enabled() and member_keys.enabled()):
        raise HTTPException(status_code=409, detail="Repliz needs the team login on this server.")
    if not team_identity.member_email(request):
        raise HTTPException(status_code=401, detail="Sign in through the team login first.")


async def _ask(fn, *args):
    try:
        return await asyncio.to_thread(fn, *args)
    except repliz_social.ReplizError as e:
        code = 400 if e.status_code in (401, 403) else e.status_code
        raise HTTPException(status_code=code, detail=e.message)


@router.get("/api/repliz")
async def repliz_state(request: Request):
    _require_member(request)
    auth = repliz_social.team_auth()
    return {"connected": bool(auth), "accounts": await _ask(repliz_social.profiles, auth) if auth else []}


@router.put("/api/repliz")
async def connect_repliz(body: Keys, request: Request):
    """Store the keys only after Repliz accepted them."""
    _require_member(request)
    auth = (body.access_key.strip(), body.secret_key.strip())
    accounts = await _ask(repliz_social.profiles, auth)
    member_keys.put(repliz_social.TEAM, {"repliz_key": auth[0], "repliz_secret": auth[1]})
    return {"connected": True, "accounts": accounts}


@router.post("/api/repliz/link")
async def link_account(body: NewAccount, request: Request):
    """The page that adds a social account to the team's Repliz."""
    _require_member(request)
    auth = repliz_social.team_auth()
    if not auth:
        raise HTTPException(status_code=400, detail="Connect Repliz first.")
    return {"url": await _ask(repliz_social.connect_url, auth, body.platform)}


@router.delete("/api/repliz")
async def disconnect_repliz(request: Request):
    _require_member(request)
    member_keys.put(repliz_social.TEAM, {"repliz_key": "", "repliz_secret": ""})
    return {"connected": False, "accounts": []}
