"""Member keys: each member's API keys on the server, encrypted, by email."""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import member_key_routes
import member_keys
import team_identity


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(member_keys, "KEYS_DIR", str(tmp_path))
    monkeypatch.setenv("MEMBER_KEYS_SECRET", "test-secret")
    return tmp_path


def test_saved_key_reads_back(store):
    member_keys.put("ani@x.com", {"zernio": "sk_ani"})
    assert member_keys.get("ani@x.com") == (True, {"zernio": "sk_ani"})


def test_keys_are_encrypted_on_disk(store):
    member_keys.put("ani@x.com", {"groq": "gsk_secret_value"})
    assert "gsk_secret_value" not in (store / member_keys.FILE).read_text()


def test_members_do_not_see_each_others_keys(store):
    member_keys.put("ani@x.com", {"zernio": "sk_ani"})
    assert member_keys.get("budi@x.com") == (False, {})


def test_empty_value_removes_a_key(store):
    member_keys.put("ani@x.com", {"zernio": "sk_ani", "groq": "gsk_1"})
    assert member_keys.put("ani@x.com", {"zernio": ""}) == (True, {"groq": "gsk_1"})


def test_unknown_names_are_ignored(store):
    member_keys.put("ani@x.com", {"stripe": "nope"})
    assert json.loads((store / member_keys.FILE).read_text()) == {"ani@x.com": {}}


def test_another_secret_cannot_read_the_file(store, monkeypatch):
    member_keys.put("ani@x.com", {"zernio": "sk_ani"})
    monkeypatch.setenv("MEMBER_KEYS_SECRET", "other")
    assert member_keys.get("ani@x.com") == (True, {})


def test_without_secret_the_feature_is_off(store, monkeypatch):
    monkeypatch.delenv("MEMBER_KEYS_SECRET")
    with pytest.raises(RuntimeError):
        member_keys.put("ani@x.com", {"zernio": "sk"})


@pytest.fixture
def client(store, monkeypatch):
    monkeypatch.setenv("CF_ACCESS_TEAM_DOMAIN", "t.cloudflareaccess.com")
    monkeypatch.setenv("CF_ACCESS_AUD", "aud")
    monkeypatch.setattr(team_identity, "member_email",
                        lambda request: request.headers.get("x-test-email"))
    app = FastAPI()
    app.include_router(member_key_routes.router)
    return TestClient(app)


def test_route_saves_and_returns_only_the_callers_keys(client):
    client.put("/api/me/keys", json={"zernio": "sk_ani"}, headers={"x-test-email": "ani@x.com"})
    body = client.get("/api/me/keys", headers={"x-test-email": "budi@x.com"}).json()
    assert (body["email"], body["stored"], body["keys"]) == ("budi@x.com", False, {})


def test_route_needs_the_team_login(client):
    assert client.get("/api/me/keys").status_code == 401


def test_route_is_off_without_the_secret(client, monkeypatch):
    monkeypatch.delenv("MEMBER_KEYS_SECRET")
    assert client.get("/api/me/keys", headers={"x-test-email": "ani@x.com"}).json() == {"enabled": False}


def test_route_hidden_on_the_cloud(client, monkeypatch):
    monkeypatch.setenv("BILLING_ENABLED", "1")
    assert client.get("/api/me/keys", headers={"x-test-email": "ani@x.com"}).status_code == 404
