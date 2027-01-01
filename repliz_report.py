"""What was posted and how the accounts do, for the Report menu.

Blocking, like repliz_social: call through ``asyncio.to_thread``. ``email`` None
means every member's accounts; report_access.py says who may ask for that.
Statistics per clip are left out: Repliz only gives them from its Gold plan.
"""
from collections import Counter
from datetime import datetime

import repliz_stats
from repliz_schedule import in_range
from repliz_social import (ReplizError, _accounts, _call, _id, _is_ours,
                           _is_owned_by, _name, _tags, owner_tag)

_KIND = {"success": "published", "error": "failed"}  # the rest still waits


def _visible(account, email) -> bool:
    return _is_ours(account) if email is None else _is_owned_by(account, email)


def _owner(account, members):
    return next((m for m in members if owner_tag(m) in _tags(account)), None)


def _day(post, zone) -> str:
    at = datetime.fromisoformat(post["scheduleAt"].replace("Z", "+00:00"))
    return at.astimezone(zone).date().isoformat()


def report(auth, email, members, start, end) -> dict:
    """Post counts per account and day (the days of ``start``'s offset), and
    why posts failed."""
    accounts = {a["_id"]: a for a in _accounts(auth, connected_only=False) if _visible(a, email)}
    posts = in_range(auth, accounts, start, end)
    counts = Counter((p["accountId"], _day(p, start.tzinfo), _KIND.get(p["status"], "scheduled"))
                     for p in posts)
    reasons = Counter((p["accountId"], p.get("errorMessage") or "Unknown")
                      for p in posts if p["status"] == "error")
    return {
        "accounts": [{"id": i, "name": _name(a), "platform": a["type"], "picture": a.get("picture"),
                      "owner": _owner(a, members)} for i, a in accounts.items()],
        "counts": [{"account": a, "day": d, "kind": k, "n": n} for (a, d, k), n in counts.items()],
        "failures": [{"account": a, "reason": r, "n": n} for (a, r), n in reasons.items()]}


def account_stats(auth, email, account_id) -> dict:
    account = _call(auth, "GET", f"/account/{_id(account_id)}")
    if not _visible(account, email):
        raise ReplizError(404, "Unknown Repliz account or post.")
    raw = _call(auth, "GET", f"/account/{account['_id']}/statistic")
    return repliz_stats.normalize(account["type"], raw)
