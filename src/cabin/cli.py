"""Command line entry point: `cabin hook|replay|preview|download-models|config`."""

from __future__ import annotations

import argparse
import dataclasses
import os
import sys
from pathlib import Path

from cabin.announce import announce, preview, replay
from cabin.config import Config, config_path, load_config
from cabin.hook import line_for, read_payload
from cabin.models import download_models
from cabin.system import log, process_running

DEFAULT_PREVIEW_TEXT = "This is how cabin sounds."


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cabin", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")

    hook = sub.add_parser("hook", help="run as a Claude Code hook (payload on stdin)")
    hook.add_argument("event", choices=["stop", "notify"])

    sub.add_parser("replay", help="replay the last spoken line (voice only)")

    pv = sub.add_parser("preview", help="play a chord and a sample line now")
    pv.add_argument("kind", nargs="?", default="done", choices=["done", "permission", "idle"])
    pv.add_argument("--text", default=DEFAULT_PREVIEW_TEXT)

    dl = sub.add_parser("download-models", help="fetch the Kokoro model files")
    dl.add_argument("--force", action="store_true", help="re-download even if present")

    sub.add_parser("config", help="show the config path and effective values")
    return parser


def _hook(event: str, cfg: Config) -> None:
    if os.environ.get("CABIN") == "off":
        return
    if cfg.require_process and not process_running(cfg.require_process):
        return
    stream = sys.stdin
    payload = read_payload(stream) if stream is not None else {}
    result = line_for(event, payload, cfg)
    if result is None:
        return
    line, kind = result
    announce(cfg, line, kind)


def _print_config(cfg: Config) -> None:
    path = config_path()
    state = "exists" if path.exists() else "not found, using defaults"
    print(f"config file: {path} ({state})")
    for f in dataclasses.fields(cfg):
        value = getattr(cfg, f.name)
        if isinstance(value, Path):
            value = str(value)
        print(f"  {f.name} = {value!r}")


def _force_utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def main(argv: list[str] | None = None) -> int:
    _force_utf8_output()
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    cfg = load_config()
    background = args.command in ("hook", "replay")
    try:
        if args.command == "hook":
            _hook(args.event, cfg)
        elif args.command == "replay":
            replay(cfg)
        elif args.command == "preview":
            preview(cfg, args.kind, args.text)
        elif args.command == "download-models":
            download_models(cfg, force=args.force)
        elif args.command == "config":
            _print_config(cfg)
    except Exception as e:
        message = f"{type(e).__name__}: {e}"
        if background:
            # hooks and hotkeys must never break Claude Code: log and exit 0
            log(cfg, message)
            return 0
        print(f"error: {message}", file=sys.stderr)
        return 1
    return 0
