"""FastAPI app: normalize Bangla text, then synthesize a mastered voice-over."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import settings, synth
from .audio import assemble
from .normalizer import chunk_script, normalize

STATIC = Path(__file__).parent / "static"
MAX_CHARS = 6000

app = FastAPI(title="Wahid Bangla Voice")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class NormalizeIn(BaseModel):
    text: str = Field(max_length=MAX_CHARS)
    lexicon: dict[str, str] | None = None
    lang: str = "bn"


class SynthIn(BaseModel):
    script: str = Field(max_length=MAX_CHARS, description="Pronunciation script (already normalized).")
    provider: str = "edge"
    voice: str = "bn-BD-NabanitaNeural"
    style: str | None = None
    api_key: str | None = Field(default=None, description="Optional BYOK key, used once and never stored.")
    format: str = "mp3"


class LoginIn(BaseModel):
    password: str = Field(min_length=6, max_length=200)


class SettingsIn(BaseModel):
    gemini_api_key: str | None = Field(default=None, max_length=300)
    google_tts_api_key: str | None = Field(default=None, max_length=300)
    azure_speech_key: str | None = Field(default=None, max_length=300)
    defaults: dict | None = None


class TestIn(BaseModel):
    provider: str = "gemini"
    voice: str | None = None
    api_key: str | None = Field(default=None, max_length=300, description="Test this key instead of the saved one.")


def _owner(token: str | None) -> bool:
    return settings.is_owner(token)


def _require_owner(token: str | None) -> None:
    if not _owner(token):
        raise HTTPException(401, "Sign in as the owner first.")


@app.get("/")
def index():
    # Always fetch the latest page so new logos and styles show up straight away.
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/api/voices")
def voices(x_owner_token: str | None = Header(default=None)):
    owner = _owner(x_owner_token)
    configured = synth.available_providers()
    if owner:
        configured = {p: ok or bool(settings.saved_key(p)) for p, ok in configured.items()}
    return {
        "voices": [v.__dict__ for v in synth.VOICES],
        "configured": configured,
        "default_style": synth.DEFAULT_STYLE,
        "settings": settings.public_view(owner),
    }


@app.get("/api/usage")
def usage(x_owner_token: str | None = Header(default=None)):
    """Characters this app has sent to Google this month, against the free allowance."""
    _require_owner(x_owner_token)
    used = settings.usage_this_month()
    return {
        "month": settings.month_key(),
        "tiers": {t: {"used": used.get(t, 0), "limit": lim} for t, lim in synth.FREE_TIERS.items()},
    }


@app.post("/api/owner/login")
def owner_login(body: LoginIn):
    """First call sets the owner password; later calls check it."""
    if not settings.owner_set():
        return {"token": settings.set_password(body.password), "created": True}
    if not settings.check_password(body.password):
        time.sleep(1.5)  # slow down guessing
        raise HTTPException(401, "Wrong password.")
    return {"token": settings.new_token(), "created": False}


@app.post("/api/owner/settings")
def owner_settings(body: SettingsIn, x_owner_token: str | None = Header(default=None)):
    _require_owner(x_owner_token)
    keys = {f: getattr(body, f) for f in settings.KEY_FIELDS}
    settings.update(keys, body.defaults)
    return settings.public_view(True)


@app.post("/api/owner/test")
def owner_test(body: TestIn, x_owner_token: str | None = Header(default=None)):
    """Make a one-sentence clip with the saved key to prove it works."""
    _require_owner(x_owner_token)
    key = (body.api_key or "").strip() or settings.saved_key(body.provider)
    if not key:
        raise HTTPException(400, f"No saved key for {body.provider}.")
    voice = body.voice or next(v.voice for v in synth.VOICES if v.provider == body.provider)
    try:
        audio = synth.synthesize_chunk(body.provider, "আসসালামু আলাইকুম। পরীক্ষা সফল হয়েছে।",
                                       voice, None, key)
    except synth.SynthesisError as e:
        raise HTTPException(502, str(e)) from e
    return {"ok": True, "bytes": len(audio)}


@app.post("/api/normalize")
def api_normalize(body: NormalizeIn):
    if body.lang == "en":  # English voices read normal text well as it is
        return {"script": "\n".join(" ".join(l.split()) for l in body.text.strip().splitlines()), "warnings": []}
    r = normalize(body.text, body.lexicon)
    return {"script": r.text, "warnings": r.warnings}


@app.post("/api/synthesize")
def api_synthesize(body: SynthIn, x_owner_token: str | None = Header(default=None)):
    if body.provider not in synth.PROVIDERS:
        raise HTTPException(400, "unknown provider")
    if body.format not in ("mp3", "wav"):
        raise HTTPException(400, "format must be mp3 or wav")
    chunks = chunk_script(body.script, synth.CHUNK_CHARS[body.provider])
    if not chunks:
        raise HTTPException(400, "empty script")

    key = body.api_key
    if not key and _owner(x_owner_token):
        key = settings.saved_key(body.provider)

    def one(text: str) -> bytes:
        return synth.synthesize_chunk(body.provider, text, body.voice, body.style, key)

    used = body.provider
    try:
        with ThreadPoolExecutor(max_workers=1 if body.provider == "gemini" else 3) as pool:
            audio = list(pool.map(one, chunks))
    except synth.SynthesisError as e:
        # The free premium Bangla voice is an unofficial service; if it is down,
        # fall back to the always-available MMS voice instead of failing.
        if body.provider != "edge" or not body.voice.startswith("bn-"):
            raise HTTPException(502, str(e)) from e
        used = "mms"
        try:
            chunks = chunk_script(body.script, synth.CHUNK_CHARS["mms"])
            with ThreadPoolExecutor(max_workers=3) as pool:
                audio = list(pool.map(lambda t: synth.synthesize_chunk("mms", t, "mms-ben"), chunks))
        except synth.SynthesisError as e2:
            raise HTTPException(502, f"{e} Backup voice also failed: {e2}") from e2
    if body.provider == "google_cloud":
        settings.add_usage(synth.google_tier(body.voice), sum(len(c) for c in chunks))
    out = assemble(audio, fmt=body.format)
    media = "audio/mpeg" if body.format == "mp3" else "audio/wav"
    return Response(out, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="voiceover.{body.format}"',
                             "X-Voice-Used": used, "Access-Control-Expose-Headers": "X-Voice-Used"})
