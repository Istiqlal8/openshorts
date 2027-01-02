"""Repliz publisher (repliz_social.py, repliz_routes.py) against a mocked API."""
import json
from datetime import datetime, timedelta, timezone
from typing import get_args

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import member_keys
import repliz_music
import repliz_routes
import repliz_social as r
import team_identity
from repliz_music import Music

AUTH = ("ak", "sk")
ME = "ani@x.com"
MINE = r.owner_tag(ME)
ACCOUNTS = [
    {"_id": "tt1", "name": "Bunda", "type": "tiktok", "isConnected": True, "tags": ["Clipper", MINE]},
    {"_id": "tt2", "name": "Bot", "type": "tiktok", "isConnected": True, "tags": []},
    {"_id": "fb1", "name": "Binar", "type": "facebook", "isConnected": True},
    {"_id": "tt3", "name": "Budi", "type": "tiktok", "isConnected": True, "tags": ["clipper", r.owner_tag("budi@x.com")]},
    {"_id": "tt4", "name": "Lama", "type": "tiktok", "isConnected": True, "tags": ["clipper"]},
    {"_id": "ig1", "name": "Off", "type": "instagram", "isConnected": False},
]


@pytest.fixture
def repliz(monkeypatch, tmp_path):
    sent = []

    def handler(request):
        if request.headers["authorization"] != httpx.BasicAuth(*AUTH)._auth_header:
            return httpx.Response(401, json={"message": "Unauthorized"})
        path = request.url.path.removeprefix("/public")
        if request.method == "POST":
            sent.append(json.loads(request.content))
            if path == "/account/link":
                return httpx.Response(200, json={"url": "https://repliz.com/connect/x"})
            return httpx.Response(200, json={"scheduleId": "s1"})
        if path == "/account":
            return httpx.Response(200, json={"docs": ACCOUNTS, "totalPages": 1})
        if request.method == "PUT":
            sent.append((path, json.loads(request.content)))
            return httpx.Response(200, json={})
        found = [a for a in ACCOUNTS if path == f"/account/{a['_id']}"]
        if found:
            return httpx.Response(200, json=found[0])
        if path == "/account/pin1":
            return httpx.Response(200, json={"_id": "pin1", "name": "Pins", "type": "pinterest", "tags": ["clipper", MINE]})
        if path == "/account/x1":
            return httpx.Response(200, json={"_id": "x1", "name": "X", "type": "twitter", "tags": ["clipper", MINE]})
        if path == "/addon/pinterest/board":
            return httpx.Response(200, json={"docs": [{"id": "77", "name": "Buku"}]})
        if path == "/addon/tiktok/music":
            asked = " ".join(request.url.params[k] for k in ("countryCode", "dateRange", "genre"))
            return httpx.Response(200, json={"docs": [{"id": "76", "name": asked, "artist": "CHAYRA"}, {"name": "No id"}]})
        if path == "/schedule/s1":
            return httpx.Response(200, json={"status": "error", "errorMessage": "too long",
                                             "account": {"type": "tiktok"}})
        return httpx.Response(404, json={"message": "account not found"})

    real = httpx.Client
    monkeypatch.setattr(r.httpx, "Client",
                        lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(r.video_host, "enabled", lambda: True)
    monkeypatch.setattr(repliz_music, "_charts", {})
    monkeypatch.setattr(r.video_host, "upload", lambda path: "https://cdn.test/v.mp4")
    monkeypatch.setattr(member_keys, "KEYS_DIR", str(tmp_path))
    monkeypatch.setenv("MEMBER_KEYS_SECRET", "test-secret")
    monkeypatch.delenv("BILLING_ENABLED", raising=False)
    monkeypatch.setattr(team_identity, "enabled", lambda: True)
    monkeypatch.setattr(team_identity, "member_email", lambda req: req.headers.get("x-test"))
    return sent


def publish(**kw):
    return r.publish(AUTH, ME, "repliz:tt1", kw.pop("platforms", ["tiktok"]), "/x/v.mp4", "caption", "yt", **kw)


def test_profiles_lists_only_the_members_own_accounts(repliz):
    assert r.profiles(AUTH, ME) == [
        {"username": "repliz:tt1", "label": "Bunda", "connected": ["tiktok"], "via": "repliz"}]


def test_publish_schedules_on_the_chosen_account(repliz):
    assert publish()["request_id"] == "repliz:s1"
    assert repliz[0]["accountId"] == "tt1"
    assert repliz[0]["medias"][0]["url"] == "https://cdn.test/v.mp4"


def test_publish_reads_a_plain_time_in_the_given_timezone(repliz):
    day = (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%d")
    publish(scheduled=f"{day}T12:00:00", timezone="Asia/Bangkok")
    assert repliz[0]["scheduleAt"] == f"{day}T05:00:00+00:00"


def test_publish_refuses_a_date_after_the_video_is_deleted(repliz):
    late = (datetime.now(timezone.utc) + timedelta(days=20)).isoformat()
    with pytest.raises(r.ReplizError):
        publish(scheduled=late)
    assert repliz == []


def test_publish_refuses_a_platform_the_account_is_not(repliz):
    with pytest.raises(r.ReplizError):
        publish(platforms=["tiktok", "youtube"])
    assert repliz == []


def test_publish_refuses_an_account_of_another_bot(repliz):
    with pytest.raises(r.ReplizError):
        r.publish(AUTH, ME, "repliz:tt2", ["tiktok"], "/x/v.mp4", "caption", "yt")
    assert repliz == []


@pytest.mark.parametrize("account", ["tt3", "tt4"])
def test_publish_refuses_an_account_the_member_does_not_own(repliz, account):
    with pytest.raises(r.ReplizError) as e:
        r.publish(AUTH, ME, f"repliz:{account}", ["tiktok"], "/x/v.mp4", "caption", "yt")
    assert (e.value.status_code, repliz) == (403, [])


def test_owner_tag_fits_the_repliz_limit():
    assert len(r.owner_tag("a-very-long-address@some-company.example.com")) <= 30


def test_each_pinterest_board_is_a_profile(repliz):
    account = {"_id": "pin1", "name": "Pins", "type": "pinterest"}
    assert [(p["username"], p["label"]) for p in r._profiles_of(AUTH, account)] == [
        ("repliz:pin1.77", "Pins · Buku")]


def test_publish_sends_the_pinterest_board(repliz):
    r.publish(AUTH, ME, "repliz:pin1.77", ["pinterest"], "/x/v.mp4", "caption", "yt")
    assert repliz[0]["additionalInfo"]["channel"]["id"] == "77"


def test_publish_shortens_a_caption_the_network_would_refuse(repliz):
    r.publish(AUTH, ME, "repliz:x1", ["twitter"], "/x/v.mp4", "kata " * 100, "yt")
    assert len(repliz[0]["description"]) <= 280


def test_id_cannot_walk_the_api_path(repliz):
    with pytest.raises(r.ReplizError):
        r.status(AUTH, "repliz:../me")


def test_status_reports_why_a_post_failed(repliz):
    assert r.status(AUTH, "repliz:s1") == {"status": "failed", "results": [
        {"platform": "tiktok", "success": False, "message": "too long"}]}


@pytest.fixture
def client(repliz):
    app = FastAPI()
    app.include_router(repliz_routes.router)
    return TestClient(app, headers={"x-test": "ani@x.com"})


def test_connect_stores_the_keys_for_the_team(client):
    body = client.put("/api/repliz", json={"access_key": "ak", "secret_key": "sk"}).json()
    assert [a["label"] for a in body["accounts"]] == ["Bunda"]
    assert r.team_auth() == AUTH
    assert "sk" not in body.values()


def test_connect_does_not_store_wrong_keys(client):
    assert client.put("/api/repliz", json={"access_key": "ak", "secret_key": "no"}).status_code == 400
    assert r.team_auth() is None


def test_connect_needs_a_signed_in_member(client):
    resp = client.put("/api/repliz", json={"access_key": "ak", "secret_key": "sk"}, headers={"x-test": ""})
    assert resp.status_code == 401


def test_new_account_link_tags_the_account_as_ours(client, repliz):
    client.put("/api/repliz", json={"access_key": "ak", "secret_key": "sk"})
    resp = client.post("/api/repliz/link")
    assert resp.json() == {"url": "https://repliz.com/connect/x"}
    assert repliz[0]["tags"] == ["clipper", MINE]
    assert "tiktok_open" not in repliz[0]["platforms"]  # Repliz refuses the whole link


def test_new_account_link_needs_repliz_connected(client):
    assert client.post("/api/repliz/link").status_code == 400


def test_disconnect_stops_using_the_keys(client):
    client.put("/api/repliz", json={"access_key": "ak", "secret_key": "sk"})
    body = client.delete("/api/repliz").json()
    assert (body["connected"], body["saved"], r.team_auth()) == (False, True, None)


def test_reconnect_needs_no_keys_after_a_disconnect(client):
    client.put("/api/repliz", json={"access_key": "ak", "secret_key": "sk"})
    client.delete("/api/repliz")
    assert client.post("/api/repliz/reconnect").json()["connected"] is True
    assert r.team_auth() == AUTH


def test_reconnect_without_saved_keys_is_refused(client):
    assert client.post("/api/repliz/reconnect").status_code == 400


@pytest.fixture
def connected(client, repliz):
    client.put("/api/repliz", json={"access_key": "ak", "secret_key": "sk"})
    return client


def test_state_shows_own_and_unassigned_accounts_only(connected):
    body = connected.get("/api/repliz").json()
    assert ([a["label"] for a in body["accounts"]], [a["label"] for a in body["unassigned"]]) == (
        ["Bunda"], ["Lama"])


def test_claim_adds_the_members_tag_to_an_unassigned_account(connected, repliz):
    assert connected.post("/api/repliz/accounts/tt4/claim").status_code == 200
    assert repliz == [("/account/tt4/tag", {"tags": ["clipper", MINE]})]


@pytest.mark.parametrize("account, status", [("tt3", 409), ("tt2", 404)])
def test_claim_refuses_an_account_that_is_not_free(connected, repliz, account, status):
    assert connected.post(f"/api/repliz/accounts/{account}/claim").status_code == status
    assert repliz == []


def test_publish_puts_the_picked_track_under_the_clip(repliz):
    publish(music=Music(id="76", name="Mudik Raya", volume=30).info())
    music = repliz[0]["additionalInfo"]["music"]
    assert (music["id"], music["volume"]) == ("76", {"video": 100, "music": 30})


def test_publish_leaves_the_track_out_of_other_networks(repliz):
    r.publish(AUTH, ME, "repliz:x1", ["twitter"], "/x/v.mp4", "caption", "yt", music=Music(id="76").info())
    assert "music" not in repliz[0]["additionalInfo"]


def test_publish_without_a_track_sends_none(repliz):
    publish()
    assert "music" not in repliz[0]["additionalInfo"]


def test_music_lists_the_trending_tracks(connected):
    tracks = connected.get("/api/repliz/music", params={"genre": "R&B/SOUL"}).json()["tracks"]
    assert [(t["id"], t["name"], t["artist"]) for t in tracks] == [("76", "ID 7DAY R&B/SOUL", "CHAYRA")]


def test_music_needs_a_signed_in_member(connected):
    assert connected.get("/api/repliz/music", headers={"x-test": ""}).status_code == 401


def test_music_search_asks_every_genre_once_per_track(connected):
    tracks = connected.get("/api/repliz/music", params={"every": True}).json()["tracks"]
    assert [t["id"] for t in tracks] == ["76"]


@pytest.fixture
def charts(monkeypatch):
    """Repliz's answers by genre; a genre in ``lost`` never answers."""
    lost, asked = set(), []

    def call(auth, method, path, timeout, params):
        asked.append(params["genre"])
        if params["genre"] in lost:
            raise r.ReplizError(502, "lost")
        return {"docs": [{"id": params["genre"]}]}

    monkeypatch.setattr(repliz_music, "_call", call)
    monkeypatch.setattr(repliz_music, "_charts", {})
    return lost, asked


def test_music_search_leaves_out_a_genre_that_does_not_answer(charts):
    charts[0].add("POP")
    found = {t["id"] for t in repliz_music.every_genre(AUTH, "7DAY")}
    assert "POP" not in found and "WORLD_MUSIC" in found


def test_music_search_says_so_when_repliz_is_down(charts):
    charts[0].update(get_args(repliz_music.Genre))
    with pytest.raises(r.ReplizError):
        repliz_music.every_genre(AUTH, "7DAY")


def test_a_chart_is_asked_once(charts):
    for _ in range(2):
        repliz_music.trending(AUTH, "7DAY", "POP")
    assert charts[1] == ["POP"]


def test_an_old_chart_is_shown_when_repliz_does_not_answer(charts, monkeypatch):
    repliz_music.trending(AUTH, "7DAY", "POP")
    monkeypatch.setattr(repliz_music, "KEEP_SECONDS", -1)
    charts[0].add("POP")
    assert repliz_music.trending(AUTH, "7DAY", "POP") == [dict.fromkeys(repliz_music._SHOWN) | {"id": "POP"}]
