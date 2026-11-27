"""Pure text helpers: turn a reply into a short speakable line, and fix pronunciations."""

import re


def speakable(text: str, max_chars: int = 240) -> str:
    """First paragraph of a reply, with markdown stripped, cut at sentence boundaries."""
    paras = [p for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if not paras:
        return ""
    t = paras[0]
    t = re.sub(r"```.*?```", " ", t, flags=re.DOTALL)
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)          # links -> label
    t = re.sub(r"^\s*(#+|[-*]|\d+\.)\s+", "", t, flags=re.MULTILINE)  # headers, bullets
    t = re.sub(r"[*_`>|]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    out = ""
    for s in re.split(r"(?<=[.!?])\s+", t):
        if out and len(out) + len(s) > max_chars:
            break
        out = (out + " " + s).strip()
    return out[:max_chars + 60]


def split_name(line: str, name: str) -> tuple[str, str] | None:
    """If the line opens with `name` followed by punctuation, return (name, rest) else None."""
    if not name:
        return None
    m = re.match(rf"^\s*{re.escape(name)}\s*[,.!:;-]+\s*(.*)", line, re.DOTALL | re.IGNORECASE)
    if not m:
        return None
    return name, m.group(1)


def apply_pronunciations(phonemes: str, table: dict[str, str]) -> str:
    """Replace known bad phoneme strings with corrected ones, in table order."""
    for wrong, right in table.items():
        phonemes = phonemes.replace(wrong, right)
    return phonemes
