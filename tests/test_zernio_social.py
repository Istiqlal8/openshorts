"""Zernio publisher (zernio_social.py): the request shapes sent to Zernio and
the dashboard shapes read back, against a mocked HTTP transport."""
import json

import httpx
import pytest

import zernio_social as z

PROFILES = {"profiles": [
    {"_id": "p_default", "name": "Default", "isDefault": True},
    {"_id": "p_nadia", "name": "Nadia", "isDefault": False},
]}
ACCOUNTS = [
    {"_id": "a_tt", "platform": "tiktok", "profileId": {"_id": "p_nadia"}, "isActive": True, "enabled": True},
    {"_id": "a_yt", "platform": "youtube", "profileId": {"_id": "p_nadia"}, "isActive": True, "enabled": True},
    {"_id": "a_off", "platform": "instagram", "profileId": {"_id": "p_nadia"}, "isActive": True, "enabled": False},
    {"_id": "a_x", "platform": "twitter", "profileId": {"_id": "p_default"}, "isActive": True, "enabled": True},
]


@pytest.fixture
def zernio(monkeypatch):
    """Fake Zernio: records every request, answers like the real API."""
    sent = []

    def handler(request: httpx.Request):
        body = json.loads(request.content) if request.content and request.method == "POST" else None
        sent.append((request.method, request.url.path, dict(request.url.params), body))
        path = request.url.path
        if request.method == "PUT":
            return httpx.Response(200)
        if path.endswith("/profiles"):
            return httpx.Response(200, json=PROFILES)
        if path.endswith("/accounts"):
            pid = request.url.params.get("profileId")
            rows = [a for a in ACCOUNTS if not pid or a["profileId"]["_id"] == pid]
            return httpx.Response(200, json={"accounts": rows})
        if path.endswith("/media/presign"):
            name = body["filename"]
            return httpx.Response(200, json={"uploadUrl": f"https://up.test/{name}",
                                             "publicUrl": f"https://cdn.test/{name}"})
        if path.endswith("/posts") and request.method == "POST":
            return httpx.Response(201, json={"post": {"_id": "post_1", "status": "scheduled"}})
        if path.endswith("/posts/post_1"):
            return httpx.Response(200, json={"post": {"status": "partial", "platforms": [
                {"platform": "tiktok", "status": "published"},
                {"platform": "youtube", "status": "failed", "errorMessage": "quota"}]}})
        return httpx.Response(401, json={"error": "Invalid API key"})

    real = httpx.Client
    monkeypatch.setattr(z.httpx, "Client",
                        lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    return sent


@pytest.fixture
def clip(tmp_path):
    path = tmp_path / "clip.mp4"
    path.write_bytes(b"video")
    return str(path)


def _post_body(sent):
    return next(b for m, p, _, b in sent if m == "POST" and p.endswith("/posts"))


def test_profiles_lists_postable_platforms_per_profile(zernio):
    assert z.profiles("k") == [{"username": "Default", "connected": []},
                               {"username": "Nadia", "connected": ["tiktok", "youtube"]}]


def test_publish_targets_the_accounts_of_the_picked_profile(zernio, clip):
    z.publish("k", "Nadia", ["tiktok", "youtube"], clip, "caption", "Title")
    targets = [(t["platform"], t["accountId"]) for t in _post_body(zernio)["platforms"]]
    assert targets == [("tiktok", "a_tt"), ("youtube", "a_yt")]


def test_publish_sends_the_youtube_title_on_the_youtube_target(zernio, clip):
    z.publish("k", "Nadia", ["youtube"], clip, "caption", "Judul YouTube")
    yt = _post_body(zernio)["platforms"][0]
    assert yt["platformSpecificData"]["title"] == "Judul YouTube"


def test_publish_schedules_when_a_date_is_given(zernio, clip):
    z.publish("k", "Nadia", ["tiktok"], clip, "c", "t", "2026-12-24T09:00:00", "Asia/Jakarta")
    body = _post_body(zernio)
    assert (body["scheduledFor"], body["timezone"], "publishNow" in body) == \
        ("2026-12-24T09:00:00", "Asia/Jakarta", False)


def test_publish_now_without_a_date(zernio, clip):
    z.publish("k", "Nadia", ["tiktok"], clip, "c", "t")
    assert _post_body(zernio)["publishNow"] is True


def test_publish_attaches_the_uploaded_video_and_thumbnail(zernio, clip, tmp_path):
    thumb = tmp_path / "thumb.jpg"
    thumb.write_bytes(b"jpg")
    z.publish("k", "Nadia", ["youtube"], clip, "c", "t", thumbnail_path=str(thumb))
    assert _post_body(zernio)["mediaItems"] == [
        {"type": "video", "url": "https://cdn.test/clip.mp4", "thumbnail": "https://cdn.test/thumb.jpg"}]


def test_publish_returns_the_post_id_as_request_id(zernio, clip):
    assert z.publish("k", "Nadia", ["tiktok"], clip, "c", "t")["request_id"] == "post_1"


def test_publish_refuses_a_platform_the_profile_has_not_connected(zernio, clip):
    with pytest.raises(z.ZernioError, match="instagram"):
        z.publish("k", "Nadia", ["instagram"], clip, "c", "t")


def test_publish_refuses_an_unknown_profile(zernio, clip):
    with pytest.raises(z.ZernioError, match="not found"):
        z.publish("k", "Siapa", ["tiktok"], clip, "c", "t")


def test_publish_sends_no_post_when_targets_are_refused(zernio, clip):
    with pytest.raises(z.ZernioError):
        z.publish("k", "Nadia", ["instagram"], clip, "c", "t")
    assert not any(p.endswith("/posts") for _, p, _, _ in zernio)


def test_status_maps_a_partial_post_to_failed_with_per_platform_results(zernio):
    data = z.status("k", "post_1")
    assert data == {"status": "failed", "results": [
        {"platform": "tiktok", "success": True, "message": None},
        {"platform": "youtube", "success": False, "message": "quota"}]}


def test_a_rejected_key_raises_with_zernio_message(zernio):
    with pytest.raises(z.ZernioError, match="Invalid API key") as err:
        z.status("bad", "missing")
    assert err.value.status_code == 401


def test_tiktok_direct_post_sends_no_draft_flag(zernio, clip, monkeypatch):
    monkeypatch.setattr(z, "TIKTOK_DRAFT", False)
    z.publish("k", "Nadia", ["tiktok"], clip, "c", "t")
    assert "draft" not in _post_body(zernio)["tiktokSettings"]


def test_tiktok_media_upload_mode_sends_a_draft(zernio, clip, monkeypatch):
    monkeypatch.setattr(z, "TIKTOK_DRAFT", True)
    z.publish("k", "Nadia", ["tiktok"], clip, "c", "t")
    assert _post_body(zernio)["tiktokSettings"]["draft"] is True
