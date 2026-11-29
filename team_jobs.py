"""Which member submitted which job, as a sidecar in the job's own folder.

The sidecar lives and dies with the job directory, so the retention sweep
that deletes a job also drops it from its owner's list.
"""
import json
import os
import time

STAMP = ".member.json"


def stamp(job_dir, email, source):
    try:
        os.makedirs(job_dir, exist_ok=True)
        with open(os.path.join(job_dir, STAMP), "w") as f:
            json.dump({"email": email, "source": source, "created_at": time.time()}, f)
    except Exception as e:
        print(f"⚠️ [Team] Could not stamp job owner in {job_dir}: {e}")


def _read(path):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


def list_for(output_dir, email):
    """This member's jobs, newest first: [{job_id, source, created_at}]."""
    try:
        names = os.listdir(output_dir)
    except FileNotFoundError:
        return []
    found = []
    for job_id in names:
        meta = _read(os.path.join(output_dir, job_id, STAMP))
        if meta and meta.get("email") == email:
            found.append({"job_id": job_id, "source": meta.get("source"),
                          "created_at": meta.get("created_at")})
    return sorted(found, key=lambda j: j["created_at"] or 0, reverse=True)
