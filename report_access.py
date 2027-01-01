"""Who may look at every member's posts and accounts, not only their own: the
emails in REPORT_ALL_EMAILS (comma separated). Looking only; changing a post
stays with its owner. The list is set on the server, because any member can
invite others in the Team menu."""
import os

from fastapi import HTTPException

import team_access


def sees_all(email) -> bool:
    return email in {e.strip().lower() for e in os.environ.get("REPORT_ALL_EMAILS", "").split(",")}


def scope(email, everyone):
    """Whose accounts to read: ``email``, or None for everyone's."""
    if not everyone:
        return email
    if not sees_all(email):
        raise HTTPException(status_code=403, detail="You can only open your own accounts.")
    return None


async def members(everyone) -> list:
    """The emails that can own an account; only needed to name the owners."""
    policy = team_access.AccessPolicy()
    if not everyone or not policy.configured:
        return []
    try:
        return await policy.members()
    except Exception as e:  # the posts still stand without the names
        print(f"⚠️ [Report] Team members unavailable: {type(e).__name__}: {e}")
        return []
