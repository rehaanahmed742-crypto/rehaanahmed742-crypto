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


def clean(text: str) -> str:
    text = re.sub(r"<[^>]*>", " ", text or "")
    text = re.sub(r"[*_`~\[\]()#>|!\\]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 180:
        text = text[:177].rstrip() + "…"
    return text


def main() -> int:
    author = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("AUTHOR", "")) or "someone"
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
    entries = [ln.strip() for ln in section.splitlines() if ln.strip().startswith("- ")]

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entries.insert(0, f"- **@{author}** · {today} — {body}")
    entries = entries[:MAX_ENTRIES]

    new_section = "\n" + "\n".join(entries) + "\n"
    README.write_text(f"{head}{START}{new_section}{END}{tail}", encoding="utf-8")
    print(f"guestbook: added @{author} ({len(entries)} entries kept)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
