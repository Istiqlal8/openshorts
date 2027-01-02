"""Each team member's own API keys, kept on the server under their email.

The team login (Cloudflare Access) says who is calling; the keys follow that
person to any browser. Values are encrypted with MEMBER_KEYS_SECRET (Fernet),
so the file on disk is useless without the server's env. Unset secret = the
feature is off and the dashboard keeps keys in the browser as before.
"""
import base64
import hashlib
import json
import os
import threading

from cryptography.fernet import Fernet, InvalidToken

KEYS_DIR = os.environ.get("MEMBER_KEYS_DIR", "data")
FILE = "member_keys.json"
NAMES = ("gemini", "zernio", "zernio_profile", "groq", "tts_voice",
         "repliz_key", "repliz_secret", "repliz_off")
MAX_LEN = 500
_lock = threading.Lock()


def _fernet():
    secret = os.environ.get("MEMBER_KEYS_SECRET", "").strip()
    if not secret:
        return None
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest()))


def enabled():
    return _fernet() is not None


def _path():
    return os.path.join(KEYS_DIR, FILE)


def _read_all():
    try:
        with open(_path()) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _write_all(data):
    os.makedirs(KEYS_DIR, exist_ok=True)
    tmp = _path() + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.chmod(tmp, 0o600)
    os.replace(tmp, _path())


def get(email):
    """(stored, {name: plaintext}) for this member; stored=False when never saved."""
    f = _fernet()
    row = _read_all().get(email)
    if f is None or row is None:
        return False, {}
    keys = {}
    for name, token in row.items():
        try:
            keys[name] = f.decrypt(token.encode()).decode()
        except (InvalidToken, AttributeError):
            continue  # secret rotated: that key has to be entered again
    return True, keys


def put(email, updates):
    """Merge ``updates`` into the member's keys; an empty value removes one."""
    f = _fernet()
    if f is None:
        raise RuntimeError("Member keys are not configured on this server.")
    with _lock:
        data = _read_all()
        row = data.get(email, {})
        for name, value in updates.items():
            if name not in NAMES or value is None:
                continue
            value = str(value).strip()[:MAX_LEN]
            if value:
                row[name] = f.encrypt(value.encode()).decode()
            else:
                row.pop(name, None)
        data[email] = row
        _write_all(data)
    return get(email)


def for_request(request, name):
    """The signed-in caller's stored ``name`` key, or None."""
    import team_identity  # here, not at the top: team_identity is optional for get/put

    if not enabled():
        return None
    email = team_identity.member_email(request)
    return get(email)[1].get(name) if email else None
