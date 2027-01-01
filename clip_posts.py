"""Where each clip of a job was sent, kept next to the clips so the cards can
say which ones are already scheduled. The live list is repliz_schedule.py."""
import glob
import json
import os
import threading

FILE = ".posts.json"
_lock = threading.Lock()


def _read(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def rows(job_dir) -> list:
    return _read(os.path.join(job_dir, FILE))


def _write(path, rows):
    with open(path + ".tmp", "w") as f:
        json.dump(rows, f)
    os.replace(path + ".tmp", path)


def record(job_dir, clip_index, request_id, platform, at):
    path = os.path.join(job_dir, FILE)
    with _lock:
        _write(path, [*_read(path), {"clip": clip_index, "id": request_id,
                                     "platform": platform, "at": at}])


def _jobs(output_dir):
    return glob.glob(os.path.join(glob.escape(output_dir), "*", FILE))


def _change(output_dir, request_id, change):
    """Rewrite the row of a post, whichever job it came from; None drops it."""
    with _lock:
        for path in _jobs(output_dir):
            rows = _read(path)
            if any(r["id"] == request_id for r in rows):
                new = [change(r) if r["id"] == request_id else r for r in rows]
                _write(path, [r for r in new if r])


def forget(output_dir, request_id):
    _change(output_dir, request_id, lambda row: None)


def move(output_dir, request_id, at):
    _change(output_dir, request_id, lambda row: {**row, "at": at})


def twins(output_dir, request_id) -> list:
    """The other posts of the same clip."""
    for path in _jobs(output_dir):
        rows = _read(path)
        clip = next((r["clip"] for r in rows if r["id"] == request_id), None)
        if clip is not None:
            return [r["id"] for r in rows if r["clip"] == clip and r["id"] != request_id]
    return []


def with_posts(result, job_dir):
    """The job result plus ``posts`` on each clip that was sent somewhere. A
    copy, never the live record."""
    rows = _read(os.path.join(job_dir, FILE))
    if not rows or not isinstance(result, dict):
        return result
    return {**result, "clips": [
        {**clip, "posts": [r for r in rows if r["clip"] == i]}
        for i, clip in enumerate(result.get("clips") or [])]}
