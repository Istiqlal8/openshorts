"""TikTok tracks for posts that go out through Repliz: the songs trending in
Indonesia, and the one a member picked for a clip.

Blocking, like repliz_social: call through ``asyncio.to_thread``.
"""
from concurrent.futures import ThreadPoolExecutor
from typing import Literal, get_args

from pydantic import BaseModel, Field

from repliz_social import ReplizError, _call

COUNTRY = "ID"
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
    data = _call(auth, "GET", "/addon/tiktok/music", params={
        "countryCode": COUNTRY, "dateRange": period, "genre": genre})
    return [{k: track.get(k) for k in _SHOWN} for track in data.get("docs") or []
            if track.get("id")]  # some come without one, and cannot be posted


def _steady(auth, period, genre) -> list:
    """Asked twice: with a dozen charts, one lost connection would fail a search."""
    try:
        return trending(auth, period, genre)
    except ReplizError as e:
        if e.status_code < 500:
            raise
        return trending(auth, period, genre)


def every_genre(auth, period) -> list:
    """The charts of all genres as one list: "ALL" is only the top 100."""
    with ThreadPoolExecutor(4) as pool:
        charts = pool.map(lambda genre: _steady(auth, period, genre), get_args(Genre))
        return list({track["id"]: track for chart in charts for track in chart}.values())
