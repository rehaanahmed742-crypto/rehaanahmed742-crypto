#!/usr/bin/env python3
"""Generate crisp pixel-art / Bayer-dithered woodblock profile banners (dark & light)."""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

# Logical pixel grid: 423 x 125 -> 4x nearest-neighbor -> 1692 x 500 (2x Retina for 846px column)
LW, LH = 423, 125
SCALE = 4

BAYER4 = np.array([
    [0,  8,  2, 10],
    [12, 4, 14,  6],
    [3, 11,  1,  9],
    [15, 7, 13,  5],
], dtype=np.float32) / 16.0

PALETTES = {
    "dark": {
        "sky": (11, 11, 12),
        "grid": (22, 20, 20),
        "star_dim": (88, 82, 74),
        "star_hi": (212, 204, 188),
        "red": (205, 58, 43),
        "red_hi": (232, 82, 62),
        "red_dark": (118, 30, 24),
        "blossom_hi": (232, 224, 210),
        "blossom_mid": (208, 152, 148),
        "blossom_dark": (122, 68, 66),
        "branch": (96, 86, 78),
        "branch_hi": (148, 136, 122),
        "moon_hi": (232, 224, 206),
        "moon_mid": (176, 168, 152),
        "moon_dark": (92, 86, 78),
        "snow": (224, 216, 198),
        "snow_mid": (164, 156, 142),
        "mt_mid": (92, 86, 78),
        "mt_dark": (42, 40, 38),
        "mt_deep": (22, 21, 22),
        "cloud_hi": (166, 158, 144),
        "cloud_mid": (94, 88, 80),
        "cloud_dark": (40, 38, 36),
        "cliff_hi": (148, 140, 128),
        "cliff_mid": (74, 70, 66),
        "cliff_dark": (34, 32, 32),
        "cliff_deep": (18, 17, 18),
        "obs_hi": (218, 210, 192),
        "obs_mid": (132, 126, 116),
        "obs_dark": (54, 52, 50),
        "win_glow": (236, 178, 92),
        "pine": (20, 20, 21),
        "pine_rim": (86, 82, 74),
        "border": (42, 39, 36),
    },
    "light": {
        "sky": (242, 237, 225),
        "grid": (233, 227, 214),
        "star_dim": (176, 166, 148),
        "star_hi": (92, 82, 68),
        "red": (181, 52, 31),
        "red_hi": (206, 68, 44),
        "red_dark": (118, 32, 20),
        "blossom_hi": (248, 240, 228),
        "blossom_mid": (214, 134, 122),
        "blossom_dark": (166, 68, 58),
        "branch": (68, 58, 48),
        "branch_hi": (116, 102, 86),
        "moon_hi": (250, 245, 232),
        "moon_mid": (212, 196, 168),
        "moon_dark": (148, 136, 116),
        "snow": (250, 246, 238),
        "snow_mid": (214, 206, 190),
        "mt_mid": (116, 108, 96),
        "mt_dark": (62, 56, 48),
        "mt_deep": (32, 28, 25),
        "cloud_hi": (252, 248, 240),
        "cloud_mid": (204, 196, 180),
        "cloud_dark": (142, 132, 116),
        "cliff_hi": (144, 134, 118),
        "cliff_mid": (88, 80, 70),
        "cliff_dark": (48, 42, 37),
        "cliff_deep": (28, 24, 21),
        "obs_hi": (248, 243, 232),
        "obs_mid": (148, 138, 122),
        "obs_dark": (64, 58, 50),
        "win_glow": (181, 52, 31),
        "pine": (34, 30, 26),
        "pine_rim": (106, 98, 84),
        "border": (201, 191, 169),
    },
}


def bayer(x: int, y: int) -> float:
    return float(BAYER4[y & 3, x & 3])


def set_px(buf: np.ndarray, x: int, y: int, col: tuple[int, int, int]) -> None:
    if 0 <= x < LW and 0 <= y < LH:
        buf[y, x] = col


def draw_rect(buf: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    x0, x1 = max(0, x0), min(LW, x1)
    y0, y1 = max(0, y0), min(LH, y1)
    if x1 > x0 and y1 > y0:
        buf[y0:y1, x0:x1] = col


def draw_line(buf: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], thickness: int = 1) -> None:
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        t = i / steps
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        if thickness <= 1:
            set_px(buf, x, y, col)
        else:
            r = thickness // 2
            draw_rect(buf, x - r, y - r, x - r + thickness, y - r + thickness, col)


def draw_spark(buf: np.ndarray, cx: int, cy: int, size: int, p: dict) -> None:
    set_px(buf, cx, cy, p["red_hi"])
    for d in range(1, size + 1):
        c = p["red_hi"] if d <= 2 else p["red"] if d <= size - 1 else p["red_dark"]
        set_px(buf, cx + d, cy, c)
        set_px(buf, cx - d, cy, c)
        set_px(buf, cx, cy + d, c)
        set_px(buf, cx, cy - d, c)
    # 1px diagonal shoulders for crisp diamond core
    if size >= 4:
        for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            set_px(buf, cx + dx, cy + dy, p["red"])


def draw_sakura_cluster(buf: np.ndarray, cx: int, cy: int, r: int, p: dict, rng: random.Random) -> None:
    # 5-petal stylized pixel flower
    angles = [i * (2 * math.pi / 5) + rng.uniform(-0.18, 0.18) for i in range(5)]
    for a in angles:
        px = cx + math.cos(a) * r
        py = cy + math.sin(a) * r
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                if abs(dx) + abs(dy) <= 1:
                    col = p["blossom_hi"] if (dx + dy <= 0 and rng.random() > 0.25) else p["blossom_mid"]
                    set_px(buf, int(round(px)) + dx, int(round(py)) + dy, col)
    # Center
    set_px(buf, cx, cy, p["red"] if rng.random() > 0.35 else p["blossom_dark"])


def draw_pine(buf: np.ndarray, cx: int, base_y: int, h: int, p: dict) -> None:
    # Layered triangular conifer silhouette with subtle moonlight edge
    layers = max(3, h // 5)
    draw_line(buf, cx, base_y, cx, base_y - h + 3, p["pine"], 1)
    for i in range(layers):
        ly = base_y - 2 - int(i * (h - 3) / layers)
        w = max(2, int((1.0 - i / (layers + 0.4)) * (h * 0.46)))
        for dy in range(-4, 1):
            row_w = max(1, int(w * (1.0 - abs(dy) / 5.2)))
            for dx in range(-row_w, row_w + 1):
                col = p["pine_rim"] if (dx == row_w and dy <= -1) else p["pine"]
                set_px(buf, cx + dx, ly + dy, col)


def render_banner(theme: str) -> Image.Image:
    p = PALETTES[theme]
    rng = random.Random(42)
    buf = np.zeros((LH, LW, 3), dtype=np.uint8)
    buf[:, :] = p["sky"]

    # 1. Subtle graph paper grid
    for x in range(0, LW, 12):
        buf[:, x] = p["grid"]
    for y in range(0, LH, 12):
        buf[y, :] = p["grid"]

    # 2. Starfield (tiny pinpricks & faint cross stars)
    for _ in range(95):
        sx = rng.randint(4, LW - 5)
        sy = rng.randint(3, 84)
        c = p["star_hi"] if rng.random() > 0.72 else p["star_dim"]
        set_px(buf, sx, sy, c)
    for cx, cy in ((52, 22), (118, 14), (242, 16), (274, 38), (394, 24), (164, 10)):
        set_px(buf, cx, cy, p["star_hi"])
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            set_px(buf, cx + dx, cy + dy, p["star_dim"])

    # Crimson 4-point pixel sparks (matching the reference!)
    draw_spark(buf, 142, 25, 4, p)
    draw_spark(buf, 222, 17, 6, p)
    draw_spark(buf, 266, 29, 3, p)

    # 3. Detailed cratered Full Moon (upper right)
    mx, my, mr = 312, 26, 15.5
    craters = [
        (mx - 4, my - 4, 4.2, 0.45),
        (mx + 5, my + 3, 3.6, 0.35),
        (mx - 1, my + 6, 2.8, 0.3),
        (mx + 4, my - 6, 2.4, 0.28),
        (mx - 7, my + 3, 2.2, 0.25),
    ]
    for y in range(int(my - mr - 2), int(my + mr + 3)):
        for x in range(int(mx - mr - 2), int(mx + mr + 3)):
            dx, dy = x - mx, y - my
            dist = math.hypot(dx, dy)
            if dist <= mr:
                # Sphere shading from upper-left
                nx, ny = dx / mr, dy / mr
                nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
                shade = max(0.0, min(1.0, 0.35 + 0.52 * (-0.35 * nx - 0.35 * ny + 0.86 * nz)))
                for cx, cy, cr, depth in craters:
                    cd = math.hypot(x - cx, y - cy)
                    if cd < cr:
                        shade -= depth * (1.0 - (cd / cr) ** 2)
                b = bayer(x, y)
                if shade > 0.66 + (b - 0.5) * 0.28:
                    col = p["moon_hi"]
                elif shade > 0.34 + (b - 0.5) * 0.28:
                    col = p["moon_mid"]
                else:
                    col = p["moon_dark"]
                set_px(buf, x, y, col)

    # 4. Distant low horizon ridge
    for x in range(LW):
        ry = int(93 + 5 * math.sin(x * 0.025) + 3 * math.sin(x * 0.07 + 1.2) + 2 * math.cos(x * 0.13))
        for y in range(ry, LH):
            if y == ry:
                set_px(buf, x, y, p["mt_mid"])
            else:
                set_px(buf, x, y, p["mt_deep"])

    # 5. Majestic Mount Fuji (centered)
    fx, summit_y, base_y = 186, 40, 108
    crater_hw = 10
    slope_w = 112
    for y in range(summit_y, base_y + 1):
        u = (y - summit_y) / (base_y - summit_y)  # 0 at summit, 1 at base
        hw = crater_hw + int(slope_w * (u ** 1.38))
        # Subtle crater rim dip at summit
        if y == summit_y:
            for dx in range(-crater_hw + 1, crater_hw):
                set_px(buf, fx + dx, y, p["snow"])
            continue
        # Snow line finger undulations
        for x in range(fx - hw, fx + hw + 1):
            dx = x - fx
            nx = dx / max(1, hw)
            # Multiple organic downward snow tongues
            tongue = (
                0.30
                + 0.11 * math.sin(nx * 14.0 + 0.4)
                + 0.06 * math.cos(nx * 27.0)
                - 0.06 * abs(nx)
            )
            # Right flank shadowed by moon angle
            light = 0.68 - 0.58 * max(0.0, nx + 0.06) + 0.14 * math.sin(nx * 19.0 + u * 6.0)
            b = bayer(x, y)
            if u < tongue:
                # Snow cap
                if light > 0.46 + (b - 0.5) * 0.28:
                    col = p["snow"]
                else:
                    col = p["snow_mid"]
            else:
                # Volcanic flanks with subtle vertical gullies
                gully = 0.09 * math.sin(nx * 26.0 - u * 4.0)
                v = light + gully - u * 0.24
                if v > 0.38 + (b - 0.5) * 0.30:
                    col = p["mt_mid"]
                elif v > 0.12 + (b - 0.5) * 0.30:
                    col = p["mt_dark"]
                else:
                    col = p["mt_deep"]
            set_px(buf, x, y, col)

    # 6. Layered stylized mist & pixel clouds drifting around Fuji's base
    cloud_bands = [
        (0, 148, 92, 16),
        (24, 178, 102, 14),
        (165, 290, 104, 14),
        (10, 128, 111, 14),
        (196, 330, 113, 12),
    ]
    for x0, x1, cy, h in cloud_bands:
        for x in range(max(0, x0), min(LW, x1)):
            t = (x - x0) / max(1, x1 - x0)
            env = math.sin(t * math.pi)
            billow = 0.55 + 0.45 * abs(math.sin(x * 0.085 + cy))
            top = int(cy - h * 0.65 * env * billow)
            bot = int(cy + h * 0.35 * env)
            for y in range(top, min(LH, bot + 1)):
                v = 1.0 - (y - top) / max(1, bot - top + 1)
                b = bayer(x, y)
                if v > 0.68 + (b - 0.5) * 0.28:
                    set_px(buf, x, y, p["cloud_hi"])
                elif v > 0.34 + (b - 0.5) * 0.30:
                    set_px(buf, x, y, p["cloud_mid"])
                elif env > 0.22 and b < 0.7:
                    set_px(buf, x, y, p["cloud_dark"])

    # 7. Rocky cliff promontory on the right (supports observatory & stairs)
    def cliff_top(x: int) -> int:
        if x < 248:
            return LH + 10
        if x < 276:
            return int(116 - (x - 248) * 1.15 + 2 * math.sin(x * 0.6))
        if x < 312:
            return int(84 - (x - 276) * 0.38 + 2 * math.cos(x * 0.45))
        if x < 368:
            return int(70 - 3 * math.sin((x - 312) * 0.06))
        return int(72 + (x - 368) * 0.22 + 2 * math.sin(x * 0.4))

    # 7. Rocky cliff promontory with crisp stratified rock ledges (no dotty noise)
    cliff_rng = random.Random(101)
    strata_bias = [cliff_rng.uniform(-0.14, 0.14) for _ in range(LH)]
    for x in range(246, LW):
        top = cliff_top(x)
        if top >= LH:
            continue
        for y in range(top, LH):
            dy = y - top
            depth = dy / max(1, LH - top)
            # Angular diagonal rock faces & horizontal sedimentary ledges
            facet = 0.24 if ((x + y * 2) // 13) % 3 == 0 else (-0.16 if ((x - y * 2) // 11) % 3 == 0 else 0.0)
            ledge = strata_bias[(y + (x // 18)) % LH]
            crevice = -0.35 if ((y + int(2 * math.sin(x * 0.12))) % 9 == 0) else 0.0
            if dy <= 1:
                col = p["cliff_hi"]
            elif dy == 2 and (x % 3 != 0):
                col = p["cliff_mid"]
            else:
                b = bayer(x, y)
                v = 0.36 - depth * 0.56 + facet + ledge + crevice
                if v > 0.42 + (b - 0.5) * 0.26:
                    col = p["cliff_hi"]
                elif v > 0.16 + (b - 0.5) * 0.26:
                    col = p["cliff_mid"]
                elif v > -0.10 + (b - 0.5) * 0.26:
                    col = p["cliff_dark"]
                else:
                    col = p["cliff_deep"]
            set_px(buf, x, y, col)

    # 8. Observatory Complex perched on cliff top (center ~334, deck y=69)
    ox, oy = 334, 69
    # Left low wing building
    draw_rect(buf, ox - 28, oy - 11, ox - 10, oy + 1, p["obs_dark"])
    draw_rect(buf, ox - 28, oy - 12, ox - 9, oy - 11, p["obs_hi"])
    draw_rect(buf, ox - 26, oy - 10, ox - 12, oy - 1, p["obs_mid"])
    draw_rect(buf, ox - 24, oy - 7, ox - 21, oy - 4, p["win_glow"])
    draw_rect(buf, ox - 17, oy - 7, ox - 14, oy - 4, p["win_glow"])

    # Main cylindrical tower
    for y in range(oy - 14, oy + 1):
        for x in range(ox - 12, ox + 13):
            nx = (x - ox) / 12.0
            shade = 0.58 - 0.42 * nx + (0.08 if x % 4 == 0 else 0.0)
            b = bayer(x, y)
            col = p["obs_hi"] if shade > 0.62 + (b - 0.5) * 0.2 else p["obs_mid"] if shade > 0.30 else p["obs_dark"]
            set_px(buf, x, y, col)
    # Gallery railing & rim
    draw_rect(buf, ox - 14, oy - 15, ox + 15, oy - 14, p["obs_hi"])
    for rx in range(ox - 14, ox + 15, 2):
        set_px(buf, rx, oy - 16, p["obs_mid"])
    # Warm tower windows
    draw_rect(buf, ox - 6, oy - 9, ox - 4, oy - 6, p["win_glow"])
    draw_rect(buf, ox + 2, oy - 9, ox + 4, oy - 6, p["win_glow"])

    # Hemispherical Dome
    dr = 13.0
    dy0 = oy - 16
    for y in range(dy0 - 15, dy0 + 1):
        for x in range(ox - 14, ox + 15):
            dx, dy = x - ox, y - dy0
            if dy <= 0 and math.hypot(dx, dy) <= dr:
                nx, ny = dx / dr, dy / dr
                nz = math.sqrt(max(0.0, 1.0 - nx * nx - ny * ny))
                shade = max(0.0, 0.35 + 0.62 * (-0.3 * nx - 0.45 * ny + 0.78 * nz))
                # Observing slit band
                if -2 <= dx <= 2 and dy <= -2:
                    col = p["cliff_deep"]
                else:
                    b = bayer(x, y)
                    col = p["obs_hi"] if shade > 0.60 + (b - 0.5) * 0.24 else p["obs_mid"] if shade > 0.30 else p["obs_dark"]
                set_px(buf, x, y, col)

    # 9. Silhouette Pine Trees along cliff
    for px, py, ph in ((296, 78, 16), (304, 75, 19), (355, 72, 18), (390, 79, 20), (404, 83, 17)):
        draw_pine(buf, px, py, ph, p)

    # 10. Stone Stairway winding diagonally down cliff right toward the torii
    for i in range(18):
        sx = 342 + i * 2
        sy = 71 + int(i * 1.9)
        draw_rect(buf, sx, sy, sx + 7, sy + 1, p["cliff_hi"])
        draw_rect(buf, sx, sy + 1, sx + 7, sy + 2, p["cliff_dark"])

    # 11. Glowing Crimson Japanese Torii Gate (right foreground)
    tx, ty = 374, 85
    # Dark stone plinths
    draw_rect(buf, tx - 14, ty + 28, tx - 8, ty + 32, p["cliff_dark"])
    draw_rect(buf, tx + 8, ty + 28, tx + 14, ty + 32, p["cliff_dark"])
    # Twin pillars (hashira)
    draw_rect(buf, tx - 12, ty + 6, tx - 9, ty + 29, p["red"])
    draw_rect(buf, tx - 12, ty + 6, tx - 11, ty + 29, p["red_hi"])
    draw_rect(buf, tx + 9, ty + 6, tx + 12, ty + 29, p["red"])
    draw_rect(buf, tx + 9, ty + 6, tx + 10, ty + 29, p["red_hi"])
    # Lower crossbeam (nuki)
    draw_rect(buf, tx - 16, ty + 11, tx + 17, ty + 14, p["red"])
    draw_rect(buf, tx - 16, ty + 11, tx + 17, ty + 12, p["red_hi"])
    # Central tablet plaque (gakuzuka)
    draw_rect(buf, tx - 2, ty + 4, tx + 3, ty + 12, p["red_dark"])
    draw_rect(buf, tx - 1, ty + 6, tx + 2, ty + 10, p["blossom_hi"])
    # Upper curved lintel (kasagi & shimaki)
    draw_rect(buf, tx - 18, ty + 3, tx + 19, ty + 6, p["red"])
    draw_rect(buf, tx - 20, ty + 1, tx + 21, ty + 3, p["red_hi"])
    # Upturned outer wing tips
    draw_rect(buf, tx - 22, ty, tx - 18, ty + 2, p["red_hi"])
    draw_rect(buf, tx + 19, ty, tx + 23, ty + 2, p["red_hi"])
    # Thin dark roof cap line
    draw_line(buf, tx - 22, ty - 1, tx - 18, ty - 1, p["cliff_deep"])
    draw_line(buf, tx - 18, ty, tx + 18, ty, p["cliff_deep"])
    draw_line(buf, tx + 19, ty - 1, tx + 22, ty - 1, p["cliff_deep"])

    # 12. Graceful Cherry Blossom Branch (upper-left)
    branch_pts = [
        (-2, 4), (16, 12), (34, 15), (50, 22), (68, 24), (84, 32), (104, 34), (118, 42)
    ]
    for (x0, y0), (x1, y1) in zip(branch_pts, branch_pts[1:]):
        draw_line(buf, x0, y0, x1, y1, p["branch"], 2)
        draw_line(buf, x0, y0 - 1, x1, y1 - 1, p["branch_hi"], 1)
    # Forked twigs
    twigs = [
        (16, 12, 26, 26), (34, 15, 42, 6), (50, 22, 42, 34),
        (68, 24, 78, 12), (84, 32, 76, 44), (104, 34, 114, 24),
    ]
    for x0, y0, x1, y1 in twigs:
        draw_line(buf, x0, y0, x1, y1, p["branch"], 1)

    clusters = [
        (10, 12, 3), (24, 10, 3), (28, 24, 2), (40, 16, 3), (44, 7, 2),
        (54, 24, 3), (42, 34, 2), (66, 22, 3), (78, 12, 2), (82, 31, 3),
        (76, 44, 2), (96, 33, 3), (112, 24, 2), (116, 40, 2), (14, 26, 2),
        (60, 10, 2), (94, 46, 2),
    ]
    for cx, cy, r in clusters:
        draw_sakura_cluster(buf, cx, cy, r, p, rng)

    # Drifting falling sakura petals across left/center sky
    petals = [
        (22, 44), (36, 56), (58, 48), (68, 62), (92, 54), (108, 66),
        (126, 48), (82, 76), (48, 70), (14, 60),
    ]
    for px, py in petals:
        set_px(buf, px, py, p["blossom_mid"])
        set_px(buf, px + 1, py, p["blossom_hi"])

    # 13. Subtle 1px hairline border (left, top, right — open bottom joins flush to header!)
    buf[0, :] = p["border"]
    buf[:, 0] = p["border"]
    buf[:, LW - 1] = p["border"]

    img = Image.fromarray(buf, mode="RGB")
    return img.resize((LW * SCALE, LH * SCALE), resample=Image.NEAREST)


def main() -> None:
    for theme in PALETTES:
        out_path = OUT / f"banner-{theme}.png"
        render_banner(theme).save(out_path, optimize=True)
        print(f"wrote {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
