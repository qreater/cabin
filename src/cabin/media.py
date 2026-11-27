"""Detect whether a media app is actually producing sound (via the WASAPI peak meter)."""

from __future__ import annotations

import time


def media_playing(apps: tuple[str, ...], window: float = 0.35, threshold: float = 0.002) -> bool:
    """True if any of `apps` (executable names) is producing sound right now.

    Peak is sampled for about `window` seconds. Empty `apps` returns False without touching COM.
    Any error returns False, which just means a normal full announcement.
    """
    if not apps:
        return False
    wanted = {a.lower() for a in apps}
    try:
        import comtypes
        comtypes.CoInitialize()
        from pycaw.pycaw import AudioUtilities, IAudioMeterInformation

        meters = []
        for s in AudioUtilities.GetAllSessions():
            try:
                if s.Process and s.Process.name().lower() in wanted:
                    meters.append(s._ctl.QueryInterface(IAudioMeterInformation))
            except Exception:
                continue
        if not meters:
            return False
        end = time.time() + window
        while time.time() < end:
            for m in meters:
                try:
                    if m.GetPeakValue() > threshold:
                        return True
                except Exception:
                    continue
            time.sleep(0.05)
    except Exception:
        return False
    return False
