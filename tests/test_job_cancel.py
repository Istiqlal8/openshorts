"""Cancelling a clip job: the process dies, the files go, nothing revives it."""
import asyncio
import json
import sys
import time

import pytest
from fastapi import HTTPException

import job_cancel
import team_jobs

app = pytest.importorskip("app")
ME = "ani@x.com"


@pytest.fixture
def make(tmp_path, monkeypatch):
    out, up = tmp_path / "output", tmp_path / "uploads"
    out.mkdir()
    up.mkdir()
    for name, value in {"OUTPUT_DIR": str(out), "UPLOAD_DIR": str(up), "jobs": {}, "_running_jobs": set(),
                        "_draining": False, "_stopping": False, "BILLING_ENABLED": False}.items():
        monkeypatch.setattr(app, name, value)
    monkeypatch.setattr(app.team_identity, "enabled", lambda: True)
    monkeypatch.setattr(app.team_identity, "member_email", lambda req: ME)

    def make(status, cmd=("x",), email=ME):
        folder = out / "job"
        folder.mkdir()
        (folder / app._RESUME_FILE).write_text(json.dumps({"cmd": list(cmd), "priority": 2}))
        (up / "job_v.mp4").write_bytes(b"v")
        team_jobs.stamp(str(folder), email, "https://y/1")
        app.jobs["job"] = {"status": status, "logs": [], "cmd": list(cmd), "env": {},
                           "output_dir": str(folder), "result": None}
        return folder, up / "job_v.mp4"
    return make


def cancel():
    return asyncio.run(app.cancel_job("job", None))


def test_cancel_queued_job_deletes_its_files(make):
    folder, upload = make("queued")
    cancel()
    assert (app.jobs["job"]["status"], folder.exists(), upload.exists()) == ("cancelled", False, False)


def test_cancelled_job_is_skipped_by_the_queue(make, monkeypatch):
    make("queued")
    started = []
    monkeypatch.setattr(app, "run_job_wrapper", lambda job_id: started.append(job_id))

    async def go():
        q = asyncio.PriorityQueue()
        monkeypatch.setattr(app, "job_queue", q)
        monkeypatch.setattr(app, "concurrency_semaphore", asyncio.Semaphore(1))
        q.put_nowait((2, 0, "job"))
        await app.cancel_job("job", None)
        worker = asyncio.create_task(app.process_queue())
        await asyncio.wait_for(q.join(), 5)
        worker.cancel()
    asyncio.run(go())
    assert started == []


def test_cancel_running_job_kills_its_children_and_frees_the_slot(make, tmp_path):
    beat = tmp_path / "beat"
    child = f"import time\nwhile True:\n open({str(beat)!r},'a').write('x'); time.sleep(.05)"
    parent = f"import subprocess,sys; subprocess.run([sys.executable,'-c',{child!r}])"
    folder, _ = make("queued", cmd=(sys.executable, "-c", parent))

    async def go(monkey):
        sem = asyncio.Semaphore(1)
        await sem.acquire()
        q = asyncio.PriorityQueue()
        q.put_nowait((2, 0, "job"))
        await q.get()
        monkey.setattr(app, "concurrency_semaphore", sem)
        monkey.setattr(app, "job_queue", q)
        app._running_jobs.add("job")
        task = asyncio.create_task(app.run_job_wrapper("job"))
        while not beat.exists():
            await asyncio.sleep(0.05)
        await app.cancel_job("job", None)
        await asyncio.wait_for(task, 15)
        return sem.locked()

    with pytest.MonkeyPatch.context() as monkey:
        locked = asyncio.run(go(monkey))
    size = beat.stat().st_size
    time.sleep(0.4)
    assert beat.stat().st_size == size
    assert (locked, app.jobs["job"]["status"], folder.exists()) == (False, "cancelled", False)


def test_cancelled_job_is_not_resumed_after_a_restart(make):
    folder, _ = make("processing")
    job_cancel.request(str(folder))
    app.jobs.clear()
    app._resume_interrupted_jobs()
    assert (app.jobs, folder.exists()) == ({}, False)


def test_cancelled_job_leaves_the_lists_at_once(make):
    folder, _ = make("processing")
    job_cancel.request(str(folder))
    assert team_jobs.list_for(app.OUTPUT_DIR, ME) == team_jobs.list_all(app.OUTPUT_DIR) == []


@pytest.mark.parametrize("status, email, code", [("processing", "budi@x.com", 404), ("completed", ME, 409)])
def test_cancel_refuses_another_members_or_a_finished_job(make, status, email, code):
    folder, _ = make(status, email=email)
    with pytest.raises(HTTPException) as e:
        cancel()
    assert (e.value.status_code, folder.exists()) == (code, True)
