"""Download the Kokoro model files from the kokoro-onnx GitHub release."""

from __future__ import annotations

import os
import urllib.request
from pathlib import Path

from cabin.config import Config

BASE_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
MODEL_URL = BASE_URL + "kokoro-v1.0.int8.onnx"
VOICES_URL = BASE_URL + "voices-v1.0.bin"
CHUNK = 1 << 20  # 1 MiB


def _fetch(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    print(f"downloading {dest.name} ...")
    with urllib.request.urlopen(url, timeout=60) as resp, open(part, "wb") as f:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = resp.read(CHUNK)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  {done / 1e6:7.1f} / {total / 1e6:.1f} MB", end="", flush=True)
            else:
                print(f"\r  {done / 1e6:7.1f} MB", end="", flush=True)
    print()
    os.replace(part, dest)


def download_models(cfg: Config, force: bool = False) -> None:
    """Fetch the model and voices files into the folder of cfg.model / cfg.voices."""
    for url, dest in ((MODEL_URL, cfg.model), (VOICES_URL, cfg.voices)):
        if dest.exists() and not force:
            print(f"skip {dest.name}: already exists ({dest})")
            continue
        _fetch(url, dest)
        print(f"saved {dest}")
