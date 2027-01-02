"""The TikTok tracks each member saved, kept on the server under their email."""
import json
import os
import threading

from pydantic import BaseModel, Field

import member_keys

FILE = "saved_music.json"
MAX_TRACKS = 300
_lock = threading.Lock()


class Track(BaseModel):
    """A track as repliz_music lists it, enough to show, play and post it."""
    id: str = Field(pattern=r"^\d{1,32}$")
    name: str = Field("", max_length=300)
    artist: str = Field("", max_length=300)
    thumbnail: str | None = Field(None, max_length=2000, pattern=r"^(https://|$)")
    url: str | None = Field(None, max_length=2000, pattern=r"^(https://|$)")
    duration: float | None = None


class Full(Exception):
    """The member already saved MAX_TRACKS."""


def _path():
    return os.path.join(member_keys.KEYS_DIR, FILE)


def _read():
    try:
        with open(_path()) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def _write(data):
    os.makedirs(member_keys.KEYS_DIR, exist_ok=True)
    tmp = _path() + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, _path())


def tracks(email) -> list:
    """Last saved first."""
    return _read().get(email, [])


def save(email, track: Track) -> list:
    with _lock:
        data = _read()
        others = [t for t in data.get(email, []) if t["id"] != track.id]
        if len(others) >= MAX_TRACKS:
            raise Full
        data[email] = [track.model_dump(), *others]
        _write(data)
        return data[email]


def remove(email, track_id) -> list:
    with _lock:
        data = _read()
        data[email] = [t for t in data.get(email, []) if t["id"] != track_id]
        _write(data)
        return data[email]
