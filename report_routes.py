"""/api/report: the Report menu. Everyone sees their own accounts; report_access.py
says who may also open every member's."""
from fastapi import APIRouter, Request
from pydantic import AwareDatetime

import repliz_report
import report_access
from repliz_routes import _ask, _require_auth, _require_member

router = APIRouter()


@router.get("/api/report")
async def report(request: Request, start: AwareDatetime, end: AwareDatetime, everyone: bool = False):
    email = _require_member(request)
    scope = report_access.scope(email, everyone)
    members = await report_access.members(everyone)
    data = await _ask(repliz_report.report, _require_auth(), scope, members, start, end)
    return {"seesAll": report_access.sees_all(email), **data}


@router.get("/api/report/accounts/{account_id}")
async def account(account_id: str, request: Request, everyone: bool = False):
    scope = report_access.scope(_require_member(request), everyone)
    return await _ask(repliz_report.account_stats, _require_auth(), scope, account_id)
