#!/usr/bin/env python3
"""Build the profile's custom activity charts (stdlib only).

Fetches GitHub data and writes dark/light SVGs + static reduced-motion variants
plus shields.io endpoint JSON files into --out (default: dist).

Environment: GITHUB_TOKEN or GH_TOKEN (required).
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.github.com"
DEFAULT_USER = "rehaanahmed742-crypto"
# GitHub renders profile READMEs in a fixed 846px column; author at that width
# so the SVGs display 1:1.
W = 846
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": {
        "bg": "#0B0B0C", "bg2": "#0E0D0D", "surface": "#121112", "text": "#E8E1CE",
        "muted": "#8A8578", "border": "#2A2724", "grid": "#1F1D1B",
        "accent": "#D9482F", "accent2": "#E8E1CE", "accent3": "#C98A4B",
        "bar_from": "#D9482F", "bar_to": "#6E2019",
        "cells": ["#161414", "#3D1714", "#6E2019", "#A82B20", "#D9482F"],
    },
    "light": {
        "bg": "#F2EDE1", "bg2": "#ECE5D5", "surface": "#FBF7EC", "text": "#1A1613",
        "muted": "#6B6154", "border": "#C9BFA9", "grid": "#DFD7C5",
        "accent": "#B5341F", "accent2": "#1A1613", "accent3": "#9A6324",
        "bar_from": "#B5341F", "bar_to": "#6B2116",
        "cells": ["#E6DFCE", "#E4BEB6", "#D68070", "#C04A35", "#9B2318"],
    },
}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def make_fetcher(token: str):
    class FetchError(RuntimeError):
        def __init__(self, path: str, code: int, body: str):
            self.path, self.code, self.body = path, code, body
            super().__init__(f"GitHub API {code} for {path}: {body[:240]}")

    def fetch(path: str, accept: str | None = None):
        url = path if path.startswith("http") else f"{API}{path}"
        headers = {
            "Authorization": f"Bearer {token}",
            "User-Agent": "rehaan-profile-charts",
            "Accept": accept or "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read().decode("utf-8", "replace").strip()
            except Exception:
                body = ""
            raise FetchError(path, exc.code, body) from None
    return fetch


def graphql(token: str, query: str, variables: dict) -> dict:
    req = urllib.request.Request(
        f"{API}/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": "rehaan-profile-charts",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if payload.get("errors"):
        raise RuntimeError(f"GraphQL errors: {payload['errors']}")
    return payload["data"]


def paginate(fetch, path: str, accept: str | None = None, max_pages: int = 10) -> list:
    sep = "&" if "?" in path else "?"
    items: list = []
    for page in range(1, max_pages + 1):
        batch = fetch(f"{path}{sep}per_page=100&page={page}", accept=accept)
        if not isinstance(batch, list) or not batch:
            break
        items.extend(batch)
        if len(batch) < 100:
            break
    return items


def add_months(year: int, month: int, delta: int) -> tuple[int, int]:
    idx = year * 12 + (month - 1) + delta
    return idx // 12, idx % 12 + 1


def month_window(now: datetime) -> tuple[datetime, list[tuple[int, int]]]:
    start_y, start_m = add_months(now.year, now.month, -11)
    months = [add_months(start_y, start_m, i) for i in range(12)]
    return datetime(start_y, start_m, 1, tzinfo=timezone.utc), months


def fetch_repos(fetch, user: str) -> list[dict]:
    return paginate(fetch, f"/users/{user}/repos?type=owner&sort=created")


def fetch_contributions(token: str, user: str, now: datetime, start: datetime, months: list[tuple[int, int]]):
    query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }"""
    data = graphql(token, query, {
        "login": user,
        "from": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "to": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    cal = data["user"]["contributionsCollection"]["contributionCalendar"]
    buckets = {f"{y:04d}-{m:02d}": 0 for y, m in months}
    for week in cal.get("weeks", []):
        for day in week.get("contributionDays", []):
            key = str(day.get("date", ""))[:7]
            if key in buckets:
                buckets[key] += int(day.get("contributionCount", 0))
    values = [buckets[f"{y:04d}-{m:02d}"] for y, m in months]
    return values, int(cal.get("totalContributions", 0))


def fetch_commit_timing(fetch, user: str, repos: list[dict]):
    cells: Counter[tuple[int, int]] = Counter()
    total = 0
    skipped = []
    for repo in repos:
        if repo.get("fork"):
            continue
        try:
            commits = paginate(fetch, f"/repos/{user}/{repo['name']}/commits", max_pages=5)
        except Exception as exc:
            code = getattr(exc, "code", None)
            if code in (403, 404, 409):
                skipped.append(f"{repo['name']} ({code})")
                continue
            raise
        for commit in commits:
            if (commit.get("author") or {}).get("login") != user:
                continue
            date_s = ((commit.get("commit") or {}).get("author") or {}).get("date")
            if not date_s:
                continue
            try:
                dt = datetime.fromisoformat(date_s.replace("Z", "+00:00")).astimezone(timezone.utc)
            except ValueError:
                continue
            cells[(dt.weekday(), dt.hour)] += 1
            total += 1
    if skipped:
        print(f"activity_chart: skipped commits for {len(skipped)} repo(s): {', '.join(skipped[:5])}", file=sys.stderr)
    return cells, total


def month_ends(months: list[tuple[int, int]], now: datetime) -> list[datetime]:
    out = []
    for y, m in months:
        ny, nm = add_months(y, m, 1)
        end = datetime(ny, nm, 1, tzinfo=timezone.utc)
        out.append(min(end, now) if (y, m) == months[-1] else end)
    return out


def cumulative(events: list[datetime], ends: list[datetime]) -> list[int]:
    return [sum(1 for dt in events if dt <= end) for end in ends]


def fetch_stars_forks(fetch, user: str, repos: list[dict], months: list[tuple[int, int]], now: datetime):
    ends = month_ends(months, now)
    # Stars this account has given.
    given_events = []
    for item in paginate(fetch, f"/users/{user}/starred", accept="application/vnd.github.star+json", max_pages=5):
        ts = item.get("starred_at") if isinstance(item, dict) else None
        if ts:
            given_events.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
    # Stars and forks received on original (non-fork) repos only.
    received_events, fork_events = [], []
    skipped = []
    for repo in repos:
        if repo.get("fork"):
            continue
        if repo.get("stargazers_count", 0) > 0:
            try:
                stars = paginate(fetch, f"/repos/{user}/{repo['name']}/stargazers",
                                 accept="application/vnd.github.star+json", max_pages=5)
            except Exception as exc:
                if getattr(exc, "code", None) not in (403, 404):
                    raise
                # Integration tokens can't read star timestamps; keep the total
                # (from the repo list) and anchor it at now so the cumulative
                # line ends at the true count.
                received_events.append(now)
                skipped.append(f"{repo['name']} stars ({getattr(exc, 'code', '?')}: {getattr(exc, 'body', '')[:80]})")
                stars = []
            for item in stars:
                ts = item.get("starred_at") if isinstance(item, dict) else None
                if ts:
                    received_events.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
        if repo.get("forks_count", 0) > 0:
            try:
                forks = paginate(fetch, f"/repos/{user}/{repo['name']}/forks?sort=newest", max_pages=5)
            except Exception as exc:
                if getattr(exc, "code", None) not in (403, 404):
                    raise
                skipped.append(f"{repo['name']} forks ({getattr(exc, 'code', '?')})")
                forks = []
            for item in forks:
                ts = item.get("created_at") if isinstance(item, dict) else None
                if ts:
                    fork_events.append(datetime.fromisoformat(ts.replace("Z", "+00:00")))
    if skipped:
        print(f"activity_chart: skipped star/fork calls: {'; '.join(skipped)}", file=sys.stderr)
    series = {
        "given": cumulative(given_events, ends),
        "received": cumulative(received_events, ends),
        "forks": cumulative(fork_events, ends),
    }
    return series, {"given": len(given_events), "received": len(received_events), "forks": len(fork_events)}


FREEZE = "@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}"


def style_block(animated: bool, rules: str) -> str:
    css = (rules + FREEZE) if animated else FREEZE
    return f"<style>{css}</style>"


def frame_defs(t: dict, height: int, extra: str = "") -> str:
    return f'''<defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['bg']}"/><stop offset="100%" stop-color="{t['bg2']}"/>
    </linearGradient>
    <pattern id="microgrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M24 0H0V24" fill="none" stroke="{t['text']}" stroke-opacity=".025" stroke-width="1"/>
    </pattern>
    <clipPath id="frame"><rect width="{W}" height="{height}" rx="6"/></clipPath>{extra}
  </defs>'''


def frame_body(t: dict, height: int) -> str:
    return f'''<g clip-path="url(#frame)">
    <rect width="{W}" height="{height}" fill="url(#bg)"/>
    <rect width="{W}" height="{height}" fill="url(#microgrid)"/>
  </g>
  <rect x=".75" y=".75" width="{W - 1.5}" height="{height - 1.5}" rx="5.25" fill="none" stroke="{t['border']}" stroke-width="1.5"/>'''


def header(t: dict, title: str, subtitle: str, pill: str | None = None) -> str:
    parts = [
        f'<text x="28" y="34" font-family="{MONO}" font-size="16" font-weight="700"><tspan fill="{t["accent"]}">&gt;</tspan><tspan dx="7" fill="{t["text"]}">{esc(title)}</tspan></text>',
        f'<text x="28" y="54" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{esc(subtitle)}</text>',
    ]
    if pill:
        width = max(72, round(len(pill) * 6.8 + 26))
        x = W - 28 - width
        parts.append(f'<rect x="{x}" y="20" width="{width}" height="24" rx="4" fill="{t["surface"]}" stroke="{t["border"]}"/>')
        parts.append(f'<text x="{x + width / 2:.1f}" y="36" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{t["accent"]}">{esc(pill)}</text>')
    return "\n  ".join(parts)


def month_range_label(months: list[tuple[int, int]]) -> str:
    y1, m1 = months[0]
    y2, m2 = months[-1]
    if y1 == y2:
        return f"{MONTHS[m1 - 1]} – {MONTHS[m2 - 1]} {y1}"
    return f"{MONTHS[m1 - 1]} {y1} – {MONTHS[m2 - 1]} {y2}"


def chart_contributions(theme: str, months: list[tuple[int, int]], values: list[int], animated: bool) -> str:
    t = THEMES[theme]
    height = 330
    ymax = max(4, math.ceil(max(values + [1]) / 4) * 4)
    left, right, top, base = 58.0, W - 30.0, 92.0, 268.0
    slot = (right - left) / 12
    bar_w = 34.0
    def ypos(v: float) -> float:
        return base - (v / ymax) * (base - top)
    grid, tracks, bars, labels = [], [], [], []
    for k in range(5):
        val = ymax * k / 4
        gy = ypos(val)
        dash = "" if k == 0 else ' stroke-dasharray="3 5"'
        op = "1" if k == 0 else ".65"
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{right}" y2="{gy:.1f}" stroke="{t["grid"]}" stroke-width="1" opacity="{op}"{dash}/>')
        grid.append(f'<text x="48" y="{gy + 4:.1f}" text-anchor="end" font-family="{MONO}" font-size="10" fill="{t["muted"]}">{int(round(val))}</text>')
    for i, (val, (year, mon)) in enumerate(zip(values, months)):
        cx = left + slot * (i + 0.5)
        bx = cx - bar_w / 2
        h = max(0.0, (val / ymax) * (base - top))
        tracks.append(f'<rect x="{bx:.1f}" y="{top}" width="{bar_w}" height="{base - top}" rx="3" fill="{t["surface"]}" opacity=".65"/>')
        if val > 0:
            if animated:
                bars.append(f'<rect class="bar" style="animation-delay:{0.04 * i:.2f}s" x="{bx:.1f}" y="{base - h:.1f}" width="{bar_w}" height="{h:.1f}" rx="2" fill="url(#bars)"/>')
            else:
                bars.append(f'<rect x="{bx:.1f}" y="{base - h:.1f}" width="{bar_w}" height="{h:.1f}" rx="2" fill="url(#bars)"/>')
            labels.append(f'<text x="{cx:.1f}" y="{base - h - 7:.1f}" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{t["text"]}">{val}</text>')
        labels.append(f'<text x="{cx:.1f}" y="294" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{t["muted"]}">{MONTHS[mon - 1]}</text>')
        if i == 0 or mon == 1:
            labels.append(f'<text x="{cx:.1f}" y="310" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="{t["muted"]}" opacity=".75">{year}</text>')
    rules = ".bar{transform-box:fill-box;transform-origin:50% 100%;animation:grow .9s cubic-bezier(.22,1,.36,1) both}.bar:hover{filter:brightness(1.18)}@keyframes grow{from{opacity:.15;transform:scaleY(0)}to{opacity:1;transform:scaleY(1)}}"
    extra = f'''\n    <linearGradient id="bars" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['bar_from']}"/><stop offset="100%" stop-color="{t['bar_to']}" stop-opacity=".72"/>
    </linearGradient>'''
    subtitle = f"{month_range_label(months)} · monthly totals · UTC"
    body = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="Monthly contributions over the last 12 months">
  <title>Contributions over time</title>
  {style_block(animated, rules)}
  {frame_defs(t, height, extra)}
  {frame_body(t, height)}
  {header(t, "Contributions over time", subtitle, f"{sum(values)} contributions")}
  {''.join(grid)}
  {''.join(tracks)}
  {''.join(bars)}
  {''.join(labels)}
</svg>
'''
    return body


def chart_commits(theme: str, cells: Counter, total: int, animated: bool) -> str:
    t = THEMES[theme]
    height = 330
    x0, y0 = 58.0, 96.0
    gx, ch, gy = 3.0, 22.0, 4.0
    cw = (W - 30 - x0 - 23 * gx) / 24
    max_cell = max(cells.values(), default=0)
    items = []
    peak = max(cells.items(), key=lambda kv: kv[1]) if cells else None
    for day in range(7):
        row_y = y0 + day * (ch + gy)
        items.append(f'<text x="48" y="{row_y + 15:.1f}" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{t["muted"]}">{DAYS[day]}</text>')
        for hour in range(24):
            count = cells.get((day, hour), 0)
            if count and max_cell:
                level = min(4, max(1, math.ceil(count / max_cell * 4)))
            else:
                level = 0
            fill = t["cells"][level]
            cx = x0 + hour * (cw + gx)
            if animated:
                delay = min(0.55, (day * 24 + hour) * 0.012)
                cls = f' class="cell" style="animation-delay:{delay:.2f}s"'
            else:
                cls = ""
            stroke = ''
            if peak and (day, hour) == peak[0]:
                stroke = f' stroke="{t["accent3"]}" stroke-width="1.4"'
            items.append(f'<rect{cls} x="{cx:.1f}" y="{row_y:.1f}" width="{cw}" height="{ch}" rx="2" fill="{fill}"{stroke}><title>{DAYS[day]} {hour:02d}:00 UTC — {count} commit{"s" if count != 1 else ""}</title></rect>')
    hour_labels = []
    for hour in range(24):
        if hour % 3 == 0 or hour == 23:
            cx = x0 + hour * (cw + gx) + cw / 2
            hour_labels.append(f'<text x="{cx:.1f}" y="296" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{t["muted"]}">{hour}</text>')
    # legend (top right, under the pill)
    lx, ly = W - 198.0, 60.0
    legend = [f'<text x="{lx:.1f}" y="{ly + 9:.1f}" font-family="{MONO}" font-size="10" fill="{t["muted"]}">less</text>']
    sx = lx + 30.0
    for i, col in enumerate(t["cells"]):
        legend.append(f'<rect x="{sx + i * 14:.1f}" y="{ly:.1f}" width="11" height="11" rx="3" fill="{col}" stroke="{t["border"]}" stroke-width=".6"/>')
    legend.append(f'<text x="{sx + 5 * 14 + 4:.1f}" y="{ly + 9:.1f}" font-family="{MONO}" font-size="10" fill="{t["muted"]}">more</text>')
    subtitle = "Linked commits in original repos · UTC"
    if peak:
        subtitle += f" · peak {DAYS[peak[0][0]]} {peak[0][1]:02d}:00"
    rules = ".cell{transform-box:fill-box;transform-origin:50% 50%;animation:pop .55s cubic-bezier(.22,1,.36,1) both}.cell:hover{filter:brightness(1.22)}@keyframes pop{from{opacity:.1;transform:scale(.7)}to{opacity:1;transform:scale(1)}}"
    body = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="Commits by weekday and hour in UTC">
  <title>Commits by weekday and hour</title>
  {style_block(animated, rules)}
  {frame_defs(t, height)}
  {frame_body(t, height)}
  {header(t, "Commits by weekday & hour", subtitle, f"{total} commits")}
  {''.join(legend)}
  {''.join(items)}
  {''.join(hour_labels)}
  <text x="{W / 2}" y="315" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{t["muted"]}" opacity=".8">hour of day (UTC)</text>
</svg>
'''
    return body


def chart_stars(theme: str, months: list[tuple[int, int]], series: dict, counts: dict, animated: bool) -> str:
    t = THEMES[theme]
    height = 330
    all_vals = [v for vals in series.values() for v in vals]
    ymax = max(4, math.ceil((max(all_vals + [1]) + 1) / 4) * 4)
    left, right, top, base = 58.0, W - 30.0, 110.0, 268.0
    slot = (right - left) / 12
    xs = [left + slot * (i + 0.5) for i in range(12)]
    def ypos(v: float) -> float:
        return base - (v / ymax) * (base - top)
    grid, labels = [], []
    for k in range(5):
        val = ymax * k / 4
        gy = ypos(val)
        dash = "" if k == 0 else ' stroke-dasharray="3 5"'
        op = "1" if k == 0 else ".65"
        grid.append(f'<line x1="{left}" y1="{gy:.1f}" x2="{right}" y2="{gy:.1f}" stroke="{t["grid"]}" stroke-width="1" opacity="{op}"{dash}/>')
        grid.append(f'<text x="48" y="{gy + 4:.1f}" text-anchor="end" font-family="{MONO}" font-size="10" fill="{t["muted"]}">{int(round(val))}</text>')
    for i, ((year, mon), cx) in enumerate(zip(months, xs)):
        labels.append(f'<text x="{cx:.1f}" y="292" text-anchor="middle" font-family="{MONO}" font-size="10.5" fill="{t["muted"]}">{MONTHS[mon - 1]}</text>')
        if i == 0 or mon == 1:
            labels.append(f'<text x="{cx:.1f}" y="308" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="{t["muted"]}" opacity=".75">{year}</text>')

    def points(vals: list[int]) -> str:
        return " ".join(f'{"M" if i == 0 else "L"}{x:.1f},{ypos(v):.1f}' for i, (x, v) in enumerate(zip(xs, vals)))

    given_pts = points(series["given"])
    area_d = f"M{xs[0]:.1f},{base:.1f} L{given_pts[1:]} L{xs[-1]:.1f},{base:.1f} Z"
    given_line = f'<path class="ln" fill="none" d="{given_pts}" stroke="{t["accent"]}" stroke-width="2.8"/>'
    recv_line = f'<path class="ln b" fill="none" d="{points(series["received"])}" stroke="{t["accent2"]}" stroke-width="2.6"/>'
    fork_line = f'<path class="fade" fill="none" d="{points(series["forks"])}" stroke="{t["accent3"]}" stroke-width="2" stroke-dasharray="6 5" opacity=".9"/>'
    if not animated:
        given_line = given_line.replace(' class="ln"', "")
        recv_line = recv_line.replace(' class="ln b"', "")
        fork_line = fork_line.replace(' class="fade"', "")

    markers = []
    for x, v in zip(xs, series["given"]):
        markers.append(f'<circle class="fade" cx="{x:.1f}" cy="{ypos(v):.1f}" r="3" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="1.8"/>')
    for x, v in zip(xs, series["received"]):
        if v > 0:
            markers.append(f'<circle class="fade" cx="{x:.1f}" cy="{ypos(v):.1f}" r="3.6" fill="{t["bg"]}" stroke="{t["accent2"]}" stroke-width="2"/>')
    for x, v in zip(xs, series["forks"]):
        if v > 0:
            markers.append(f'<circle class="fade" cx="{x:.1f}" cy="{ypos(v):.1f}" r="3.4" fill="{t["bg"]}" stroke="{t["accent3"]}" stroke-width="2"/>')
    if not animated:
        markers = [m.replace(' class="fade"', "") for m in markers]
    last_given_x, last_given_y = xs[-1], ypos(series["given"][-1])
    pulse = f'<circle class="pulse" cx="{last_given_x:.1f}" cy="{last_given_y:.1f}" r="5" fill="none" stroke="{t["accent"]}" stroke-width="1.6"/>' if animated else ""

    legend_items = [
        ("Stars given", counts["given"], t["accent"]),
        ("Stars received", counts["received"], t["accent2"]),
        ("Forks received", counts["forks"], t["accent3"]),
    ]
    legend, lx = [], 30.0
    for label, count, color in legend_items:
        legend.append(f'<circle cx="{lx + 5:.1f}" cy="82" r="4.5" fill="{color}"/>')
        txt = f"{label} · {count}"
        legend.append(f'<text x="{lx + 16:.1f}" y="86" font-family="{FONT}" font-size="12" fill="{t["muted"]}">{esc(txt)}</text>')
        lx += 16 + len(txt) * 6.5 + 30

    rules = (
        ".ln{fill:none;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1200;stroke-dashoffset:1200;animation:draw 1.5s ease forwards}"
        ".ln.b{animation-delay:.18s}@keyframes draw{to{stroke-dashoffset:0}}"
        ".fade{animation:fade .9s ease both;animation-delay:.35s}@keyframes fade{from{opacity:0}to{opacity:1}}"
        ".pulse{transform-box:fill-box;transform-origin:50% 50%;animation:pulse 2.8s ease-out infinite}"
        "@keyframes pulse{0%{transform:scale(1);opacity:.55}75%,100%{transform:scale(3.2);opacity:0}}"
    )
    extra = f'''\n    <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity=".26"/><stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </linearGradient>'''
    subtitle = "Cumulative monthly · received counts original repos only · UTC"
    area = f'<path class="fade" d="{area_d}" fill="url(#area)"/>' if animated else f'<path d="{area_d}" fill="url(#area)"/>'
    body = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" role="img" aria-label="Stars given, stars received, and forks received over time">
  <title>Stars &amp; forks over time</title>
  {style_block(animated, rules)}
  {frame_defs(t, height, extra)}
  {frame_body(t, height)}
  {header(t, "Stars & forks over time", subtitle, "12 months")}
  {''.join(legend)}
  {''.join(grid)}
  {area}
  {fork_line}
  {recv_line}
  {given_line}
  {pulse}
  {''.join(markers)}
  {''.join(labels)}
</svg>
'''
    return body


def badge(label: str, message: str, color: str) -> str:
    return json.dumps({"schemaVersion": 1, "label": label, "message": message, "color": color},
                      separators=(",", ":")) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="dist", help="output directory (default: dist)")
    parser.add_argument("--user", default="", help="GitHub login (default: $PROFILE_USER or owner in $GITHUB_REPOSITORY)")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("activity_chart: set GITHUB_TOKEN or GH_TOKEN", file=sys.stderr)
        return 1
    user = args.user or os.environ.get("PROFILE_USER") or os.environ.get("GITHUB_REPOSITORY", "").split("/")[0] or DEFAULT_USER

    now = datetime.now(timezone.utc)
    start, months = month_window(now)
    fetch = make_fetcher(token)
    repos = fetch_repos(fetch, user)
    values, _calendar_total = fetch_contributions(token, user, now, start, months)
    cells, total_commits = fetch_commit_timing(fetch, user, repos)
    series, counts = fetch_stars_forks(fetch, user, repos, months, now)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    builders = {
        "contributions": lambda theme, animated: chart_contributions(theme, months, values, animated),
        "commits": lambda theme, animated: chart_commits(theme, cells, total_commits, animated),
        "stars": lambda theme, animated: chart_stars(theme, months, series, counts, animated),
    }
    written = 0
    for name, builder in builders.items():
        for theme in THEMES:
            (out / f"chart-{name}-{theme}.svg").write_text(builder(theme, True), encoding="utf-8")
            (out / f"chart-{name}-{theme}-static.svg").write_text(builder(theme, False), encoding="utf-8")
            written += 2

    (out / "badge-commits.json").write_text(badge("commits", str(total_commits), "D9482F"), encoding="utf-8")
    (out / "badge-contributions.json").write_text(badge("contributions · 12 mo", str(sum(values)), "B5341F"), encoding="utf-8")
    (out / "badge-repos.json").write_text(badge("public repos", str(len(repos)), "5C564C"), encoding="utf-8")
    (out / "badge-stars.json").write_text(badge("stars · original", str(counts["received"]), "B87333"), encoding="utf-8")
    print(
        f"activity_chart: {written} SVGs + 4 badges -> {out} | "
        f"contributions={sum(values)} commits={total_commits} repos={len(repos)} "
        f"stars given/received/forks={counts['given']}/{counts['received']}/{counts['forks']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
