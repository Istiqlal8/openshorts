"""Who is calling, from the Cloudflare Access login in front of the app.

Cloudflare Access signs every request it lets through with a JWT (the
Cf-Access-Jwt-Assertion header, also the CF_Authorization cookie). The
signature is checked against the team's public keys, so a request that reached
the origin some other way (the office LAN) cannot claim an identity.

CF_ACCESS_TEAM_DOMAIN (e.g. "myteam.cloudflareaccess.com") and CF_ACCESS_AUD
(the Access application's AUD tag) turn it on; unset, nobody is identified and
every job belongs to "no one", which is how self-host behaved before.
"""
import os

import jwt

_jwks_clients = {}


def _config():
    team = os.environ.get("CF_ACCESS_TEAM_DOMAIN", "").strip()
    aud = os.environ.get("CF_ACCESS_AUD", "").strip()
    return (team, aud) if team and aud else None


def enabled():
    return _config() is not None


def _jwks(team):
    if team not in _jwks_clients:
        _jwks_clients[team] = jwt.PyJWKClient(
            f"https://{team}/cdn-cgi/access/certs", cache_keys=True)
    return _jwks_clients[team]


def email_from_token(token, team, aud, jwks=None):
    """The verified email in an Access JWT; raises when it does not verify."""
    key = (jwks or _jwks(team)).get_signing_key_from_jwt(token).key
    claims = jwt.decode(token, key, algorithms=["RS256"], audience=aud,
                        issuer=f"https://{team}")
    email = str(claims.get("email") or "").strip().lower()
    return email or None


def member_email(request):
    """The signed-in member's email, or None (feature off, or no valid login)."""
    cfg = _config()
    if cfg is None:
        return None
    token = (request.headers.get("cf-access-jwt-assertion")
             or request.cookies.get("CF_Authorization"))
    if not token:
        return None
    try:
        return email_from_token(token, *cfg)
    except Exception as e:
        print(f"⚠️ [Team] Access token rejected: {type(e).__name__}: {e}")
        return None
