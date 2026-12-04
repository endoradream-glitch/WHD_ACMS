"""Free, keyless Bangla voice: Meta MMS-TTS (facebook/mms-tts-ben) run on CPU with ONNX.

Licence: CC-BY-NC 4.0, so personal and non-commercial use only.
The ~115 MB model is downloaded once on first use and cached on disk.
"""
from __future__ import annotations

import io
import os
import threading
import unicodedata
import wave
from pathlib import Path

import httpx
import numpy as np

REPO = os.environ.get("MMS_REPO", "naklitechie/mms-tts-bn-ONNX")
BASE = f"https://huggingface.co/{REPO}/resolve/main"
CACHE = Path(os.environ.get("MMS_CACHE", "/tmp/mms-tts-bn"))
SAMPLE_RATE = 16000

# Character vocabulary of facebook/mms-tts-ben (VitsTokenizer, add_blank=True, pad id 0).
VOCAB = {
    " ": 57, "'": 30, "-": 67, "0": 61, "1": 15, "2": 31, "3": 62, "4": 45, "5": 3,
    "6": 0, "7": 53, "8": 8, "9": 11, "_": 19, "ঁ": 26, "ং": 25, "ঃ": 13, "অ": 50,
    "আ": 27, "ই": 24, "ঈ": 33, "উ": 66, "ঊ": 34, "ঋ": 63, "এ": 1, "ঐ": 35, "ও": 54,
    "ঔ": 49, "ক": 9, "খ": 39, "গ": 71, "ঘ": 7, "ঙ": 70, "চ": 65, "ছ": 23, "জ": 47,
    "ঝ": 43, "ঞ": 5, "ট": 55, "ঠ": 73, "ড": 21, "ঢ": 22, "ণ": 51, "ত": 42, "থ": 14,
    "দ": 17, "ধ": 58, "ন": 60, "প": 6, "ফ": 64, "ব": 28, "ভ": 16, "ম": 41, "য": 38,
    "র": 69, "ল": 10, "শ": 48, "ষ": 46, "স": 20, "হ": 29, "়": 68, "া": 59,
    "ি": 12, "ী": 18, "ু": 4, "ূ": 40, "ৃ": 2, "ে": 37, "ৈ": 56, "ো": 72, "ৌ": 44,
    "্": 36, "ৎ": 52, "—": 32,
}
PAD = 0

_session = None
_lock = threading.Lock()


def tokenize(text: str) -> list[int]:
    # The model was trained without punctuation; turn sentence/clause marks
    # into spaces so words stay separated, and drop anything it can't say.
    text = unicodedata.normalize("NFC", text)  # NFC keeps য় etc. as base + nukta
    for ch in "।,;:!?\"“”‘’()[]{}.…\n\t":
        text = text.replace(ch, " ")
    text = " ".join(text.split())
    ids = [VOCAB[c] for c in text.lower() if c in VOCAB]
    out = [PAD]
    for i in ids:
        out += [i, PAD]
    return out


def _download(name: str) -> Path:
    path = CACHE / name
    if path.exists() and path.stat().st_size > 0:
        return path
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    with httpx.stream("GET", f"{BASE}/{name}", follow_redirects=True, timeout=300) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_bytes(1 << 20):
                f.write(chunk)
    tmp.rename(path)
    return path


def session():
    global _session
    with _lock:
        if _session is None:
            import onnxruntime as ort

            opts = ort.SessionOptions()
            opts.intra_op_num_threads = os.cpu_count() or 1
            _session = ort.InferenceSession(str(_download("model.onnx")), opts,
                                            providers=["CPUExecutionProvider"])
        return _session


def synthesize(text: str) -> bytes:
    ids = tokenize(text)
    if len(ids) < 3:
        raise ValueError("nothing speakable in this text")
    sess = session()
    feeds = {}
    for inp in sess.get_inputs():
        if "mask" in inp.name:
            feeds[inp.name] = np.ones((1, len(ids)), dtype=np.int64)
        else:
            feeds[inp.name] = np.array([ids], dtype=np.int64)
    wav = np.asarray(sess.run(None, feeds)[0], dtype=np.float32).reshape(-1)
    peak = float(np.max(np.abs(wav))) or 1.0
    pcm = (np.clip(wav / max(peak, 1e-6) * 0.9, -1, 1) * 32767).astype("<i2").tobytes()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm)
    return buf.getvalue()
