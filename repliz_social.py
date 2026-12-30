"""Social posting through Repliz (https://repliz.com), next to Zernio.

One Repliz account serves the whole team: its keys are entered once in Settings
(repliz_routes.py) and every connected TikTok / Instagram / YouTube account tagged
``clipper`` in Repliz shows up as a profile named ``repliz:<account id>``. Blocking (httpx sync client):
call the public functions through ``asyncio.to_thread`` from a request handler.
"""
import os
from datetime import datetime, timedelta, timezone as tz
from zoneinfo import ZoneInfo

import httpx

import member_keys
import team_identity
import video_host
from zernio_social import PLATFORMS, TIKTOK_DRAFT, ZernioError

API = os.environ.get("REPLIZ_API_URL", "https://api.repliz.com/public").rstrip("/")
PREFIX = "repliz:"
# The Repliz workspace is shared with other bots: only accounts carrying this
# tag in Repliz are listed here or can be posted to.
TAG = os.environ.get("REPLIZ_TAG", "clipper").strip().lower()
# Row of the encrypted key store that belongs to the team, not to a member.
TEAM = "@repliz"
# Repliz schedule status -> the statuses the dashboard polls for.
_STATUS = {"success": "completed", "error": "failed"}


class ReplizError(ZernioError):
    """Handled wherever a Zernio refusal is."""


def is_repliz(value) -> bool:
    return str(value or "").startswith(PREFIX)


def _id(value) -> str:
    """The Repliz id behind a ``repliz:`` value; it goes into a URL path."""
    found = value.removeprefix(PREFIX)
    if not found.isalnum():
        raise ReplizError(400, "Unknown Repliz account or post.")
    return found


def team_auth():
    """The team's (access key, secret key), or None when not connected."""
    if not member_keys.enabled():
        return None
    keys = member_keys.get(TEAM)[1]
    pair = (keys.get("repliz_key"), keys.get("repliz_secret"))
    return pair if all(pair) else None


def auth_for(request):
    """The team's keys, only for a signed-in member."""
    return team_auth() if team_identity.member_email(request) else None


def _call(auth, method, path, **kwargs):
    try:
        with httpx.Client(timeout=60.0) as client:
            resp = client.request(method, API + path, auth=auth, **kwargs)
    except httpx.HTTPError as e:
        raise ReplizError(502, "Repliz could not be reached. Try again.") from e
    if resp.status_code >= 400:
        raise ReplizError(resp.status_code, f"Repliz: {_message(resp)}")
    return resp.json() if resp.content else {}


def _message(resp) -> str:
    if resp.status_code == 401:
        return "the access key or secret key is wrong"
    try:
        return str(resp.json().get("message") or resp.status_code)[:300]
    except (ValueError, AttributeError):
        return f"error {resp.status_code}"


def _is_ours(account) -> bool:
    return TAG in [str(t).strip().lower() for t in account.get("tags") or []]


def profiles(auth) -> list:
    """Connected accounts in the shape the dashboard's profile picker reads."""
    rows, page, pages = [], 1, 1
    while page <= pages:
        data = _call(auth, "GET", "/account", params={
            "page": page, "limit": 100, "status": "connected",
            "types[]": list(PLATFORMS), "tags[]": TAG})
        rows += data.get("docs") or []
        pages = data.get("totalPages") or 1
        page += 1
    return [{"username": PREFIX + a["_id"], "label": a.get("name") or a.get("username") or a["_id"],
             "connected": [a["type"]], "via": "repliz"}
            for a in rows if a.get("type") in PLATFORMS and a.get("isConnected") and _is_ours(a)]


def connect_url(auth, platform) -> str:
    """One-time Repliz page where someone signs in to their ``platform`` account
    without a Repliz login; the account arrives already tagged as ours."""
    link = _call(auth, "POST", "/account/link", json={
        "platforms": [platform], "limit": 1, "days": 1, "tags": [TAG]})
    return link["url"]


def _publish_at(scheduled, timezone) -> str:
    """UTC time for Repliz; a time without an offset is read in ``timezone``."""
    now = datetime.now(tz.utc)
    if not scheduled:
        return now.isoformat()
    when = datetime.fromisoformat(scheduled)
    if when.tzinfo is None:
        when = when.replace(tzinfo=ZoneInfo(timezone or "UTC"))
    # The platform downloads the video when the post goes out.
    days = video_host.kept_days() - 1
    if when > now + timedelta(days=days):
        raise ReplizError(400, f"Repliz posts can be scheduled up to {days} days ahead.")
    return when.astimezone(tz.utc).isoformat()


def publish(auth, profile, platforms, video_path, caption, youtube_title,
            scheduled=None, timezone="UTC", thumbnail_path=None) -> dict:
    """Host the video and create the Repliz schedule (due now when not
    scheduled). Same contract as ``zernio_social.publish``."""
    account = _call(auth, "GET", f"/account/{_id(profile)}")
    if not _is_ours(account):
        raise ReplizError(403, f"'{account.get('name')}' is not tagged '{TAG}' in Repliz.")
    platform = account.get("type")
    if set(platforms) != {platform}:
        raise ReplizError(400, f"'{account.get('name')}' only posts to {platform}.")
    if not video_host.enabled():
        raise ReplizError(503, "Posting through Repliz is not set up on this server yet.")
    publish_at = _publish_at(scheduled, timezone)
    media = {"type": "video", "url": video_host.upload(video_path)}
    if thumbnail_path:
        media.update(thumbnail=video_host.upload(thumbnail_path), customThumbnail=True)
    body = {"title": youtube_title if platform == "youtube" else "", "description": caption,
            "type": "video", "topic": "", "replies": [], "medias": [media],
            "additionalInfo": {"isDraft": platform == "tiktok" and TIKTOK_DRAFT,
                               "privacy": "public"},
            "accountId": account["_id"], "scheduleAt": publish_at}
    made = _call(auth, "POST", "/schedule", json=body)
    return {"request_id": PREFIX + made["scheduleId"], "status": "pending"}


def status(auth, request_id) -> dict:
    """``{status, results}`` of a post in the shape the dashboard polls."""
    post = _call(auth, "GET", f"/schedule/{_id(request_id)}")
    raw = post.get("status") or "unknown"
    return {"status": _STATUS.get(raw, raw), "results": [{
        "platform": (post.get("account") or {}).get("type"),
        "success": {"success": True, "error": False}.get(raw),
        "message": post.get("errorMessage")}]}
