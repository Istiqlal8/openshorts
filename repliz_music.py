"""TikTok tracks for posts that go out through Repliz: the songs trending in
Indonesia, and the one a member picked for a clip.

Blocking, like repliz_social: call through ``asyncio.to_thread``.
"""
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Literal, get_args

from pydantic import BaseModel, Field

from repliz_social import ReplizError, _call

COUNTRY = "ID"
TIMEOUT = 4.0
TRIES = 3
KEEP_SECONDS = 6 * 3600
_charts: dict = {}  # (period, genre) -> (when, tracks)
Period = Literal["1DAY", "7DAY", "30DAY", "90DAY"]
Genre = Literal["ALL", "POP", "HIP_HOP/RAP", "R&B/SOUL", "ROCK", "ELECTRONIC",
                "DEVOTIONAL", "LO-FI", "EASY_LISTENING", "BGM",
                "WORLD_MUSIC", "ARABIC_POP", "CHILDHOOD"]
_SHOWN = ("id", "name", "artist", "thumbnail", "duration", "url")


class Music(BaseModel):
    """The picked track. TikTok only reads ``id`` and the volume; the rest is
    what Repliz shows in its own calendar."""
    id: str = Field(pattern=r"^\d{1,32}$")
    name: str = Field("", max_length=300)
    artist: str = Field("", max_length=300)
    thumbnail: str = Field("", max_length=2000)
    volume: int = Field(20, ge=0, le=100)

    def info(self) -> dict:
        """Repliz's ``additionalInfo.music``; the clip keeps its own sound."""
        return {**self.model_dump(exclude={"volume"}),
                "volume": {"video": 100, "music": self.volume}}


def trending(auth, period, genre) -> list:
    """One chart, kept for KEEP_SECONDS. An old one beats none when Repliz
    does not answer."""
    kept = _charts.get((period, genre))
    if kept and time.monotonic() - kept[0] < KEEP_SECONDS:
        return kept[1]
    try:
        tracks = _ask(auth, period, genre)
    except ReplizError:
        if kept:
            return kept[1]
        raise
    _charts[period, genre] = (time.monotonic(), tracks)
    return tracks


def _ask(auth, period, genre) -> list:
    """Repliz answers in half a second or the connection hangs: give up early
    and ask again."""
    for left in reversed(range(TRIES)):
        try:
            data = _call(auth, "GET", "/addon/tiktok/music", timeout=TIMEOUT, params={
                "countryCode": COUNTRY, "dateRange": period, "genre": genre})
            break
        except ReplizError as e:
            if e.status_code < 500 or not left:
                raise
    return [{k: track.get(k) for k in _SHOWN} for track in data.get("docs") or []
            if track.get("id")]  # some come without one, and cannot be posted


def every_genre(auth, period) -> list:
    """The charts of all genres as one list: "ALL" is only the top 100. A genre
    that cannot be had is left out, unless none can."""
    def chart(genre):
        try:
            return trending(auth, period, genre)
        except ReplizError as e:
            return e

    with ThreadPoolExecutor(len(get_args(Genre))) as pool:
        charts = list(pool.map(chart, get_args(Genre)))
    found = [c for c in charts if isinstance(c, list)]
    if not found:
        raise charts[0]
    return list({track["id"]: track for c in found for track in c}.values())
