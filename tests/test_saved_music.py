"""Each member's saved TikTok tracks (saved_music.py, saved_music_routes.py)."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import member_keys
import saved_music
import saved_music_routes
import team_identity

URL = "/api/music/saved"


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(member_keys, "KEYS_DIR", str(tmp_path))
    monkeypatch.setenv("MEMBER_KEYS_SECRET", "test-secret")
    monkeypatch.delenv("BILLING_ENABLED", raising=False)
    monkeypatch.setattr(team_identity, "enabled", lambda: True)
    monkeypatch.setattr(team_identity, "member_email", lambda req: req.headers.get("x-test"))
    app = FastAPI()
    app.include_router(saved_music_routes.router)
    return TestClient(app, headers={"x-test": "ani@x.com"})


def ids(resp):
    return [t["id"] for t in resp.json()["tracks"]]


def test_save_lists_the_last_saved_first_without_doubles(client):
    for track in ("1", "2", "1"):
        client.post(URL, json={"id": track, "name": "Iqro'"})
    assert ids(client.get(URL)) == ["1", "2"]


def test_saved_tracks_are_not_shown_to_another_member(client):
    client.post(URL, json={"id": "1"})
    assert ids(client.get(URL, headers={"x-test": "budi@x.com"})) == []


def test_remove_drops_only_that_track(client):
    client.post(URL, json={"id": "1"})
    client.post(URL, json={"id": "2"})
    assert ids(client.delete(f"{URL}/1")) == ["2"]


def test_save_refuses_more_than_the_limit(client, monkeypatch):
    monkeypatch.setattr(saved_music, "MAX_TRACKS", 1)
    client.post(URL, json={"id": "1"})
    assert client.post(URL, json={"id": "2"}).status_code == 409


def test_save_refuses_an_address_that_is_not_https(client):
    assert client.post(URL, json={"id": "1", "url": "javascript:alert(1)"}).status_code == 422


def test_saved_music_needs_a_signed_in_member(client):
    assert client.get(URL, headers={"x-test": ""}).status_code == 401
