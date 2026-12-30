"""A clip's product choice on disk, and the combined file that goes with it."""
import glob
import json
import os
import re
import threading

import product_videos

_lock = threading.Lock()


def store_choice(job_dir, clip_index, choice):
    """Persist the clip's product choice in its metadata (restores keep it).

    One at a time and swapped in whole: two clips combined together used to
    read the file while the other was still writing it, and answer 500.
    """
    with _lock:
        for path in glob.glob(os.path.join(glob.escape(job_dir), "*_metadata.json")):
            with open(path) as f:
                data = json.load(f)
            shorts = data.get("shorts") or []
            if clip_index >= len(shorts):
                continue
            if choice:
                shorts[clip_index]["product"] = choice
            else:
                shorts[clip_index].pop("product", None)
            tmp = path + ".tmp"
            with open(tmp, "w") as f:
                json.dump(data, f, indent=4)
            os.replace(tmp, path)


def ready_file(job_dir, clip):
    """Name of the up-to-date combined file of a clip, or None."""
    choice = clip.get("product")
    source = os.path.basename(clip.get("video_url") or "")
    product = product_videos.get_product(choice["id"]) if choice and source else None
    if not product:
        return None
    plain = product_videos.combined_name(source, product["id"], choice["layout"])
    prefix = plain[:-len(source)]
    # The "end" layout may carry a voice tag between the two (combined_name).
    wanted = re.compile(re.escape(prefix) + r"(vo[0-9a-zA-Z]+_)?" + re.escape(source))
    inputs = (os.path.join(job_dir, source), product_videos.video_path(product))
    found = [p for p in glob.glob(os.path.join(glob.escape(job_dir), prefix + "*"))
             if wanted.fullmatch(os.path.basename(p)) and product_videos.fresh(p, *inputs)]
    return os.path.basename(max(found, key=os.path.getmtime)) if found else None


def with_urls(result, output_dir, job_id):
    """The job result plus ``product_url`` on each clip whose combined file is
    ready. A copy, never the live record."""
    clips = (result or {}).get("clips") if isinstance(result, dict) else None
    if not any(isinstance(c, dict) and c.get("product") for c in clips or []):
        return result
    job_dir = os.path.join(output_dir, job_id)
    out = []
    for clip in clips:
        name = ready_file(job_dir, clip) if clip.get("product") else None
        out.append({**clip, "product_url": f"/videos/{job_id}/{name}"} if name else clip)
    return {**result, "clips": out}
