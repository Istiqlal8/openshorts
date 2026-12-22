"""Product videos: a team-wide library, and a clip combined with one of them.

The library is shared by everyone behind the team login (self-host only) and
lives in PRODUCTS_DIR, outside the job output dir, so the job retention sweep
never deletes it. A combined clip is derived on demand from the clip's
CURRENT file, so later edits (hooks, captions, reframes) carry over instead of
going stale. Two layouts:

* ``end``   - the clip, then the product video as a closing segment.
* ``stack`` - the clip on the top half, the product on the bottom half, for
  the clip's duration (the product loops); the clip's audio only.
* ``top``   - the same, with the product on the top half.
"""
import json
import os
import subprocess
import threading
import time
import uuid

from ffmpeg_utils import LOUDNORM_FILTER, QUALITY_FAST, blurred_backdrop, video_encode_args

PRODUCTS_DIR = os.environ.get("PRODUCTS_DIR", "products")
INDEX = "index.json"
LAYOUTS = ("end", "stack", "top")
STACKED = ("stack", "top")
MAX_NAME = 80
_lock = threading.Lock()


class ProductError(Exception):
    pass


# --------------------------------------------------------------------------- #
# Library
# --------------------------------------------------------------------------- #
def _index_path():
    return os.path.join(PRODUCTS_DIR, INDEX)


def _read_index():
    try:
        with open(_index_path()) as f:
            return json.load(f)
    except (OSError, ValueError):
        return []


def _write_index(rows):
    os.makedirs(PRODUCTS_DIR, exist_ok=True)
    tmp = _index_path() + ".tmp"
    with open(tmp, "w") as f:
        json.dump(rows, f, indent=2)
    os.replace(tmp, _index_path())


def list_products():
    """Newest first."""
    return sorted(_read_index(), key=lambda r: r.get("created_at", 0), reverse=True)


def get_product(product_id):
    for row in _read_index():
        if row.get("id") == product_id:
            return row
    return None


def video_path(product):
    return os.path.join(PRODUCTS_DIR, product["file"])


def add_product(name, src_path, added_by=None):
    """Move an uploaded file into the library once ffprobe sees a video in it."""
    info = probe(src_path)
    if not info:
        raise ProductError("That file is not a video ffmpeg can read.")
    product_id = uuid.uuid4().hex[:12]
    row = {"id": product_id, "name": (name or "").strip()[:MAX_NAME] or "Produk",
           "file": f"{product_id}.mp4", "duration": round(info["duration"], 2),
           "width": info["width"], "height": info["height"],
           "added_by": added_by, "created_at": int(time.time())}
    os.makedirs(PRODUCTS_DIR, exist_ok=True)
    os.replace(src_path, video_path(row))
    with _lock:
        _write_index(_read_index() + [row])
    return row


def choice(product_id, layout):
    """The {id, layout} a clip stores, checked against the library."""
    if layout not in LAYOUTS:
        raise ProductError(f"Unknown layout {layout!r}.")
    if not get_product(product_id):
        raise ProductError("That product video is not in the library.")
    return {"id": product_id, "layout": layout}


def delete_product(product_id):
    with _lock:
        rows = _read_index()
        row = next((r for r in rows if r.get("id") == product_id), None)
        if row is None:
            return False
        _write_index([r for r in rows if r is not row])
    try:
        os.remove(video_path(row))
    except OSError:
        pass
    return True


# --------------------------------------------------------------------------- #
# Combining
# --------------------------------------------------------------------------- #
def probe(path):
    """{width, height, fps, duration, has_audio} or None when it holds no video."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,width,height,avg_frame_rate:format=duration",
             "-of", "json", path], capture_output=True, text=True, timeout=60)
        data = json.loads(out.stdout or "{}")
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    streams = data.get("streams") or []
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video or not video.get("width"):
        return None
    num, _, den = (video.get("avg_frame_rate") or "30/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 30.0
    return {"width": int(video["width"]), "height": int(video["height"]),
            "fps": round(fps, 3) if 1 <= fps <= 120 else 30.0,
            "duration": float((data.get("format") or {}).get("duration") or 0),
            "has_audio": any(s.get("codec_type") == "audio" for s in streams)}


def _audio_in(index, info, label):
    """Input `index`'s audio as 48 kHz stereo, or silence of its length."""
    if info["has_audio"]:
        return f"[{index}:a]aresample=48000,aformat=channel_layouts=stereo[{label}];"
    return (f"anullsrc=r=48000:cl=stereo,atrim=duration={info['duration']:.3f}"
            f"[{label}];")


def _loudnorm():
    return f",{LOUDNORM_FILTER}" if os.environ.get("AUDIO_NORMALIZE", "1").strip() != "0" else ""


def _end_graph(clip, product):
    """Clip, then the product fitted on a blurred copy of itself."""
    w, h, fps = clip["width"], clip["height"], clip["fps"]
    return (
        f"[0:v]scale={w}:{h},setsar=1,fps={fps},format=yuv420p[cv];"
        f"[1:v]split[pa][pb];[pa]{blurred_backdrop(w, h, 14)}[bg];"
        f"[pb]scale={w}:{h}:force_original_aspect_ratio=decrease[fg];"
        f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={fps},format=yuv420p[pv];"
        + _audio_in(0, clip, "ca") + _audio_in(1, product, "pa2")
        + f"[cv][ca][pv][pa2]concat=n=2:v=1:a=1[v][araw];[araw]anull{_loudnorm()}[a]"
    )


def _stack_graph(clip, product_on_top=False):
    """Clip and product halves stacked, both cover-cropped; clip on top unless asked."""
    w, h, fps = clip["width"], clip["height"], clip["fps"]
    half = (h // 2) - (h // 2) % 2
    cover = f"scale={w}:{half}:force_original_aspect_ratio=increase,crop={w}:{half}"
    order = "[p][c]" if product_on_top else "[c][p]"
    return (
        f"[0:v]{cover},setsar=1,fps={fps}[c];"
        f"[1:v]{cover},setsar=1,fps={fps}[p];"
        f"{order}vstack=inputs=2,scale={w}:{h},format=yuv420p[v];"
        + _audio_in(0, clip, "araw").rstrip(";") + f";[araw]anull{_loudnorm()}[a]"
    )


def combined_name(clip_filename, product_id, layout):
    return f"prod_{product_id}_{layout}_{os.path.basename(clip_filename)}"


def _fresh(out_path, *inputs):
    return (os.path.exists(out_path) and os.path.getsize(out_path) > 0
            and all(os.path.getmtime(out_path) >= os.path.getmtime(p) for p in inputs))


def render(clip_path, product, layout, out_path):
    """Write the combined clip (reused while newer than both inputs)."""
    if layout not in LAYOUTS:
        raise ProductError(f"Unknown layout {layout!r}.")
    src = video_path(product)
    if not os.path.exists(src):
        raise ProductError("The product video is missing from the library.")
    if _fresh(out_path, clip_path, src):
        return out_path
    clip, prod = probe(clip_path), probe(src)
    if not clip or not prod:
        raise ProductError("A video could not be read.")
    stacked = layout in STACKED
    loop = ["-stream_loop", "-1"] if stacked else []
    graph = _stack_graph(clip, layout == "top") if stacked else _end_graph(clip, prod)
    duration = ["-t", f"{clip['duration']:.3f}"] if stacked else []
    tmp = out_path + ".part.mp4"
    cmd = (["ffmpeg", "-y", "-i", clip_path, *loop, "-i", src, "-filter_complex", graph,
            "-map", "[v]", "-map", "[a]", *duration, *video_encode_args(QUALITY_FAST),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp])
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if result.returncode != 0 or not os.path.exists(tmp):
        raise ProductError(f"ffmpeg failed: {result.stderr[-400:]}")
    os.replace(tmp, out_path)
    return out_path
