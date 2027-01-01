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


def forget(output_dir, request_id):
    """Drop a post that was cancelled, whichever job it came from."""
    with _lock:
        for path in glob.glob(os.path.join(glob.escape(output_dir), "*", FILE)):
            rows = _read(path)
            kept = [r for r in rows if r["id"] != request_id]
            if len(kept) != len(rows):
                _write(path, kept)


def with_posts(result, job_dir):
    """The job result plus ``posts`` on each clip that was sent somewhere. A
    copy, never the live record."""
    rows = _read(os.path.join(job_dir, FILE))
    if not rows or not isinstance(result, dict):
        return result
    return {**result, "clips": [
        {**clip, "posts": [r for r in rows if r["clip"] == i]}
        for i, clip in enumerate(result.get("clips") or [])]}
