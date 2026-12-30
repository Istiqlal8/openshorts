"""The "over the clip" product layout: the product takes over the picture.

The speaker opens the clip, then the product video covers the whole frame to
the end while the speaker keeps talking. The clip's captions must stay on top
of the product, so they are burned after the cover, onto a render made from
the clip's caption-free file.
"""
import os
import uuid

import layout_ranges
import product_videos


def visible_layout(ranges, duration):
    """The clip's layout ranges cut at the cover: captions over the product
    belong at their normal position, not on the seam of a hidden split."""
    until = product_videos.cover_start(duration)
    return [{**r, "end": min(r["end"], until)}
            for r in layout_ranges.normalise(ranges) if r["start"] < until]


def render_captioned(clean_path, product, out_path, recaption):
    """Cover ``clean_path`` and put its captions back on top.

    ``recaption(video_path, duration)`` returns the captioned file, or None
    when it could not caption. Returns ``out_path``, or None in that case.
    """
    # A neutral name: "*_<clip file>" would be picked up as the clip itself.
    bare = os.path.join(os.path.dirname(out_path), f"cover_{uuid.uuid4().hex[:12]}.mp4")
    try:
        product_videos.render(clean_path, product, "cover", bare)
        captioned = recaption(bare, product_videos.probe(clean_path)["duration"])
        if not captioned:
            return None
        os.replace(captioned, out_path)
        return out_path
    finally:
        if os.path.exists(bare):
            os.remove(bare)
