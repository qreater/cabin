"""Configuration: TOML file with safe defaults. Bad values fall back per key and never raise."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MODEL_FILE = "kokoro-v1.0.int8.onnx"
VOICES_FILE = "voices-v1.0.bin"


def default_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "cabin"


def config_path() -> Path:
    """CABIN_CONFIG if set, else %APPDATA%\\cabin\\config.toml."""
    env = os.environ.get("CABIN_CONFIG")
    if env:
        return Path(env)
    base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(base) / "cabin" / "config.toml"


@dataclass(frozen=True)
class Config:
    data_dir: Path = field(default_factory=default_data_dir)
    # model and voices default to files inside data_dir/models (derived in __post_init__)
    model: Path | None = None
    voices: Path | None = None
    voice: str = "af_heart"
    speed: float = 1.05
    threads: int = 2
    volume: float = 1.0
    user_name: str = ""
    name_phonemes: str = ""
    pronunciations: dict[str, str] = field(default_factory=dict)
    chime_done: str = "majestic"
    chime_permission: str = "majestic_rise"
    chime_idle: str = "nightdrive"
    media_apps: tuple[str, ...] = ("spotify.exe",)
    require_process: str = ""
    max_chars: int = 240

    def __post_init__(self) -> None:
        if self.model is None:
            object.__setattr__(self, "model", self.data_dir / "models" / MODEL_FILE)
        if self.voices is None:
            object.__setattr__(self, "voices", self.data_dir / "models" / VOICES_FILE)

    @property
    def state_file(self) -> Path:
        return self.data_dir / "last.json"

    @property
    def last_voice(self) -> Path:
        return self.data_dir / "last.wav"

    @property
    def chime_cache(self) -> Path:
        return self.data_dir / "cache"

    @property
    def log_file(self) -> Path:
        return self.data_dir / "cabin.log"

    def chime_for(self, kind: str) -> str:
        mapping = {"done": self.chime_done, "permission": self.chime_permission,
                   "idle": self.chime_idle}
        try:
            return mapping[kind]
        except KeyError:
            raise ValueError(f"unknown announcement kind: {kind!r}") from None


def _expand(value: str) -> Path:
    return Path(os.path.expandvars(os.path.expanduser(value)))


def _pick(raw: dict[str, Any], section: str, key: str, types: tuple[type, ...],
          default: Any) -> Any:
    sec = raw.get(section)
    if not isinstance(sec, dict) or key not in sec:
        return default
    value = sec[key]
    if isinstance(value, bool) or not isinstance(value, types):
        return default
    return value


def load_config(path: Path | None = None) -> Config:
    """Load the TOML config. A missing or unreadable file gives all defaults."""
    path = path or config_path()
    try:
        with open(path, "rb") as f:
            raw = tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError):
        return Config()

    kwargs: dict[str, Any] = {}
    data_dir_raw = _pick(raw, "paths", "data_dir", (str,), None)
    if data_dir_raw:
        kwargs["data_dir"] = _expand(data_dir_raw)
    model_raw = _pick(raw, "voice", "model", (str,), None)
    if model_raw:
        kwargs["model"] = _expand(model_raw)
    voices_raw = _pick(raw, "voice", "voices", (str,), None)
    if voices_raw:
        kwargs["voices"] = _expand(voices_raw)

    d = Config()  # single source of truth for defaults
    kwargs["voice"] = _pick(raw, "voice", "name", (str,), d.voice)
    kwargs["speed"] = float(_pick(raw, "voice", "speed", (int, float), d.speed))
    kwargs["threads"] = _pick(raw, "voice", "threads", (int,), d.threads)
    kwargs["volume"] = float(_pick(raw, "voice", "volume", (int, float), d.volume))
    kwargs["user_name"] = _pick(raw, "user", "name", (str,), d.user_name)
    kwargs["name_phonemes"] = _pick(raw, "user", "name_phonemes", (str,), d.name_phonemes)

    table = raw.get("pronunciations")
    if isinstance(table, dict):
        kwargs["pronunciations"] = {str(k): v for k, v in table.items() if isinstance(v, str)}

    kwargs["chime_done"] = _pick(raw, "chimes", "done", (str,), d.chime_done)
    kwargs["chime_permission"] = _pick(raw, "chimes", "permission", (str,), d.chime_permission)
    kwargs["chime_idle"] = _pick(raw, "chimes", "idle", (str,), d.chime_idle)

    apps = _pick(raw, "behavior", "media_apps", (list,), None)
    if apps is not None:
        kwargs["media_apps"] = tuple(
            a.strip().lower() for a in apps if isinstance(a, str) and a.strip())
    kwargs["require_process"] = _pick(raw, "behavior", "require_process", (str,),
                                      d.require_process)
    kwargs["max_chars"] = _pick(raw, "behavior", "max_chars", (int,), d.max_chars)

    try:
        return Config(**kwargs)
    except (TypeError, ValueError):
        return Config()
