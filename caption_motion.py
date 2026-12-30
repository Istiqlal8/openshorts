"""How caption lines move: timing between lines, and the "smooth" look.

Two things made burned captions look jittery next to CapCut's:

* ASR word times overlap by a few frames, so a line was still on screen when
  the next one arrived and the two were drawn over each other.
* The active word grew while its neighbours did not, so the whole centred line
  shifted sideways on every word.

``close_gaps`` fixes the first for every look. ``smooth_line`` draws a line as
ONE event whose words fade in as they are spoken, each already in its final
place, so nothing ever moves.
"""

# A pause shorter than this keeps the line up until the next one replaces it,
# instead of blinking it off for a few frames.
HOLD_SECONDS = 0.35
# A pause this long starts a new line in the smooth look.
PHRASE_PAUSE = 0.6
FADE_IN_MS = 140
# A fade that starts exactly on the word reads as late: start it a bit before.
LEAD_MS = 60
SENTENCE_END = (".", "?", "!", "…")


def ends_phrase(word, next_word):
    """True when a new line should start after ``word`` (smooth look)."""
    return (word["word"].endswith(SENTENCE_END)
            or next_word["start"] - word["end"] >= PHRASE_PAUSE)


def close_gaps(blocks):
    """Make each line end no later than the next one starts, in place."""
    for block, following in zip(blocks, blocks[1:]):
        last, next_start = block[-1], following[0]["start"]
        if next_start - last["end"] < HOLD_SECONDS:
            last["end"] = max(last["start"], next_start)
    return blocks


def _colour_tags(start, end, base, active):
    """Ease to the active colour while the word is spoken, then back."""
    if active == base:
        return ""
    back = f"\\t({end},{end + FADE_IN_MS},\\1c{base})" if end is not None else ""
    return f"\\1c{base}\\t({start},{start + FADE_IN_MS},\\1c{active}){back}"


def _reveal_tags(start, outline_alpha, shadow_alpha):
    """Fade the word in at ``start``; it holds its place in the line before."""
    return ("\\alpha&HFF&"
            f"\\t({start},{start + FADE_IN_MS},"
            f"\\1a&H00&\\3a&H{outline_alpha}&\\4a&H{shadow_alpha}&)")


def smooth_line(block, texts, base, active, reveal, alphas):
    """The text of one event showing the whole ``block``.

    ``base`` / ``active``: inline ASS colours. ``alphas``: the style's own
    (outline, shadow) alpha as hex pairs, which a revealed word fades to.
    """
    origin = block[0]["start"]
    starts = [max(0, round((w["start"] - origin) * 1000) - LEAD_MS) for w in block]
    parts = []
    for i, text in enumerate(texts):
        end = starts[i + 1] if i + 1 < len(starts) else None
        tags = _colour_tags(starts[i], end, base, active)
        if reveal:
            tags += _reveal_tags(starts[i], *alphas)
        parts.append(f"{{{tags}}}{text}{{\\r}}" if tags else text)
    line = " ".join(parts)
    return line if reveal else f"{{\\fad({FADE_IN_MS},0)}}{line}"
