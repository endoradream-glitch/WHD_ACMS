"""FastAPI app: normalize Bangla text, then synthesize a mastered voice-over."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import synth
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


class SynthIn(BaseModel):
    script: str = Field(max_length=MAX_CHARS, description="Pronunciation script (already normalized).")
    provider: str = "mms"
    voice: str = "mms-ben"
    style: str | None = None
    api_key: str | None = Field(default=None, description="Optional BYOK key, used once and never stored.")
    format: str = "mp3"


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/voices")
def voices():
    return {
        "voices": [v.__dict__ for v in synth.VOICES],
        "configured": synth.available_providers(),
        "default_style": synth.DEFAULT_STYLE,
    }


@app.post("/api/normalize")
def api_normalize(body: NormalizeIn):
    r = normalize(body.text, body.lexicon)
    return {"script": r.text, "warnings": r.warnings}


@app.post("/api/synthesize")
def api_synthesize(body: SynthIn):
    if body.provider not in synth.PROVIDERS:
        raise HTTPException(400, "unknown provider")
    if body.format not in ("mp3", "wav"):
        raise HTTPException(400, "format must be mp3 or wav")
    chunks = chunk_script(body.script, synth.CHUNK_CHARS[body.provider])
    if not chunks:
        raise HTTPException(400, "empty script")

    def one(text: str) -> bytes:
        return synth.synthesize_chunk(body.provider, text, body.voice, body.style, body.api_key)

    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            audio = list(pool.map(one, chunks))
    except synth.SynthesisError as e:
        raise HTTPException(502, str(e)) from e
    out = assemble(audio, fmt=body.format)
    media = "audio/mpeg" if body.format == "mp3" else "audio/wav"
    return Response(out, media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="voiceover.{body.format}"'})
