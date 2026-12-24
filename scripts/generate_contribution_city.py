#!/usr/bin/env python3
"""Generate Aman Undirwade's animated 3D GitHub contribution city."""

import html
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "aman-undirwade")
TOKEN = os.environ.get("GITHUB_TOKEN")
API = "https://api.github.com/graphql"
OUTPUT = Path("assets/city.svg")

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
          }
        }
      }
    }
  }
}
"""

# Charcoal, violet and electric-lime colours from the profile README.
PALETTE = [
    ("#252936", "#1D222D", "#171B25"),
    ("#46405F", "#37324D", "#2E2943"),
    ("#6658A2", "#514784", "#443B70"),
    ("#8E76FF", "#705DCE", "#5B4CB0"),
    ("#B6FF4A", "#8AC338", "#6B992C"),
]
LEVELS = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}


def fetch_calendar(year):
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is missing")

    now = datetime.now(timezone.utc)
    start = datetime(year, 1, 1, tzinfo=timezone.utc)
    end = (
        now
        if year == now.year
        else datetime(year + 1, 1, 1, tzinfo=timezone.utc) - timedelta(seconds=1)
    )
    variables = {
        "login": USERNAME,
        "from": start.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "to": end.isoformat(timespec="seconds").replace("+00:00", "Z"),
    }
    body = json.dumps({"query": QUERY, "variables": variables}).encode()
    request = urllib.request.Request(
        API,
        data=body,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "aman-undirwade-contribution-city",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {error.code}: {details[:700]}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Could not reach GitHub GraphQL: {error}") from error

    if payload.get("errors"):
        messages = "; ".join(item.get("message", "GraphQL error") for item in payload["errors"])
        raise RuntimeError(f"GitHub GraphQL error: {messages}")

    user = (payload.get("data") or {}).get("user")
    if not user:
        raise RuntimeError(f"GitHub user @{USERNAME} was not found")
    calendar = user["contributionsCollection"]["contributionCalendar"]
    if not calendar.get("weeks"):
        raise RuntimeError(f"GitHub returned an empty contribution calendar for {year}")
    return calendar

def scale_count(value):
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}M"
    if value >= 10_000:
        return f"{value / 1_000:.1f}K"
    if value >= 1_000:
        return f"{value / 1_000:.2f}K"
    return f"{value:,}"


def points(coords):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)


def render_day(week_index, day_index, day, max_count):
    """Render one contribution day as an isometric, window-lit city tower."""
    count = int(day.get("contributionCount") or 0)
    level = LEVELS.get(str(day.get("contributionLevel") or "NONE"), 0)
    if count and level == 0:
        ratio = count / max(1, max_count)
        level = 1 if ratio < .2 else 2 if ratio < .4 else 3 if ratio < .7 else 4

    # Preserve the existing 52 x 7 calendar projection and ground-plane layout.
    x = 500 + week_index * 11.3 - day_index * 11.3
    base_y = 168 + week_index * 4.15 + day_index * 4.15
    width = 19.5
    depth = 10.0

    # A quiet day gets a low block; active days become progressively taller towers.
    height = 3.2 if count == 0 else 11.0 + 66.0 * (count / max(1, max_count)) ** 0.68
    # Profile palette: electric-lime roofs, charcoal fronts, olive side faces.
    roof_color = "#B6FF4A" if count else "#263B2A"
    roof_opacity = [".18", ".38", ".58", ".78", "1.0"][level]
    left_color = "#10151E"
    right_color = "#263B2A"

    # Isometric roof and the two visible building faces.
    roof = [
        (x, base_y - height),
        (x + width / 2, base_y - height - depth / 2),
        (x + width, base_y - height),
        (x + width / 2, base_y - height + depth / 2),
    ]
    left_face = [
        roof[0], roof[3],
        (x + width / 2, base_y + depth / 2),
        (x, base_y),
    ]
    right_face = [
        roof[3], roof[2],
        (x + width, base_y),
        (x + width / 2, base_y + depth / 2),
    ]

    delay = min(3.0, (week_index + day_index) * .045)
    opacity = ".24" if count == 0 else ".99"
    label = html.escape(f"{day.get('date', '')}: {count} contributions")

    parts = [
        f'<g class="cell" style="animation-delay:{delay:.3f}s" opacity="{opacity}">',
        f'<title>{label}</title>',
        # Charcoal front and dark-olive side, edged with restrained lime and violet.
        f'<polygon points="{points(left_face)}" fill="{left_color}" stroke="#263B2A" stroke-opacity=".72" stroke-width=".55"/>',
        f'<polygon points="{points(right_face)}" fill="{right_color}" stroke="#8E76FF" stroke-opacity=".22" stroke-width=".55"/>',
    ]

    # Small cyan/blue windows follow the perspective of each isometric face.
    if count > 0:
        floor_step = 8.2
        floors = max(1, int((height - 5.0) / floor_step))
        window_opacity = .62 + level * .08
        for floor in range(floors):
            vertical = 3.7 + floor * floor_step
            for column in range(2):
                along = .19 + column * .43
                window_width = 2.15
                window_height = 3.0
                window_color = "#D9FF91"

                # Left facade: its horizontal edges slope down toward the right.
                wx = x + along * (width / 2)
                wy = base_y - height + along * (depth / 2) + vertical
                slope = window_width * depth / width
                left_window = [
                    (wx, wy),
                    (wx + window_width, wy + slope),
                    (wx + window_width, wy + slope + window_height),
                    (wx, wy + window_height),
                ]
                parts.append(
                    f'<polygon points="{points(left_window)}" fill="{window_color}" opacity="{window_opacity:.2f}"/>'
                )

                # Right facade: the perspective slopes in the opposite direction.
                rx = x + width / 2 + along * (width / 2)
                ry = base_y - height + depth / 2 - along * (depth / 2) + vertical
                right_window = [
                    (rx, ry),
                    (rx + window_width, ry - slope),
                    (rx + window_width, ry - slope + window_height),
                    (rx, ry + window_height),
                ]
                parts.append(
                    f'<polygon points="{points(right_window)}" fill="{window_color}" opacity="{max(.55, window_opacity - .06):.2f}"/>'
                )

    # The roof is drawn last so its electric-lime surface stays crisp.
    roof_outline = points(roof)
    parts.append(
        f'<polygon points="{roof_outline}" fill="{roof_color}" opacity="{roof_opacity}" stroke="#B6FF4A" stroke-opacity=".72" stroke-width=".7"/>'
    )
    parts.append(
        f'<path d="M{x + width / 2:.1f},{base_y - height - depth / 2:.1f} '
        f'L{x + width:.1f},{base_y - height:.1f} '
        f'L{x + width / 2:.1f},{base_y - height + depth / 2:.1f} Z" '
        f'fill="#8E76FF" opacity=".12"/>'
    )
    parts.append('</g>')
    return "".join(parts)

def build_svg(calendar, year):
    weeks = calendar["weeks"]
    days = [
        (week_index, day_index, day)
        for week_index, week in enumerate(weeks)
        for day_index, day in enumerate(week.get("contributionDays", []))
    ]
    counts = [int(day.get("contributionCount") or 0) for _, _, day in days]
    total = int(calendar.get("totalContributions") or sum(counts))
    active_days = sum(1 for count in counts if count > 0)
    peak_day = max(counts, default=0)
    max_count = max(counts, default=1)
    dates = [str(day.get("date")) for _, _, day in days if day.get("date")]
    period = f"{dates[0]}  —  {dates[-1]}" if dates else "GITHUB CONTRIBUTION CALENDAR"

    cells = "\n".join(
        render_day(week_index, day_index, day, max_count)
        for week_index, day_index, day in sorted(days, key=lambda item: (item[0] + item[1], item[0]))
    )
    username = html.escape(USERNAME, quote=True)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="428" viewBox="0 72 1200 428" role="img" aria-labelledby="title description">
  <title id="title">{username} — {year} GitHub Contribution City</title>
  <desc id="description">An animated isometric contribution skyline for {year}, generated from GitHub contribution activity.</desc>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0C1018"/><stop offset=".62" stop-color="#090B10"/><stop offset="1" stop-color="#131222"/></linearGradient>
    <radialGradient id="limeGlow"><stop offset="0" stop-color="#B6FF4A" stop-opacity=".16"/><stop offset="1" stop-color="#B6FF4A" stop-opacity="0"/></radialGradient>
    <radialGradient id="violetGlow"><stop offset="0" stop-color="#8E76FF" stop-opacity=".2"/><stop offset="1" stop-color="#8E76FF" stop-opacity="0"/></radialGradient>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#252936" stroke-width=".8" opacity=".58"/></pattern>
    <linearGradient id="scan" x1="0" x2="1"><stop offset="0" stop-color="#B6FF4A" stop-opacity="0"/><stop offset=".5" stop-color="#B6FF4A" stop-opacity=".8"/><stop offset="1" stop-color="#8E76FF" stop-opacity="0"/></linearGradient>
  </defs>
  <style>
    /* Each voxel compresses against the ground plane, then rises from its base. */
    .cell {{ transform-box:fill-box; transform-origin:50% 100%; animation:rise 1100ms cubic-bezier(.16,.82,.24,1) both; }}
    @keyframes rise {{
      0% {{ transform:translateY(16px) scaleY(.015); }}
      78% {{ transform:translateY(-2px) scaleY(1.035); }}
      100% {{ transform:translateY(0) scaleY(1); }}
    }}
    .pulse {{ animation:pulse 3.6s ease-in-out infinite; }}
    @keyframes pulse {{ 0%,100% {{ opacity:.28; }} 50% {{ opacity:.9; }} }}
    .scanline {{ animation:scan 7s ease-in-out infinite; }}
    @keyframes scan {{ 0%,100% {{ transform:translateX(-30px); opacity:.18; }} 50% {{ transform:translateX(40px); opacity:.65; }} }}
    @media (prefers-reduced-motion: reduce) {{ .cell,.pulse,.scanline {{ animation:none !important; }} }}
  </style>
  <rect y="72" width="1200" height="428" rx="22" fill="url(#bg)"/>
  <rect y="72" width="1200" height="428" rx="22" fill="url(#grid)"/>
  <circle cx="880" cy="210" r="390" fill="url(#limeGlow)"/>
  <circle cx="1080" cy="90" r="300" fill="url(#violetGlow)"/>
  <path d="M40 90H1160M40 452H1160" stroke="#343947" stroke-width="1" opacity=".75"/>
  <path d="M44 72V478M1156 72V478" stroke="#343947" stroke-dasharray="2 8" opacity=".75"/>
  <text x="56" y="113" fill="#F4F5F7" font-family="Arial,Helvetica,sans-serif" font-size="37" font-weight="800" letter-spacing="-1.2">CONTRIBUTION</text>
  <text x="1144" y="113" text-anchor="end" fill="#858B9A" font-family="monospace" font-size="11" letter-spacing="1.4">{year}</text>
  <text x="56" y="163" fill="#B6FF4A" font-family="Arial,Helvetica,sans-serif" font-size="54" font-weight="800" letter-spacing="-2">CITY.</text>
  <text x="58" y="229" fill="#F4F5F7" font-family="Arial,Helvetica,sans-serif" font-size="48" font-weight="800">{scale_count(total)}</text>
  <text x="60" y="254" fill="#A7ADBA" font-family="monospace" font-size="13" letter-spacing="1.5">CONTRIBUTIONS</text>
  <path d="M58 278H288" stroke="#343947"/>
  <text x="58" y="311" fill="#B6FF4A" font-family="monospace" font-size="14" font-weight="700" letter-spacing="1.2">{active_days:,} ACTIVE DAYS</text>
  <text x="58" y="339" fill="#8E76FF" font-family="monospace" font-size="12.5" font-weight="700" letter-spacing="1.0">PEAK DAY  /  {peak_day:,} CONTRIBUTIONS</text>
  <g transform="translate(-158 -61) scale(1.20)">
    {cells}
  </g>
  <path class="scanline" d="M405 190H1135" stroke="url(#scan)" stroke-width="1.2" opacity=".35"/>
  <circle class="pulse" cx="1038" cy="234" r="4" fill="#B6FF4A"/>
  <text x="56" y="474" fill="#B6FF4A" font-family="monospace" font-size="13" letter-spacing="1.3">@{username}</text>
</svg>
'''


def update_readme_year_selector(years, cache_version):
    """Keep a compact year selector and one city image in the README."""
    readme_path = Path("README.md")
    content = readme_path.read_text(encoding="utf-8")
    start_marker = "<!-- contribution-city-years:start -->"
    end_marker = "<!-- contribution-city-years:end -->"
    if start_marker not in content or end_marker not in content:
        raise RuntimeError("README contribution-city-years markers are missing")

    buttons = []
    for index, year in enumerate(years):
        current = index == 0
        state = "CURRENT" if current else "VIEW"
        badge_color = "B6FF4A" if current else "343947"
        badge = (
            f"https://img.shields.io/badge/{year}-{state}-{badge_color}"
            f"?style=flat-square&labelColor=090B10"
        )
        target = f"https://github.com/{USERNAME}/{USERNAME}/blob/main/assets/city-{year}.svg"
        buttons.append(
            f'<a href="{target}"><img src="{badge}" '
            f'alt="View {year} contribution city" /></a>'
        )

    image_url = (
        f"https://raw.githubusercontent.com/{USERNAME}/{USERNAME}/main/"
        f"assets/city-{years[0]}.svg?v={cache_version}"
    )
    button_html = "\\n  &nbsp;\\n  ".join(buttons)
    replacement = (
        start_marker + "\\n"
        '<p align="center">\\n'
        '  <strong>SELECT YEAR</strong>\\n'
        '  &nbsp;·&nbsp;\\n'
        f'  {button_html}\\n'
        '</p>\\n'
        '<div align="center">\\n'
        f'  <img src="{image_url}" alt="{html.escape(USERNAME)} {years[0]} GitHub contribution city" width="100%" />\\n'
        '</div>\\n'
        + end_marker
    )
    start = content.index(start_marker)
    end = content.index(end_marker, start) + len(end_marker)
    readme_path.write_text(content[:start] + replacement + content[end:], encoding="utf-8")


def main():
    today = datetime.now(timezone.utc).date()
    years = [today.year - offset for offset in range(3)]
    cache_version = today.strftime("%Y%m%d")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    for index, year in enumerate(years):
        calendar = fetch_calendar(year)
        svg = build_svg(calendar, year)
        year_output = Path(f"assets/city-{year}.svg")
        year_output.write_text(svg, encoding="utf-8")
        if index == 0:
            OUTPUT.write_text(svg, encoding="utf-8")
        print(f"Updated @{USERNAME} / {year}: {calendar['totalContributions']} contributions")

    update_readme_year_selector(years, cache_version)
    print(f"Updated README year selector: {', '.join(str(year) for year in years)}")

if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
