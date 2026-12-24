#!/usr/bin/env python3
"""Render the uploaded portrait photo as an animated terminal-style ASCII portrait."""

import html
import json
import os
import sys
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "aman-undirwade")
SOURCE = Path("assets/aman-portrait-ascii.json")
OUTPUT = Path("assets/ascii-portrait.svg")

WIDTH = 440
HEIGHT = 430
COLS = 130
ROWS = 70
RAMP = "  .,:;irsXA253hMHGS#9B&@"


def load_ascii_lines():
    """Read the ASCII image map converted from the portrait uploaded by Aman."""
    if not SOURCE.exists():
        raise RuntimeError(f"Uploaded portrait character map is missing: {SOURCE}")
    try:
        lines = json.loads(SOURCE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Could not read the uploaded portrait map: {error}") from error

    if not isinstance(lines, list) or len(lines) != ROWS:
        raise RuntimeError(f"Expected {ROWS} portrait rows; received {len(lines) if isinstance(lines, list) else 'invalid data'}")

    normalized = []
    for line in lines:
        if not isinstance(line, str):
            raise RuntimeError("Portrait character map contains a non-text row")
        normalized.append(line[:COLS].ljust(COLS))
    return normalized

def render_svg(lines):
    safe_user = html.escape(USERNAME, quote=True)
    width, height = 1000, 700
    # The uploaded ASCII map contains generous transparent/blank side margins.
    # Crop those once so the portrait occupies a much larger, clearer area.
    active_columns = [
        index
        for line in lines
        for index, character in enumerate(line)
        if character != " "
    ]
    if not active_columns:
        raise RuntimeError("The uploaded ASCII portrait map contains no visible characters")
    left = max(0, min(active_columns) - 2)
    right = min(len(lines[0]), max(active_columns) + 3)
    cropped_lines = [line[left:right].ljust(right - left) for line in lines]

    # Upsample the source character map with bilinear interpolation. The original
    # uploaded map has only 50 active columns; rendering those directly stretches
    # each glyph and makes facial features look blocky. A denser 3x-by-2x grid
    # produces smaller, smoother glyphs while retaining the source's tonal detail.
    ramp_index = {character: index for index, character in enumerate(RAMP)}
    ramp_max = len(RAMP) - 1
    source_h = len(cropped_lines)
    source_w = len(cropped_lines[0])
    target_w = source_w * 3
    target_h = source_h * 2
    source_values = [[ramp_index.get(character, 0) for character in line] for line in cropped_lines]

    def sample(x, y):
        x0, y0 = int(x), int(y)
        x1, y1 = min(source_w - 1, x0 + 1), min(source_h - 1, y0 + 1)
        dx, dy = x - x0, y - y0
        top = source_values[y0][x0] * (1 - dx) + source_values[y0][x1] * dx
        bottom = source_values[y1][x0] * (1 - dx) + source_values[y1][x1] * dx
        return round(top * (1 - dy) + bottom * dy)

    portrait_lines = []
    for y in range(target_h):
        source_y = y * (source_h - 1) / max(1, target_h - 1)
        portrait_lines.append("".join(
            RAMP[max(0, min(ramp_max, sample(x * (source_w - 1) / max(1, target_w - 1), source_y)))]
            for x in range(target_w)
        ))

    accent = "#B6FF4A"
    pale = "#D9FF91"
    violet = "#8E76FF"
    muted = "#84908A"
    white = "#E8F0E5"

    # A wide editorial terminal card: portrait on the left, readable profile
    # details on the right, and a large outlined name along the bottom.
    art_x = 38
    art_top = 100
    art_width = 450
    row_height = 3.05
    font_size = 4.0
    row_duration = 0.08
    row_stagger = 0.022

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        f'<title id="title">{safe_user} — animated ASCII portrait</title>',
        '<desc id="description">A large, clear ASCII portrait derived from the uploaded photograph, revealed one line at a time in electric lime and violet inside a terminal-style profile panel.</desc>',
        '<defs>',
        '<linearGradient id="panel-bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0A0E0C"/><stop offset=".58" stop-color="#080B0A"/><stop offset="1" stop-color="#101018"/></linearGradient>',
        '<linearGradient id="panel-border" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#B6FF4A"/><stop offset=".5" stop-color="#263B2A"/><stop offset="1" stop-color="#8E76FF"/></linearGradient>',
        '<linearGradient id="portrait-gradient" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B6FF4A"/><stop offset=".42" stop-color="#D9FF91"/><stop offset=".76" stop-color="#A7D77A"/><stop offset="1" stop-color="#8E76FF"/></linearGradient>',
        '<linearGradient id="name-gradient" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B6FF4A"/><stop offset=".5" stop-color="#D9FF91"/><stop offset="1" stop-color="#8E76FF"/></linearGradient>',
        '</defs>',
        '<style>',
        '.cursor { animation:blink 1s steps(2,start) infinite; }',
        '@keyframes blink { to { opacity:0; } }',
        '@media (prefers-reduced-motion: reduce) { .cursor { animation:none; } }',
        '</style>',
        f'<rect x="1.5" y="1.5" width="{width-3}" height="{height-3}" rx="18" fill="url(#panel-bg)" stroke="url(#panel-border)" stroke-width="2"/>',
        '<path d="M2 54H998" stroke="#263B2A" stroke-width="1"/>',
        '<circle cx="28" cy="28" r="6" fill="#FF5F56"/>',
        '<circle cx="49" cy="28" r="6" fill="#FFBD2E"/>',
        '<circle cx="70" cy="28" r="6" fill="#27C93F"/>',
        f'<text x="96" y="33" fill="{muted}" font-family="monospace" font-size="15">{safe_user}@github:~$ ./portrait.sh</text>',
        f'<text x="970" y="32" text-anchor="end" fill="{accent}" font-family="monospace" font-size="12" letter-spacing="2">ASCII / PROFILE 001</text>',
        # Portrait frame and a faint grid behind the character rendering.
        '<rect x="22" y="70" width="484" height="472" rx="12" fill="#070A08" stroke="#263B2A" stroke-width="1.2"/>',
        '<path d="M34 84H494M34 528H494" stroke="#263B2A" stroke-width=".7" opacity=".75"/>',
        '<text x="38" y="99" fill="#7C8795" font-family="monospace" font-size="9" letter-spacing="1.5">VISUAL ID / UPLOADED PORTRAIT</text>',
    ]

    for row_index, line in enumerate(portrait_lines):
        y = art_top + row_index * row_height
        delay = row_index * row_stagger
        safe_line = html.escape(line, quote=False)
        clip_id = f"portrait-line-{row_index}"
        parts.append(
            f'<clipPath id="{clip_id}"><rect x="{art_x}" y="{y - 5.0:.2f}" '
            f'width="0" height="{row_height + .4:.2f}">'
            f'<animate attributeName="width" from="0" to="{art_width}" '
            f'begin="{delay:.3f}s" dur="{row_duration:.3f}s" fill="freeze"/>'
            f'</rect></clipPath>'
        )
        parts.append(
            f'<g clip-path="url(#{clip_id})">'
            f'<text xml:space="preserve" x="{art_x}" y="{y:.2f}" '
            f'fill="url(#portrait-gradient)" font-family="monospace" '
            f'font-size="{font_size}" font-weight="600" '
            f'textLength="{art_width}" lengthAdjust="spacingAndGlyphs">{safe_line}</text>'
            f'</g>'
        )

    # Profile readout: only established, non-sensitive profile details.
    x_label, x_value = 558, 692
    parts.extend([
        f'<text x="{x_label}" y="111" fill="#8E76FF" font-family="monospace" font-size="20" font-weight="700">{safe_user}@github</text>',
        '<path d="M558 126H964" stroke="#343947" stroke-width="1"/>',
        f'<text x="{x_label}" y="170" fill="{accent}" font-family="monospace" font-size="19" font-weight="700">Name:</text>',
        f'<text x="{x_value}" y="170" fill="{white}" font-family="monospace" font-size="19">Aman Undirwade</text>',
        f'<text x="{x_label}" y="213" fill="{violet}" font-family="monospace" font-size="19" font-weight="700">Building:</text>',
        f'<text x="{x_value}" y="213" fill="{white}" font-family="monospace" font-size="19">Mantis Predict</text>',
        f'<text x="{x_label}" y="256" fill="{accent}" font-family="monospace" font-size="19" font-weight="700">Focus:</text>',
        f'<text x="{x_value}" y="256" fill="{white}" font-family="monospace" font-size="18">Business transformation</text>',
        f'<text x="{x_label}" y="299" fill="{violet}" font-family="monospace" font-size="19" font-weight="700">Explore:</text>',
        f'<text x="{x_value}" y="299" fill="{white}" font-family="monospace" font-size="18">Data · AI/ML · Automation</text>',
        f'<text x="{x_label}" y="367" fill="#8E76FF" font-family="monospace" font-size="18" font-weight="700">Contact</text>',
        '<path d="M640 361H964" stroke="#343947" stroke-width="1"/>',
        f'<text x="{x_label}" y="411" fill="{accent}" font-family="monospace" font-size="18" font-weight="700">Website:</text>',
        f'<text x="{x_value}" y="411" fill="{white}" font-family="monospace" font-size="17">mantispredict.com</text>',
        f'<text x="{x_label}" y="454" fill="{violet}" font-family="monospace" font-size="18" font-weight="700">GitHub:</text>',
        f'<text x="{x_value}" y="454" fill="{white}" font-family="monospace" font-size="17">github.com/aman-undirwade</text>',
        f'<text x="{x_label}" y="497" fill="{accent}" font-family="monospace" font-size="18" font-weight="700">LinkedIn:</text>',
        f'<text x="{x_value}" y="497" fill="{white}" font-family="monospace" font-size="17">linkedin.com/in/aman-undirwade</text>',
        '<path d="M24 566H976" stroke="#3A4142" stroke-width="1" stroke-dasharray="2 6"/>',
        '<text x="500" y="652" text-anchor="middle" fill="none" stroke="url(#name-gradient)" stroke-width="1.35" paint-order="stroke" font-family="Arial,Helvetica,sans-serif" font-size="72" font-weight="800" letter-spacing="4" textLength="875" lengthAdjust="spacingAndGlyphs">AMAN UNDIRWADE</text>',
        f'<text x="500" y="682" text-anchor="middle" fill="{muted}" font-family="monospace" font-size="10" letter-spacing="3">BUSINESS  ×  DATA  ×  TECHNOLOGY</text>',
        f'<text x="38" y="682" fill="{accent}" font-family="monospace" font-size="10">@{safe_user}</text>',
        f'<rect class="cursor" x="954" y="669" width="7" height="14" fill="{accent}"/>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"

def main():
    lines = load_ascii_lines()
    svg = render_svg(lines)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")
    print(f"Generated {OUTPUT} from the uploaded portrait map ({COLS} x {ROWS} characters).")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"WARNING: ASCII portrait was not refreshed: {error}", file=sys.stderr)
        # Keep this optional artwork from blocking the contribution-city refresh.
        sys.exit(0)
