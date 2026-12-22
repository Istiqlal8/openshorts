"""/api/team/results: every team job, searchable and paged."""
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import team_jobs
import team_results


def _job(root, job_id, email=None, source=None, title=None, created_at=None):
    d = root / job_id
    d.mkdir()
    if email is not None or source is not None:
        (d / team_jobs.STAMP).write_text(json.dumps(
            {"email": email, "source": source, "created_at": created_at}))
    if title:
        (d / f"{title}_metadata.json").write_text("{}")
    return d


@pytest.fixture
def output(tmp_path, monkeypatch):
    root = tmp_path / "output"
    root.mkdir()
    monkeypatch.setattr(team_results, "OUTPUT_DIR", str(root))
    monkeypatch.delenv("CF_ACCESS_TEAM_DOMAIN", raising=False)
    return root


def _client(describe=None, billing=False):
    app = FastAPI()
    app.include_router(team_results.make_router(
        describe or (lambda _id: {"status": "completed", "clips": 3}), billing))
    return TestClient(app)


def test_list_all_includes_every_member_newest_first(output):
    _job(output, "a", "ani@x.com", "https://y/1", created_at=1)
    _job(output, "b", "budi@x.com", "https://y/2", created_at=2)
    assert [j["job_id"] for j in team_jobs.list_all(str(output))] == ["b", "a"]


def test_list_all_keeps_unstamped_jobs_that_made_clips(output):
    _job(output, "old", title="Talk")
    _job(output, "empty")
    assert [(j["job_id"], j["title"]) for j in team_jobs.list_all(str(output))] == [("old", "Talk")]


def test_search_matches_title_source_or_member(output):
    _job(output, "a", "ani@x.com", "https://y/1", title="Resep Rendang", created_at=1)
    _job(output, "b", "budi@x.com", "https://y/2", title="Kajian", created_at=2)
    body = _client().get("/api/team/results", params={"q": "rendang"}).json()
    assert [j["job_id"] for j in body["jobs"]] == ["a"]


def test_member_filter_and_member_list(output):
    _job(output, "a", "ani@x.com", "u1", created_at=1)
    _job(output, "b", "budi@x.com", "u2", created_at=2)
    body = _client().get("/api/team/results", params={"member": "budi@x.com"}).json()
    assert ([j["job_id"] for j in body["jobs"]], body["members"]) == (["b"], ["ani@x.com", "budi@x.com"])


def test_pages_report_the_full_total(output):
    for i in range(5):
        _job(output, f"j{i}", "ani@x.com", f"u{i}", created_at=i + 1)
    body = _client().get("/api/team/results", params={"offset": 2, "limit": 2}).json()
    assert (body["total"], [j["job_id"] for j in body["jobs"]]) == (5, ["j2", "j1"])


def test_row_carries_status_and_clip_count(output):
    _job(output, "a", "ani@x.com", "u1", created_at=1)
    job = _client().get("/api/team/results").json()["jobs"][0]
    assert (job["status"], job["clips"]) == ("completed", 3)


def test_ids_only_returns_just_the_finished_jobs(output):
    _job(output, "a", "ani@x.com", "u1", created_at=1)
    _job(output, "b", "ani@x.com", "u2", created_at=2)
    status = {"a": "completed", "b": "processing"}
    client = _client(lambda job_id: {"status": status[job_id], "clips": None})
    assert client.get("/api/team/results", params={"ids_only": True}).json() == {"total": 1, "ids": ["a"]}


def test_hidden_on_the_cloud(output):
    assert _client(billing=True).get("/api/team/results").status_code == 404


def test_needs_the_team_login_when_it_is_on(output, monkeypatch):
    monkeypatch.setenv("CF_ACCESS_TEAM_DOMAIN", "t.cloudflareaccess.com")
    monkeypatch.setenv("CF_ACCESS_AUD", "aud")
    assert _client().get("/api/team/results").status_code == 401
