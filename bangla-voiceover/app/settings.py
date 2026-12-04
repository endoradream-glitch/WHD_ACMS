"""Owner settings saved on the server: API keys and default voice options.

The app is public, so saved keys are only used for requests that carry the
owner's token. The owner sets a password the first time they save settings;
logging in with it gives the browser a token it keeps until "Sign out".
Keys never leave the server: the API only reports the last four characters.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import threading
from pathlib import Path

PATH = Path(os.environ.get("SETTINGS_PATH", "/var/lib/wahid-bangla-voice/settings.json"))
KEY_FIELDS = ("gemini_api_key", "google_tts_api_key", "azure_speech_key")
PROVIDER_KEY = {"gemini": "gemini_api_key", "google_cloud": "google_tts_api_key", "azure": "azure_speech_key"}
DEFAULT_FIELDS = ("provider", "voice", "style")

_lock = threading.Lock()


def _path() -> Path:
    try:
        PATH.parent.mkdir(parents=True, exist_ok=True)
        return PATH
    except OSError:  # read-only or unprivileged host
        fallback = Path.home() / ".wahid-bangla-voice" / "settings.json"
        fallback.parent.mkdir(parents=True, exist_ok=True)
        return fallback


def load() -> dict:
    p = _path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return {}


def save(data: dict) -> None:
    p = _path()
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    os.chmod(tmp, 0o600)
    tmp.replace(p)


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()


def owner_set() -> bool:
    return bool(load().get("password_hash"))


def check_password(password: str) -> bool:
    s = load()
    if not s.get("password_hash"):
        return False
    return hmac.compare_digest(_hash(password, s["salt"]), s["password_hash"])


def set_password(password: str) -> str:
    """First-time setup, or change of password. Returns a fresh owner token."""
    with _lock:
        s = load()
        s["salt"] = secrets.token_hex(16)
        s["password_hash"] = _hash(password, s["salt"])
        token = secrets.token_urlsafe(32)
        s["tokens"] = [hashlib.sha256(token.encode()).hexdigest()]  # signs out other devices
        save(s)
    return token


def new_token() -> str:
    with _lock:
        s = load()
        token = secrets.token_urlsafe(32)
        s["tokens"] = (s.get("tokens", []) + [hashlib.sha256(token.encode()).hexdigest()])[-10:]
        save(s)
    return token


def is_owner(token: str | None) -> bool:
    if not token:
        return False
    h = hashlib.sha256(token.encode()).hexdigest()
    return any(hmac.compare_digest(h, t) for t in load().get("tokens", []))


def update(keys: dict[str, str | None], defaults: dict | None) -> None:
    """Empty string removes a key; None leaves it unchanged."""
    with _lock:
        s = load()
        for field, value in keys.items():
            if field not in KEY_FIELDS or value is None:
                continue
            if value.strip():
                s[field] = value.strip()
            else:
                s.pop(field, None)
        if defaults is not None:
            s["defaults"] = {k: defaults[k] for k in DEFAULT_FIELDS if defaults.get(k) is not None}
        save(s)


def month_key() -> str:
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m")


def add_usage(tier: str, chars: int) -> None:
    with _lock:
        s = load()
        usage = s.setdefault("usage", {})
        m = month_key()
        usage = s["usage"] = {m: usage.get(m, {})}  # keep only the current month
        usage[m][tier] = usage[m].get(tier, 0) + chars
        save(s)


def usage_this_month() -> dict:
    return load().get("usage", {}).get(month_key(), {})


def saved_key(provider: str) -> str | None:
    field = PROVIDER_KEY.get(provider)
    return load().get(field) if field else None


def public_view(owner: bool) -> dict:
    s = load()
    view = {
        "owner_set": bool(s.get("password_hash")),
        "is_owner": owner,
        "defaults": s.get("defaults", {}),
        "saved_keys": {},
    }
    if owner:
        view["saved_keys"] = {f: True for f in KEY_FIELDS if s.get(f)}  # never echo any part of a key
    return view
