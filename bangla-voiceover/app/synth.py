"""Speech synthesis providers. Each returns WAV bytes for one chunk of text.

Keys come from the environment or, for BYOK, from the request. They are never
logged or written to disk.
"""
from __future__ import annotations

import base64
import io
import os
import re
import wave
from dataclasses import dataclass
from xml.sax.saxutils import escape

import httpx

TIMEOUT = httpx.Timeout(120.0, connect=15.0)

DEFAULT_STYLE = (
    "A warm, confident professional Bangladeshi voice-over artist reading in standard "
    "Bangla with a Dhaka accent. Clear diction, natural pacing, documentary narration."
)


class SynthesisError(RuntimeError):
    pass


@dataclass
class Voice:
    provider: str
    voice: str
    label: str
    accent: str
    lang: str = "bn"


# The voice catalogue shown in the UI. Gemini voices are multilingual; the
# accent comes from the language of the text plus the style instruction.
VOICES = [
    Voice("edge", "bn-BD-NabanitaNeural", "Free · Nabanita (female, premium)", "Bangladeshi (bn-BD)"),
    Voice("edge", "bn-BD-PradeepNeural", "Free · Pradeep (male, premium)", "Bangladeshi (bn-BD)"),
    Voice("edge", "en-US-AndrewMultilingualNeural", "Free English · Andrew (male, warm)", "American English", "en"),
    Voice("edge", "en-US-AvaMultilingualNeural", "Free English · Ava (female, expressive)", "American English", "en"),
    Voice("edge", "en-US-BrianMultilingualNeural", "Free English · Brian (male, casual)", "American English", "en"),
    Voice("edge", "en-US-EmmaMultilingualNeural", "Free English · Emma (female, cheerful)", "American English", "en"),
    Voice("edge", "en-US-GuyNeural", "Free English · Guy (male, newsreader)", "American English", "en"),
    Voice("edge", "en-GB-RyanNeural", "Free English · Ryan (male)", "British English", "en"),
    Voice("edge", "en-GB-SoniaNeural", "Free English · Sonia (female)", "British English", "en"),
    Voice("edge", "en-IN-PrabhatNeural", "Free English · Prabhat (male)", "South Asian English", "en"),
    Voice("edge", "en-IN-NeerjaNeural", "Free English · Neerja (female)", "South Asian English", "en"),
    Voice("mms", "mms-ben", "Backup · Meta MMS Bangla (basic)", "Bangla, plain reading"),
    Voice("gemini", "Kore", "Gemini · Kore (female, firm)", "bn-BD via style prompt", "any"),
    Voice("gemini", "Charon", "Gemini · Charon (male, informative)", "bn-BD via style prompt", "any"),
    Voice("gemini", "Zephyr", "Gemini · Zephyr (female, bright)", "bn-BD via style prompt", "any"),
    Voice("gemini", "Puck", "Gemini · Puck (male, upbeat)", "bn-BD via style prompt", "any"),
    Voice("google_cloud", "bn-IN-Chirp3-HD-Achird", "Google Chirp 3 HD · Achird (male)", "bn-IN, ~50 min/day free"),
    Voice("google_cloud", "bn-IN-Chirp3-HD-Charon", "Google Chirp 3 HD · Charon (male)", "bn-IN, ~50 min/day free"),
    Voice("google_cloud", "bn-IN-Chirp3-HD-Fenrir", "Google Chirp 3 HD · Fenrir (male)", "bn-IN, ~50 min/day free"),
    Voice("google_cloud", "bn-IN-Chirp3-HD-Puck", "Google Chirp 3 HD · Puck (male)", "bn-IN, ~50 min/day free"),
    Voice("google_cloud", "bn-IN-Chirp3-HD-Achernar", "Google Chirp 3 HD · Achernar (female)", "bn-IN, ~50 min/day free"),
    Voice("google_cloud", "bn-IN-Chirp3-HD-Kore", "Google Chirp 3 HD · Kore (female)", "bn-IN, ~50 min/day free"),
    Voice("google_cloud", "bn-IN-Chirp3-HD-Leda", "Google Chirp 3 HD · Leda (female)", "bn-IN, ~50 min/day free"),
    Voice("google_cloud", "bn-IN-Wavenet-A", "Google WaveNet A (female)", "bn-IN, ~200 min/day free"),
    Voice("google_cloud", "bn-IN-Wavenet-B", "Google WaveNet B (male)", "bn-IN, ~200 min/day free"),
    Voice("azure", "bn-BD-NabanitaNeural", "Azure · Nabanita (female)", "bn-BD (Bangladesh)"),
    Voice("azure", "bn-BD-PradeepNeural", "Azure · Pradeep (male)", "bn-BD (Bangladesh)"),
]

# Max characters per request. Gemini keeps prosody steadier over longer
# passages; Cloud TTS caps input at 5,000 bytes (about 1,600 Bangla chars).
CHUNK_CHARS = {"edge": 900, "mms": 200, "gemini": 1200, "google_cloud": 1200, "azure": 1500}


def _wav_from_pcm(pcm: bytes, rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)
    return buf.getvalue()


def _find_audio_b64(obj) -> str | None:
    """Pull base64 audio out of a Gemini response, whichever shape it has."""
    if isinstance(obj, dict):
        if obj.get("type") == "audio" and isinstance(obj.get("data"), str):
            return obj["data"]
        inline = obj.get("inlineData") or obj.get("inline_data")
        if isinstance(inline, dict) and "data" in inline:
            return inline["data"]
        for v in obj.values():
            found = _find_audio_b64(v)
            if found:
                return found
    elif isinstance(obj, list):
        for v in reversed(obj):  # the last audio item is the final output
            found = _find_audio_b64(v)
            if found:
                return found
    return None


def _api_message(r: httpx.Response) -> str:
    """The human-readable part of a Google API error."""
    if r.status_code == 429:
        return ("free quota used up for now. Gemini's daily allowance resets at midnight "
                "Pacific time (2 PM in Bangladesh). Switch to a Google Chirp 3 HD voice or wait.")
    try:
        data = r.json()
        data = data[0] if isinstance(data, list) else data
        return data["error"]["message"]
    except Exception:
        return r.text[:300]


# Monthly free allowances published on cloud.google.com/text-to-speech/pricing.
FREE_TIERS = {"chirp3": 1_000_000, "standard_wavenet": 4_000_000}


def google_tier(voice: str) -> str:
    return "chirp3" if "Chirp3" in voice else "standard_wavenet"


def gemini(text: str, voice: str, style: str | None, api_key: str | None,
           model: str | None = None) -> bytes:
    """Gemini TTS through the Gemini API (Google AI Studio key)."""
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SynthesisError("Gemini needs an API key: set GEMINI_API_KEY or paste your own key.")
    model = model or os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
    body = {
        "model": model,
        "input": [{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{"type": "speech_metadata", "style": style or DEFAULT_STYLE}],
            }],
        }],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice}]},
    }
    r = httpx.post(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        headers={"x-goog-api-key": key, "Content-Type": "application/json"},
        json=body,
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        raise SynthesisError(f"Gemini API {r.status_code}: {_api_message(r)}")
    data = _find_audio_b64(r.json())
    if not data:
        raise SynthesisError("Gemini API returned no audio.")
    audio = base64.b64decode(data)
    return audio if audio[:4] == b"RIFF" else _wav_from_pcm(audio)


def google_cloud(text: str, voice: str, style: str | None, api_key: str | None) -> bytes:
    """Cloud Text-to-Speech v1. Accepts an API key restricted to the TTS API."""
    key = api_key or os.environ.get("GOOGLE_TTS_API_KEY")
    if not key:
        raise SynthesisError("Google Cloud TTS needs GOOGLE_TTS_API_KEY.")
    lang = "-".join(voice.split("-")[:2])
    body = {
        "input": {"text": text},
        "voice": {"languageCode": lang, "name": voice},
        "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000},
    }
    r = httpx.post(
        "https://texttospeech.googleapis.com/v1/text:synthesize",
        params={"key": key},
        json=body,
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        raise SynthesisError(f"Cloud TTS {r.status_code}: {_api_message(r)}")
    return base64.b64decode(r.json()["audioContent"])


def azure(text: str, voice: str, style: str | None, api_key: str | None) -> bytes:
    """Azure AI Speech neural TTS (needs a paid S0 resource for commercial output)."""
    key = api_key or os.environ.get("AZURE_SPEECH_KEY")
    region = os.environ.get("AZURE_SPEECH_REGION", "southeastasia")
    if not key:
        raise SynthesisError("Azure needs AZURE_SPEECH_KEY and AZURE_SPEECH_REGION.")
    ssml = (
        '<speak version="1.0" xml:lang="bn-BD" xmlns="http://www.w3.org/2001/10/synthesis">'
        f'<voice name="{escape(voice)}"><prosody rate="-5%">{escape(text)}</prosody></voice></speak>'
    )
    r = httpx.post(
        f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
        headers={
            "Ocp-Apim-Subscription-Key": key,
            "Content-Type": "application/ssml+xml",
            "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm",
            "User-Agent": "bangla-voiceover",
        },
        content=ssml.encode(),
        timeout=TIMEOUT,
    )
    if r.status_code != 200:
        raise SynthesisError(f"Azure {r.status_code}: {r.text[:300]}")
    return r.content


def mms(text: str, voice: str, style: str | None, api_key: str | None) -> bytes:
    """Keyless fallback. Non-commercial licence (CC-BY-NC 4.0)."""
    from . import mms as mms_model

    try:
        return mms_model.synthesize(text)
    except Exception as e:  # download or model errors
        raise SynthesisError(f"Free MMS voice failed: {e}") from e


def edge(text: str, voice: str, style: str | None, api_key: str | None) -> bytes:
    """Free Microsoft neural voices (the Edge "Read aloud" service). No key needed.

    Unofficial service: fine for personal/hobby use, may change without notice.
    `style` here is a speed tweak like "-5%" (anything else is ignored).
    """
    import edge_tts

    rate = style if style and re.fullmatch(r"[+-]\d{1,2}%", style) else "-4%"
    last: Exception | None = None
    for _ in range(3):
        try:
            buf = bytearray()
            for part in edge_tts.Communicate(text, voice, rate=rate).stream_sync():
                if part["type"] == "audio":
                    buf += part["data"]
            if buf:
                return bytes(buf)  # MP3; assemble() decodes any format
            last = SynthesisError("no audio returned")
        except Exception as e:  # network blips, token rotation
            last = e
    raise SynthesisError(f"Free premium voice is unavailable right now ({last}).")


PROVIDERS = {"edge": edge, "mms": mms, "gemini": gemini, "google_cloud": google_cloud, "azure": azure}


def synthesize_chunk(provider: str, text: str, voice: str, style: str | None = None,
                     api_key: str | None = None) -> bytes:
    if provider not in PROVIDERS:
        raise SynthesisError(f"Unknown provider: {provider}")
    return PROVIDERS[provider](text, voice, style, api_key)


def available_providers() -> dict[str, bool]:
    return {
        "edge": True,
        "mms": True,
        "gemini": bool(os.environ.get("GEMINI_API_KEY")),
        "google_cloud": bool(os.environ.get("GOOGLE_TTS_API_KEY")),
        "azure": bool(os.environ.get("AZURE_SPEECH_KEY")),
    }
