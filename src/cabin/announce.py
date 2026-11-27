"""Announce, replay and preview: chord + spoken line, through the shared playback queue."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from cabin import dsp
from cabin.chimes import get_chime
from cabin.config import Config
from cabin.media import media_playing
from cabin.system import play_exclusive, set_low_priority
from cabin.tts import Speaker

NO_WINDOW = 0x08000000
GAP_SECONDS = 0.15


def write_wav(audio: np.ndarray, path: Path) -> None:
    sf.write(str(path), audio.T, 48000, subtype="PCM_24")


def save_state(cfg: Config, line: str, kind: str, chime: str, has_voice: bool) -> None:
    """Remember the last announcement (text, chime, whether its voice WAV exists) for replay."""
    try:
        cfg.state_file.parent.mkdir(parents=True, exist_ok=True)
        with open(cfg.state_file, "w", encoding="utf-8") as f:
            json.dump({"line": line, "kind": kind, "chime": chime, "has_voice": has_voice,
                       "time": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False)
    except OSError:
        pass


def load_state(cfg: Config) -> dict[str, Any] | None:
    try:
        with open(cfg.state_file, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return None
    return state if isinstance(state, dict) else None


def save_voice(cfg: Config, audio: np.ndarray) -> None:
    """Write the voice-only WAV atomically, so replay never reads a half-written file."""
    cfg.last_voice.parent.mkdir(parents=True, exist_ok=True)
    tmp = cfg.last_voice.parent / f"{cfg.last_voice.stem}.{os.getpid()}.tmp.wav"
    write_wav(audio, tmp)
    os.replace(tmp, cfg.last_voice)


def _play_chord_and_voice(cfg: Config, chime: str, voice: np.ndarray | None) -> None:
    parts = [get_chime(chime, cfg.chime_cache) * cfg.volume]
    if voice is not None:
        parts += [np.zeros((2, int(dsp.SR * GAP_SECONDS))), voice]
    wav = Path(tempfile.gettempdir()) / f"cabin-{os.getpid()}.wav"
    write_wav(np.concatenate(parts, axis=1), wav)
    try:
        play_exclusive(wav)
    finally:
        try:
            wav.unlink()
        except OSError:
            pass


def announce(cfg: Config, line: str, kind: str) -> None:
    """Chord always; spoken line unless a media app is producing sound."""
    set_low_priority()
    chime = cfg.chime_for(kind)
    chord_only = media_playing(cfg.media_apps)
    voice = None if chord_only else Speaker(cfg).render(line)
    if voice is not None:
        save_voice(cfg, voice)
    save_state(cfg, line, kind, chime, has_voice=voice is not None)
    _play_chord_and_voice(cfg, chime, voice)


def _other_replay_pid(pid_file: Path) -> int | None:
    """PID of a replay that is still running (and is not us), or None."""
    try:
        import psutil
        pid = int(pid_file.read_text().strip())
        if pid == os.getpid():
            return None
        cmd = psutil.Process(pid).cmdline()
        if any("cabin" in c.lower() for c in cmd) and "replay" in cmd:
            return pid
    except Exception:
        pass
    return None


def replay(cfg: Config) -> None:
    """Replay the last spoken line (voice only). Pressing again while it plays stops it."""
    pid_file = Path(tempfile.gettempdir()) / "cabin-replay.pid"
    other = _other_replay_pid(pid_file)
    if other:
        subprocess.run(["taskkill", "/PID", str(other), "/F"], capture_output=True,
                       creationflags=NO_WINDOW, check=False)
        try:
            pid_file.unlink()
        except OSError:
            pass
        return
    pid_file.write_text(str(os.getpid()))
    try:
        last = load_state(cfg)
        if last is None:
            return
        line = str(last.get("line", ""))
        if not (last.get("has_voice") and cfg.last_voice.exists()):
            # last time was chord-only: render the voice now and keep it for next replay
            voice = Speaker(cfg).render(line)
            if voice is None:
                return
            save_voice(cfg, voice)
            save_state(cfg, line, str(last.get("kind", "done")),
                       str(last.get("chime", "majestic")), has_voice=True)
        play_exclusive(cfg.last_voice)
    finally:
        try:
            if pid_file.read_text().strip() == str(os.getpid()):
                pid_file.unlink()
        except OSError:
            pass


def preview(cfg: Config, kind: str, text: str) -> None:
    """Render and play chord + voice now, ignoring media and require_process gates."""
    chime = cfg.chime_for(kind)
    voice = Speaker(cfg).render(text)
    _play_chord_and_voice(cfg, chime, voice)
