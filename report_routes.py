"""/api/report: the Report menu. Everyone sees their own accounts; the emails in
REPORT_ALL_EMAILS (comma separated) may also open every member's. That list is
set on the server, because any member can invite others in the Team menu."""
import os

from fastapi import APIRouter, HTTPException, Request
from pydantic import AwareDatetime

import repliz_report
import team_access
from repliz_routes import _ask, _require_auth, _require_member

router = APIRouter()


def sees_all(email) -> bool:
    return email in {e.strip().lower() for e in os.environ.get("REPORT_ALL_EMAILS", "").split(",")}


def _scope(request, everyone):
    """Whose accounts: the caller's email, or None for everyone's."""
    email = _require_member(request)
    if not everyone:
        return email
    if not sees_all(email):
        raise HTTPException(status_code=403, detail="You can only open your own report.")
    return None


async def _members():
    policy = team_access.AccessPolicy()
    if not policy.configured:
        return []
    try:
        return await policy.members()
    except Exception as e:  # the numbers still stand without the names
        print(f"⚠️ [Report] Team members unavailable: {type(e).__name__}: {e}")
        return []


@router.get("/api/report")
async def report(request: Request, start: AwareDatetime, end: AwareDatetime, everyone: bool = False):
    scope = _scope(request, everyone)
    members = await _members() if everyone else []
    data = await _ask(repliz_report.report, _require_auth(), scope, members, start, end)
    return {"seesAll": sees_all(_require_member(request)), **data}


@router.get("/api/report/accounts/{account_id}")
async def account(account_id: str, request: Request, everyone: bool = False):
    scope = _scope(request, everyone)
    return await _ask(repliz_report.account_stats, _require_auth(), scope, account_id)
