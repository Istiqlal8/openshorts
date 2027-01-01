"""One shape for the account statistics Repliz passes on, which differ on every
network: ``{followers, gained, label, total, days: [{day, n}]}``. None: that
network does not tell."""


def _days(rows, field):
    return [{"day": r["date"][:10], "n": r.get(field) or 0} for r in rows or []]


def _sum(rows, field):
    return sum(r.get(field) or 0 for r in rows) if rows else None


def _net(source, gained, lost):
    if not source or source.get(gained) is None:
        return None
    return source[gained] - (source.get(lost) or 0)


def _tiktok(raw):  # a TikTok Open account only has the profile counts
    rows = raw.get("metrics")
    return "Views", _sum(rows, "videoViews"), _days(rows, "videoViews"), _sum(rows, "dailyTotalFollowers")


def _instagram(raw):  # its daily numbers are reach, not views
    return "Reach", raw.get("reach"), _days(raw.get("metrics"), "reach"), _net(raw, "newFollows", "unfollows")


def _threads(raw):
    views = raw.get("views") or {}
    return "Views", views.get("total"), _days(views.get("graphs"), "value"), None


def _summary(label, field, gained=None, lost=None, daily=None):
    def read(raw):
        summary = raw.get("summary") or {}
        return label, summary.get(field), _days(raw.get("metrics"), daily or field), _net(summary, gained, lost)
    return read


_READ = {
    "tiktok": _tiktok, "instagram": _instagram, "threads": _threads,
    "facebook": _summary("Views", "views", "newFollows", "unfollows"),
    "youtube": _summary("Views", "views", "subscribersGained", "subscribersLost"),
    "pinterest": _summary("Impressions", "impression"),
    "linkedin": _summary("Impressions", "impressions", "newFollowers"),
}


def normalize(platform, raw) -> dict:
    read = _READ.get(platform)
    label, total, days, gained = read(raw) if read else ("Views", None, [], None)
    return {"followers": raw.get("followersCount", raw.get("subscribersCount")), "gained": gained,
            "label": label, "total": total, "days": days}
