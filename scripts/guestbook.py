#!/usr/bin/env python3
"""Append a guestbook issue to README.md between the GUESTBOOK markers.

Reads AUTHOR, BODY, NUMBER from the environment (set by the workflow).
Keeps the 8 newest entries, strips all markup, and never trusts the input.
"""
from __future__ import annotations

import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
START = "<!-- GUESTBOOK:START -->"
END = "<!-- GUESTBOOK:END -->"
MAX_ENTRIES = 8
ENTRY_RE = re.compile(r"^- \*\*@([A-Za-z0-9-]+)\*\*")


def clean(text: str) -> str:
    text = re.sub(r"<[^>]*>", " ", text or "")
    text = re.sub(r"[*_`~\[\]()#>|!\\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 180:
        text = text[:177].rstrip() + "…"
    return text


def avatar(author: str) -> str:
    return (
        f'<img src="https://github.com/{author}.png?size=32" '
        'width="20" height="20" alt="">'
    )


def normalize(entry: str) -> str:
    """Add an avatar to older entries written before avatars existed."""
    if "<img" in entry:
        return entry
    match = ENTRY_RE.match(entry)
    if not match:
        return entry
    return f"- {avatar(match.group(1))} " + entry[2:]


def main() -> int:
    author = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("AUTHOR", ""))
    body = clean(os.environ.get("BODY", ""))
    if not body:
        print("empty guestbook message; skipping", file=sys.stderr)
        return 1

    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print("guestbook markers missing from README", file=sys.stderr)
        return 1

    head, rest = text.split(START, 1)
    section, tail = rest.split(END, 1)
    entries = [normalize(ln.strip()) for ln in section.splitlines() if ln.strip().startswith("- ")]

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    prefix = f"{avatar(author)} " if author else ""
    entries.insert(0, f"- {prefix}**@{author or 'someone'}** · {today} — {body}")
    entries = entries[:MAX_ENTRIES]

    new_section = "\n" + "\n".join(entries) + "\n"
    README.write_text(f"{head}{START}{new_section}{END}{tail}", encoding="utf-8")
    print(f"guestbook: added @{author or 'someone'} ({len(entries)} entries kept)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
