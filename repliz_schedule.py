"""The posts a member has waiting, published or failed in the team's Repliz.

Blocking, like repliz_social: call through ``asyncio.to_thread``.
"""
from repliz_social import (PREFIX, ReplizError, _accounts, _call, _id,
                           _is_owned_by, _name)


def _view(post, names) -> dict:
    media = (post.get("medias") or [{}])[0]
    return {"id": post["_id"], "at": post.get("scheduleAt"),
            "text": post.get("description") or post.get("title") or "",
            "platform": (post.get("account") or {}).get("type"),
            "account": names.get(post.get("accountId"), ""),
            "video": media.get("url"), "thumbnail": media.get("thumbnail"),
            "url": post.get("postUrl"), "error": post.get("errorMessage")}


def posts(auth, email, status, page, limit) -> dict:
    """One page of the member's posts: the next to go out first, or for ended
    ones the latest first."""
    # A lost login still has posts waiting, and those are about to fail.
    names = {a["_id"]: _name(a) for a in _accounts(auth, connected_only=False)
             if _is_owned_by(a, email)}
    if not names:  # an empty filter would list the whole workspace
        return {"posts": [], "page": 1, "pages": 1}

    def fetch(number):
        return _call(auth, "GET", "/schedule", params={
            "page": number, "limit": limit, "status": status, "accountIds[]": list(names)})

    data = fetch(page if status == "pending" else 1)
    pages = max(1, data.get("totalPages") or 1)
    rows = data.get("docs") or []
    if status != "pending":  # Repliz only sorts the earliest first
        wanted = max(1, pages - page + 1)
        rows = (rows if wanted == 1 else fetch(wanted).get("docs") or [])[::-1]
    # Checked again here: the filter is Repliz's, the promise is ours.
    return {"posts": [_view(p, names) for p in rows if p.get("accountId") in names],
            "page": page, "pages": pages}


def taken_clips(auth, email, profile, rows) -> list:
    """Which clips (``clip_posts`` rows) already wait or went out on the account
    of ``profile``. Asked live: a post that failed, or was deleted in Repliz,
    does not hold its clip back."""
    if not rows:
        return []
    account = _call(auth, "GET", f"/account/{_id(profile.partition('.')[0])}")
    if not _is_owned_by(account, email):
        raise ReplizError(403, "That account is not yours. Pick one of your own accounts.")
    live, page, pages = set(), 1, 1
    while page <= pages:
        data = _call(auth, "GET", "/schedule", params={
            "page": page, "limit": 100, "accountIds[]": [account["_id"]]})
        live |= {request_id(p["_id"]) for p in data.get("docs") or []
                 if p.get("accountId") == account["_id"] and p.get("status") != "error"}
        pages = data.get("totalPages") or 1
        page += 1
    return sorted({r["clip"] for r in rows if r["id"] in live})


def cancel(auth, email, post_id) -> None:
    post = _call(auth, "GET", f"/schedule/{_id(post_id)}")
    account = _call(auth, "GET", f"/account/{_id(post['accountId'])}")
    if not _is_owned_by(account, email):
        raise ReplizError(404, "Unknown Repliz account or post.")
    if post.get("status") != "pending":
        raise ReplizError(409, "That post has already gone out.")
    _call(auth, "DELETE", f"/schedule/{_id(post_id)}")


def request_id(post_id) -> str:
    return PREFIX + post_id
