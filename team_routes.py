"""/api/team/*: the members behind Cloudflare Access and each one's jobs."""
import re

from fastapi import APIRouter, HTTPException, Request

import team_access
import team_identity
import team_jobs

router = APIRouter()
OUTPUT_DIR = "output"
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _me(request):
    email = team_identity.member_email(request)
    if not email:
        raise HTTPException(status_code=401, detail="Sign in through the team login first.")
    return email


def _policy():
    policy = team_access.AccessPolicy()
    if not policy.configured:
        raise HTTPException(status_code=503, detail="Team invites are not configured on this server.")
    return policy


async def _guarded(call):
    try:
        return await call
    except RuntimeError as e:
        raise HTTPException(status_code=502, detail=str(e))


@router.get("/api/team")
async def team(request: Request):
    if not team_identity.enabled():
        return {"enabled": False}
    me = _me(request)
    members = await _guarded(_policy().members())
    return {"enabled": True, "me": me, "members": members, "max": team_access.MAX_MEMBERS}


@router.post("/api/team/invite")
async def invite(request: Request):
    _me(request)
    email = str((await request.json()).get("email") or "").strip().lower()
    if not _EMAIL.match(email):
        raise HTTPException(status_code=400, detail="That does not look like an email address.")
    policy = _policy()
    members = await _guarded(policy.members())
    if email not in members and len(members) >= team_access.MAX_MEMBERS:
        raise HTTPException(status_code=409, detail=f"The team is full ({team_access.MAX_MEMBERS} people).")
    return {"members": await _guarded(policy.add(email))}


@router.delete("/api/team/members/{email}")
async def remove(email: str, request: Request):
    me = _me(request)
    email = email.strip().lower()
    if email == me:
        raise HTTPException(status_code=400, detail="You cannot remove yourself; ask another member.")
    return {"members": await _guarded(_policy().remove(email))}


@router.get("/api/team/jobs")
async def my_jobs(request: Request):
    """The caller's jobs. With the team login off, the jobs nobody owns."""
    email = team_identity.member_email(request)
    if team_identity.enabled() and not email:
        raise HTTPException(status_code=401, detail="Sign in through the team login first.")
    return {"jobs": team_jobs.list_for(OUTPUT_DIR, email)}
