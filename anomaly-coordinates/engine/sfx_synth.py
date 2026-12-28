"""Zero-dependency procedural documentary SFX synthesizer (44.1 kHz stereo WAV).

Generates clean, copyright-free short sound effects for episode.json `sfx_cues`:
  - sonar_ping: crisp deep-ocean sonar ping with subtle resonant tail
  - stamp_slam: cinematic sub-bass impact + crisp transient for verdict/stamp slam
  - seismic_rumble: low-frequency tectonic rumble / earthquake thump
  - drill_pulse: metallic hydraulic rotary drill burst
  - telegraph_tick: vintage Morse telegraph crisp ticks
  - whoosh_reveal: soft dark air-swell transition
  - crystal_chime: subtle scientific discovery confirmation chime
"""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

SR = 44100


def _write_stereo_wav(path: Path, samples: list[float]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(x) for x in samples), default=1.0)
    scale = 0.88 / max(peak, 1e-6)
    buf = bytearray()
    for s in samples:
        v = max(-32767, min(32767, int(round(s * scale * 32767.0))))
        buf += struct.pack("<hh", v, v)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(buf))
    return path


def _gen_sonar_ping() -> list[float]:
    n = int(SR * 1.05)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.008) * math.exp(-t * 4.2)
        v = (math.sin(2 * math.pi * 1320 * t) * 0.72
             + math.sin(2 * math.pi * 2640 * t) * 0.22 * math.exp(-t * 9.0)
             + math.sin(2 * math.pi * 660 * t) * 0.16 * math.exp(-t * 5.0))
        out.append(v * env)
    return out


def _gen_stamp_slam() -> list[float]:
    n = int(SR * 0.82)
    rng = random.Random(42)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        # Sub-bass pitch drop 135 Hz -> 38 Hz
        freq = 38.0 + 97.0 * math.exp(-t * 18.0)
        sub = math.sin(2 * math.pi * freq * t) * math.exp(-t * 5.2)
        # Crisp wooden/metal transient crack in first 45 ms
        noise = (rng.random() * 2.0 - 1.0) * math.exp(-t * 55.0)
        lp = lp * 0.68 + noise * 0.32
        attack = min(1.0, t / 0.003)
        out.append((sub * 0.82 + lp * 0.65) * attack)
    return out


def _gen_seismic_rumble() -> list[float]:
    n = int(SR * 1.20)
    rng = random.Random(109)
    out = []
    lp1 = lp2 = 0.0
    for i in range(n):
        t = i / SR
        env = math.sin(math.pi * min(1.0, t / 1.20)) ** 0.75 * math.exp(-t * 1.4)
        noise = rng.random() * 2.0 - 1.0
        lp1 = lp1 * 0.965 + noise * 0.035
        lp2 = lp2 * 0.94 + lp1 * 0.06
        thump = math.sin(2 * math.pi * (46.0 + 18.0 * math.exp(-t * 5.0)) * t) * 0.55
        out.append((lp2 * 4.5 + thump) * env)
    return out


def _gen_drill_pulse() -> list[float]:
    n = int(SR * 0.95)
    rng = random.Random(77)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.04) * math.exp(-max(0.0, t - 0.18) * 3.8)
        mod = 0.65 + 0.35 * math.sin(2 * math.pi * 22.0 * t)
        metal = (math.sin(2 * math.pi * 168 * t) * 0.45
                 + math.sin(2 * math.pi * 336 * t) * 0.25
                 + math.sin(2 * math.pi * 512 * t) * 0.14)
        grit = (rng.random() * 2.0 - 1.0) * 0.30
        lp = lp * 0.75 + grit * 0.25
        out.append((metal + lp) * mod * env)
    return out


def _gen_telegraph_tick() -> list[float]:
    n = int(SR * 1.10)
    beeps = [(0.02, 0.07), (0.14, 0.07), (0.28, 0.16), (0.50, 0.07), (0.64, 0.16)]
    out = [0.0] * n
    for st, dur in beeps:
        i0 = int(st * SR)
        i1 = min(n, int((st + dur) * SR))
        for i in range(i0, i1):
            t = (i - i0) / SR
            env = min(1.0, t / 0.004) * min(1.0, (dur - t) / 0.006)
            out[i] += math.sin(2 * math.pi * 880 * t) * env * 0.75
    return out


def _gen_whoosh_reveal() -> list[float]:
    n = int(SR * 0.85)
    rng = random.Random(303)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        u = t / 0.85
        env = (math.sin(math.pi * u) ** 1.6)
        cutoff = 0.04 + 0.22 * math.sin(math.pi * u)
        noise = rng.random() * 2.0 - 1.0
        lp = lp * (1.0 - cutoff) + noise * cutoff
        sub = math.sin(2 * math.pi * (62.0 + 48.0 * u) * t) * 0.25
        out.append((lp * 2.2 + sub) * env)
    return out


def _gen_crystal_chime() -> list[float]:
    n = int(SR * 0.78)
    out = []
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.005) * math.exp(-t * 5.2)
        v = (math.sin(2 * math.pi * 1046.5 * t) * 0.55
             + math.sin(2 * math.pi * 1568.0 * t) * 0.35 * math.exp(-t * 3.0)
             + math.sin(2 * math.pi * 2093.0 * t) * 0.18 * math.exp(-t * 7.5))
        out.append(v * env)
    return out


GENERATORS = {
    "sonar_ping": _gen_sonar_ping,
    "stamp_slam": _gen_stamp_slam,
    "seismic_rumble": _gen_seismic_rumble,
    "drill_pulse": _gen_drill_pulse,
    "telegraph_tick": _gen_telegraph_tick,
    "whoosh_reveal": _gen_whoosh_reveal,
    "crystal_chime": _gen_crystal_chime,
}


def ensure_sfx_wav(sfx_type: str, cache_dir: Path) -> Path:
    """Return path to cached stereo WAV for the requested SFX type."""
    key = sfx_type.strip().lower()
    if key not in GENERATORS:
        raise ValueError(f"Unknown sfx type '{sfx_type}'. Available: {sorted(GENERATORS)}")
    out = cache_dir / f"sfx_{key}.wav"
    if not out.exists() or out.stat().st_size < 1000:
        _write_stereo_wav(out, GENERATORS[key]())
    return out
