"""The backend serves the built dashboard at / without shadowing the API."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import dashboard_static


@pytest.fixture
def dist(tmp_path, monkeypatch):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>app</html>")
    (tmp_path / "assets" / "main-abc.js").write_text("js")
    monkeypatch.setattr(dashboard_static, "DIST_DIR", str(tmp_path))
    return tmp_path


def _client(billing=False):
    app = FastAPI()

    @app.get("/api/ping")
    def ping():
        return {"ok": True}

    dashboard_static.mount(app, billing)
    return TestClient(app)


def test_index_is_served_uncached(dist):
    res = _client().get("/")
    assert (res.text, res.headers["cache-control"]) == ("<html>app</html>", "no-store, must-revalidate")


def test_hashed_assets_are_cached(dist):
    assert "immutable" in _client().get("/assets/main-abc.js").headers["cache-control"]


def test_api_routes_still_win(dist):
    assert _client().get("/api/ping").json() == {"ok": True}


def test_not_mounted_on_the_cloud(dist):
    assert _client(billing=True).get("/").status_code == 404


def test_not_mounted_without_a_build(tmp_path, monkeypatch):
    monkeypatch.setattr(dashboard_static, "DIST_DIR", str(tmp_path / "missing"))
    assert _client().get("/").status_code == 404
