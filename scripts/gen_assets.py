#!/usr/bin/env python3
"""Generate the profile's SVG assets (terminal hero + project cards, dark/light)."""
from __future__ import annotations

import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
FONT = MONO

THEMES = {
    "dark": {
        "bg": "#0B0B0C", "bg2": "#0B0B0C", "text": "#E8E1CE", "muted": "#8A8578",
        "border": "#2E2C28", "surface": "#101012", "chip": "#17171A",
        "chip_text": "#C9C2AF", "chip_hover": "#221F1B",
        "grid": "#E8E1CE", "grid_op": ".05",
        "red": "#D9482F", "red_dim": "#7A2418",
        "name_stops": ("#E8E1CE", "#D9482F", "#E8E1CE"),
    },
    "light": {
        "bg": "#F2EDE1", "bg2": "#F2EDE1", "text": "#1A1613", "muted": "#6B6154",
        "border": "#C9BFA9", "surface": "#FBF7EC", "chip": "#EDE4D0",
        "chip_text": "#3A3227", "chip_hover": "#E2D5B8",
        "grid": "#1A1613", "grid_op": ".07",
        "red": "#B5341F", "red_dim": "#7A2418",
        "name_stops": ("#1A1613", "#B5341F", "#1A1613"),
    },
}

PROJECTS = [
    {
        "slug": "enterprisepilot", "repo": "enterprisepilot",
        "desc": "Multi-branch retail ops workbench: inventory ledger, POS, transfers, "
                "and four-eyes AI proposal execution.",
        "chips": ["Next.js 16", "TypeScript", "Supabase", "AI Agents"],
    },
    {
        "slug": "deal-memory-agent", "repo": "deal-memory-agent",
        "desc": "A sales agent with a memory bank per deal: recalls calls, objections, "
                "and context to write briefs and follow-ups.",
        "chips": ["Python", "FastAPI", "Hindsight", "Groq"],
    },
    {
        "slug": "neurosense", "repo": "Neurosense",
        "desc": "Accessibility-first Flutter app with on-device gesture, object, and "
                "sound recognition for blind and low-vision users.",
        "chips": ["Flutter", "Dart", "On-device ML"],
    },
    {
        "slug": "ocean-cleaner", "repo": "ocean-cleaner",
        "desc": "A thorough Linux application uninstaller and system cleaner: find "
                "leftovers, reclaim space, stay safe.",
        "chips": ["Rust", "CLI", "Linux"],
    },
]

# GitHub's profile README column is 846px wide; cards sit two-up at 390px each.
# Author the SVGs at their real display size and map the design space 1:1.
HERO_W, HERO_H = 846, 340
CARD_W, CARD_H = 390, 190 * 390 / 560

FREEZE_CSS = "@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}"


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


# --- hero scene ------------------------------------------------------------

STARS = [
    (60, 40, 3), (120, 70, 2), (170, 30, 4), (230, 58, 2), (300, 24, 3),
    (360, 66, 2), (420, 38, 4), (500, 20, 2), (560, 52, 3), (640, 26, 2),
    (760, 40, 3), (800, 90, 2), (90, 120, 2), (330, 96, 2), (610, 84, 2),
]
RED_SPARKS = [(190, 96, 5), (450, 72, 7), (720, 120, 4), (540, 116, 6)]
BLOSSOMS = [(18, 34), (36, 28), (52, 40), (70, 30), (86, 44), (102, 36), (118, 48), (134, 40), (150, 52)]
BRANCH = "M0 40 C 30 30 46 46 72 36 C 96 28 112 44 138 38 C 152 35 158 44 166 48"


def flower(x: float, y: float, color: str) -> str:
    pts = [(0, -2.6), (2.5, -0.8), (1.6, 2.2), (-1.6, 2.2), (-2.5, -0.8)]
    petals = "".join(f'<circle cx="{x + dx:.1f}" cy="{y + dy:.1f}" r="1.9" fill="{color}" opacity=".8"/>' for dx, dy in pts)
    return petals + f'<circle cx="{x:.1f}" cy="{y:.1f}" r=".9" fill="none" stroke="{color}" stroke-width=".8"/>'


def cross_star(x: int, y: int, size: int, color: str, opacity: str = ".7") -> str:
    return (f'<path d="M{x - size} {y}H{x + size}M{x} {y - size}V{y + size}" '
            f'stroke="{color}" stroke-width="1.1" opacity="{opacity}" stroke-linecap="round"/>')


def spark(x: int, y: int, size: int, color: str) -> str:
    s, k = size, round(size * 0.28, 1)
    return (f'<path d="M{x} {y - s}L{x + k} {y - k}L{x + s} {y}L{x + k} {y + k}'
            f'L{x} {y + s}L{x - k} {y + k}L{x - s} {y}L{x - k} {y - k}Z" fill="{color}"/>')


def hero(theme: str, animated: bool) -> str:
    t = THEMES[theme]
    twinkle = (
        lambda begin: f'<animate attributeName="opacity" values=".7;.15;.7" dur="4.2s" begin="{begin}s" repeatCount="indefinite"/>'
        if animated else ""
    )
    stars = "".join(
        cross_star(x, y, size, t["text"]) for x, y, size in STARS
    )
    twinkles = "".join(
        f'<circle cx="{x}" cy="{y}" r="{size - 1}" fill="{t["text"]}" opacity="0">{twinkle(i * 0.7)}</circle>'
        for i, (x, y, size) in enumerate(STARS[:6])
    )
    sparks = "".join(spark(x, y, size, t["red"]) for x, y, size in RED_SPARKS)
    blossoms = "".join(flower(x, y, t["red"]) for x, y in BLOSSOMS)
    scan = f'<rect width="{HERO_W}" height="{HERO_H}" fill="url(#scan)"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{HERO_W}" height="{HERO_H}" viewBox="0 0 {HERO_W} {HERO_H}" role="img" aria-label="Rehaan Ahmed — AI, ML, Linux, automation">
  <style>{FREEZE_CSS}</style>
  <defs>
    <pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M24 0H0V24" fill="none" stroke="{t['grid']}" stroke-opacity="{t['grid_op']}" stroke-width="1"/>
    </pattern>
    <pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse">
      <rect width="4" height="1" fill="{t['text']}" opacity=".035"/>
    </pattern>
    <clipPath id="scene"><rect width="{HERO_W}" height="262"/></clipPath>
  </defs>

  <rect width="{HERO_W}" height="{HERO_H}" fill="{t['bg']}"/>
  <g clip-path="url(#scene)">
    <rect width="{HERO_W}" height="262" fill="url(#grid)"/>

    {stars}
    {twinkles}
    {sparks}

    <!-- moon -->
    <circle cx="690" cy="64" r="40" fill="{t['text']}"/>
    <circle cx="676" cy="50" r="6" fill="{t['bg']}" opacity=".3"/>
    <circle cx="702" cy="78" r="4" fill="{t['bg']}" opacity=".3"/>
    <circle cx="706" cy="50" r="3" fill="{t['bg']}" opacity=".3"/>
    <circle cx="686" cy="74" r="3" fill="{t['bg']}" opacity=".3"/>

    <!-- far ridge -->
    <path d="M0 238V192l70 14 60-22 80 30 60-18 60 24 70-14 70 26 80-18 70 22 80-12 76 16v0z"
          fill="{t['surface']}" stroke="{t['muted']}" stroke-width="1.1" opacity=".9"/>

    <!-- fuji -->
    <path d="M30 238L150 160L215 118L250 92L285 118L350 160L470 238Z" fill="{t['text']}"/>
    <path d="M250 92L285 118L350 160L470 238H360L300 170L270 120Z" fill="{t['bg']}" opacity=".18"/>
    <path d="M196 130L206 122L214 134L222 120L232 136L240 122L248 138L258 124L266 136L274 122L282 134L290 120L304 130"
          fill="none" stroke="{t['bg']}" stroke-width="2" opacity=".55"/>
    <path d="M250 92L196 130M250 92L304 130" stroke="{t['bg']}" stroke-width="1" opacity=".25"/>
    <path d="M232 148l-4 12 8-8m28 10l6 14 4-12m-62 26l-6 16 10-10" stroke="{t['bg']}" stroke-width="1.2" opacity=".3" fill="none"/>

    <!-- foreground ground -->
    <rect y="238" width="{HERO_W}" height="3" fill="{t['text']}" opacity=".8"/>
    <path d="M0 241h{HERO_W}v21H0z" fill="{t['bg']}"/>

    <!-- torii -->
    <g fill="{t['red']}">
      <rect x="742" y="176" width="7" height="65"/>
      <rect x="786" y="176" width="7" height="65"/>
      <rect x="732" y="170" width="71" height="7"/>
      <rect x="736" y="158" width="63" height="6"/>
      <rect x="740" y="186" width="55" height="4"/>
      <rect x="762" y="186" width="11" height="20" fill="{t['bg']}"/>
    </g>

    <!-- blossoms -->
    <path d="{BRANCH}" fill="none" stroke="{t['muted']}" stroke-width="1.2"/>
    {blossoms}

    {scan}
  </g>

  <!-- title row -->
  <line x1="0" y1="262" x2="{HERO_W}" y2="262" stroke="{t['border']}" stroke-width="1"/>
  <text x="28" y="300" font-family="{FONT}" font-size="38" font-weight="700" fill="{t['red']}">&gt;_</text>
  <text x="98" y="300" font-family="{FONT}" font-size="38" font-weight="700" letter-spacing="-1" fill="{t['text']}">Rehaan Ahmed</text>
  <text x="818" y="292" text-anchor="end" font-family="{FONT}" font-size="12" fill="{t['red']}">[ Ocean OS ] [ EnterprisePilot ] [ NeuroSense-X ]</text>
  <text x="100" y="324" font-family="{FONT}" font-size="14" fill="{t['muted']}">AI / ML · Linux · Automation</text>
  <text x="818" y="324" text-anchor="end" font-family="{FONT}" font-size="10.5" fill="{t['muted']}" opacity=".8">rehaanahmed742-crypto · REV 01</text>

  <rect x=".75" y=".75" width="{HERO_W - 1.5}" height="{HERO_H - 1.5}" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
</svg>
'''


def card(project: dict, theme: str, animated: bool) -> str:
    t = THEMES[theme]
    red = t["red"]
    desc = wrap(project["desc"], 54)[:2]
    if len(wrap(project["desc"], 54)) > 2:
        desc[-1] = desc[-1][:51].rstrip() + "…"
    lines = "".join(
        f'<text x="16" y="{76 + i * 17}" font-family="{MONO}" font-size="15" fill="{t["muted"]}">{esc(line)}</text>'
        for i, line in enumerate(desc)
    )
    tags, x = [], 16
    for label in project["chips"]:
        chunk = f"[{label}]"
        tags.append(f'<text class="tag" x="{x}" y="130" font-family="{MONO}" font-size="13" fill="{red}">{esc(chunk)}</text>')
        x += round(len(chunk) * 7.8) + 10

    cmd = f"git clone github.com/{project['slug']}"
    cursor_x = 34 + round(len(cmd) * 7.8) + 2

    if animated:
        css = (
            ".cursor{animation:blink 1.05s steps(1,end) infinite}"
            "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
            ".frame{transition:stroke .2s ease}"
            f".card:hover .frame{{stroke:{red}}}"
            f".card:hover .cursor{{fill:{red}}}"
        )
        cursor = f'<rect class="cursor" x="{cursor_x}" y="161" width="8" height="13" fill="{t["text"]}"/>'
        style = f"<style>{css}{FREEZE_CSS}</style>"
    else:
        cursor = f'<rect x="{cursor_x}" y="161" width="8" height="13" fill="{t["text"]}"/>'
        style = f"<style>{FREEZE_CSS}</style>"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" class="card" width="{CARD_W}" height="{CARD_H:.2f}" viewBox="0 0 {CARD_W} {CARD_H:.2f}" role="img" aria-label="{esc(project["repo"])} — {esc(project["desc"])}">
  {style}
  <g transform="scale({CARD_W / 560:.6f})">
    <rect width="560" height="190" fill="{t['surface']}"/>
    <circle cx="18" cy="15" r="3.4" fill="{red}"/>
    <circle cx="30" cy="15" r="3.4" fill="{t['muted']}" opacity=".6"/>
    <circle cx="42" cy="15" r="3.4" fill="{t['muted']}" opacity=".3"/>
    <text x="56" y="19" font-family="{MONO}" font-size="12" fill="{t['muted']}">~/projects/{esc(project['slug'])}</text>
    <text x="544" y="19" text-anchor="end" font-family="{MONO}" font-size="12" fill="{red}">[ open ]</text>
    <line x1="0" y1="28" x2="560" y2="28" stroke="{t['border']}" stroke-width="1"/>

    <text x="16" y="56" font-family="{MONO}" font-size="22" font-weight="700"><tspan fill="{red}">&gt;&#160;</tspan><tspan fill="{t['text']}">{esc(project['repo'])}</tspan></text>
    {lines}
    {''.join(tags)}

    <line x1="0" y1="150" x2="560" y2="150" stroke="{t['border']}" stroke-width="1"/>
    <text x="16" y="172" font-family="{MONO}" font-size="13" fill="{red}">$</text>
    <text x="34" y="172" font-family="{MONO}" font-size="13" fill="{t['muted']}">{esc(cmd)}</text>
    {cursor}
    <rect class="frame" x=".75" y=".75" width="558.5" height="188.5" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
  </g>
</svg>
'''


def main() -> None:
    for theme in THEMES:
        (OUT / f"hero-{theme}.svg").write_text(hero(theme, True), encoding="utf-8")
        (OUT / f"hero-{theme}-static.svg").write_text(hero(theme, False), encoding="utf-8")
        for p in PROJECTS:
            (OUT / f"card-{p['slug']}-{theme}.svg").write_text(card(p, theme, True), encoding="utf-8")
            (OUT / f"card-{p['slug']}-{theme}-static.svg").write_text(card(p, theme, False), encoding="utf-8")
    total = 4 + 4 * len(PROJECTS)
    print(f"wrote {total} SVGs to {OUT}")


if __name__ == "__main__":
    main()
