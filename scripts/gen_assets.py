#!/usr/bin/env python3
"""Generate the profile's SVG assets (header, about/projects panel, and project cards)."""
from __future__ import annotations

import html
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": {
        "bg": "#0B0B0C",
        "surface": "#0E0D0D",
        "panel": "#111011",
        "text": "#E8E1CE",
        "body": "#C9C2B3",
        "muted": "#8A8578",
        "border": "#2A2724",
        "divider": "#22201D",
        "red": "#D9482F",
        "red_soft": "#E05A40",
        "grid_op": ".028",
    },
    "light": {
        "bg": "#F2EDE1",
        "surface": "#F7F3E9",
        "panel": "#FBF7EC",
        "text": "#1A1613",
        "body": "#3A332A",
        "muted": "#6B6154",
        "border": "#C9BFA9",
        "divider": "#D6CCB7",
        "red": "#B5341F",
        "red_soft": "#C9442D",
        "grid_op": ".04",
    },
}

W = 846
HEADER_H = 88
PANEL_H = 290
CARD_W, CARD_H = 390, 190 * 390 / 560

FREEZE_CSS = "@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}"

FEATURED_PANEL = [
    {
        "slug": "ocean-cleaner",
        "title": "Ocean Cleaner",
        "desc": "A thorough Linux uninstaller and system cleaner written in Rust for a fast, tidy workspace.",
        "icon": "terminal",
    },
    {
        "slug": "enterprisepilot",
        "title": "EnterprisePilot",
        "desc": "An AI-powered retail operations platform for inventory, transfers, POS, and approved workflows.",
        "icon": "building",
    },
    {
        "slug": "neurosense",
        "title": "NeuroSense-X",
        "desc": "A multimodal AI/ML accessibility platform for on-device gesture, object, and sound recognition.",
        "icon": "brain",
    },
]

PROJECTS = [
    {
        "slug": "enterprisepilot",
        "repo": "enterprisepilot",
        "desc": "Multi-branch retail ops workbench: inventory ledger, POS, transfers, "
                "and four-eyes AI proposal execution.",
        "chips": ["Next.js 16", "TypeScript", "Supabase", "AI Agents"],
    },
    {
        "slug": "deal-memory-agent",
        "repo": "deal-memory-agent",
        "desc": "A sales agent with a memory bank per deal: recalls calls, objections, "
                "and context to write briefs and follow-ups.",
        "chips": ["Python", "FastAPI", "Hindsight", "Groq"],
    },
    {
        "slug": "neurosense",
        "repo": "Neurosense",
        "desc": "Accessibility-first Flutter app with on-device gesture, object, and "
                "sound recognition for blind and low-vision users.",
        "chips": ["Flutter", "Dart", "On-device ML"],
    },
    {
        "slug": "ocean-cleaner",
        "repo": "ocean-cleaner",
        "desc": "A thorough Linux application uninstaller and system cleaner: find "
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


def small_icon(kind: str, x: float, y: float, color: str) -> str:
    if kind == "prompt":
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.5" '
            f'stroke-linecap="square" stroke-linejoin="miter">'
            f'<path d="M2 3.5 L7 8 L2 12.5"/>'
            f'<path d="M9.5 12.5 H15"/>'
            f'</g>'
        )
    if kind == "linux":
        # Minimalist pixel/geometric penguin silhouette
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.35" stroke-linejoin="round">'
            f'<path d="M8.5 1.8 C5.8 1.8 4.9 4.2 5.0 6.8 C3.6 8.6 3.0 11.4 3.8 13.4 '
            f'C4.5 14.5 5.8 14.8 8.5 14.8 C11.2 14.8 12.5 14.5 13.2 13.4 '
            f'C14.0 11.4 13.4 8.6 12.0 6.8 C12.1 4.2 11.2 1.8 8.5 1.8 Z"/>'
            f'<path d="M7.0 5.6 L8.5 6.8 L10.0 5.6" stroke-linecap="round"/>'
            f'<circle cx="7.0" cy="4.2" r="0.6" fill="{color}" stroke="none"/>'
            f'<circle cx="10.0" cy="4.2" r="0.6" fill="{color}" stroke="none"/>'
            f'<path d="M6.0 14.8 L4.4 15.8 H7.2 M11.0 14.8 L12.6 15.8 H9.8" stroke-linecap="round"/>'
            f'</g>'
        )
    if kind == "layers":
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.35" '
            f'stroke-linejoin="round" stroke-linecap="round">'
            f'<path d="M8.5 2 L15.5 5.8 L8.5 9.6 L1.5 5.8 Z"/>'
            f'<path d="M1.5 9.4 L8.5 13.2 L15.5 9.4"/>'
            f'<path d="M1.5 12.5 L8.5 16.0 L15.5 12.5"/>'
            f'</g>'
        )
    if kind == "code":
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{color}" stroke-width="1.45" '
            f'stroke-linecap="square" stroke-linejoin="miter">'
            f'<path d="M5.5 4 L1.5 8 L5.5 12"/>'
            f'<path d="M11.5 4 L15.5 8 L11.5 12"/>'
            f'<path d="M9.6 2.5 L7.4 13.5"/>'
            f'</g>'
        )
    return ""


def project_icon(kind: str, x: float, y: float, fg: str, bg: str, muted: str) -> str:
    """Crisp 52x48 retro pixel-line icons matching the reference image."""
    if kind == "terminal":
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="1" y="4" width="50" height="38" rx="2" fill="{bg}" stroke="{muted}" stroke-width="1.6"/>'
            f'<rect x="5" y="8" width="42" height="30" rx="1" fill="{fg}" fill-opacity=".10" stroke="{fg}" stroke-width="1.3"/>'
            f'<path d="M13 17 L21 23 L13 29" fill="none" stroke="{fg}" stroke-width="2.6" stroke-linecap="square" stroke-linejoin="miter"/>'
            f'<path d="M25 29 H36" fill="none" stroke="{fg}" stroke-width="2.6" stroke-linecap="square"/>'
            f'<rect x="18" y="42" width="16" height="3" fill="{muted}"/>'
            f'<rect x="12" y="45" width="28" height="2" fill="{muted}" opacity=".8"/>'
            f'</g>'
        )
    if kind == "building":
        win = []
        # Left tall wing windows
        for r in range(5):
            for c in range(3):
                win.append(f'<rect x="{11 + c * 6}" y="{9 + r * 7}" width="3.5" height="4" fill="{bg}"/>')
        # Right wing windows
        for r in range(4):
            for c in range(2):
                win.append(f'<rect x="{33 + c * 6}" y="{18 + r * 6.5}" width="3.5" height="3.8" fill="{bg}"/>')
        return (
            f'<g transform="translate({x},{y})">'
            f'<rect x="7" y="4" width="22" height="42" fill="{fg}" opacity=".9"/>'
            f'<rect x="29" y="14" width="17" height="32" fill="{fg}" opacity=".68"/>'
            f'<rect x="2" y="25" width="7" height="21" fill="{fg}" opacity=".5"/>'
            f'<rect x="16" y="38" width="5" height="8" fill="{bg}"/>'
            + "".join(win)
            + f'<line x1="1" y1="46" x2="51" y2="46" stroke="{muted}" stroke-width="1.6"/>'
            f'</g>'
        )
    if kind == "brain":
        return (
            f'<g transform="translate({x},{y})" fill="none" stroke="{fg}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="M26 9 C20 6 12 9 11 16 C6 17 4 23 7 28 C5 33 8 39 14 39 C16 43 22 44 26 41"/>'
            f'<path d="M26 9 C32 6 40 9 41 16 C46 17 48 23 45 28 C47 33 44 39 38 39 C36 43 30 44 26 41"/>'
            f'<line x1="26" y1="9" x2="26" y2="41" opacity=".8"/>'
            f'<path d="M16 14 C19 16 19 21 15 23 M12 28 C16 27 19 30 18 34 M19 36 C21 33 24 33 26 35"/>'
            f'<path d="M36 14 C33 16 33 21 37 23 M40 28 C36 27 33 30 34 34 M33 36 C31 33 28 33 26 35"/>'
            f'<circle cx="15" cy="23" r="1.4" fill="{fg}" stroke="none"/>'
            f'<circle cx="37" cy="23" r="1.4" fill="{fg}" stroke="none"/>'
            f'<circle cx="18" cy="34" r="1.4" fill="{fg}" stroke="none"/>'
            f'<circle cx="34" cy="34" r="1.4" fill="{fg}" stroke="none"/>'
            f'</g>'
        )
    return ""


def header_svg(theme: str, animated: bool) -> str:
    t = THEMES[theme]
    cursor = (
        f'<rect class="cursor" x="72" y="45" width="16" height="4" fill="{t["red"]}"/>'
        if animated
        else f'<rect x="72" y="45" width="16" height="4" fill="{t["red"]}"/>'
    )
    css = (
        ".cursor{animation:blink 1.1s steps(1,end) infinite}@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:.2}}"
        + FREEZE_CSS
        if animated
        else FREEZE_CSS
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{HEADER_H}" viewBox="0 0 {W} {HEADER_H}" role="img" aria-label="Rehaan Ahmed — AI / ML, Linux, Automation">
  <style>{css}</style>
  <rect width="{W}" height="{HEADER_H}" fill="{t['bg']}"/>
  <line x1="0" y1="0.75" x2="{W}" y2="0.75" stroke="{t['border']}" stroke-width="1.5"/>

  <!-- prompt + name -->
  <path d="M30 22 L58 35 L30 48" fill="none" stroke="{t['red']}" stroke-width="5.5" stroke-linecap="square" stroke-linejoin="miter"/>
  {cursor}
  <text x="108" y="48" font-family="{MONO}" font-size="34" font-weight="700" letter-spacing="-0.8" fill="{t['text']}">Rehaan Ahmed</text>
  <text x="110" y="71" font-family="{MONO}" font-size="13.5" fill="{t['muted']}">AI / ML · Linux · Automation</text>

  <!-- bracketed project jump links -->
  <text x="816" y="45" text-anchor="end" font-family="{MONO}" font-size="11.5" letter-spacing="0.2" fill="{t['red']}">[ Ocean Cleaner ]   [ EnterprisePilot ]   [ NeuroSense-X ]</text>
  <text x="816" y="71" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{t['muted']}" opacity=".75">github.com/rehaanahmed742-crypto</text>

  <!-- border frame (open top joins seamlessly to banner) -->
  <line x1="0.75" y1="0" x2="0.75" y2="{HEADER_H}" stroke="{t['border']}" stroke-width="1.5"/>
  <line x1="{W - 0.75}" y1="0" x2="{W - 0.75}" y2="{HEADER_H}" stroke="{t['border']}" stroke-width="1.5"/>
  <line x1="0" y1="{HEADER_H - 0.75}" x2="{W}" y2="{HEADER_H - 0.75}" stroke="{t['border']}" stroke-width="1.5"/>
</svg>
'''


def about_projects_svg(theme: str, animated: bool) -> str:
    t = THEMES[theme]
    col_x = 324

    bio_lines = wrap(
        "Builder at the intersection of AI/ML, systems & automation. "
        "I ship practical, open tech — from Linux tools to intelligent platforms.",
        33,
    )
    bio_svg = "".join(
        f'<text x="28" y="{68 + i * 19}" font-family="{MONO}" font-size="12.2" fill="{t["body"]}">{esc(line)}</text>'
        for i, line in enumerate(bio_lines)
    )

    skills = [
        ("prompt", "AI / Machine Learning"),
        ("linux", "Linux & Systems"),
        ("layers", "Automation & Tooling"),
        ("code", "Open Source"),
    ]
    skills_svg = []
    sy = 180
    for kind, label in skills:
        skills_svg.append(small_icon(kind, 28, sy - 13, t["body"]))
        skills_svg.append(
            f'<text x="58" y="{sy}" font-family="{MONO}" font-size="12" fill="{t["muted"]}">{esc(label)}</text>'
        )
        sy += 26

    proj_svg = []
    py = 60
    for proj in FEATURED_PANEL:
        proj_svg.append(project_icon(proj["icon"], col_x + 28, py, t["body"], t["bg"], t["muted"]))
        proj_svg.append(
            f'<text x="{col_x + 98}" y="{py + 15}" font-family="{MONO}" font-size="14" font-weight="700" fill="{t["red"]}">&gt; {esc(proj["title"])}</text>'
        )
        dlines = wrap(proj["desc"], 52)[:2]
        for i, line in enumerate(dlines):
            proj_svg.append(
                f'<text x="{col_x + 98}" y="{py + 34 + i * 16}" font-family="{MONO}" font-size="11.5" fill="{t["muted"]}">{esc(line)}</text>'
            )
        py += 74

    dot_css = (
        ".pulse{animation:p 2.4s ease-in-out infinite}@keyframes p{0%,100%{opacity:1}50%{opacity:.25}}"
        + FREEZE_CSS
        if animated
        else FREEZE_CSS
    )
    dot = f'<circle class="pulse" cx="28" cy="29" r="3" fill="{t["red"]}"/>' if animated else f'<circle cx="28" cy="29" r="3" fill="{t["red"]}"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{PANEL_H}" viewBox="0 0 {W} {PANEL_H}" role="img" aria-label="About Rehaan Ahmed and featured projects">
  <style>{dot_css}</style>
  <defs>
    <pattern id="pgrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M24 0H0V24" fill="none" stroke="{t['text']}" stroke-opacity="{t['grid_op']}" stroke-width="1"/>
    </pattern>
  </defs>
  <rect width="{W}" height="{PANEL_H}" fill="{t['bg']}"/>
  <rect width="{W}" height="{PANEL_H}" fill="url(#pgrid)"/>

  <!-- Left column: About -->
  {dot}
  <text x="40" y="34" font-family="{MONO}" font-size="15" font-weight="700" fill="{t['red']}">&gt; About</text>
  {bio_svg}
  {''.join(skills_svg)}

  <!-- Center hairline divider -->
  <line x1="{col_x}" y1="18" x2="{col_x}" y2="{PANEL_H - 18}" stroke="{t['divider']}" stroke-width="1.2"/>

  <!-- Right column: Projects -->
  <text x="{col_x + 28}" y="34" font-family="{MONO}" font-size="15" font-weight="700" fill="{t['red']}">&gt; Projects</text>
  {''.join(proj_svg)}

  <!-- Outer hairline border -->
  <rect x="0.75" y="0.75" width="{W - 1.5}" height="{PANEL_H - 1.5}" fill="none" stroke="{t['border']}" stroke-width="1.5"/>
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
    cursor_x = 34 + round(len(cmd) * 7.8) + 8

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

    <text x="16" y="56" font-family="{MONO}" font-size="22" font-weight="700"><tspan fill="{red}">&gt;</tspan><tspan dx="8" fill="{t['text']}">{esc(project['repo'])}</tspan></text>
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
    count = 0
    for theme in THEMES:
        (OUT / f"header-{theme}.svg").write_text(header_svg(theme, True), encoding="utf-8")
        (OUT / f"header-{theme}-static.svg").write_text(header_svg(theme, False), encoding="utf-8")
        (OUT / f"about-projects-{theme}.svg").write_text(about_projects_svg(theme, True), encoding="utf-8")
        (OUT / f"about-projects-{theme}-static.svg").write_text(about_projects_svg(theme, False), encoding="utf-8")
        count += 4
        for p in PROJECTS:
            (OUT / f"card-{p['slug']}-{theme}.svg").write_text(card(p, theme, True), encoding="utf-8")
            (OUT / f"card-{p['slug']}-{theme}-static.svg").write_text(card(p, theme, False), encoding="utf-8")
            count += 2
    print(f"wrote {count} SVGs to {OUT}")


if __name__ == "__main__":
    main()
