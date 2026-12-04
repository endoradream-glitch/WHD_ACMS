"""Render the same Bangla demo script with every voice you have a key for.

    GEMINI_API_KEY=... GOOGLE_TTS_API_KEY=... python -m scripts.make_samples

Writes samples/<provider>-<voice>.mp3 so you can compare them side by side.
Providers without a key are skipped.
"""
from __future__ import annotations

import sys
from pathlib import Path

from app import synth
from app.audio import assemble
from app.normalizer import chunk_script, normalize

DEMO = (
    "আসসালামু আলাইকুম। বাংলাদেশের অর্থনীতি গত দশ বছরে দ্রুত এগিয়েছে. "
    "২০২৪ সালে প্রবৃদ্ধি ছিল ৫.৮%, আর রপ্তানি আয় ছাড়িয়েছে ৫,০০০ কোটি ডলার। "
    "আমাদের নতুন সেবা নিতে আজই কল করুন ০১৭১২৩৪৫৬৭৮ নম্বরে, মাসিক ফি মাত্র ৳২৫০।"
)


def main() -> int:
    out_dir = Path("samples")
    out_dir.mkdir(exist_ok=True)
    script = normalize(DEMO).text
    print("Pronunciation script:\n ", script, "\n")
    configured = synth.available_providers()
    made = 0
    for v in synth.VOICES:
        if not configured[v.provider]:
            continue
        try:
            chunks = [synth.synthesize_chunk(v.provider, c, v.voice)
                      for c in chunk_script(script, synth.CHUNK_CHARS[v.provider])]
        except synth.SynthesisError as e:
            print(f"✗ {v.label}: {e}")
            continue
        path = out_dir / f"{v.provider}-{v.voice}.mp3"
        path.write_bytes(assemble(chunks))
        print(f"✓ {v.label} -> {path}")
        made += 1
    if not made:
        print("No samples made. Set GEMINI_API_KEY, GOOGLE_TTS_API_KEY or AZURE_SPEECH_KEY.")
    return 0 if made else 1


if __name__ == "__main__":
    sys.exit(main())
