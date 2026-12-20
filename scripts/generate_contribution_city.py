#!/usr/bin/env python3
"""Generate Aman Undirwade's animated 3D GitHub contribution city."""

import html
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "aman-undirwade")
TOKEN = os.environ.get("GITHUB_TOKEN")
API = "https://api.github.com/graphql"
OUTPUT = Path("assets/city.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    contributionsCollection {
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


def fetch_calendar():
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN is missing")
    body = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode()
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
        raise RuntimeError("GitHub returned an empty calendar; keeping the previous SVG")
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
    roof_colors = ["#15243A", "#174A80", "#1D69B5", "#168FC7", "#24D9F4"]
    roof_color = roof_colors[level]
    left_color = "#071322" if count else "#101A29"
    right_color = "#0A1D35" if count else "#131D2D"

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
        # Deep navy building walls with a subtle blue edge.
        f'<polygon points="{points(left_face)}" fill="{left_color}" stroke="#153654" stroke-opacity=".65" stroke-width=".55"/>',
        f'<polygon points="{points(right_face)}" fill="{right_color}" stroke="#1D4770" stroke-opacity=".7" stroke-width=".55"/>',
    ]

    # Small cyan/blue windows follow the perspective of each isometric face.
    if count > 0:
        floor_step = 8.2
        floors = max(1, int((height - 5.0) / floor_step))
        window_colors = ["#167BC4", "#23BDEB", "#51E9F7", "#2A8DFF"]
        for floor in range(floors):
            vertical = 3.7 + floor * floor_step
            for column in range(2):
                along = .19 + column * .43
                window_width = 2.15
                window_height = 3.0
                color_index = (week_index * 3 + day_index + floor + column) % len(window_colors)
                window_color = window_colors[color_index]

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
                    f'<polygon points="{points(left_window)}" fill="{window_color}" opacity=".94"/>'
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
                    f'<polygon points="{points(right_window)}" fill="{window_color}" opacity=".9"/>'
                )

    # The roof is drawn last so its crisp cyan/blue top plane stays clean.
    roof_outline = points(roof)
    parts.append(
        f'<polygon points="{roof_outline}" fill="{roof_color}" stroke="#45DDF5" stroke-opacity=".62" stroke-width=".7"/>'
    )
    parts.append(
        f'<path d="M{x + width / 2:.1f},{base_y - height - depth / 2:.1f} '
        f'L{x + width:.1f},{base_y - height:.1f} '
        f'L{x + width / 2:.1f},{base_y - height + depth / 2:.1f} Z" '
        f'fill="#63E8F6" opacity=".12"/>'
    )
    parts.append('</g>')
    return "".join(parts)

def build_svg(calendar):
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
<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="500" viewBox="0 0 1200 500" role="img" aria-labelledby="title description">
  <title id="title">{username} — Live GitHub Contribution City</title>
  <desc id="description">An animated isometric contribution skyline in charcoal, electric lime and violet. Each building represents one day in the GitHub contribution calendar; taller buildings mean more contributions.</desc>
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
  <rect width="1200" height="500" rx="22" fill="url(#bg)"/>
  <rect width="1200" height="500" rx="22" fill="url(#grid)"/>
  <circle cx="880" cy="210" r="390" fill="url(#limeGlow)"/>
  <circle cx="1080" cy="90" r="300" fill="url(#violetGlow)"/>
  <path d="M40 90H1160M40 452H1160" stroke="#343947" stroke-width="1" opacity=".75"/>
  <path d="M44 22V478M1156 22V478" stroke="#343947" stroke-dasharray="2 8" opacity=".75"/>
  <text x="56" y="56" fill="#B6FF4A" font-family="monospace" font-size="12" font-weight="700" letter-spacing="2.4">FIELD NOTE / 002</text>
  <text x="56" y="113" fill="#F4F5F7" font-family="Arial,Helvetica,sans-serif" font-size="37" font-weight="800" letter-spacing="-1.2">CONTRIBUTION</text>
  <text x="56" y="163" fill="#B6FF4A" font-family="Arial,Helvetica,sans-serif" font-size="54" font-weight="800" letter-spacing="-2">CITY.</text>
  <text x="58" y="229" fill="#F4F5F7" font-family="Arial,Helvetica,sans-serif" font-size="48" font-weight="800">{scale_count(total)}</text>
  <text x="60" y="254" fill="#A7ADBA" font-family="monospace" font-size="11" letter-spacing="1.7">CONTRIBUTIONS</text>
  <path d="M58 278H288" stroke="#343947"/>
  <text x="58" y="311" fill="#B6FF4A" font-family="monospace" font-size="12" font-weight="700" letter-spacing="1.3">{active_days:,} ACTIVE DAYS</text>
  <text x="58" y="339" fill="#8E76FF" font-family="monospace" font-size="11" font-weight="700" letter-spacing="1.1">PEAK DAY  /  {peak_day:,} CONTRIBUTIONS</text>
  <text x="58" y="389" fill="#CAD0DC" font-family="Arial,Helvetica,sans-serif" font-size="13">Every building is one day.</text>
  <text x="58" y="410" fill="#858B9A" font-family="Arial,Helvetica,sans-serif" font-size="12">Height follows contribution volume.</text>
  <path d="M435 430L1088 430L1150 402L497 402Z" fill="#1D222D" opacity=".34" stroke="#8E76FF" stroke-opacity=".17"/>
  {cells}
  <path class="scanline" d="M405 190H1135" stroke="url(#scan)" stroke-width="1.2" opacity=".35"/>
  <circle class="pulse" cx="1116" cy="74" r="4" fill="#B6FF4A"/>
  <text x="56" y="474" fill="#B6FF4A" font-family="monospace" font-size="11" letter-spacing="1.5">@{username}</text>
  <text x="1144" y="474" text-anchor="end" fill="#858B9A" font-family="monospace" font-size="10" letter-spacing="1.2">{html.escape(period, quote=True)}  /  SYNCED FROM GITHUB</text>
</svg>
'''


def main():
    calendar = fetch_calendar()
    svg = build_svg(calendar)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")
    print(f"Updated @{USERNAME}: {calendar['totalContributions']} contributions")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
