"""The Report menu: own accounts for everyone, all of them for the listed few."""
import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import repliz_routes
import repliz_social as r
import repliz_stats
import report_access
import report_routes
import team_identity

ME, BOSS = "ani@x.com", "bos@x.com"
ACCOUNTS = [{"_id": "a1", "name": "Bunda", "type": "tiktok", "tags": ["clipper", r.owner_tag(ME)]},
            {"_id": "b1", "name": "Budi", "type": "tiktok", "tags": ["clipper", r.owner_tag("budi@x.com")]},
            {"_id": "z1", "name": "Bukan clipper", "type": "tiktok", "tags": []}]
POSTS = [("a1", "success", "2027-01-01T18:00:00.000Z", None), ("a1", "error", "2027-01-01T05:00:00.000Z", "limit"),
         ("a1", "error", "2027-01-01T06:00:00.000Z", "limit"), ("b1", "pending", "2027-01-03T05:00:00.000Z", None),
         ("z1", "success", "2027-01-03T05:00:00.000Z", None)]
RANGE = {"start": "2027-01-01T00:00:00+07:00", "end": "2027-01-31T23:59:59+07:00"}


@pytest.fixture
def api(monkeypatch):
    def handler(request):
        path = request.url.path.removeprefix("/public")
        if path == "/account":
            return httpx.Response(200, json={"docs": ACCOUNTS, "totalPages": 1})
        if path == "/schedule":  # ignores the filters on purpose
            return httpx.Response(200, json={"totalPages": 1, "docs": [
                {"_id": str(i), "accountId": a, "status": s, "scheduleAt": t, "errorMessage": e}
                for i, (a, s, t, e) in enumerate(POSTS)]})
        if path.endswith("/statistic"):
            return httpx.Response(200, json={"followersCount": 7})
        return httpx.Response(200, json=next(a for a in ACCOUNTS if a["_id"] == path[9:]))

    async def members(everyone):
        return [ME, "budi@x.com"] if everyone else []

    real = httpx.Client
    monkeypatch.setattr(r.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(r, "team_auth", lambda: ("ak", "sk"))
    monkeypatch.setattr(repliz_routes.member_keys, "enabled", lambda: True)
    monkeypatch.setattr(report_access, "members", members)
    monkeypatch.setenv("REPORT_ALL_EMAILS", f" {BOSS.upper()}, lain@x.com")
    monkeypatch.delenv("BILLING_ENABLED", raising=False)
    monkeypatch.setattr(team_identity, "enabled", lambda: True)
    monkeypatch.setattr(team_identity, "member_email", lambda req: req.headers.get("x-test"))
    app = FastAPI()
    app.include_router(report_routes.router)
    return lambda who, path="", **q: TestClient(app, headers={"x-test": who}).get(f"/api/report{path}", params=q)


def test_own_report_counts_by_the_teams_day(api):
    d = api(ME, **RANGE).json()
    assert [a["id"] for a in d["accounts"]] == ["a1"]
    assert sorted((c["day"], c["kind"], c["n"]) for c in d["counts"]) == [
        ("2027-01-01", "failed", 2), ("2027-01-02", "published", 1)]
    assert d["failures"] == [{"account": "a1", "reason": "limit", "n": 2}]


def test_listed_email_sees_every_clipper_account_with_its_owner(api):
    d = api(BOSS, everyone=True, **RANGE).json()
    assert {a["id"]: a["owner"] for a in d["accounts"]} == {"a1": ME, "b1": "budi@x.com"}
    assert {c["account"] for c in d["counts"]} == {"a1", "b1"}


def test_others_cannot_open_everyones(api, monkeypatch):
    assert api(ME, everyone=True, **RANGE).status_code == 403
    assert api(ME, "/accounts/b1", everyone=True).status_code == 403
    monkeypatch.setenv("REPORT_ALL_EMAILS", "")
    assert api(BOSS, everyone=True, **RANGE).status_code == 403


@pytest.mark.parametrize("who, account, everyone, code", [
    (ME, "a1", False, 200), (ME, "b1", False, 404), (BOSS, "b1", True, 200), (BOSS, "z1", True, 404)])
def test_account_statistics_follow_the_same_rule(api, who, account, everyone, code):
    assert api(who, f"/accounts/{account}", everyone=everyone).status_code == code


@pytest.mark.parametrize("platform, raw, want", [
    ("tiktok", {"followersCount": 9, "metrics": [{"date": "2026-12-30", "videoViews": 5, "dailyTotalFollowers": -2}]}, (9, -2, 5, 1)),
    ("tiktok", {"followersCount": 9}, (9, None, None, 0)),
    ("youtube", {"subscribersCount": 4, "summary": {"views": 8, "subscribersGained": 3, "subscribersLost": 1},
                 "metrics": [{"date": "2026-12-30", "views": 8}]}, (4, 2, 8, 1)),
    ("facebook", {"followersCount": 4, "summary": None, "metrics": []}, (4, None, None, 0))])
def test_statistics_take_one_shape(platform, raw, want):
    s = repliz_stats.normalize(platform, raw)
    assert (s["followers"], s["gained"], s["total"], len(s["days"])) == want
