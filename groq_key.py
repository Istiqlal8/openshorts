"""A member's own Groq key for the transcription of their job (self-host).

Sent as ``X-Groq-Key`` or stored in the member's account. Where Groq does the
transcription every new job needs one, so members do not share one quota; the
server's GROQ_API_KEY only serves jobs resumed after a restart (their manifest
holds no secrets). The cloud ignores it: transcription there runs on the managed key.
"""
import os
import re

HEADER = "X-Groq-Key"
_SHAPE = re.compile(r"^[A-Za-z0-9_\-]{10,200}$")


def required(billing_enabled) -> bool:
    return (not billing_enabled
            and os.environ.get("TRANSCRIBE_BACKEND", "").strip().lower() == "groq")


def from_request(headers, billing_enabled):
    """The caller's Groq key, or None. Raises ValueError on a malformed one."""
    if billing_enabled:
        return None
    raw = (headers.get(HEADER) or "").strip()
    if not raw:
        return None
    if not _SHAPE.match(raw):
        raise ValueError("That Groq API key does not look right.")
    return raw
