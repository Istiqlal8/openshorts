"""Product videos: a team-wide library, and a clip combined with one of them.

The library is shared by everyone behind the team login (self-host only) and
lives in PRODUCTS_DIR, outside the job output dir, so the job retention sweep
never deletes it. A combined clip is derived on demand from the clip's
CURRENT file, so later edits (hooks, captions, reframes) carry over instead of
going stale. The layouts:

* ``end``   - the clip, then the product video as a closing segment.
* ``stack`` - the clip on the top half, the product on the bottom half, for
  the clip's duration (the product loops); the clip's audio only.
* ``top``   - the same, with the product on the top half.
* ``cover`` - the clip opens, then the product covers the whole picture to the
  end while the clip's audio goes on (product_cover.py keeps its captions on top).

A product with a written script gets it spoken over its ``end`` segment, with
subtitles (product_voiceover.py); the other layouts keep the clip's voice.
"""
import json
import os
import subprocess
import threading
import time
import uuid

from ffmpeg_utils import (LOUDNORM_FILTER, QUALITY_FAST, blurred_backdrop, escape_filter_value,
                          video_encode_args)

PRODUCTS_DIR = os.environ.get("PRODUCTS_DIR", "products")
INDEX = "index.json"
LAYOUTS = ("cover", "end", "stack", "top")
CLIP_LONG = ("cover", "stack", "top")   # as long as the clip, with its audio only
COVER_FROM = 1 / 3   # share of the clip shown before the product covers it
MAX_NAME = 80
MAX_SCRIPT = 600
VO_BED = 0.25   # the product's own sound under its voice-over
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


def update_product(product_id, name=None, script=None):
    """Rename a product or set its voice-over script; None leaves a field as is."""
    with _lock:
        rows = _read_index()
        row = next((r for r in rows if r.get("id") == product_id), None)
        if row is None:
            return None
        if name is not None:
            row["name"] = name.strip()[:MAX_NAME] or row["name"]
        if script is not None:
            row["script"] = script.strip()[:MAX_SCRIPT]
        _write_index(rows)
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


def _fitted_product(clip, trim="", tail=""):
    """[pv]: the product fitted on a blurred copy of itself at the clip's size."""
    w, h, fps = clip["width"], clip["height"], clip["fps"]
    return (f"[1:v]{trim}split[pa][pb];[pa]{blurred_backdrop(w, h, 14)}[bg];"
            f"[pb]scale={w}:{h}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={fps},format=yuv420p{tail}[pv];")


def _product_part(clip, product, vo):
    """The product segment of the ``end`` layout: [pv] video, [pa2] audio."""
    trim = f"trim=duration={vo['seconds']:.3f},setpts=PTS-STARTPTS," if vo else ""
    subs = f",subtitles=filename='{escape_filter_value(vo['subs'])}'" if vo else ""
    video = _fitted_product(clip, trim, subs)
    if not vo:
        return video + _audio_in(1, product, "pa2")
    bed = (f"[1:a]atrim=duration={vo['seconds']:.3f},asetpts=PTS-STARTPTS,aresample=48000,"
           f"aformat=channel_layouts=stereo,volume={VO_BED}[bed];" if product["has_audio"] else
           f"anullsrc=r=48000:cl=stereo,atrim=duration={vo['seconds']:.3f}[bed];")
    return (video + bed + "[2:a]aresample=48000,aformat=channel_layouts=stereo,apad[vo];"
            "[bed][vo]amix=inputs=2:duration=first:normalize=0[pa2];")


def _end_graph(clip, product, vo=None):
    """Clip, then the product; ``vo`` ({seconds, subs}) speaks its script over it."""
    w, h, fps = clip["width"], clip["height"], clip["fps"]
    return (
        f"[0:v]scale={w}:{h},setsar=1,fps={fps},format=yuv420p[cv];"
        + _product_part(clip, product, vo) + _audio_in(0, clip, "ca")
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


def cover_start(duration):
    """Seconds of the clip shown before the product covers it."""
    return round(duration * COVER_FROM, 3)


def _cover_graph(clip, start):
    """The clip, its picture replaced by the product from ``start`` seconds on."""
    w, h, fps = clip["width"], clip["height"], clip["fps"]
    return (
        f"[0:v]scale={w}:{h},setsar=1,fps={fps},format=yuv420p[cv];"
        + _fitted_product(clip, tail=f",setpts=PTS-STARTPTS+{start:.3f}/TB")
        + f"[cv][pv]overlay=enable='gte(t,{start:.3f})'[v];"
        + _audio_in(0, clip, "araw") + f"[araw]anull{_loudnorm()}[a]"
    )


def combined_name(clip_filename, product_id, layout, voice_tag=None):
    vo = f"vo{voice_tag}_" if voice_tag else ""
    return f"prod_{product_id}_{layout}_{vo}{os.path.basename(clip_filename)}"


def fresh(out_path, *inputs):
    return (os.path.exists(out_path) and os.path.getsize(out_path) > 0
            and all(os.path.exists(p) and os.path.getmtime(out_path) >= os.path.getmtime(p)
                    for p in inputs))


def _inputs(clip_path, src, layout, voiceover):
    """ffmpeg inputs: the clip, the product (looped when it must outlast something), the voice."""
    loop = ["-stream_loop", "-1"] if layout in CLIP_LONG or voiceover else []
    voice = ["-i", voiceover["audio"]] if voiceover else []
    return ["-i", clip_path, *loop, "-i", src, *voice]


def render(clip_path, product, layout, out_path, voiceover=None):
    """Write the combined clip (reused while newer than both inputs).

    ``voiceover`` = {audio, subs}: the product's spoken script, for ``end`` only.
    """
    if layout not in LAYOUTS:
        raise ProductError(f"Unknown layout {layout!r}.")
    src = video_path(product)
    if not os.path.exists(src):
        raise ProductError("The product video is missing from the library.")
    if fresh(out_path, clip_path, src):
        return out_path
    clip, prod = probe(clip_path), probe(src)
    if not clip or not prod:
        raise ProductError("A video could not be read.")
    clip_long = layout in CLIP_LONG
    voiceover = None if clip_long else voiceover
    if layout == "cover":
        graph = _cover_graph(clip, cover_start(clip["duration"]))
    elif clip_long:
        graph = _stack_graph(clip, layout == "top")
    else:
        graph = _end_graph(clip, prod, voiceover and {
            "seconds": max(prod["duration"], voiceover["seconds"] + 0.5), "subs": voiceover["subs"]})
    duration = ["-t", f"{clip['duration']:.3f}"] if clip_long else []
    tmp = out_path + ".part.mp4"
    cmd = (["ffmpeg", "-y", *_inputs(clip_path, src, layout, voiceover), "-filter_complex", graph,
            "-map", "[v]", "-map", "[a]", *duration, *video_encode_args(QUALITY_FAST),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp])
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if result.returncode != 0 or not os.path.exists(tmp):
        raise ProductError(f"ffmpeg failed: {result.stderr[-400:]}")
    os.replace(tmp, out_path)
    return out_path
