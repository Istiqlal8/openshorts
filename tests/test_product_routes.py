"""/api/products: the team's shared product-video library over HTTP."""
import shutil
import subprocess

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import product_routes
import product_videos as pv

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(pv, "PRODUCTS_DIR", str(tmp_path / "products"))
    monkeypatch.setenv("BILLING_ENABLED", "0")
    app = FastAPI()
    app.include_router(product_routes.router)
    return TestClient(app)


@pytest.fixture
def video_bytes(tmp_path):
    path = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=10:d=1",
                    "-c:v", "libx264", "-preset", "ultrafast", str(path)], check=True)
    return path.read_bytes()


def _upload(client, data, name="Buku"):
    return client.post("/api/products", data={"name": name},
                       files={"file": ("buku.mp4", data, "video/mp4")})


@needs_ffmpeg
def test_uploaded_product_is_listed_with_its_video_url(client, video_bytes):
    row = _upload(client, video_bytes).json()
    listed = client.get("/api/products").json()["products"]
    assert listed == [row] and row["video_url"] == f"/api/products/{row['id']}/video"


@needs_ffmpeg
def test_listing_never_exposes_the_file_name(client, video_bytes):
    _upload(client, video_bytes)
    assert "file" not in client.get("/api/products").json()["products"][0]


def test_upload_that_is_not_a_video_is_refused(client):
    assert _upload(client, b"not a video").status_code == 400


@needs_ffmpeg
def test_product_video_is_served(client, video_bytes):
    row = _upload(client, video_bytes).json()
    assert client.get(row["video_url"]).content == video_bytes


@needs_ffmpeg
def test_deleted_product_is_gone_from_the_list(client, video_bytes):
    row = _upload(client, video_bytes).json()
    client.delete(f"/api/products/{row['id']}")
    assert client.get("/api/products").json()["products"] == []


def test_unknown_product_is_404(client):
    assert client.delete("/api/products/nope").status_code == 404


def test_routes_do_not_exist_in_hosted_mode(client, monkeypatch):
    monkeypatch.setenv("BILLING_ENABLED", "1")
    assert client.get("/api/products").status_code == 404


def _seed(names):
    """Products in the index without encoding videos: newest is the last name."""
    rows = [{"id": f"p{i}", "name": n, "file": f"p{i}.mp4", "added_by": "ani@x.com",
             "created_at": i + 1} for i, n in enumerate(names)]
    pv._write_index(rows)


def test_page_reports_the_total(client):
    _seed(["a", "b", "c", "d", "e"])
    body = client.get("/api/products", params={"offset": 1, "limit": 2}).json()
    assert (body["total"], [p["name"] for p in body["products"]]) == (5, ["d", "c"])


def test_search_matches_the_name(client):
    _seed(["Buku Iqro", "Mushaf", "Buku Doa"])
    body = client.get("/api/products", params={"q": "buku", "limit": 50}).json()
    assert [p["name"] for p in body["products"]] == ["Buku Doa", "Buku Iqro"]


def test_bulk_delete_removes_the_listed_ids(client):
    _seed(["a", "b", "c"])
    assert client.post("/api/products/bulk-delete", json={"ids": ["p0", "p2"]}).json() == {"deleted": 2}
    assert [p["id"] for p in client.get("/api/products").json()["products"]] == ["p1"]


def test_bulk_delete_all_matching_follows_the_search(client):
    _seed(["Buku Iqro", "Mushaf", "Buku Doa"])
    client.post("/api/products/bulk-delete", json={"all_matching": True, "q": "buku"})
    assert [p["name"] for p in client.get("/api/products").json()["products"]] == ["Mushaf"]


def test_patch_sets_the_voiceover_script(client):
    _seed(["Buku"])
    row = client.patch("/api/products/p0", json={"script": "Beli sekarang"}).json()
    assert (row["script"], row["name"]) == ("Beli sekarang", "Buku")


def test_patch_unknown_product_is_404(client):
    assert client.patch("/api/products/nope", json={"name": "x"}).status_code == 404
