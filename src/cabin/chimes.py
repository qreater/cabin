"""Chime generators (car-style welcome/glass/nightdrive/majestic sounds) and their WAV cache.

The synthesis functions are copied verbatim from the claude-voice prototype (sound.py).
Constants, operation order and numpy calls are unchanged; do not retune.
"""

import os
from pathlib import Path

import numpy as np
from pedalboard import Delay, Pedalboard

from cabin import dsp
from cabin.dsp import SR, _master, _place


def _fm_bell(freq, dur, ratio=3.5, index=2.2, decay=1.6, idecay=4.0):
    """FM bell: clean, glassy, no noise."""
    t = np.arange(int(SR * dur)) / SR
    mod = index * np.exp(-t * idecay) * np.sin(2 * np.pi * freq * ratio * t)
    car = np.sin(2 * np.pi * freq * t + mod)
    return car * np.exp(-t * decay) * np.minimum(1, t / 0.004)


def _pad(freqs, dur, swell=0.6):
    """Soft detuned-sine pad that swells in and fades out."""
    t = np.arange(int(SR * dur)) / SR
    x = np.zeros((2, len(t)))
    for f in freqs:
        for ch, det in ((0, -0.15), (1, 0.15)):     # cents-ish detune per side = width
            ff = f * (1 + det / 100 * 3)
            x[ch] += np.sin(2 * np.pi * ff * t) + 0.25 * np.sin(2 * np.pi * ff * 2 * t)
    env = np.minimum(1, t / swell) * np.exp(-np.maximum(0, t - swell) * 1.4)
    return x * env / len(freqs)


# ---- chimes ---------------------------------------------------------------

def chime_welcome():
    """Luxury-car welcome: rising Dmaj9 FM-bell arpeggio sweeping left to right over a soft pad."""
    notes = [587.33, 739.99, 880.0, 1108.73, 1318.51]
    buf = np.zeros((2, int(SR * 3.4)))
    buf += 0.35 * _pad([293.66, 440.0, 554.37], 3.4, swell=0.9)
    for i, f in enumerate(notes):
        _place(buf, _fm_bell(f, 2.4, ratio=3.5, index=1.6, decay=1.9) * 0.55, 0.11 * i, -0.6 + 0.3 * i)
    return _master(buf)


def chime_glass():
    """EV glass: two crystalline notes with a ping-pong echo, very airy."""
    buf = np.zeros((2, int(SR * 3.0)))
    _place(buf, _fm_bell(1318.51, 2.6, ratio=1.41, index=1.3, decay=1.5) * 0.6, 0.0, -0.35)
    _place(buf, _fm_bell(987.77, 2.6, ratio=1.41, index=1.3, decay=1.4) * 0.6, 0.26, 0.35)
    echo = Pedalboard([Delay(delay_seconds=0.19, feedback=0.3, mix=0.25)])
    buf = np.stack([echo(buf[0:1].astype(np.float32), SR)[0],
                    Pedalboard([Delay(delay_seconds=0.29, feedback=0.3, mix=0.25)])(buf[1:2].astype(np.float32), SR)[0]])
    return _master(buf, room=0.85, wet=0.38, lp=12000)


def chime_nightdrive():
    """Night drive: warm Cmaj7 swell, chord only (the bells were removed on request)."""
    buf = np.zeros((2, int(SR * 3.6)))
    buf += 0.6 * _pad([261.63, 329.63, 392.0, 493.88], 3.6, swell=0.7)
    return _master(buf, room=0.9, wet=0.4, lp=9000)


def _strings(freq, dur, swell, bright_from=3.0, bright_to=14.0, voices=3, spread=0.12):
    """Band-limited detuned 'string section' voice whose brightness opens as it swells (stereo)."""
    t = np.arange(int(SR * dur)) / SR
    bright = bright_from + (bright_to - bright_from) * np.minimum(1, t / (swell * 1.4))
    out = np.zeros((2, len(t)))
    for v in range(voices):
        det = (v - (voices - 1) / 2) * spread / 100 * 6          # small detune per voice
        f = freq * (1 + det)
        pan = (v / max(1, voices - 1)) * 2 - 1
        wave = np.zeros(len(t))
        for h in range(1, int(11000 / f)):
            wave += np.sin(2 * np.pi * f * h * t + v * 1.7 * h) / h * np.exp(-h / bright)
        gl, gr = np.cos((pan * 0.8 + 1) * np.pi / 4), np.sin((pan * 0.8 + 1) * np.pi / 4)
        out[0] += wave * gl
        out[1] += wave * gr
    env = (np.minimum(1, t / swell) ** 1.6) * np.exp(-np.maximum(0, t - swell * 1.1) * 1.1)
    return out * env / voices


def _riser(dur, f0=180, f1=1400):
    """Soft rising sine sweep that leads into the chord (no noise)."""
    t = np.arange(int(SR * dur)) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.sin(ph) + 0.3 * np.sin(2 * ph)
    env = (t / dur) ** 2.2 * (1 - np.exp(-(dur - t) * 40))
    return np.stack([tone * env * 0.8, np.sin(ph + 0.6) * env * 0.8])


def _majestic(with_riser):
    lead = 0.9 if with_riser else 0.0
    dur = lead + 4.6
    buf = np.zeros((2, int(SR * dur)))
    s = int(SR * lead)
    # wide Cmaj9 voicing: low root + fifth, mid triad, high 7th/9th sparkle
    voicing = [(65.41, 0.9), (98.0, 0.7), (130.81, 0.8), (164.81, 0.6), (196.0, 0.6),
               (246.94, 0.45), (293.66, 0.4), (392.0, 0.3), (587.33, 0.18)]
    n = buf.shape[1] - s
    for f, g in voicing:
        x = _strings(f, dur - lead, swell=1.3)
        m = min(n, x.shape[1])
        buf[:, s:s + m] += g * x[:, :m]
    # shimmer: octave-up sines fading in late, very quiet
    t = np.arange(buf.shape[1] - s) / SR
    sh = sum(np.sin(2 * np.pi * f * 2 * t) for f in (523.25, 659.25, 987.77)) / 3
    sh_env = np.clip((t - 0.8) / 1.2, 0, 1) * np.exp(-np.maximum(0, t - 2.0) * 1.2)
    buf[0, s:] += 0.12 * sh * sh_env
    buf[1, s:] += 0.12 * np.roll(sh, 240) * sh_env
    if with_riser:
        r = _riser(lead + 0.15)
        buf[:, :r.shape[1]] += 0.35 * r
    return _master(buf, room=0.97, wet=0.45, lp=10000, level_db=-19.0)


def chime_majestic():
    """Majestic: wide string-like Cmaj9 that blooms open in a big hall, with a faint shimmer."""
    return _majestic(False)


def chime_majestic_rise():
    """Majestic with a soft rising sweep leading into the chord."""
    return _majestic(True)


CHIMES = {"welcome": chime_welcome, "glass": chime_glass, "nightdrive": chime_nightdrive,
          "majestic": chime_majestic, "majestic_rise": chime_majestic_rise}

_CACHE_SOURCES = (Path(__file__), Path(dsp.__file__))


def get_chime(name: str, cache_dir: Path) -> np.ndarray:
    """Chords are deterministic, so render once and load the WAV after (majestic takes ~7s to
    synthesize, ~5ms to load). The cache is only trusted while it is newer than chimes.py and
    dsp.py, so it rebuilds itself whenever either changes. Unknown names fall back to majestic.
    """
    import soundfile as sf
    key = name if name in CHIMES else "majestic"
    fn = CHIMES[key]
    path = Path(cache_dir) / f"{key}.wav"
    try:
        newest_source = max(os.path.getmtime(p) for p in _CACHE_SOURCES)
        if os.path.getmtime(path) > newest_source:
            data, _ = sf.read(path, dtype="float32", always_2d=True)
            return data.T
    except OSError:
        pass
    audio = fn()
    try:
        os.makedirs(cache_dir, exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp.wav"
        sf.write(tmp, audio.T, SR, subtype="FLOAT")
        os.replace(tmp, path)
    except OSError:
        pass
    return audio
