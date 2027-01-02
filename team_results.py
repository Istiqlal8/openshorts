"""/api/team/results: the signed-in member's own jobs, searchable and paged.
report_access.py says who may also open everyone's.

With the team login off nobody is identified, so every job is listed.

The job list comes from disk (team_jobs.list_all); status and clip count come
from the app's job records through ``describe``, only for the page shown.
"""
from fastapi import APIRouter, HTTPException, Request

import report_access
import team_identity
import team_jobs

OUTPUT_DIR = "output"
MAX_LIMIT = 100


def filter_rows(rows, q=""):
    q = q.strip().lower()
    return [r for r in rows
            if q in " ".join(str(r.get(k) or "") for k in ("title", "source", "job_id", "email")).lower()]


def _rows(request, everyone):
    """The jobs to list, and whether the caller may open everyone's."""
    if not team_identity.enabled():
        return team_jobs.list_all(OUTPUT_DIR), False
    email = team_identity.member_email(request)
    if not email:
        raise HTTPException(status_code=401, detail="Sign in through the team login first.")
    owner = report_access.scope(email, everyone)
    rows = team_jobs.list_all(OUTPUT_DIR)
    return [r for r in rows if owner is None or r["email"] == owner], report_access.sees_all(email)


def make_router(describe, billing_enabled):
    """``describe(job_id)`` -> {"status", "clips"} for one job."""
    router = APIRouter()

    @router.get("/api/team/results")
    async def results(request: Request, q: str = "", offset: int = 0,
                      limit: int = 50, ids_only: bool = False,
                      everyone: bool = False):
        if billing_enabled:
            raise HTTPException(status_code=404, detail="Not found")
        rows, sees_all = _rows(request, everyone)
        hits = filter_rows(rows, q)
        if ids_only:  # "select all" across pages: only what can be zipped
            done = [r["job_id"] for r in hits if describe(r["job_id"])["status"] == "completed"]
            return {"total": len(done), "ids": done}
        offset = max(0, offset)
        page = hits[offset:offset + max(1, min(MAX_LIMIT, limit))]
        return {"total": len(hits), "seesAll": sees_all,
                "jobs": [{**r, **describe(r["job_id"])} for r in page]}

    return router
