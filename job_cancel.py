"""Stopping a clip job its member no longer wants (self-host).

A cancel is a marker file in the job's folder. The instance running the job
sees it, kills the job's processes and deletes its files. Being on disk, it
also holds during a deploy handover, when the request can land on another
instance than the one running the job, and keeps the job from being resumed.
"""
import glob
import os
import shutil
import signal

MARK = ".cancelled"


def request(job_dir):
    with open(os.path.join(job_dir, MARK), "w"):
        pass


def requested(job_dir) -> bool:
    return os.path.exists(os.path.join(job_dir, MARK))


def kill(process):
    """Kill the job and what it started (ffmpeg would keep writing). The job
    leads its own process group, see app._job_preexec."""
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def delete_files(job_dir, upload_dir, job_id):
    for path in glob.glob(os.path.join(upload_dir, f"{glob.escape(job_id)}_*")):
        try:
            os.remove(path)
        except OSError:
            pass
    shutil.rmtree(job_dir, ignore_errors=True)
