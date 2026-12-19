#!/usr/bin/env python3
"""Generate the profile's SVG assets (animated hero + project cards, dark/light)."""
from __future__ import annotations

import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": {
        "bg": "#0A0F1E", "bg2": "#0E1730", "text": "#F2F6FF", "muted": "#8FA0BF",
        "border": "#1B2742", "surface": "#0F1729", "chip": "#16233D",
        "chip_text": "#BFD0EA", "grid": "#7C9CFF", "glow1": "#5B8CFF",
        "glow2": "#22D3EE", "glow3": "#A855F7", "glow_op": ".30", "grid_op": ".06",
        "name_stops": ("#7C9CFF", "#5EEAD4", "#A78BFA"),
    },
    "light": {
        "bg": "#F7F9FD", "bg2": "#EEF3FC", "text": "#0B1220", "muted": "#55657E",
        "border": "#DCE4F2", "surface": "#FFFFFF", "chip": "#EEF3FB",
        "chip_text": "#33445F", "grid": "#5B8CFF", "glow1": "#7C9CFF",
        "glow2": "#22D3EE", "glow3": "#C084FC", "glow_op": ".20", "grid_op": ".07",
        "name_stops": ("#3B6FF5", "#0EA5A5", "#7C3AED"),
    },
}

PROJECTS = [
    {
        "slug": "enterprisepilot", "repo": "enterprisepilot", "accent": "#7C9CFF",
        "desc": "Multi-branch retail ops workbench — inventory ledger, POS, transfers, "
                "and four-eyes AI proposal execution.",
        "chips": ["Next.js 16", "TypeScript", "Supabase", "AI Agents"],
    },
    {
        "slug": "deal-memory-agent", "repo": "deal-memory-agent", "accent": "#5EEAD4",
        "desc": "A sales agent with a memory bank per deal — recalls calls, objections, "
                "and context to write briefs and follow-ups.",
        "chips": ["Python", "FastAPI", "Hindsight", "Groq"],
    },
    {
        "slug": "neurosense", "repo": "Neurosense", "accent": "#F472B6",
        "desc": "Accessibility-first Flutter app with on-device gesture, object, and "
                "sound recognition for blind and low-vision users.",
        "chips": ["Flutter", "Dart", "On-device ML"],
    },
    {
        "slug": "ocean-cleaner", "repo": "ocean-cleaner", "accent": "#FBBF24",
        "desc": "A thorough Linux application uninstaller and system cleaner — find "
                "leftovers, reclaim space, stay safe.",
        "chips": ["Rust", "CLI", "Linux"],
    },
]


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def wrap(text: str, max_chars: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        cand = f"{cur} {word}".strip()
        if len(cand) <= max_chars:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def hero(theme: str) -> str:
    t = THEMES[theme]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="320" viewBox="0 0 1200 320" role="img" aria-label="Rehaan Ahmed — AI engineer building agentic systems">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg']}"/>
      <stop offset="100%" stop-color="{t['bg2']}"/>
    </linearGradient>
    <pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M40 0H0V40" fill="none" stroke="{t['grid']}" stroke-opacity="{t['grid_op']}" stroke-width="1"/>
    </pattern>
    <linearGradient id="name" x1="-60%" y1="0" x2="160%" y2="0" spreadMethod="reflect">
      <stop offset="0%" stop-color="{t['name_stops'][0]}"/>
      <stop offset="50%" stop-color="{t['name_stops'][1]}"/>
      <stop offset="100%" stop-color="{t['name_stops'][2]}"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="-0.35 0;0.35 0;-0.35 0" dur="16s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="rule" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['glow1']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['glow2']}"/>
      <stop offset="100%" stop-color="{t['glow3']}" stop-opacity="0"/>
    </linearGradient>
    <filter id="blur" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="55"/>
    </filter>
    <clipPath id="frame">
      <rect x="0" y="0" width="1200" height="320" rx="20"/>
    </clipPath>
  </defs>

  <g clip-path="url(#frame)">
    <rect width="1200" height="320" fill="url(#bg)"/>
    <rect width="1200" height="320" fill="url(#grid)"/>

    <circle cx="180" cy="60" r="150" fill="{t['glow1']}" opacity="{t['glow_op']}" filter="url(#blur)">
      <animate attributeName="cx" values="180;300;180" dur="18s" repeatCount="indefinite"/>
    </circle>
    <circle cx="1020" cy="270" r="160" fill="{t['glow2']}" opacity="{t['glow_op']}" filter="url(#blur)">
      <animate attributeName="cx" values="1020;900;1020" dur="22s" repeatCount="indefinite"/>
    </circle>
    <circle cx="760" cy="40" r="120" fill="{t['glow3']}" opacity="{t['glow_op']}" filter="url(#blur)">
      <animate attributeName="cy" values="40;90;40" dur="20s" repeatCount="indefinite"/>
    </circle>

    <!-- floating particles -->
    <g fill="{t['glow2']}">
      <circle cx="140" cy="230" r="2.5" opacity=".55">
        <animate attributeName="cy" values="230;214;230" dur="7s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values=".55;.15;.55" dur="7s" repeatCount="indefinite"/>
      </circle>
      <circle cx="1060" cy="100" r="2" opacity=".5">
        <animate attributeName="cy" values="100;116;100" dur="9s" repeatCount="indefinite"/>
        <animate attributeName="opacity" values=".5;.15;.5" dur="9s" repeatCount="indefinite"/>
      </circle>
      <circle cx="940" cy="220" r="1.8" opacity=".45">
        <animate attributeName="cy" values="220;206;220" dur="8s" repeatCount="indefinite"/>
      </circle>
      <circle cx="260" cy="90" r="1.8" opacity=".4">
        <animate attributeName="cy" values="90;102;90" dur="6.5s" repeatCount="indefinite"/>
      </circle>
    </g>

    <!-- frame corner ticks -->
    <g stroke="{t['border']}" stroke-width="1.5" fill="none">
      <path d="M24 44V24h20"/><path d="M1176 44V24h-20"/>
      <path d="M24 276v20h20"/><path d="M1176 276v20h-20"/>
    </g>

    <text x="600" y="132" text-anchor="middle" font-family="{FONT}" font-size="62" font-weight="700" letter-spacing="-1.5" fill="url(#name)">Rehaan Ahmed</text>

    <text x="600" y="178" text-anchor="middle" font-family="{FONT}" font-size="19" fill="{t['muted']}">AI engineer — agentic systems, RAG pipelines, and products that ship</text>

    <g>
      <rect x="414" y="212" width="372" height="36" rx="18" fill="{t['surface']}" stroke="{t['border']}"/>
      <circle cx="438" cy="230" r="4.5" fill="#34D399">
        <animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/>
      </circle>
      <text x="454" y="235" font-family="{MONO}" font-size="13" fill="{t['chip_text']}">now building · agent memory &amp; retail ops AI</text>
    </g>

    <rect x="0" y="318" width="1200" height="2" fill="url(#rule)"/>
  </g>
  <rect x=".75" y=".75" width="1198.5" height="318.5" rx="19.25" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
</svg>
'''


def card(project: dict, theme: str) -> str:
    t = THEMES[theme]
    accent = project["accent"]
    desc = wrap(project["desc"], 66)
    if len(desc) > 2:
        desc = desc[:2]
        desc[-1] = desc[-1][:63].rstrip() + "…"
    lines = "".join(
        f'<text x="30" y="{90 + i * 21}" font-family="{FONT}" font-size="13.5" fill="{t["muted"]}">{esc(line)}</text>'
        for i, line in enumerate(desc)
    )
    chips, x = [], 30
    for label in project["chips"]:
        w = round(len(label) * 6.9 + 22)
        chips.append(
            f'<rect x="{x}" y="141" width="{w}" height="26" rx="7" fill="{t["chip"]}"/>'
            f'<text x="{x + w / 2:.1f}" y="158" text-anchor="middle" font-family="{MONO}" '
            f'font-size="11" fill="{t["chip_text"]}">{esc(label)}</text>'
        )
        x += w + 8

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="560" height="190" viewBox="0 0 560 190" role="img" aria-label="{esc(project["repo"])} — {esc(project["desc"])}">
  <defs>
    <clipPath id="card-clip"><rect width="560" height="190" rx="16"/></clipPath>
    <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{accent}" stop-opacity=".10"/>
      <stop offset="45%" stop-color="{accent}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#card-clip)">
    <rect width="560" height="190" fill="{t['surface']}"/>
    <rect width="560" height="190" fill="url(#sheen)"/>
    <rect x="0" y="0" width="4" height="190" fill="{accent}"/>
  </g>
  <rect x=".75" y=".75" width="558.5" height="188.5" rx="15.25" fill="none" stroke="{t['border']}" stroke-width="1.5"/>

  <text x="30" y="33" font-family="{MONO}" font-size="10.5" letter-spacing="2.5" fill="{accent}">FEATURED</text>
  <text x="30" y="62" font-family="{FONT}" font-size="19" font-weight="650" fill="{t['text']}">{esc(project['repo'])}</text>
  {lines}
  {''.join(chips)}
  <text x="530" y="33" text-anchor="end" font-family="{FONT}" font-size="16" fill="{accent}">↗</text>
</svg>
'''


def main() -> None:
    for theme in THEMES:
        (OUT / f"hero-{theme}.svg").write_text(hero(theme), encoding="utf-8")
        for p in PROJECTS:
            (OUT / f"card-{p['slug']}-{theme}.svg").write_text(card(p, theme), encoding="utf-8")
    print(f"wrote {2 + 2 * len(PROJECTS)} SVGs to {OUT}")


if __name__ == "__main__":
    main()
