"""/api/music/saved: the signed-in member's own saved TikTok tracks."""
import asyncio

from fastapi import APIRouter, HTTPException, Request

import saved_music
from repliz_routes import _require_member

router = APIRouter()


@router.get("/api/music/saved")
async def saved(request: Request):
    return {"tracks": await asyncio.to_thread(saved_music.tracks, _require_member(request))}


@router.post("/api/music/saved")
async def save(track: saved_music.Track, request: Request):
    email = _require_member(request)
    try:
        return {"tracks": await asyncio.to_thread(saved_music.save, email, track)}
    except saved_music.Full:
        raise HTTPException(status_code=409, detail=(
            f"You can save up to {saved_music.MAX_TRACKS} tracks. Remove some first."))


@router.delete("/api/music/saved/{track_id}")
async def remove(track_id: str, request: Request):
    return {"tracks": await asyncio.to_thread(saved_music.remove, _require_member(request), track_id)}
