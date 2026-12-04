import io
import shutil
import wave

import pytest
from fastapi.testclient import TestClient

from app import main, synth


def tone_wav(seconds=0.5, rate=24000):
    import math
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        frames = b"".join(
            int(8000 * math.sin(2 * math.pi * 220 * i / rate)).to_bytes(2, "little", signed=True)
            for i in range(int(seconds * rate))
        )
        w.writeframes(frames)
    return buf.getvalue()


client = TestClient(main.app)


def test_normalize_endpoint():
    r = client.post("/api/normalize", json={"text": "দাম ৳৫০০."})
    assert r.status_code == 200
    assert r.json()["script"] == "দাম পাঁচশো টাকা।"


def test_voices_endpoint():
    r = client.get("/api/voices")
    assert {v["provider"] for v in r.json()["voices"]} == {"edge", "mms", "gemini", "google_cloud", "azure"}


def test_missing_key_is_reported(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    r = client.post("/api/synthesize", json={"script": "হ্যালো।", "provider": "gemini"})
    assert r.status_code == 502
    assert "API key" in r.json()["detail"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_synthesize_assembles_mp3(monkeypatch):
    calls = []

    def fake(provider, text, voice, style=None, api_key=None):
        calls.append(text)
        return tone_wav()

    monkeypatch.setattr(synth, "synthesize_chunk", fake)
    r = client.post("/api/synthesize", json={"script": "এক। দুই।\n\nতিন।", "provider": "gemini"})
    assert r.status_code == 200
    assert r.headers["content-type"] == "audio/mpeg"
    assert len(r.content) > 1000
    assert sorted(calls) == ["এক। দুই।", "তিন।"]


def test_gemini_response_parsing():
    import base64
    pcm = b"\x00\x01" * 100
    payload = {"steps": [{"type": "model_output", "content": [{"type": "audio", "data": base64.b64encode(pcm).decode()}]}]}
    assert synth._find_audio_b64(payload) == base64.b64encode(pcm).decode()
    legacy = {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16", "data": "QUJD"}}]}}]}
    assert synth._find_audio_b64(legacy) == "QUJD"


def test_english_text_is_not_normalized():
    r = client.post("/api/normalize", json={"text": "It costs $5.  Call   999.", "lang": "en"})
    assert r.json()["script"] == "It costs $5. Call 999."


def test_free_bangla_voice_falls_back_to_mms(monkeypatch):
    if not shutil.which("ffmpeg"):
        pytest.importorskip("imageio_ffmpeg")

    def down(*a, **k):
        raise synth.SynthesisError("offline")

    monkeypatch.setitem(synth.PROVIDERS, "edge", down)
    monkeypatch.setitem(synth.PROVIDERS, "mms", lambda *a, **k: tone_wav())
    r = client.post("/api/synthesize", json={"script": "পরীক্ষা।", "provider": "edge", "voice": "bn-BD-PradeepNeural"})
    assert r.status_code == 200 and r.headers["X-Voice-Used"] == "mms"


def test_english_free_voice_has_no_bangla_fallback(monkeypatch):
    monkeypatch.setitem(synth.PROVIDERS, "edge", lambda *a, **k: (_ for _ in ()).throw(synth.SynthesisError("offline")))
    r = client.post("/api/synthesize", json={"script": "Hello.", "provider": "edge", "voice": "en-US-GuyNeural"})
    assert r.status_code == 502
