"""The product a clip was generated with: rendered by the job itself, offered as
``product_url``, put in the ZIP, and stored without two saves colliding."""
import asyncio
import json
import os
import threading
import zipfile

import pytest

import app
import clip_products
import product_videos as pv

CHOICE = {"id": "p1", "layout": "cover"}


@pytest.fixture
def job(tmp_path, monkeypatch):
    monkeypatch.setattr(pv, "PRODUCTS_DIR", str(tmp_path / "products"))
    monkeypatch.setattr(app, "OUTPUT_DIR", str(tmp_path / "output"))
    pv._write_index([{"id": "p1", "name": "Buku", "file": "p1.mp4", "created_at": 1}])
    (tmp_path / "products" / "p1.mp4").write_bytes(b"p")
    folder = tmp_path / "output" / "job"
    folder.mkdir(parents=True)
    clips = [{"video_url": f"/videos/job/v_clip_{n}.mp4", "product": dict(CHOICE)} for n in (1, 2)]
    for n in (1, 2):
        (folder / f"v_clip_{n}.mp4").write_bytes(b"c")
    (folder / "v_metadata.json").write_text(json.dumps({"shorts": clips}))
    record = {"status": "completed", "logs": [], "result": {"clips": clips}}
    monkeypatch.setitem(app.jobs, "job", record)
    return folder, record


def _combine(folder, n=1, name=None):
    path = folder / (name or f"prod_p1_cover_v_clip_{n}.mp4")
    path.write_bytes(b"combined")
    return path


def _fake_render(folder, fail=()):
    def render(job_id, index, clip, voice=None):
        if index in fail:
            raise RuntimeError("boom")
        return str(_combine(folder, index + 1))
    return render


def test_concurrent_saves_keep_every_choice(job):
    folder, _ = job
    meta = folder / "v_metadata.json"
    data = {"shorts": [{} for _ in range(12)], "transcript": "x" * 200_000}
    meta.write_text(json.dumps(data))
    threads = [threading.Thread(target=clip_products.store_choice, args=(str(folder), i, CHOICE))
               for i in range(12)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert all(s["product"] == CHOICE for s in json.loads(meta.read_text())["shorts"])


def test_product_url_only_for_a_ready_combined_file(job):
    folder, record = job
    _combine(folder, 1)
    clips = clip_products.with_urls(record["result"], app.OUTPUT_DIR, "job")["clips"]
    assert clips[0]["product_url"] == "/videos/job/prod_p1_cover_v_clip_1.mp4"
    assert "product_url" not in clips[1] and "product_url" not in record["result"]["clips"][0]


def test_a_combined_file_older_than_the_clip_is_not_offered(job):
    folder, record = job
    os.utime(_combine(folder), (1, 1))
    assert clip_products.ready_file(str(folder), record["result"]["clips"][0]) is None


def test_the_combined_file_of_another_version_is_not_offered(job):
    folder, record = job
    _combine(folder, name="prod_p1_cover_subtitled_1_v_clip_1.mp4")
    assert clip_products.ready_file(str(folder), record["result"]["clips"][0]) is None


def test_the_spoken_combined_file_is_found(job):
    folder, record = job
    clip = {**record["result"]["clips"][0], "product": {"id": "p1", "layout": "end"}}
    name = "prod_p1_end_vo0123456789_v_clip_1.mp4"
    _combine(folder, name=name)
    assert clip_products.ready_file(str(folder), clip) == name


def test_the_job_combines_every_clip_and_survives_a_failure(job, monkeypatch):
    folder, record = job
    monkeypatch.setattr(app, "_clip_product_file", _fake_render(folder, fail={0}))
    asyncio.run(app._combine_job_products("job", {}))
    assert record["status"] == "completed"
    assert (folder / "prod_p1_cover_v_clip_2.mp4").exists()
    assert any("clip 1 failed: boom" in line for line in record["logs"])


def test_the_job_is_processing_while_it_combines(job, monkeypatch):
    folder, record = job
    seen = []
    monkeypatch.setattr(app, "_clip_product_file", lambda *a: seen.append(record["status"]))
    asyncio.run(app._combine_job_products("job", {}))
    assert seen == ["processing", "processing"]


def test_the_zip_holds_the_combined_clips(job, monkeypatch):
    folder, _ = job

    async def ready(*_):
        return True

    async def voice(_):
        return None
    monkeypatch.setattr(app, "_ensure_job_files", ready)
    monkeypatch.setattr(app, "_product_voice", voice)
    monkeypatch.setattr(app, "_clip_product_file", _fake_render(folder))
    response = asyncio.run(app.download_all_clips("job", None))
    with zipfile.ZipFile(response.path) as zf:
        assert zf.namelist() == ["clip_01_prod_p1_cover_v_clip_1.mp4", "clip_02_prod_p1_cover_v_clip_2.mp4"]
