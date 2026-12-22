"""Social posting through Zernio (https://zernio.com), the self-host publisher.

Each team member brings their own Zernio API key from Settings (resolved by
``app.resolve_upload_post``: ``X-Zernio-Key`` header, body key, then the
``ZERNIO_API_KEY`` env). The profile picked in the dashboard header is a
Zernio profile; a post goes to every connected account of the chosen platforms
inside that profile. Blocking (httpx sync client): call the public functions
through ``asyncio.to_thread`` from a request handler.
"""
import mimetypes
import os

import httpx

API = os.environ.get("ZERNIO_API_URL", "https://zernio.com/api/v1").rstrip("/")
PLATFORMS = ("tiktok", "instagram", "youtube")
# Same switch the Upload-Post path reads: MEDIA_UPLOAD sends TikTok posts to the
# creator's inbox as drafts, DIRECT_POST publishes them.
TIKTOK_DRAFT = os.environ.get("TIKTOK_POST_MODE", "MEDIA_UPLOAD").strip() == "MEDIA_UPLOAD"
# Zernio post status -> the terminal statuses the dashboard polls for.
_STATUS = {"published": "completed", "failed": "failed", "partial": "failed",
           "cancelled": "failed"}


class ZernioError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _message(resp) -> str:
    try:
        body = resp.json()
    except ValueError:
        return resp.text[:300]
    return str(body.get("error") or body)[:300] if isinstance(body, dict) else str(body)[:300]


def _call(key, method, path, timeout=60.0, **kwargs):
    with httpx.Client(timeout=timeout) as client:
        resp = client.request(method, API + path,
                              headers={"Authorization": f"Bearer {key}"}, **kwargs)
    if resp.status_code >= 400:
        raise ZernioError(resp.status_code, f"Zernio: {_message(resp)}")
    return resp.json() if resp.content else {}


def _profiles(key) -> list:
    return _call(key, "GET", "/profiles").get("profiles") or []


def _profile_id(key, profile) -> str:
    """Zernio profile id from the dashboard's pick (a name or an id); the
    default profile when nothing is picked."""
    rows = _profiles(key)
    for p in rows:
        if profile and profile in (p.get("_id"), p.get("name")):
            return p["_id"]
    if not profile:
        for p in rows:
            if p.get("isDefault"):
                return p["_id"]
    raise ZernioError(400, f"Zernio profile '{profile}' not found for this API key")


def _postable(account) -> bool:
    return (account.get("platform") in PLATFORMS and account.get("isActive", True)
            and account.get("enabled", True))


def profiles(key) -> list:
    """``[{username, connected}]`` per Zernio profile, the shape the dashboard's
    profile picker reads (``username`` is the profile name)."""
    rows = _profiles(key)
    connected = {p["_id"]: [] for p in rows}
    for a in _call(key, "GET", "/accounts").get("accounts") or []:
        pid = (a.get("profileId") or {}).get("_id")
        if pid in connected and _postable(a) and a["platform"] not in connected[pid]:
            connected[pid].append(a["platform"])
    return [{"username": p.get("name") or p["_id"], "connected": connected[p["_id"]]}
            for p in rows]


def _targets(key, profile, platforms) -> list:
    pid = _profile_id(key, profile)
    accounts = _call(key, "GET", "/accounts", params={"profileId": pid}).get("accounts") or []
    targets = [{"platform": a["platform"], "accountId": a["_id"]}
               for a in accounts if _postable(a) and a["platform"] in platforms]
    missing = sorted(set(platforms) - {t["platform"] for t in targets})
    if missing:
        raise ZernioError(400, f"Zernio profile '{profile or 'default'}' has no connected "
                               f"{', '.join(missing)} account")
    return targets


def _upload(key, path) -> str:
    """Put a local file on Zernio's storage; returns its public URL."""
    content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
    pre = _call(key, "POST", "/media/presign",
                json={"filename": os.path.basename(path), "contentType": content_type})
    with open(path, "rb") as f:
        data = f.read()
    with httpx.Client(timeout=600.0) as client:
        resp = client.put(pre["uploadUrl"], content=data, headers={"Content-Type": content_type})
    if resp.status_code >= 400:
        raise ZernioError(502, f"Zernio media upload failed ({resp.status_code})")
    return pre["publicUrl"]


def _tiktok_settings() -> dict:
    settings = {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True,
                "allow_duet": True, "allow_stitch": True,
                "commercial_content_type": "none", "content_preview_confirmed": True,
                "express_consent_given": True, "media_type": "video"}
    if TIKTOK_DRAFT:
        settings["draft"] = True
    return settings


def publish(key, profile, platforms, video_path, caption, youtube_title,
            scheduled=None, timezone="UTC", thumbnail_path=None) -> dict:
    """Upload the video (and optional thumbnail) and create the Zernio post.

    Returns ``{"request_id", "status"}``: request_id is the Zernio post id that
    ``status()`` follows.
    """
    targets = _targets(key, profile, platforms)
    media = {"type": "video", "url": _upload(key, video_path)}
    if thumbnail_path:
        media["thumbnail"] = _upload(key, thumbnail_path)
    for t in targets:
        if t["platform"] == "youtube":
            t["platformSpecificData"] = {"title": youtube_title, "visibility": "public",
                                         "madeForKids": False}
    body = {"content": caption, "mediaItems": [media], "platforms": targets,
            "timezone": timezone or "UTC"}
    if "tiktok" in platforms:
        body["tiktokSettings"] = _tiktok_settings()
    if scheduled:
        body["scheduledFor"] = scheduled
    else:
        body["publishNow"] = True
    post = _call(key, "POST", "/posts", json=body, timeout=300.0)["post"]
    return {"request_id": post["_id"], "status": post.get("status")}


def status(key, post_id) -> dict:
    """``{status, results}`` of a post in the shape the dashboard polls."""
    post = _call(key, "GET", f"/posts/{post_id}").get("post") or {}
    results = [{"platform": p.get("platform"),
                "success": {"published": True, "failed": False}.get(p.get("status")),
                "message": p.get("errorMessage")}
               for p in post.get("platforms") or []]
    raw = post.get("status") or "unknown"
    return {"status": _STATUS.get(raw, raw), "results": results}
