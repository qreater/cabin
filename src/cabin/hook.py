"""Claude Code hook payloads -> the line to speak and the chime kind."""

from __future__ import annotations

import json
from typing import IO, Any

from cabin.config import Config
from cabin.text import speakable


def read_payload(stream: IO[str]) -> dict[str, Any]:
    """Read the JSON hook payload from stdin. A leading BOM is stripped; empty gives {}."""
    text = stream.read().lstrip("﻿")
    if not text.strip():
        return {}
    return json.loads(text)


def last_reply(transcript_path: str) -> str:
    """Text of the last assistant entry in a Claude Code JSONL transcript ('' if none)."""
    text = ""
    with open(transcript_path, encoding="utf-8-sig") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not isinstance(e, dict) or e.get("type") != "assistant":
                continue
            parts = [c.get("text", "") for c in e.get("message", {}).get("content", [])
                     if isinstance(c, dict) and c.get("type") == "text"]
            if any(p.strip() for p in parts):
                text = "\n".join(parts)
    return text


def classify_notification(payload: dict[str, Any]) -> str:
    """'permission' when Claude needs approval, otherwise 'idle' (waiting on you)."""
    message = payload.get("message") or ""
    if payload.get("notification_type") == "permission_prompt" or "permission" in message.lower():
        return "permission"
    return "idle"


def line_for(event: str, payload: dict[str, Any], cfg: Config) -> tuple[str, str] | None:
    """(line, kind) to announce for a hook event, or None if nothing should be said."""
    if event == "notify":
        line = payload.get("message") or ""
        kind = classify_notification(payload)
    elif event == "stop":
        if payload.get("stop_hook_active"):
            return None
        reply = payload.get("last_assistant_message")
        if not reply:
            transcript = payload.get("transcript_path")
            reply = last_reply(transcript) if transcript else ""
        line = speakable(reply, cfg.max_chars)
        kind = "done"
    else:
        return None
    if not line:
        return None
    return line, kind
