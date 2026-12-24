#!/usr/bin/env python3
"""Render the current GitHub avatar as an animated terminal-style ASCII portrait."""

import html
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

try:
    from PIL import Image, ImageEnhance, ImageOps
except ImportError as exc:
    raise SystemExit("Pillow is required. Install it with: python -m pip install Pillow") from exc

USERNAME = os.environ.get("GITHUB_USERNAME", "aman-undirwade")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUTPUT = Path("assets/ascii-portrait.svg")

WIDTH = 440
HEIGHT = 430
COLS = 130
ROWS = 70
RAMP = "  .,:;irsXA253hMHGS#9B&@"


def request_bytes(url, accept="application/json"):
    headers = {
        "User-Agent": "aman-undirwade-github-ascii-portrait",
        "Accept": accept,
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            return response.read(), response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {error.code} fetching {url}: {details[:400]}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Network error fetching {url}: {error}") from error


def get_avatar():
    payload, _ = request_bytes(
        f"https://api.github.com/users/{urllib.parse.quote(USERNAME)}"
    )
    user = json.loads(payload.decode("utf-8"))
    avatar_url = user.get("avatar_url")
    if not avatar_url:
        raise RuntimeError(f"GitHub did not return an avatar URL for @{USERNAME}")

    parts = urllib.parse.urlsplit(avatar_url)
    query = dict(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
    query["s"] = "460"
    avatar_url = urllib.parse.urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urllib.parse.urlencode(query), "")
    )
    image_bytes, content_type = request_bytes(avatar_url, "image/*")
    if not content_type.startswith("image/"):
        raise RuntimeError(f"GitHub avatar endpoint returned {content_type or 'unknown content'}")
    return image_bytes


def to_ascii(image_bytes):
    image = Image.open(BytesIO(image_bytes)).convert("RGB")
    image = ImageOps.fit(
        image,
        (COLS, ROWS),
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.43),
    )
    grayscale = ImageOps.grayscale(image)
    grayscale = ImageOps.autocontrast(grayscale, cutoff=1)
    grayscale = ImageEnhance.Contrast(grayscale).enhance(1.45)
    pixels = list(grayscale.getdata())

    lines = []
    ramp_last = len(RAMP) - 1
    for y in range(ROWS):
        line = []
        for x in range(COLS):
            # Dark details become dense characters; bright areas recede into the background.
            light = pixels[y * COLS + x]
            index = round((255 - light) / 255 * ramp_last)
            line.append(RAMP[index])
        lines.append("".join(line))
    return lines


def render_svg(lines):
    safe_user = html.escape(USERNAME, quote=True)
    title = f"{safe_user}@github: ~$ ./portrait.sh"
    whoami = "Aman Undirwade"
    accent = "#B6FF4A"
    text_color = "#D9FF91"
    muted = "#7C8795"
    border = "#263B2A"
    art_x = 20
    art_top = 55
    art_width = 400
    row_height = 4.55
    font_size = 5.1
    row_duration = 0.25
    stagger = 0.035

    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" role="img" aria-labelledby="title description">',
        f'<title id="title">{safe_user} ASCII portrait</title>',
        '<desc id="description">A terminal-style animated ASCII rendering of the GitHub profile avatar, in electric lime on a charcoal background.</desc>',
        '<defs>',
        '<linearGradient id="terminal-bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#090D0B"/><stop offset="1" stop-color="#050807"/></linearGradient>',
        '<linearGradient id="terminal-glow" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#B6FF4A" stop-opacity=".08"/><stop offset=".52" stop-color="#B6FF4A" stop-opacity="0"/><stop offset="1" stop-color="#8E76FF" stop-opacity=".08"/></linearGradient>',
        '</defs>',
        '<style>',
        '.cursor { animation:blink 1s steps(2,start) infinite; }',
        '@keyframes blink { to { opacity:0; } }',
        '@media (prefers-reduced-motion: reduce) { .cursor { animation:none; } }',
        '</style>',
        '<rect x="1" y="1" width="438" height="428" rx="13" fill="url(#terminal-bg)" stroke="#263B2A" stroke-width="1.5"/>',
        '<rect x="2" y="2" width="436" height="426" rx="12" fill="url(#terminal-glow)"/>',
        '<path d="M2 42H438" stroke="#263B2A" stroke-width="1"/>',
        '<circle cx="20" cy="22" r="5" fill="#FF5F56"/>',
        '<circle cx="38" cy="22" r="5" fill="#FFBD2E"/>',
        '<circle cx="56" cy="22" r="5" fill="#27C93F"/>',
        f'<text x="220" y="26" text-anchor="middle" fill="{muted}" font-family="monospace" font-size="11">{html.escape(title)}</text>',
        f'<text x="418" y="26" text-anchor="end" fill="{accent}" font-family="monospace" font-size="8" letter-spacing="1">ASCII / 001</text>',
        '<g opacity=".18"><path d="M14 48H426M14 379H426" stroke="#B6FF4A" stroke-width=".5"/></g>',
    ]

    for row_index, line in enumerate(lines):
        y = art_top + row_index * row_height
        delay = row_index * stagger
        safe_line = html.escape(line, quote=False)
        clip_id = f"portrait-row-{row_index}"
        parts.append(
            f'<clipPath id="{clip_id}"><rect x="{art_x}" y="{y - 4.4:.2f}" '
            f'width="0" height="{row_height + .5:.2f}">'
            f'<animate attributeName="width" from="0" to="{art_width}" '
            f'begin="{delay:.3f}s" dur="{row_duration:.2f}s" fill="freeze"/>'
            f'</rect></clipPath>'
        )
        parts.append(
            f'<g clip-path="url(#{clip_id})">'
            f'<text xml:space="preserve" x="{art_x}" y="{y:.2f}" '
            f'fill="{text_color}" font-family="monospace" font-size="{font_size}" '
            f'textLength="{art_width}" lengthAdjust="spacingAndGlyphs">{safe_line}</text>'
            f'</g>'
        )

    footer_y = 400
    parts.extend([
        f'<path d="M2 {footer_y - 14}H438" stroke="{border}" stroke-width="1"/>',
        f'<text x="20" y="{footer_y + 5}" fill="{muted}" font-family="monospace" font-size="10">{safe_user}@github:~$ whoami</text>',
        f'<text x="205" y="{footer_y + 5}" fill="{accent}" font-family="monospace" font-size="10">{html.escape(whoami)}</text>',
        f'<rect class="cursor" x="305" y="{footer_y - 5}" width="6" height="11" fill="{accent}"/>',
        f'<text x="420" y="419" text-anchor="end" fill="{muted}" font-family="monospace" font-size="7" letter-spacing="1">PROFILE AVATAR / ASCII RENDER</text>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"


def main():
    image_bytes = get_avatar()
    lines = to_ascii(image_bytes)
    svg = render_svg(lines)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")
    print(f"Generated {OUTPUT} from @{USERNAME}'s current GitHub avatar ({COLS} x {ROWS} characters).")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"WARNING: ASCII portrait was not refreshed: {error}", file=sys.stderr)
        # Keep this optional artwork from blocking the contribution-city refresh.
        sys.exit(0)
