"""Which member submitted which job, as a sidecar in the job's own folder.

The sidecar lives and dies with the job directory, so the retention sweep
that deletes a job also drops it from its owner's list.
"""
import glob
import json
import os
import time

import job_cancel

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


def owner(job_dir):
    """The email of the member who submitted this job, or None."""
    return (_read(os.path.join(job_dir, STAMP)) or {}).get("email")


def list_for(output_dir, email):
    """This member's jobs, newest first: [{job_id, source, created_at}]."""
    try:
        names = os.listdir(output_dir)
    except FileNotFoundError:
        return []
    found = []
    for job_id in names:
        meta = _read(os.path.join(output_dir, job_id, STAMP))
        if meta and meta.get("email") == email and not job_cancel.requested(os.path.join(output_dir, job_id)):
            found.append({"job_id": job_id, "source": meta.get("source"),
                          "created_at": meta.get("created_at")})
    return sorted(found, key=lambda j: j["created_at"] or 0, reverse=True)


def _title(job_dir):
    found = glob.glob(os.path.join(glob.escape(job_dir), "*_metadata.json"))
    return os.path.basename(found[0])[:-len("_metadata.json")] if found else None


def list_all(output_dir):
    """Every job on disk, newest first: [{job_id, email, source, title, created_at}].

    Jobs from before the owner stamp have no sidecar; they are listed when a
    metadata file says clips were made, dated by the folder.
    """
    try:
        names = os.listdir(output_dir)
    except FileNotFoundError:
        return []
    found = []
    for job_id in names:
        job_dir = os.path.join(output_dir, job_id)
        if not os.path.isdir(job_dir) or job_cancel.requested(job_dir):
            continue
        meta = _read(os.path.join(job_dir, STAMP)) or {}
        title = _title(job_dir)
        if not meta and not title:
            continue
        found.append({"job_id": job_id, "email": meta.get("email"),
                      "source": meta.get("source"), "title": title,
                      "created_at": meta.get("created_at") or os.path.getmtime(job_dir)})
    return sorted(found, key=lambda j: j["created_at"] or 0, reverse=True)
