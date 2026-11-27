"""Windows plumbing: logging, process checks, priority, and the single-file playback queue."""

from __future__ import annotations

import time
from pathlib import Path

from cabin.config import Config


def log(cfg: Config, msg: str) -> None:
    """Append a timestamped line to the log file. Never raises."""
    try:
        cfg.log_file.parent.mkdir(parents=True, exist_ok=True)
        with open(cfg.log_file, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except OSError:
        pass


def process_running(name: str) -> bool:
    """True if a process with this executable name (case-insensitive) is running.
    On any error, returns True so the announcement is not silently dropped."""
    try:
        import psutil
        target = name.lower()
        for p in psutil.process_iter(["name"]):
            if (p.info.get("name") or "").lower() == target:
                return True
        return False
    except Exception:
        return True


def set_low_priority() -> None:
    """Drop this process to below-normal priority so it never competes with the user's work."""
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)
    except Exception:
        pass


def play_exclusive(wav: Path) -> None:
    """Play a WAV while holding a system-wide mutex, so announcements queue instead of overlap."""
    import ctypes
    import winsound

    k32 = ctypes.windll.kernel32
    k32.CreateMutexW.restype = ctypes.c_void_p
    h = k32.CreateMutexW(None, False, "Local\\cabin-queue")
    got = k32.WaitForSingleObject(ctypes.c_void_p(h), 180000) in (0, 0x80)  # signaled/abandoned
    try:
        if got:
            winsound.PlaySound(str(wav), winsound.SND_FILENAME)
    finally:
        if got:
            k32.ReleaseMutex(ctypes.c_void_p(h))
        k32.CloseHandle(ctypes.c_void_p(h))
