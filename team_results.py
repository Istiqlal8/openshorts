"""/api/team/results: every job the team has run, searchable and paged.

The job list comes from disk (team_jobs.list_all); status and clip count come
from the app's job records through ``describe``, only for the page shown.
"""
from fastapi import APIRouter, HTTPException, Request

import team_identity
import team_jobs

OUTPUT_DIR = "output"
MAX_LIMIT = 100


def _matches(row, q, member):
    if member and (row.get("email") or "") != member:
        return False
    if not q:
        return True
    hay = " ".join(str(row.get(k) or "") for k in ("title", "source", "email", "job_id"))
    return q in hay.lower()


def filter_rows(rows, q=None, member=None):
    q = (q or "").strip().lower()
    member = (member or "").strip().lower()
    return [r for r in rows if _matches(r, q, member)]


def members_of(rows):
    return sorted({r["email"] for r in rows if r.get("email")})


def make_router(describe, billing_enabled):
    """``describe(job_id)`` -> {"status", "clips"} for one job."""
    router = APIRouter()

    @router.get("/api/team/results")
    async def results(request: Request, q: str = "", member: str = "",
                      offset: int = 0, limit: int = 50, ids_only: bool = False):
        if billing_enabled:
            raise HTTPException(status_code=404, detail="Not found")
        if team_identity.enabled() and not team_identity.member_email(request):
            raise HTTPException(status_code=401, detail="Sign in through the team login first.")
        rows = team_jobs.list_all(OUTPUT_DIR)
        hits = filter_rows(rows, q, member)
        if ids_only:  # "select all" across pages: only what can be zipped
            done = [r["job_id"] for r in hits if describe(r["job_id"])["status"] == "completed"]
            return {"total": len(done), "ids": done}
        offset = max(0, offset)
        page = hits[offset:offset + max(1, min(MAX_LIMIT, limit))]
        return {"total": len(hits), "members": members_of(rows),
                "jobs": [{**r, **describe(r["job_id"])} for r in page]}

    return router
