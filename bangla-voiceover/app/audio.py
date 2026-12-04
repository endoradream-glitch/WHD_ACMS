"""Join synthesized chunks into one mastered voice-over file with ffmpeg."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

# Broadcast/YouTube-friendly loudness: -16 LUFS integrated, -1.5 dBTP peak.
LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=11"
# Gentle cleanup: cut rumble below 70 Hz, light de-ess-ish high shelf trim.
VOICE_EQ = "highpass=f=70,equalizer=f=6500:t=q:w=2:g=-1.5"


@lru_cache(maxsize=1)
def ffmpeg_exe() -> str:
    """System ffmpeg if present, else the static build bundled by imageio-ffmpeg."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _run(args: list[str]) -> None:
    if args and args[0] == "ffmpeg":
        args = [ffmpeg_exe(), *args[1:]]
    proc = subprocess.run(args, capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode(errors="replace")[-800:])


def assemble(chunks: list[bytes], gap_ms: int = 280, fmt: str = "mp3") -> bytes:
    """Concatenate WAV chunks with short pauses, master, and encode."""
    if not chunks:
        raise ValueError("no audio")
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        silence = d / "gap.wav"
        _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
              "-t", f"{gap_ms / 1000:.3f}", "-c:a", "pcm_s16le", str(silence)])
        listing = []
        for i, data in enumerate(chunks):
            raw = d / f"in{i}.wav"
            raw.write_bytes(data)
            norm = d / f"c{i}.wav"
            # Resample every chunk to one format and trim edge silence so gaps are even.
            _run(["ffmpeg", "-y", "-i", str(raw), "-ac", "1", "-ar", "24000",
                  "-af", "silenceremove=start_periods=1:start_threshold=-50dB,"
                         "areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse",
                  "-c:a", "pcm_s16le", str(norm)])
            if i:
                listing.append(f"file '{silence}'")
            listing.append(f"file '{norm}'")
        lst = d / "list.txt"
        lst.write_text("\n".join(listing))
        out = d / f"out.{fmt}"
        codec = ["-c:a", "libmp3lame", "-b:a", "192k"] if fmt == "mp3" else ["-c:a", "pcm_s16le"]
        _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
              "-af", f"{VOICE_EQ},{LOUDNORM}", "-ar", "44100", *codec, str(out)])
        return out.read_bytes()
