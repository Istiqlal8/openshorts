"""A product's voice-over and its subtitles, for the "at the end" segment.

The script is written once per product (menu Products); the voice is the
member's Settings voice. Each (script, voice) pair is spoken once and kept in
PRODUCTS_DIR/vo, so posting the same product again costs no Gemini quota.
"""
import hashlib
import os
import subprocess

import gemini_tts
import product_videos
import safe_zone

WORDS_PER_LINE = 4
FONT = "Montserrat ExtraBold"


def tag(script, voice):
    """Short id of a (script, voice) pair, part of every file made from it."""
    return hashlib.sha256(f"{voice}\n{script}".encode()).hexdigest()[:10]


def seconds(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def voice_file(product, voice, api_key):
    """The spoken script, synthesized on first use and reused after that."""
    script = (product.get("script") or "").strip()
    folder = os.path.join(product_videos.PRODUCTS_DIR, "vo")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{product['id']}_{tag(script, voice)}.wav")
    if not os.path.exists(path):
        tmp = path + ".part.wav"
        gemini_tts.synthesize(script, api_key, tmp, voice)
        os.replace(tmp, path)
    return path


def _lines(script):
    words = script.split()
    return [" ".join(words[i:i + WORDS_PER_LINE]) for i in range(0, len(words), WORDS_PER_LINE)]


def _ts(t):
    h, rest = divmod(max(0.0, t), 3600)
    m, s = divmod(rest, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _escape(text):
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def subtitles(script, total_seconds, width, height, out_path):
    """ASS subtitles: lines of a few words, each shown for its share of the voice."""
    lines = _lines(script)
    weights = [max(1, len(line)) for line in lines]
    size = max(24, int(height * 0.045))
    head = ("[Script Info]\nScriptType: v4.00+\n"
            f"PlayResX: {width}\nPlayResY: {height}\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, "
            "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
            f"Style: Default,{FONT},{size},&H00FFFFFF,&H00000000,&H64000000,1,1,"
            f"{max(2, size // 12)},0,2,{int(width * safe_zone.SIDE)},{int(width * safe_zone.SIDE)},"
            f"{int(height * safe_zone.BOTTOM)}\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Text\n")
    events, t = [], 0.0
    for line, weight in zip(lines, weights):
        span = total_seconds * weight / sum(weights)
        events.append(f"Dialogue: 0,{_ts(t)},{_ts(t + span)},Default,{_escape(line)}")
        t += span
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(events) + "\n")
    return out_path


def prepare(product, voice, api_key, clip_path, work_dir):
    """{audio, subs, seconds, tag} for a product with a script, else None."""
    script = (product.get("script") or "").strip()
    if not script or not api_key:
        return None
    clip = product_videos.probe(clip_path)
    if not clip:
        return None
    audio = voice_file(product, voice, api_key)
    secs = seconds(audio)
    key = tag(script, voice)
    subs = subtitles(script, secs, clip["width"], clip["height"],
                     os.path.join(work_dir, f"prod_{product['id']}_{key}.ass"))
    return {"audio": audio, "subs": subs, "seconds": secs, "tag": key}
