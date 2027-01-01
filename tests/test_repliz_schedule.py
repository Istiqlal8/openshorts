"""The Schedule menu: a member sees and cancels only their own Repliz posts."""
import asyncio
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import clip_posts
import repliz_routes
import repliz_schedule
import repliz_social as r
import team_identity

ME = "ani@x.com"
ACCOUNTS = {
    "a1": {"_id": "a1", "name": "Bunda", "type": "tiktok", "isConnected": False, "tags": ["clipper", r.owner_tag(ME)]},
    "b1": {"_id": "b1", "name": "Budi", "type": "tiktok", "isConnected": True, "tags": ["clipper", r.owner_tag("budi@x.com")]},
}
POSTS = [{"_id": f"p{i}", "accountId": "a1", "status": "pending", "scheduleAt": f"2027-01-0{i}T05:00:00Z",
          "description": f"teks {i}", "medias": [{"url": "https://cdn/v.mp4"}], "account": {"type": "tiktok"}}
         for i in (1, 2, 3)]
POSTS += [{"_id": "x1", "accountId": "b1", "status": "pending"}, {"_id": "d1", "accountId": "a1", "status": "success"}]


@pytest.fixture
def api(monkeypatch, tmp_path):
    calls = []

    def handler(request):
        path, q = request.url.path.removeprefix("/public"), request.url.params
        calls.append((request.method, path, q))
        if request.method == "DELETE":
            return httpx.Response(204)
        if path == "/account":
            return httpx.Response(200, json={"docs": list(ACCOUNTS.values()), "totalPages": 1})
        if path.startswith("/account/"):
            return httpx.Response(200, json=ACCOUNTS[path[9:]])
        if path == "/schedule":  # ignores the filters on purpose
            page, limit = int(q["page"]), int(q["limit"])
            rows = POSTS[:4]
            return httpx.Response(200, json={"docs": rows[(page - 1) * limit:page * limit],
                                             "totalPages": -(-len(rows) // limit)})
        return httpx.Response(200, json=next(p for p in POSTS if p["_id"] == path[10:]))

    real = httpx.Client
    monkeypatch.setattr(r.httpx, "Client", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    monkeypatch.setattr(r, "team_auth", lambda: ("ak", "sk"))
    monkeypatch.setattr(repliz_routes.member_keys, "enabled", lambda: True)
    monkeypatch.setattr(repliz_routes, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.delenv("BILLING_ENABLED", raising=False)
    monkeypatch.setattr(team_identity, "enabled", lambda: True)
    monkeypatch.setattr(team_identity, "member_email", lambda req: req.headers.get("x-test"))
    app = FastAPI()
    app.include_router(repliz_routes.router)
    client = TestClient(app, headers={"x-test": ME})
    client.calls = calls
    return client


def ids(resp):
    return [p["id"] for p in resp.json()["posts"]]


def test_lists_own_posts_even_of_an_account_that_lost_its_login(api):
    assert ids(api.get("/api/repliz/schedule")) == ["p1", "p2", "p3"]


def test_ended_posts_come_latest_first(api):
    first = api.get("/api/repliz/schedule", params={"status": "success", "limit": 2})
    second = api.get("/api/repliz/schedule", params={"status": "success", "limit": 2, "page": 2})
    assert (ids(first), ids(second)) == (["p3"], ["p2", "p1"])


def test_a_member_without_accounts_never_asks_for_the_whole_workspace(api):
    resp = api.get("/api/repliz/schedule", headers={"x-test": "baru@x.com"})
    assert (ids(resp), [c for c in api.calls if c[1] == "/schedule"]) == ([], [])


def test_cancel_removes_the_post_and_its_mark_on_the_clip(api, tmp_path):
    (tmp_path / "job").mkdir()
    clip_posts.record(str(tmp_path / "job"), 0, "repliz:p1", "tiktok", "2027-01-01T05:00:00Z")
    assert api.delete("/api/repliz/schedule/p1").status_code == 200
    assert api.calls[-1][:2] == ("DELETE", "/schedule/p1")
    assert "posts" not in clip_posts.with_posts({"clips": [{}]}, str(tmp_path / "job"))["clips"][0]


@pytest.mark.parametrize("post, code", [("x1", 404), ("d1", 409)])
def test_cancel_refuses_another_members_or_a_published_post(api, post, code):
    assert api.delete(f"/api/repliz/schedule/{post}").status_code == code
    assert not [c for c in api.calls if c[0] == "DELETE"]


def test_clip_carries_only_its_own_posts(tmp_path):
    clip_posts.record(str(tmp_path), 1, "repliz:p1", "tiktok", "t")
    clips = clip_posts.with_posts({"clips": [{}, {}]}, str(tmp_path))["clips"]
    assert [len(c["posts"]) for c in clips] == [0, 1]


def _rows(*pairs):
    return [{"clip": c, "id": f"repliz:{i}"} for c, i in pairs]


def test_taken_clips_ignores_deleted_posts_and_other_accounts(api):
    rows = _rows((0, "p1"), (1, "gone"), (2, "x1"))
    assert repliz_schedule.taken_clips(("ak", "sk"), ME, "repliz:a1", rows) == [0]


def test_a_failed_post_can_be_sent_again(api, monkeypatch):
    monkeypatch.setitem(POSTS[0], "status", "error")
    assert repliz_schedule.taken_clips(("ak", "sk"), ME, "repliz:a1", _rows((0, "p1"))) == []


@pytest.fixture
def send(api, tmp_path, monkeypatch):
    app = pytest.importorskip("app")
    monkeypatch.setattr(app, "OUTPUT_DIR", str(tmp_path))
    (tmp_path / "job").mkdir()
    sent = []

    async def publish():
        await asyncio.sleep(0.05)
        sent.append(1)
        return {"request_id": "repliz:p1", "publish_at": "2027-01-01T05:00:00Z"}

    req = SimpleNamespace(job_id="job", clip_index=0, platforms=["tiktok"])
    request = SimpleNamespace(headers={"x-test": ME})
    return sent, lambda: app._post_once(request, req, "repliz:a1", publish)


@pytest.mark.parametrize("together", [True, False])
def test_a_clip_never_goes_twice_to_the_same_account(send, together):
    sent, post = send

    async def go():
        if together:
            return await asyncio.gather(post(), post(), return_exceptions=True)
        return [await post(), *await asyncio.gather(post(), return_exceptions=True)]
    second = asyncio.run(go())[1]
    assert (len(sent), second.status_code) == (1, 409)
