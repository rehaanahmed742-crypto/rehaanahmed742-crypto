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
        "chip_text": "#BFD0EA", "chip_hover": "#1E3057", "grid": "#7C9CFF", "glow1": "#5B8CFF",
        "glow2": "#22D3EE", "glow3": "#A855F7", "glow_op": ".30", "grid_op": ".06",
        "name_stops": ("#7C9CFF", "#5EEAD4", "#A78BFA"),
    },
    "light": {
        "bg": "#F7F9FD", "bg2": "#EEF3FC", "text": "#0B1220", "muted": "#55657E",
        "border": "#DCE4F2", "surface": "#FFFFFF", "chip": "#EEF3FB",
        "chip_text": "#33445F", "chip_hover": "#E3ECFF", "grid": "#5B8CFF", "glow1": "#7C9CFF",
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


FREEZE_CSS = "@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}"

# GitHub's profile README column is 846px wide; cards sit two-up at 390px each.
# Author the SVGs at their real display size and map the design space 1:1.
HERO_W, HERO_H = 846, 320 * 846 / 1200
CARD_W, CARD_H = 390, 190 * 390 / 560

SNAKE_PATH = [(0, 2), (1, 2), (2, 2), (2, 1), (2, 0), (3, 0), (4, 0), (4, 1), (4, 2), (5, 2), (6, 2)]


def hex_mix(a: str, b: str, t: float) -> str:
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ca, cb))


def snake_cameo(t: dict, animated: bool) -> str:
    stops = t["name_stops"]
    head_color = stops[1]
    cell, step = 13, 16
    cells = []
    for i, (gx, gy) in enumerate(SNAKE_PATH):
        frac = i / (len(SNAKE_PATH) - 1)
        color = (
            hex_mix(stops[2], stops[0], frac / 0.5)
            if frac < 0.5
            else hex_mix(stops[0], stops[1], (frac - 0.5) / 0.5)
        )
        px, py = gx * step, gy * step
        shimmer = (
            f'<animate attributeName="opacity" values="1;.68;1" dur="2.6s" '
            f'begin="{i * 0.11:.2f}s" repeatCount="indefinite"/>'
            if animated else ""
        )
        cells.append(
            f'<rect x="{px}" y="{py}" width="{cell}" height="{cell}" rx="2.6" '
            f'fill="{color}">{shimmer}</rect>'
        )
    hx, hy = SNAKE_PATH[-1][0] * step, SNAKE_PATH[-1][1] * step
    bob = (
        '<animateTransform attributeName="transform" type="translate" '
        'values="0 0; 2.6 -3.6; 0 0; -2.2 1.4; 0 0" dur="5.6s" repeatCount="indefinite"/>'
        if animated else ""
    )
    tongue_path = (
        f'M{hx + 13} {hy + 6.5}h5l3 -2.6m-3 2.6l3 2.6'
    )
    tongue = (
        f'<path d="{tongue_path}" fill="none" stroke="{head_color}" stroke-width="1.5" stroke-linecap="round">'
        '<animate attributeName="opacity" values="0;0;1;1;0;0" dur="2.8s" '
        'begin=".6s" repeatCount="indefinite"/></path>'
        if animated else
        f'<path d="{tongue_path}" fill="none" stroke="{head_color}" stroke-width="1.5" '
        f'stroke-linecap="round" opacity=".8"/>'
    )

    def spark(begin: str) -> str:
        if not animated:
            return ""
        return f'<animate attributeName="opacity" values="0;.75;0" dur="3s" begin="{begin}s" repeatCount="indefinite"/>'

    return f'''<g transform="translate(1018 112)" aria-hidden="true">
    <g>
      {bob}
      {''.join(cells)}
      <rect x="{hx + 8}" y="{hy + 3.2}" width="2.6" height="2.6" rx=".8" fill="#081120"/>
      {tongue}
    </g>
    <rect x="-16" y="50" width="4" height="4" rx="1" fill="{stops[0]}" opacity=".55">{spark("0.4")}</rect>
    <rect x="124" y="4" width="3.5" height="3.5" rx="1" fill="{stops[1]}" opacity=".55">{spark("1.6")}</rect>
    <rect x="118" y="58" width="3" height="3" rx="1" fill="{stops[2]}" opacity=".5">{spark("2.3")}</rect>
  </g>'''


def hero(theme: str, animated: bool) -> str:
    t = THEMES[theme]

    def anim(attr: str, values: str, dur: str) -> str:
        return (
            f'<animate attributeName="{attr}" values="{values}" dur="{dur}" repeatCount="indefinite"/>'
            if animated else ""
        )

    grad_anim = (
        '<animateTransform attributeName="gradientTransform" type="translate" '
        'values="-0.35 0;0.35 0;-0.35 0" dur="16s" repeatCount="indefinite"/>'
        if animated else ""
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{HERO_W}" height="{HERO_H:.1f}" viewBox="0 0 {HERO_W} {HERO_H:.1f}" role="img" aria-label="Rehaan Ahmed — AI engineer building agentic systems">
  <style>{FREEZE_CSS}</style>
  <g transform="scale({HERO_W / 1200:.6f})">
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
      {grad_anim}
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
      {anim("cx", "180;300;180", "18s")}
    </circle>
    <circle cx="1020" cy="270" r="160" fill="{t['glow2']}" opacity="{t['glow_op']}" filter="url(#blur)">
      {anim("cx", "1020;900;1020", "22s")}
    </circle>
    <circle cx="760" cy="40" r="120" fill="{t['glow3']}" opacity="{t['glow_op']}" filter="url(#blur)">
      {anim("cy", "40;90;40", "20s")}
    </circle>

    <!-- floating particles -->
    <g fill="{t['glow2']}">
      <circle cx="140" cy="230" r="2.5" opacity=".55">
        {anim("cy", "230;214;230", "7s")}
        {anim("opacity", ".55;.15;.55", "7s")}
      </circle>
      <circle cx="1060" cy="100" r="2" opacity=".5">
        {anim("cy", "100;116;100", "9s")}
        {anim("opacity", ".5;.15;.5", "9s")}
      </circle>
      <circle cx="940" cy="220" r="1.8" opacity=".45">
        {anim("cy", "220;206;220", "8s")}
      </circle>
      <circle cx="260" cy="90" r="1.8" opacity=".4">
        {anim("cy", "90;102;90", "6.5s")}
      </circle>
    </g>

    <!-- frame corner ticks -->
    <g stroke="{t['border']}" stroke-width="1.5" fill="none">
      <path d="M24 44V24h20"/><path d="M1176 44V24h-20"/>
      <path d="M24 276v20h20"/><path d="M1176 276v20h-20"/>
    </g>

    <!-- pixel snake cameo -->
    {snake_cameo(t, animated)}

    <text x="600" y="132" text-anchor="middle" font-family="{FONT}" font-size="62" font-weight="700" letter-spacing="-1.5" fill="url(#name)">Rehaan Ahmed</text>

    <text x="600" y="178" text-anchor="middle" font-family="{FONT}" font-size="19" fill="{t['muted']}">AI engineer — agentic systems, RAG pipelines, and products that ship</text>

    <g>
      <rect x="414" y="212" width="372" height="36" rx="18" fill="{t['surface']}" stroke="{t['border']}"/>
      <circle cx="438" cy="230" r="4.5" fill="#34D399">
        {anim("opacity", "1;.35;1", "2.4s")}
      </circle>
      <text x="454" y="235" font-family="{MONO}" font-size="13" fill="{t['chip_text']}">now building · agent memory &amp; retail ops AI</text>
    </g>

    <rect x="0" y="318" width="1200" height="2" fill="url(#rule)"/>
  </g>
  <rect x=".75" y=".75" width="1198.5" height="318.5" rx="19.25" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
  </g>
</svg>
'''


def card(project: dict, theme: str, animated: bool) -> str:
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
            f'<g class="chip"><rect x="{x}" y="141" width="{w}" height="26" rx="7" fill="{t["chip"]}"/>'
            f'<text x="{x + w / 2:.1f}" y="158" text-anchor="middle" font-family="{MONO}" '
            f'font-size="11" fill="{t["chip_text"]}">{esc(label)}</text></g>'
        )
        x += w + 8

    if animated:
        hover_css = (
            ".sweep{animation:sweep 7.2s cubic-bezier(.4,0,.2,1) infinite}"
            "@keyframes sweep{0%,58%{transform:translateX(-190px)}100%{transform:translateX(760px)}}"
            ".frame,.bar,.arrow,.chip,.glow{transition:transform .28s cubic-bezier(.22,1,.36,1),stroke .28s ease,opacity .28s ease,fill .28s ease}"
            ".bar{transform-box:fill-box;transform-origin:0 50%}"
            ".card:hover .frame{stroke:" + accent + "}"
            ".card:hover .glow{opacity:.65}"
            ".card:hover .bar{transform:scaleX(1.85)}"
            ".card:hover .arrow{transform:translate(4px,-4px)}"
            ".card:hover .chip{transform:translateY(-2px)}"
            ".card:hover .chip rect{fill:" + t["chip_hover"] + "}"
        )
        sweep_group = (
            '<g transform="skewX(-18)"><rect class="sweep" x="0" y="-40" width="46" height="280" fill="url(#sweep)"/></g>'
        )
        glow_rect = f'<rect class="glow" x=".75" y=".75" width="558.5" height="188.5" rx="15.25" fill="none" stroke="{accent}" stroke-width="1.8" opacity="0"/>'
        style = f'<style>{hover_css}{FREEZE_CSS}</style>'
    else:
        sweep_group = ""
        glow_rect = ""
        style = f'<style>{FREEZE_CSS}</style>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" class="card" width="{CARD_W}" height="{CARD_H:.2f}" viewBox="0 0 {CARD_W} {CARD_H:.2f}" role="img" aria-label="{esc(project["repo"])} — {esc(project["desc"])}">
  {style}
  <g transform="scale({CARD_W / 560:.6f})">
  <defs>
    <clipPath id="card-clip"><rect width="560" height="190" rx="16"/></clipPath>
    <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{accent}" stop-opacity=".10"/>
      <stop offset="45%" stop-color="{accent}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{accent}" stop-opacity=".16"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#card-clip)">
    <rect width="560" height="190" fill="{t['surface']}"/>
    <rect width="560" height="190" fill="url(#sheen)"/>
    <rect class="bar" x="0" y="0" width="4" height="190" fill="{accent}"/>
    {sweep_group}
  </g>
  <rect class="frame" x=".75" y=".75" width="558.5" height="188.5" rx="15.25" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
  {glow_rect}

  <text x="30" y="33" font-family="{MONO}" font-size="10.5" letter-spacing="2.5" fill="{accent}">FEATURED</text>
  <text x="30" y="62" font-family="{FONT}" font-size="19" font-weight="650" fill="{t['text']}">{esc(project['repo'])}</text>
  {lines}
  {''.join(chips)}
  <text class="arrow" x="530" y="33" text-anchor="end" font-family="{FONT}" font-size="16" fill="{accent}">↗</text>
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
