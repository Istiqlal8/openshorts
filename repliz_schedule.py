"""The posts a member has waiting, published or failed in the team's Repliz.
``email`` None lists every member's; changing a post always takes its owner.

Blocking, like repliz_social: call through ``asyncio.to_thread``.
"""
from datetime import datetime, timezone

from repliz_social import (PREFIX, ReplizError, _accounts, _call, _caption, _id,
                           _is_owned_by, _name, _options, _owner, _publish_at,
                           _visible)

MAX_DAYS = 62  # a month on the board, with room for its edges
_MEDIA = ("type", "url", "thumbnail", "customThumbnail", "alt")


def _view(post, accounts) -> dict:
    media = (post.get("medias") or [{}])[0]
    account = post.get("account") or {}
    return {"id": post["_id"], "at": post.get("scheduleAt"),
            "status": post.get("status"), "picture": account.get("picture"),
            "text": post.get("description") or post.get("title") or "",
            "platform": account.get("type"), **accounts[post["accountId"]],
            "video": media.get("url"), "thumbnail": media.get("thumbnail"),
            "url": post.get("postUrl"), "error": post.get("errorMessage")}


def _readable(auth, email, members) -> dict:
    """{id: {account, owner}}. A lost login still has posts waiting, and those
    are about to fail."""
    return {a["_id"]: {"account": _name(a), "owner": _owner(a, members)}
            for a in _accounts(auth, connected_only=False) if _visible(a, email)}


def _every(auth, accounts, **filters) -> list:
    """All the posts of ``accounts``, over every page."""
    rows, page, pages = [], 1, 1
    while page <= pages:
        data = _call(auth, "GET", "/schedule", params={
            "page": page, "limit": 100, "accountIds[]": list(accounts), **filters})
        rows += data.get("docs") or []
        pages = data.get("totalPages") or 1
        page += 1
    # Checked again here: the filter is Repliz's, the promise is ours.
    return [p for p in rows if p.get("accountId") in accounts]


def in_range(auth, accounts, start, end) -> list:
    """The posts of ``accounts`` of any status from ``start`` to ``end``,
    earliest first."""
    if not 0 <= (end - start).days <= MAX_DAYS:
        raise ReplizError(400, f"Pick at most {MAX_DAYS} days.")
    if not accounts:  # an empty filter would list the whole workspace
        return []
    return _every(auth, accounts, fromDate=start.isoformat(), toDate=end.isoformat())


def between(auth, email, members, start, end) -> dict:
    accounts = _readable(auth, email, members)
    return {"posts": [_view(p, accounts) for p in in_range(auth, accounts, start, end)]}


def posts(auth, email, members, status, page, limit) -> dict:
    """One page of the member's posts: the next to go out first, or for ended
    ones the latest first."""
    accounts = _readable(auth, email, members)
    if not accounts:  # an empty filter would list the whole workspace
        return {"posts": [], "page": 1, "pages": 1}

    def fetch(number):
        return _call(auth, "GET", "/schedule", params={
            "page": number, "limit": limit, "status": status, "accountIds[]": list(accounts)})

    data = fetch(page if status == "pending" else 1)
    pages = max(1, data.get("totalPages") or 1)
    rows = data.get("docs") or []
    if status != "pending":  # Repliz only sorts the earliest first
        wanted = max(1, pages - page + 1)
        rows = (rows if wanted == 1 else fetch(wanted).get("docs") or [])[::-1]
    # Checked again here: the filter is Repliz's, the promise is ours.
    return {"posts": [_view(p, accounts) for p in rows if p.get("accountId") in accounts],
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
    live = _live(auth, account["_id"])
    return sorted({r["clip"] for r in rows if r["id"] in live})


def _live(auth, account_id) -> set:
    return {request_id(p["_id"]) for p in _every(auth, [account_id])
            if p.get("status") != "error"}


def _own_post(auth, email, post_id, *statuses) -> tuple:
    """The post and its account, when it is the member's and still one of
    ``statuses``."""
    post = _call(auth, "GET", f"/schedule/{_id(post_id)}")
    account = _call(auth, "GET", f"/account/{_id(post['accountId'])}")
    if not _is_owned_by(account, email):
        raise ReplizError(404, "Unknown Repliz account or post.")
    if post.get("status") not in statuses:
        raise ReplizError(409, "That post has already gone out.")
    return post, account


def _refuse_double(auth, post, twins) -> None:
    """A failed post may not come back once its clip was sent to the same
    account again. ``twins``: the clip's other posts."""
    if post["status"] == "error" and twins and _live(auth, post["accountId"]) & set(twins):
        raise ReplizError(409, "This clip is already scheduled or posted on that account.")


def cancel(auth, email, post_id) -> None:
    _own_post(auth, email, post_id, "pending", "error")
    _call(auth, "DELETE", f"/schedule/{_id(post_id)}")


def retry(auth, email, post_id, twins) -> None:
    post, _ = _own_post(auth, email, post_id, "error")
    _refuse_double(auth, post, twins)
    _call(auth, "PUT", f"/schedule/{_id(post_id)}/retry")


def edit(auth, email, post_id, at, text, twins) -> str:
    """Move a post that has not gone out, and change its caption unless ``text``
    is None. Returns the new time."""
    post, account = _own_post(auth, email, post_id, "pending", "error")
    if at <= datetime.now(timezone.utc):
        raise ReplizError(400, "Pick a time in the future.")
    _refuse_double(auth, post, twins)
    publish_at = _publish_at(at.isoformat(), None)
    caption = post.get("description") or "" if text is None else _caption(account["type"], text)
    _call(auth, "PUT", f"/schedule/{_id(post_id)}", json={
        "title": post.get("title") or "", "description": caption, "type": post["type"],
        "topic": post.get("topic") or "", "replies": [],
        "medias": [{k: m[k] for k in _MEDIA if k in m} for m in post["medias"]],
        "additionalInfo": post.get("additionalInfo") or _options(auth, account, ""),
        "scheduleAt": publish_at})
    return publish_at


def request_id(post_id) -> str:
    return PREFIX + post_id
