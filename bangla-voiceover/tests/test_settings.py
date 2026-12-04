import pytest
from fastapi.testclient import TestClient

from app import main, settings, synth


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "PATH", tmp_path / "settings.json")
    monkeypatch.setattr(main.time, "sleep", lambda s: None)
    return TestClient(main.app)


def login(client, pw="secret123"):
    r = client.post("/api/owner/login", json={"password": pw})
    assert r.status_code == 200, r.text
    return {"X-Owner-Token": r.json()["token"]}


def test_first_login_creates_password_then_checks_it(client):
    r = client.post("/api/owner/login", json={"password": "secret123"})
    assert r.json()["created"] is True
    assert client.post("/api/owner/login", json={"password": "wrongpass"}).status_code == 401
    assert client.post("/api/owner/login", json={"password": "secret123"}).json()["created"] is False


def test_settings_require_owner(client):
    login(client)
    assert client.post("/api/owner/settings", json={"gemini_api_key": "x"}).status_code == 401
    assert client.post("/api/owner/settings", json={"gemini_api_key": "x"},
                       headers={"X-Owner-Token": "bogus"}).status_code == 401


def test_saved_key_is_hidden_and_removable(client):
    h = login(client)
    r = client.post("/api/owner/settings", json={"gemini_api_key": "AIzaSECRETKEY9876"}, headers=h)
    assert r.json()["saved_keys"] == {"gemini_api_key": True}
    assert "9876" not in client.get("/api/voices", headers=h).text
    assert "AIzaSECRETKEY9876" not in client.get("/api/voices", headers=h).text
    assert client.get("/api/voices").json()["settings"]["saved_keys"] == {}
    assert client.get("/api/voices", headers=h).json()["configured"]["gemini"] is True
    client.post("/api/owner/settings", json={"gemini_api_key": ""}, headers=h)
    assert settings.saved_key("gemini") is None


def test_saved_key_used_only_for_owner(client, monkeypatch):
    h = login(client)
    client.post("/api/owner/settings", json={"gemini_api_key": "AIzaOWNER"}, headers=h)
    seen = []

    def fake(provider, text, voice, style=None, api_key=None):
        seen.append(api_key)
        raise synth.SynthesisError("stop")

    monkeypatch.setattr(synth, "synthesize_chunk", fake)
    body = {"script": "হ্যালো।", "provider": "gemini", "voice": "Kore"}
    client.post("/api/synthesize", json=body)
    client.post("/api/synthesize", json=body, headers=h)
    assert seen == [None, "AIzaOWNER"]


def test_defaults_saved(client):
    h = login(client)
    client.post("/api/owner/settings", json={"defaults": {"provider": "gemini", "voice": "Charon", "style": "calm"}}, headers=h)
    assert client.get("/api/voices").json()["settings"]["defaults"] == {"provider": "gemini", "voice": "Charon", "style": "calm"}


def test_owner_test_endpoint(client, monkeypatch):
    h = login(client)
    assert client.post("/api/owner/test", json={"provider": "gemini"}, headers=h).status_code == 400
    client.post("/api/owner/settings", json={"gemini_api_key": "AIzaOK"}, headers=h)
    monkeypatch.setattr(synth, "synthesize_chunk", lambda *a, **k: b"RIFF....")
    assert client.post("/api/owner/test", json={"provider": "gemini"}, headers=h).json()["ok"] is True


def test_test_endpoint_accepts_candidate_key(client, monkeypatch):
    h = login(client)
    seen = []
    monkeypatch.setattr(synth, "synthesize_chunk", lambda p, t, v, s=None, k=None: seen.append(k) or b"RIFF")
    assert client.post("/api/owner/test", json={"provider": "gemini", "api_key": "AIzaNEW"}, headers=h).status_code == 200
    assert seen == ["AIzaNEW"] and settings.saved_key("gemini") is None


def test_usage_counts_google_characters(client, monkeypatch):
    h = login(client)
    monkeypatch.setattr(synth, "synthesize_chunk", lambda *a, **k: b"RIFF")
    monkeypatch.setattr(main, "assemble", lambda chunks, fmt="mp3": b"ID3")
    body = {"script": "আমি ভাত খাই।", "provider": "google_cloud", "voice": "bn-IN-Chirp3-HD-Achird"}
    assert client.post("/api/synthesize", json=body).status_code == 200
    u = client.get("/api/usage", headers=h).json()["tiers"]
    assert u["chirp3"] == {"used": len("আমি ভাত খাই।"), "limit": 1_000_000}
    assert u["standard_wavenet"]["used"] == 0
    assert client.get("/api/usage").status_code == 401
