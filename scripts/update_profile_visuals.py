#!/usr/bin/env python3
"""
Auto-generates Pranjal3125's dynamic Cyberpunk GitHub Profile visuals:
  1. assets/contrib-3d-cyberpunk.svg    (True 3D Isometric Neon Contribution Skyline)
  2. assets/contrib-snake-cyberpunk.svg (Live Animated Cyberpunk Snake eating real commits)

Works locally (with --input JSON or GH_TOKEN) and inside GitHub Actions (using GITHUB_TOKEN).
Uses Python standard library only — zero pip dependencies.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def fetch_calendar_from_graphql(username: str, token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                weekday
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Pranjal3125-Profile-Bot",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def load_calendar(username: str, input_path: str | None) -> dict:
    if input_path:
        raw = Path(input_path).read_text(encoding="utf-8")
        idx = raw.find('{"data":')
        data = json.loads(raw[idx:] if idx != -1 else raw)
        if "data" in data:
            return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        return data

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("Set GITHUB_TOKEN or pass --input <graphql_json_file>")
    return fetch_calendar_from_graphql(username, token)


def calendar_to_grid(cal: dict) -> tuple[int, list[list[dict]]]:
    total = int(cal["totalContributions"])
    weeks_raw = cal["weeks"]
    # Pad/normalize each week to 7 rows (Sun=0..Sat=6)
    grid: list[list[dict]] = []
    for w in weeks_raw:
        col = [{"date": "", "count": 0} for _ in range(7)]
        for d in w["contributionDays"]:
            wd = int(d["weekday"])
            col[wd] = {"date": d["date"], "count": int(d["contributionCount"])}
        grid.append(col)
    return total, grid


def generate_3d_isometric_skyline(total: int, grid: list[list[dict]]) -> str:
    n_cols = len(grid)
    # Panoramic isometric basis vectors
    dx_c, dy_c = 17.4, 2.85
    dx_r, dy_r = 13.6, 8.2
    ox, oy = 178.0, 198.0

    # Find max count & peak coordinates
    max_cnt = 1
    peak_info = (0, 0, 0, "")
    for c in range(n_cols):
        for r in range(7):
            cnt = grid[c][r]["count"]
            if cnt > max_cnt:
                max_cnt = cnt
                peak_info = (c, r, cnt, grid[c][r]["date"])

    def tower_height(cnt: int) -> float:
        if cnt <= 0:
            return 4.0
        # Non-linear dramatic cyberpunk skyline scaling (1..146 -> 16px..182px)
        norm = math.sqrt(cnt / max_cnt)
        return 14.0 + norm * 168.0

    def tile_colors(cnt: int) -> tuple[str, str, str, str]:
        # Returns (top, left, right, stroke)
        if cnt <= 0:
            return ("#11192B", "#0B101D", "#070B14", "#1E293B")
        if cnt <= 5:
            return ("#38F2FF", "#00A8CC", "#00648A", "#67E8F9")
        if cnt <= 20:
            return ("#60A5FA", "#4F46E5", "#312E81", "#93C5FD")
        if cnt <= 60:
            return ("#D8B4FE", "#9333EA", "#581C87", "#E9D5FF")
        return ("#FF7AC6", "#FF2E97", "#9D174D", "#FBCFE8")

    # Isometric holographic base platform outline
    def iso_pt(c: float, r: float) -> tuple[float, float]:
        return (ox + c * dx_c - r * dx_r, oy + c * dy_c + r * dy_r)

    p0 = iso_pt(-0.8, -0.8)
    p1 = iso_pt(n_cols - 0.2, -0.8)
    p2 = iso_pt(n_cols - 0.2, 6.8)
    p3 = iso_pt(-0.8, 6.8)
    platform_pts = f"{p0[0]:.1f},{p0[1]:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f}"

    # Painter's algorithm: back-to-front (col asc, row asc)
    ux, uy = dx_c * 0.43, dy_c * 0.43
    vx, vy = -dx_r * 0.43, dy_r * 0.43

    prisms: list[str] = []
    peak_top_xy = (600.0, 120.0)
    top_spires: list[tuple[float, float, int]] = []

    for c in range(n_cols):
        for r in range(7):
            cnt = grid[c][r]["count"]
            cx, cy = iso_pt(c, r)
            h = tower_height(cnt)
            top_c, left_c, right_c, stroke_c = tile_colors(cnt)

            # Base corners
            tx, ty = cx - ux - vx, cy - uy - vy
            rx, ry = cx + ux - vx, cy + uy - vy
            bx, by = cx + ux + vx, cy + uy + vy
            lx, ly = cx - ux + vx, cy - uy + vy

            # Top corners (extruded vertically by -h)
            t2x, t2y = tx, ty - h
            r2x, r2y = rx, ry - h
            b2x, b2y = bx, by - h
            l2x, l2y = lx, ly - h

            if (c, r) == (peak_info[0], peak_info[1]):
                peak_top_xy = (cx, cy - h)
            if cnt >= 60:
                top_spires.append((cx, cy - h, cnt))

            stroke_op = "0.28" if cnt == 0 else "0.75"
            stroke_w = "0.6" if cnt == 0 else "0.85"

            # Left face, Right face, Top face
            left_pts = f"{l2x:.1f},{l2y:.1f} {b2x:.1f},{b2y:.1f} {bx:.1f},{by:.1f} {lx:.1f},{ly:.1f}"
            right_pts = f"{b2x:.1f},{b2y:.1f} {r2x:.1f},{r2y:.1f} {rx:.1f},{ry:.1f} {bx:.1f},{by:.1f}"
            top_pts = f"{t2x:.1f},{t2y:.1f} {r2x:.1f},{r2y:.1f} {b2x:.1f},{b2y:.1f} {l2x:.1f},{l2y:.1f}"

            if cnt > 0:
                prisms.append(
                    f'<g class="tower">'
                    f'<polygon points="{left_pts}" fill="{left_c}" stroke="{stroke_c}" stroke-opacity="0.25" stroke-width="0.6"/>'
                    f'<polygon points="{right_pts}" fill="{right_c}" stroke="{stroke_c}" stroke-opacity="0.2" stroke-width="0.6"/>'
                    f'<polygon points="{top_pts}" fill="{top_c}" stroke="{stroke_c}" stroke-opacity="{stroke_op}" stroke-width="{stroke_w}"/>'
                    f"</g>"
                )
            else:
                prisms.append(
                    f'<polygon points="{left_pts}" fill="{left_c}"/>'
                    f'<polygon points="{right_pts}" fill="{right_c}"/>'
                    f'<polygon points="{top_pts}" fill="{top_c}" stroke="{stroke_c}" stroke-opacity="{stroke_op}" stroke-width="{stroke_w}"/>'
                )

    # Holographic glowing beacons on mega towers
    beacons = []
    for idx, (sx, sy, scnt) in enumerate(top_spires):
        beacons.append(
            f'<line x1="{sx:.1f}" y1="{sy:.1f}" x2="{sx:.1f}" y2="{sy - 26:.1f}" stroke="#FF2E97" stroke-opacity="0.65" stroke-width="1.2" stroke-dasharray="3 3"/>'
            f'<circle class="spire-pulse" cx="{sx:.1f}" cy="{sy - 26:.1f}" r="3.2" fill="#FF7AC6"/>'
        )

    px, py = peak_top_xy
    callout_x = max(720.0, px - 245.0)
    callout_y = max(36.0, py - 88.0)

    # Month markers along front edge
    month_names = ["", "JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    month_labels = []
    seen_m = set()
    for c in range(0, n_cols, 4):
        dstr = grid[c][0]["date"] or grid[c][3]["date"]
        if dstr and len(dstr) >= 7:
            ym = dstr[:7]
            if ym not in seen_m:
                seen_m.add(ym)
                mm = int(dstr[5:7])
                mx, my = iso_pt(c, 7.7)
                month_labels.append(
                    f'<text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" fill="#64748B" font-family="{MONO}" font-size="10.5" font-weight="700">{month_names[mm]}</text>'
                )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="430" viewBox="0 0 1200 430" role="img" aria-label="Pranjal3125 3D Isometric Cyberpunk Contribution Skyline">
  <defs>
    <linearGradient id="cyberLine" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00F0FF"/>
      <stop offset="50%" stop-color="#A855F7"/>
      <stop offset="100%" stop-color="#FF2E97"/>
    </linearGradient>
    <radialGradient id="cityGlow" cx="76%" cy="55%" r="36%">
      <stop offset="0%" stop-color="#FF2E97" stop-opacity="0.22"/>
      <stop offset="50%" stop-color="#A855F7" stop-opacity="0.1"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="cyanGlow" cx="24%" cy="55%" r="35%">
      <stop offset="0%" stop-color="#00F0FF" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#000000" stop-opacity="0"/>
    </radialGradient>
    <style>
      @keyframes peakRing {{
        0% {{ transform: scale(0.5); opacity: 0.95; }}
        100% {{ transform: scale(2.4); opacity: 0; }}
      }}
      @keyframes spireBlink {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      .peak-ring {{ transform-origin: {px:.1f}px {py - 26:.1f}px; animation: peakRing 2.2s ease-out infinite; }}
      .spire-pulse {{ animation: spireBlink 2s ease-in-out infinite; }}
    </style>
  </defs>

  <!-- Pure Transparent Canvas with Ambient Neon Aura -->
  <ellipse cx="860" cy="240" rx="340" ry="155" fill="url(#cityGlow)"/>
  <ellipse cx="320" cy="250" rx="300" ry="130" fill="url(#cyanGlow)"/>

  <!-- Floating Top HUD Header (No Box!) -->
  <text x="40" y="36" fill="url(#cyberLine)" font-family="{MONO}" font-size="13.5" font-weight="800" letter-spacing="2">3D ISOMETRIC CONTRIBUTION SKYLINE // CYBERPUNK GRID</text>
  <line x1="40" y1="46" x2="540" y2="46" stroke="url(#cyberLine)" stroke-opacity="0.55" stroke-width="1.2"/>
  <text x="40" y="68" fill="#94A3B8" font-family="{MONO}" font-size="12" font-weight="600">{total} CONTRIBUTIONS (52 WEEKS)  ·  PEAK TOWER: {peak_info[2]} / DAY ({esc(peak_info[3])})</text>

  <!-- Neon Intensity Legend Top Right -->
  <g transform="translate(895, 22)">
    <text x="0" y="12" fill="#64748B" font-family="{MONO}" font-size="10.5" font-weight="700">LOW</text>
    <rect x="32" y="2" width="12" height="12" rx="2" fill="#11192B" stroke="#1E293B"/>
    <rect x="50" y="2" width="12" height="12" rx="2" fill="#00A8CC"/>
    <rect x="68" y="2" width="12" height="12" rx="2" fill="#4F46E5"/>
    <rect x="86" y="2" width="12" height="12" rx="2" fill="#9333EA"/>
    <rect x="104" y="2" width="12" height="12" rx="2" fill="#FF2E97"/>
    <text x="124" y="12" fill="#FF7AC6" font-family="{MONO}" font-size="10.5" font-weight="700">OVERDRIVE</text>
  </g>

  <!-- Holographic Isometric Base Wireframe -->
  <polygon points="{platform_pts}" fill="#070B14" fill-opacity="0.52" stroke="url(#cyberLine)" stroke-opacity="0.5" stroke-width="1.4"/>

  <!-- 3D Isometric Skyscrapers (Exact Painter's Order) -->
  {"".join(prisms)}

  <!-- Mega-Spire Beacons -->
  {"".join(beacons)}

  <!-- Animated Holographic Ring on Peak Spire -->
  <circle class="peak-ring" cx="{px:.1f}" cy="{py - 26:.1f}" r="11" fill="none" stroke="#FF2E97" stroke-width="2"/>
  <line x1="{px:.1f}" y1="{py - 26:.1f}" x2="{callout_x + 215:.1f}" y2="{callout_y + 18:.1f}" stroke="#FF2E97" stroke-opacity="0.6" stroke-width="1.2"/>

  <!-- Floating Cyber Peak Callout -->
  <g transform="translate({callout_x:.1f}, {callout_y:.1f})">
    <polygon points="10,0 218,0 228,10 228,32 0,32 0,10" fill="#090D18" fill-opacity="0.92" stroke="#FF2E97" stroke-width="1.3"/>
    <text x="114" y="20.5" text-anchor="middle" fill="#FBCFE8" font-family="{MONO}" font-size="11.5" font-weight="800" letter-spacing="0.8">PEAK SPIRE · {peak_info[2]} COMMITS</text>
  </g>

  <!-- Isometric Month Ticks -->
  {"".join(month_labels)}
</svg>'''


def build_snake_path(grid: list[list[dict]]) -> list[tuple[int, int]]:
    """
    Build a smooth orthogonal grid-step path that prowls across the entire 53-week calendar
    and guarantees visiting EVERY SINGLE non-zero contribution cell so the snake eats them all!
    """
    n_cols = len(grid)
    path: list[tuple[int, int]] = []

    def move_to(tc: int, tr: int) -> None:
        if not path:
            path.append((tc, tr))
            return
        cc, cr = path[-1]
        while cc != tc:
            cc += 1 if tc > cc else -1
            path.append((cc, cr))
        while cr != tr:
            cr += 1 if tr > cr else -1
            path.append((cc, cr))

    # Find columns that contain any commits
    active_cols = [c for c in range(n_cols) if any(grid[c][r]["count"] > 0 for r in range(7))]
    if not active_cols:
        active_cols = [n_cols - 1]
    first_active = active_cols[0]

    # Start unfurled across col 0..6 on row 3 so the full 7-segment neon tail is immediately visible!
    for sc in range(7):
        path.append((sc, 3))
    c = 6
    wave_rows = [1, 5, 2, 4, 1, 3]
    wi = 0
    while c < max(6, first_active - 1):
        step_c = min(c + 7, max(6, first_active - 1))
        move_to(step_c, wave_rows[wi % len(wave_rows)])
        c = step_c
        wi += 1

    # Now sweep EVERY column from first_active to n_cols-1 top-to-bottom / bottom-to-top (serpentine!)
    # This guarantees eating 100% of all lit contribution cells with zero teleporting!
    going_down = True
    for col in range(first_active, n_cols):
        if going_down:
            for r in range(7):
                move_to(col, r)
        else:
            for r in range(6, -1, -1):
                move_to(col, r)
        going_down = not going_down

    # Exit smoothly to bottom-right edge
    move_to(n_cols - 1, 6)
    return path


def generate_cyberpunk_snake(total: int, grid: list[list[dict]]) -> str:
    n_cols = len(grid)
    pitch = 19.0
    cell_size = 14.2
    start_x = (1120.0 - (n_cols * pitch - 4.8)) / 2.0
    start_y = 48.0

    path = build_snake_path(grid)
    n_steps = len(path)
    duration = 13.5  # seconds per full cyberpunk hunting loop

    # Map each visited cell to its FIRST hit step index
    start_idx = min(6, n_steps - 1)
    active_span = max(1, (n_steps - 1) - start_idx)
    eat_step: dict[tuple[int, int], int] = {}
    for idx, pos in enumerate(path):
        if idx >= start_idx and pos not in eat_step:
            eat_step[pos] = idx

    def cell_color(cnt: int) -> str:
        if cnt <= 0:
            return "#111827"
        if cnt <= 5:
            return "#00F0FF"
        if cnt <= 20:
            return "#6366F1"
        if cnt <= 60:
            return "#A855F7"
        return "#FF2E97"

    cell_rects: list[str] = []
    eat_css: list[str] = []

    for c in range(n_cols):
        for r in range(7):
            cnt = grid[c][r]["count"]
            x = start_x + c * pitch
            y = start_y + r * pitch
            if cnt <= 0:
                cell_rects.append(
                    f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_size:.1f}" height="{cell_size:.1f}" rx="3.2" fill="#111827" fill-opacity="0.72" stroke="#1E293B" stroke-opacity="0.45" stroke-width="0.7"/>'
                )
            else:
                col_hex = cell_color(cnt)
                hit = eat_step.get((c, r))
                if hit is not None:
                    p = ((hit - start_idx) / active_span) * 92.0  # snake finishes hunt at 92%
                    p_pre = max(0.0, p - 0.6)
                    p_flash = min(94.0, p + 0.5)
                    p_gone = min(95.5, p + 1.6)
                    cls = f"c_{c}_{r}"
                    eat_css.append(
                        f"@keyframes e_{c}_{r} {{"
                        f"0%, {p_pre:.2f}% {{ fill: {col_hex}; opacity: 1; }}"
                        f"{p:.2f}%, {p_flash:.2f}% {{ fill: #FFFFFF; opacity: 1; }}"
                        f"{p_gone:.2f}%, 96% {{ fill: #111827; opacity: 0.72; }}"
                        f"99.5%, 100% {{ fill: {col_hex}; opacity: 1; }}"
                        f"}}"
                        f".{cls} {{ animation: e_{c}_{r} {duration}s linear infinite; }}"
                    )
                    cell_rects.append(
                        f'<rect class="{cls}" x="{x:.1f}" y="{y:.1f}" width="{cell_size:.1f}" height="{cell_size:.1f}" rx="3.2" fill="{col_hex}"/>'
                    )
                else:
                    cell_rects.append(
                        f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell_size:.1f}" height="{cell_size:.1f}" rx="3.2" fill="{col_hex}"/>'
                    )

    # Build 7-segment Cyberpunk Neon Snake (Head + 6 glowing trailing segments)
    seg_specs = [
        ("#FF2E97", 14.8, 4.0, 1.00),
        ("#EC4899", 13.6, 3.8, 0.94),
        ("#C084FC", 12.4, 3.6, 0.88),
        ("#A855F7", 11.2, 3.4, 0.80),
        ("#6366F1", 10.0, 3.2, 0.72),
        ("#38BDF8", 8.8, 3.0, 0.64),
        ("#00F0FF", 7.6, 2.8, 0.56),
    ]

    snake_css: list[str] = []
    snake_rects: list[str] = []

    # Sample keyframes at every path vertex (head starts at index 6 so tail segments 0..6 are unfurled at t=0!)
    start_idx = min(6, n_steps - 1)
    active_span = max(1, (n_steps - 1) - start_idx)
    key_indices = [start_idx]
    for i in range(start_idx + 1, n_steps - 1):
        p_prev = path[i - 1]
        p_curr = path[i]
        p_next = path[i + 1]
        d1 = (p_curr[0] - p_prev[0], p_curr[1] - p_prev[1])
        d2 = (p_next[0] - p_curr[0], p_next[1] - p_curr[1])
        if d1 != d2:
            key_indices.append(i)
    key_indices.append(n_steps - 1)

    for s_idx, (s_color, s_size, s_rx, s_op) in enumerate(seg_specs):
        offset = (cell_size - s_size) / 2.0
        lag_indices = sorted(set(min(n_steps - 1, ki + s_idx) for ki in key_indices) | {start_idx, n_steps - 1})
        kf_lines = []
        for ki in lag_indices:
            src_i = max(0, ki - s_idx)
            col, row = path[src_i]
            pct = ((ki - start_idx) / active_span) * 92.0
            tx = start_x + col * pitch + offset
            ty = start_y + row * pitch + offset
            kf_lines.append(f"{pct:.2f}% {{ transform: translate({tx:.1f}px, {ty:.1f}px); opacity: {s_op}; }}")
        end_col, end_row = path[-1]
        end_tx = start_x + end_col * pitch + offset
        end_ty = start_y + end_row * pitch + offset
        kf_lines.append(f"96% {{ transform: translate({end_tx:.1f}px, {end_ty:.1f}px); opacity: 0; }}")
        st_col, st_row = path[max(0, start_idx - s_idx)]
        st_tx = start_x + st_col * pitch + offset
        st_ty = start_y + st_row * pitch + offset
        kf_lines.append(f"98% {{ transform: translate({st_tx:.1f}px, {st_ty:.1f}px); opacity: 0; }}")
        kf_lines.append(f"100% {{ transform: translate({st_tx:.1f}px, {st_ty:.1f}px); opacity: {s_op}; }}")

        snake_css.append(
            f"@keyframes snk_{s_idx} {{ {' '.join(kf_lines)} }}"
            f".snk-{s_idx} {{ animation: snk_{s_idx} {duration}s linear infinite; }}"
        )
        # Render tail first so head sits on top
        snake_rects.insert(
            0,
            f'<rect class="snk-{s_idx}" x="0" y="0" width="{s_size:.1f}" height="{s_size:.1f}" rx="{s_rx:.1f}" fill="{s_color}"/>',
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="214" viewBox="0 0 1120 214" role="img" aria-label="Pranjal3125 Live Cyberpunk Contribution Snake">
  <defs>
    <linearGradient id="snkTitle" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#00F0FF"/>
      <stop offset="50%" stop-color="#A855F7"/>
      <stop offset="100%" stop-color="#FF2E97"/>
    </linearGradient>
    <style>
      {"".join(eat_css)}
      {"".join(snake_css)}
    </style>
  </defs>

  <!-- Transparent Borderless Header -->
  <text x="{start_x:.1f}" y="28" fill="url(#snkTitle)" font-family="{MONO}" font-size="12.5" font-weight="800" letter-spacing="1.8">CYBERPUNK CONTRIBUTION SNAKE // LIVE COMMIT GRID</text>
  <text x="{1120.0 - start_x:.1f}" y="28" text-anchor="end" fill="#64748B" font-family="{MONO}" font-size="11.5" font-weight="600">{total} COMMITS CONSUMED · LOOPING LIVE</text>

  <!-- 53x7 Real Contribution Grid -->
  {"".join(cell_rects)}

  <!-- Glowing Multi-Segment Cyberpunk Snake -->
  {"".join(snake_rects)}

  <!-- Subtle Bottom Neon Accent Line -->
  <line x1="{start_x:.1f}" y1="196" x2="{1120.0 - start_x:.1f}" y2="196" stroke="url(#snkTitle)" stroke-opacity="0.35" stroke-width="1.2"/>
</svg>'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", default="Pranjal3125")
    parser.add_argument("--input", default=None, help="Optional local GraphQL JSON output path")
    args = parser.parse_args()

    cal = load_calendar(args.user, args.input)
    total, grid = calendar_to_grid(cal)

    skyline_svg = generate_3d_isometric_skyline(total, grid)
    (ASSETS_DIR / "contrib-3d-cyberpunk.svg").write_text(skyline_svg.strip() + "\n", encoding="utf-8")
    print(f"Wrote contrib-3d-cyberpunk.svg ({len(skyline_svg.encode('utf-8'))} bytes)")

    snake_svg = generate_cyberpunk_snake(total, grid)
    (ASSETS_DIR / "contrib-snake-cyberpunk.svg").write_text(snake_svg.strip() + "\n", encoding="utf-8")
    print(f"Wrote contrib-snake-cyberpunk.svg ({len(snake_svg.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
