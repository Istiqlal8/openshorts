"""Team membership = the email rules of one Cloudflare Access policy.

Inviting adds an email rule to the policy in front of the app; removing drops
it. Cloudflare then lets that person in with a one-time PIN sent to the email.
Env: CF_ACCESS_API_TOKEN (only "Access: Apps and Policies Write"),
CF_ACCOUNT_ID, CF_ACCESS_APP_ID, CF_ACCESS_POLICY_ID.
"""
import os

import httpx

API = "https://api.cloudflare.com/client/v4"
# Cloudflare Zero Trust's free plan covers 50 users.
MAX_MEMBERS = int(os.environ.get("TEAM_MAX_MEMBERS", "50"))


def _rule_email(rule):
    if isinstance(rule, dict) and isinstance(rule.get("email"), dict):
        return str(rule["email"].get("email", "")).strip().lower()
    return ""


def emails(include):
    return sorted({e for e in map(_rule_email, include or []) if e})


def with_email(include, email):
    if email in emails(include):
        return list(include)
    return [*include, {"email": {"email": email}}]


def without_email(include, email):
    return [r for r in include if _rule_email(r) != email]


class AccessPolicy:
    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.token = env.get("CF_ACCESS_API_TOKEN", "").strip()
        account = env.get("CF_ACCOUNT_ID", "").strip()
        app = env.get("CF_ACCESS_APP_ID", "").strip()
        policy = env.get("CF_ACCESS_POLICY_ID", "").strip()
        self.configured = bool(self.token and account and app and policy)
        self.url = f"{API}/accounts/{account}/access/apps/{app}/policies/{policy}"

    async def _call(self, method, body=None):
        async with httpx.AsyncClient(timeout=20) as client:
            res = await client.request(method, self.url, json=body,
                                       headers={"Authorization": f"Bearer {self.token}"})
        data = res.json()
        if res.status_code >= 400 or not data.get("success"):
            raise RuntimeError(f"Cloudflare {res.status_code}: {data.get('errors')}")
        return data["result"]

    async def members(self):
        return emails((await self._call("GET")).get("include"))

    async def _save_include(self, change):
        policy = await self._call("GET")
        body = {k: policy.get(k) for k in ("name", "decision", "exclude", "require")}
        body["include"] = change(policy.get("include") or [])
        return emails((await self._call("PUT", body)).get("include"))

    async def add(self, email):
        return await self._save_include(lambda inc: with_email(inc, email))

    async def remove(self, email):
        return await self._save_include(lambda inc: without_email(inc, email))
