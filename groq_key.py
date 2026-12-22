"""A member's own Groq key for the transcription of their job (self-host).

Sent as ``X-Groq-Key``; when absent the job uses the server's GROQ_API_KEY.
The cloud ignores it: transcription there runs on the managed key.
"""
import re

HEADER = "X-Groq-Key"
_SHAPE = re.compile(r"^[A-Za-z0-9_\-]{10,200}$")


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
