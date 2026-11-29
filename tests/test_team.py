import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

import team_access
import team_identity
import team_jobs

TEAM, AUD = "acme.cloudflareaccess.com", "aud-tag"


class _Key:
    def __init__(self, key):
        self.key = key


class _Jwks:
    def __init__(self, public_key):
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token):
        return _Key(self.public_key)


@pytest.fixture(scope="module")
def keys():
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private, _Jwks(private.public_key())


def _token(private, **claims):
    body = {"email": "Ana@Example.com", "aud": AUD, "iss": f"https://{TEAM}",
            "exp": int(time.time()) + 60, **claims}
    return jwt.encode(body, private, algorithm="RS256")


def test_valid_access_token_yields_lowercased_email(keys):
    private, jwks = keys
    assert team_identity.email_from_token(_token(private), TEAM, AUD, jwks) == "ana@example.com"


def test_token_for_another_application_is_rejected(keys):
    private, jwks = keys
    with pytest.raises(jwt.InvalidAudienceError):
        team_identity.email_from_token(_token(private, aud="other"), TEAM, AUD, jwks)


def test_token_signed_by_another_key_is_rejected(keys):
    _, jwks = keys
    forger = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    with pytest.raises(jwt.InvalidSignatureError):
        team_identity.email_from_token(_token(forger), TEAM, AUD, jwks)


def test_identity_is_off_without_env(monkeypatch):
    monkeypatch.delenv("CF_ACCESS_TEAM_DOMAIN", raising=False)
    monkeypatch.delenv("CF_ACCESS_AUD", raising=False)
    assert team_identity.member_email(object()) is None


def test_with_email_adds_once():
    include = [{"email": {"email": "a@x.co"}}]
    assert team_access.emails(team_access.with_email(include, "a@x.co")) == ["a@x.co"]


def test_without_email_keeps_other_rules():
    include = [{"email": {"email": "a@x.co"}}, {"email_domain": {"domain": "x.co"}}]
    assert team_access.without_email(include, "a@x.co") == [{"email_domain": {"domain": "x.co"}}]


def test_policy_unconfigured_without_token():
    assert not team_access.AccessPolicy(env={}).configured


def test_jobs_are_listed_only_for_their_member(tmp_path):
    team_jobs.stamp(str(tmp_path / "j1"), "ana@x.co", "https://youtu.be/1")
    team_jobs.stamp(str(tmp_path / "j2"), "budi@x.co", "https://youtu.be/2")
    assert [j["job_id"] for j in team_jobs.list_for(str(tmp_path), "ana@x.co")] == ["j1"]


def test_jobs_list_newest_first(tmp_path, monkeypatch):
    for job_id, at in (("old", 100.0), ("new", 200.0)):
        monkeypatch.setattr(team_jobs.time, "time", lambda at=at: at)
        team_jobs.stamp(str(tmp_path / job_id), "ana@x.co", None)
    assert [j["job_id"] for j in team_jobs.list_for(str(tmp_path), "ana@x.co")] == ["new", "old"]
