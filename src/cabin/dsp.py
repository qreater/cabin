"""Shared DSP helpers: fades, stereo panning and mastering for chimes and voice.

Copied verbatim from the claude-voice prototype (sound.py). Constants, operation order and
numpy calls are intentionally unchanged, so the output stays byte-identical. Do not retune.
"""

import numpy as np
from pedalboard import Compressor, HighpassFilter, Limiter, LowpassFilter, Pedalboard, Reverb

SR = 48000


def _fade(x: np.ndarray, a: float = 0.01, r: float = 0.25) -> np.ndarray:
    n = len(x)
    env = np.ones(n)
    ai, ri = int(SR * a), int(SR * r)
    env[:ai] = np.linspace(0, 1, ai) ** 2
    env[-ri:] = np.linspace(1, 0, ri) ** 2
    return x * env


def _place(buf: np.ndarray, mono: np.ndarray, start: float, pan: float) -> None:
    """Equal-power pan mono into a stereo buffer at start seconds."""
    s = int(SR * start)
    n = min(len(mono), buf.shape[1] - s)
    gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    buf[0, s:s + n] += mono[:n] * gl
    buf[1, s:s + n] += mono[:n] * gr


def _master(x: np.ndarray, room: float = 0.75, wet: float = 0.32, lp: float = 11000,
            level_db: float = -20.0) -> np.ndarray:
    board = Pedalboard([
        HighpassFilter(140), LowpassFilter(lp),
        Reverb(room_size=room, damping=0.55, wet_level=wet, dry_level=0.8, width=1.0),
        Compressor(threshold_db=-18, ratio=2.0, attack_ms=10, release_ms=200),
    ])
    y = board(x.astype(np.float32), SR)
    peak = np.abs(y).max() or 1
    y = y / peak * (10 ** (level_db / 20))
    return np.stack([_fade(c, 0.005, 0.6) for c in y])


def polish_voice(samples: np.ndarray, sr: int, level_db: float = -14.0) -> np.ndarray:
    """Kokoro 24 kHz mono -> 48 kHz stereo; trims rumble and fizz, smooths level, tiny room."""
    from pedalboard.io import StreamResampler
    x = samples.astype(np.float32)[None, :]
    if sr != SR:
        rs = StreamResampler(sr, SR, 1)
        x = np.concatenate([rs.process(x), rs.process(None)], axis=1)
    board = Pedalboard([
        HighpassFilter(90), LowpassFilter(10500),
        Compressor(threshold_db=-20, ratio=2.5, attack_ms=5, release_ms=120),
        Reverb(room_size=0.25, damping=0.7, wet_level=0.06, dry_level=1.0, width=0.6),
        Limiter(threshold_db=-3),
    ])
    y = board(np.repeat(x, 2, axis=0), SR)
    peak = np.abs(y).max() or 1
    y = y / peak * (10 ** (level_db / 20))
    return np.stack([_fade(c, 0.01, 0.15) for c in y])
