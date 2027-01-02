"""/api/repliz: connect the team's Repliz account (self-host team login)."""
import asyncio
import os
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import AwareDatetime, BaseModel, Field

import clip_posts
import member_keys
import repliz_music
import repliz_schedule
import repliz_social
import report_access
import team_identity

router = APIRouter()
OUTPUT_DIR = "output"


class Keys(BaseModel):
    access_key: str = Field(min_length=1, max_length=member_keys.MAX_LEN)
    secret_key: str = Field(min_length=1, max_length=member_keys.MAX_LEN)


class Edit(BaseModel):
    at: AwareDatetime
    text: str | None = Field(None, max_length=10000)


def _require_member(request):
    if os.environ.get("BILLING_ENABLED", "").lower() in ("1", "true", "yes"):
        raise HTTPException(status_code=404, detail="Not found")
    if not (team_identity.enabled() and member_keys.enabled()):
        raise HTTPException(status_code=409, detail="Repliz needs the team login on this server.")
    email = team_identity.member_email(request)
    if not email:
        raise HTTPException(status_code=401, detail="Sign in through the team login first.")
    return email


def _require_auth():
    auth = repliz_social.team_auth()
    if not auth:
        raise HTTPException(status_code=400, detail="Connect Repliz first.")
    return auth


def _disconnected():
    """``saved``: the keys are still here, so one click connects again."""
    return {"connected": False, "saved": bool(repliz_social.saved_auth()), "accounts": [], "unassigned": []}


async def _ask(fn, *args):
    try:
        return await asyncio.to_thread(fn, *args)
    except repliz_social.ReplizError as e:
        code = 400 if e.status_code in (401, 403) else e.status_code
        raise HTTPException(status_code=code, detail=e.message)


@router.get("/api/repliz")
async def repliz_state(request: Request):
    email = _require_member(request)
    auth = repliz_social.team_auth()
    if not auth:
        return _disconnected()
    return {"connected": True, **await _ask(repliz_social.overview, auth, email)}


@router.put("/api/repliz")
async def connect_repliz(body: Keys, request: Request):
    """Store the keys only after Repliz accepted them."""
    email = _require_member(request)
    auth = (body.access_key.strip(), body.secret_key.strip())
    state = await _ask(repliz_social.overview, auth, email)
    member_keys.put(repliz_social.TEAM, {"repliz_key": auth[0], "repliz_secret": auth[1], "repliz_off": ""})
    return {"connected": True, **state}


@router.post("/api/repliz/reconnect")
async def reconnect_repliz(request: Request):
    """Connect again with the keys kept by a disconnect."""
    email = _require_member(request)
    auth = repliz_social.saved_auth()
    if not auth:
        raise HTTPException(status_code=400, detail="Enter the Repliz keys first.")
    state = await _ask(repliz_social.overview, auth, email)
    member_keys.put(repliz_social.TEAM, {"repliz_off": ""})
    return {"connected": True, **state}


@router.post("/api/repliz/link")
async def link_account(request: Request):
    """The page where the caller adds a social account of their own."""
    email = _require_member(request)
    return {"url": await _ask(repliz_social.connect_url, _require_auth(), email)}


@router.post("/api/repliz/accounts/{account_id}/claim")
async def claim_account(account_id: str, request: Request):
    """Take an account that was linked before accounts had an owner."""
    email = _require_member(request)
    auth = _require_auth()
    await _ask(repliz_social.claim, auth, email, account_id)
    return {"connected": True, **await _ask(repliz_social.overview, auth, email)}


@router.get("/api/repliz/music")
async def trending_music(request: Request, period: repliz_music.Period = "7DAY",
                         genre: repliz_music.Genre = "ALL", every: bool = False):
    """The TikTok tracks a clip can be posted with; ``every`` joins all genres."""
    _require_member(request)
    if every:
        return {"tracks": await _ask(repliz_music.every_genre, _require_auth(), period)}
    return {"tracks": await _ask(repliz_music.trending, _require_auth(), period, genre)}


@router.get("/api/repliz/schedule")
async def schedule(request: Request, status: Literal["pending", "success", "error"] = "pending",
                   page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100),
                   everyone: bool = False):
    """The caller's own posts, or everyone's for those who may look."""
    scope = report_access.scope(_require_member(request), everyone)
    auth = repliz_social.team_auth()
    if not auth:
        return {"posts": [], "page": 1, "pages": 1}
    members = await report_access.members(everyone)
    return await _ask(repliz_schedule.posts, auth, scope, members, status, page, limit)


@router.get("/api/repliz/calendar")
async def calendar(request: Request, start: AwareDatetime, end: AwareDatetime, everyone: bool = False):
    """The posts of any status, for the board."""
    email = _require_member(request)
    scope = report_access.scope(email, everyone)
    auth = repliz_social.team_auth()
    if not auth:
        return {"seesAll": False, "posts": []}
    members = await report_access.members(everyone)
    return {"seesAll": report_access.sees_all(email),
            **await _ask(repliz_schedule.between, auth, scope, members, start, end)}


def _twins(post_id):
    return clip_posts.twins(OUTPUT_DIR, repliz_schedule.request_id(post_id))


@router.post("/api/repliz/schedule/{post_id}/retry")
async def retry_post(post_id: str, request: Request):
    email = _require_member(request)
    await _ask(repliz_schedule.retry, _require_auth(), email, post_id, _twins(post_id))
    return {"retried": True}


@router.put("/api/repliz/schedule/{post_id}")
async def edit_post(post_id: str, body: Edit, request: Request):
    email = _require_member(request)
    at = await _ask(repliz_schedule.edit, _require_auth(), email, post_id, body.at, body.text, _twins(post_id))
    await asyncio.to_thread(clip_posts.move, OUTPUT_DIR, repliz_schedule.request_id(post_id), at)
    return {"at": at}


@router.delete("/api/repliz/schedule/{post_id}")
async def cancel_post(post_id: str, request: Request):
    email = _require_member(request)
    await _ask(repliz_schedule.cancel, _require_auth(), email, post_id)
    await asyncio.to_thread(clip_posts.forget, OUTPUT_DIR, repliz_schedule.request_id(post_id))
    return {"cancelled": True}


@router.delete("/api/repliz")
async def disconnect_repliz(request: Request):
    """Stops posting through Repliz for the team; the keys stay for a reconnect."""
    _require_member(request)
    member_keys.put(repliz_social.TEAM, {"repliz_off": "1"})
    return _disconnected()
