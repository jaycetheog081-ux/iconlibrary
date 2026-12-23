#!/usr/bin/env python3
"""Build extra original icon themes for the Plug Icon Library.

Themes: Neon Grid, Sakura, Clay Pop, Pixel Arcade and Blueprint.
All artwork is generated from vectors/bitmaps in this script.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import tempfile
import zipfile

APPS = [
    ("com.apple.Maps", "Maps", "pin"),
    ("com.apple.Music", "Music", "music"),
    ("com.apple.mobileslideshow", "Photos", "flower"),
    ("com.apple.MobileSMS", "Messages", "bubble"),
    ("com.apple.calculator", "Calculator", "calc"),
    ("com.apple.mobilenotes", "Notes", "notes"),
    ("com.apple.mobiletimer", "Clock", "clock"),
    ("com.apple.camera", "Camera", "camera"),
    ("com.apple.mobilesafari", "Safari", "compass"),
    ("com.apple.weather", "Weather", "weather"),
    ("com.apple.mobilemail", "Mail", "mail"),
    ("com.apple.MobileAddressBook", "Contacts", "person"),
    ("com.apple.mobilephone", "Phone", "phone"),
    ("com.apple.mobilecal", "Calendar", "calendar"),
    ("com.apple.reminders", "Reminders", "check"),
    ("com.apple.Health", "Health", "heart"),
]

CLAY_PALETTE = [
    ("#FFE0E9", "#FF8FA8"), ("#E5F6FF", "#6FC7F5"), ("#EAFBE7", "#7EDC93"),
    ("#FFF4D8", "#FFBB5C"), ("#EFE6FF", "#A78BFA"), ("#E0FAF7", "#5EE2CF"),
]


def glyph(kind: str, fill: str = "#ffffff", stroke: str | None = None,
          stroke_width: float = 0, opacity: float = 1.0) -> str:
    """Simple, clean vector glyphs shared by the non-pixel themes."""
    def f(path: str, extra: str = "") -> str:
        base = f'fill="{fill}" fill-opacity="{opacity}"'
        if stroke:
            base = f'fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round"'
        return f'<path d="{path}" {base} {extra}/>'

    if kind == "pin":
        base = (f'fill="{fill}" fill-opacity="{opacity}"' if not stroke
                else f'fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linejoin="round"')
        hole = (f'<circle cx="128" cy="104" r="17" fill="{fill}" fill-opacity="{opacity}"/>' if not stroke
                else f'<circle cx="128" cy="104" r="17" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>')
        return f'<path d="M128 54c-27 0-49 22-49 49 0 37 49 91 49 91s49-54 49-91c0-27-22-49-49-49z" {base}/>' + hole
    if kind == "music":
        c = stroke if stroke else fill
        op = 1.0 if stroke else opacity
        return (f'<g fill="{c}" fill-opacity="{op}">'
                '<ellipse cx="94" cy="174" rx="26" ry="19" transform="rotate(-18 94 174)"/>'
                '<ellipse cx="170" cy="156" rx="26" ry="19" transform="rotate(-18 170 156)"/>'
                '<path d="M113 84l86-18v102c0 4-4 8-10 9v-76l-64 14v77c0 4-4 8-10 9V98z"/></g>')
    if kind == "flower":
        petals = []
        for i in range(6):
            if stroke:
                petals.append(f'<ellipse cx="128" cy="76" rx="27" ry="47" transform="rotate({i*60} 128 128)" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>')
            else:
                petals.append(f'<ellipse cx="128" cy="76" rx="27" ry="47" fill="{fill}" fill-opacity="{opacity*0.9:.2f}" transform="rotate({i*60} 128 128)"/>')
        center = (f'<circle cx="128" cy="128" r="23" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
                  if stroke else f'<circle cx="128" cy="128" r="23" fill="{fill}" fill-opacity="{opacity}"/>')
        return "".join(petals) + center
    if kind == "bubble":
        return f("M56 78c0-20 16-36 36-36h72c20 0 36 16 36 36v50c0 20-16 36-36 36h-39l-35 32 5-32H92c-20 0-36-16-36-36z")
    if kind == "calc":
        body = f'<rect x="68" y="46" width="120" height="164" rx="24" fill="{fill}" fill-opacity="{opacity}"/>'
        if stroke:
            body = f'<rect x="68" y="46" width="120" height="164" rx="24" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
        screen = (f'<rect x="86" y="66" width="84" height="28" rx="8" fill="#ffffff" fill-opacity="0.85"/>'
                  if not stroke else f'<rect x="86" y="66" width="84" height="28" rx="8" fill="none" stroke="{stroke}" stroke-width="{stroke_width-2}"/>')
        dots_list = []
        for i in range(4):
            cx = 102 + (i % 2) * 52
            cy = 122 + (i // 2) * 30
            if stroke:
                dots_list.append(f'<circle cx="{cx}" cy="{cy}" r="11" fill="none" stroke="{stroke}" stroke-width="{max(3, stroke_width - 2)}"/>')
            else:
                dots_list.append(f'<circle cx="{cx}" cy="{cy}" r="11" fill="#ffffff" fill-opacity="0.88"/>')
        dots = "".join(dots_list)
        return body + screen + dots
    if kind == "notes":
        body = f'<rect x="64" y="50" width="128" height="156" rx="20" fill="{fill}" fill-opacity="{opacity}"/>'
        if stroke:
            body = f'<rect x="64" y="50" width="128" height="156" rx="20" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
        lines = "".join(f'<path d="M90 {y}h76" fill="none" stroke="{"#ffffff" if not stroke else stroke}" stroke-width="{8 if not stroke else max(4, stroke_width-2)}" stroke-linecap="round" opacity="{0.75 if not stroke else 1}"/>' for y in (98, 128, 158))
        return body + lines
    if kind == "clock":
        if stroke:
            return (f'<circle cx="128" cy="128" r="76" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
                    f'<path d="M128 78v52l34 22" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round"/>')
        return (f'<circle cx="128" cy="128" r="76" fill="{fill}" fill-opacity="{opacity}"/>'
                f'<path d="M128 78v52l34 22" fill="none" stroke="currentColor" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "camera":
        if stroke:
            body = (f'<rect x="46" y="82" width="164" height="104" rx="24" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
                    f'<rect x="98" y="62" width="60" height="28" rx="10" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>')
            sw = max(4, stroke_width - 1)
            lens = (f'<circle cx="128" cy="134" r="38" fill="none" stroke="{stroke}" stroke-width="{sw}"/>'
                    f'<circle cx="128" cy="134" r="16" fill="none" stroke="{stroke}" stroke-width="{sw}"/>')
        else:
            body = (f'<rect x="46" y="82" width="164" height="104" rx="24" fill="{fill}" fill-opacity="{opacity}"/>'
                    f'<rect x="98" y="62" width="60" height="28" rx="10" fill="{fill}" fill-opacity="{opacity}"/>')
            lens = ('<circle cx="128" cy="134" r="38" fill="none" stroke="#ffffff" stroke-width="10"/>'
                    '<circle cx="128" cy="134" r="16" fill="#ffffff" fill-opacity="0.9"/>')
        return body + lens
    if kind == "compass":
        if stroke:
            return (f'<circle cx="128" cy="128" r="76" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
                    f'<path d="M128 66l18 62-18 62-18-62z" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linejoin="round"/>'
                    f'<circle cx="128" cy="128" r="7" fill="{stroke}"/>')
        return (f'<circle cx="128" cy="128" r="78" fill="{fill}" fill-opacity="{opacity}"/>'
                f'<path d="M128 68l17 60-17 60-17-60z" fill="currentColor" opacity="0.85"/>'
                f'<circle cx="128" cy="128" r="8" fill="{fill}"/>')
    if kind == "weather":
        sun = (f'<circle cx="98" cy="100" r="36" fill="{fill}" fill-opacity="{opacity}"/>'
               if not stroke else f'<circle cx="98" cy="100" r="36" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>')
        cloud = (f'<path d="M78 186c-20 0-36-14-36-32 0-17 13-30 30-32 7-26 30-43 56-43 31 0 55 22 58 52 18 4 30 18 30 35 0 21-18 37-41 37z" fill="{fill}" fill-opacity="{opacity}"/>'
                 if not stroke else f'<path d="M78 186c-20 0-36-14-36-32 0-17 13-30 30-32 7-26 30-43 56-43 31 0 55 22 58 52 18 4 30 18 30 35 0 21-18 37-41 37z" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linejoin="round"/>')
        return sun + cloud
    if kind == "mail":
        if stroke:
            return (f'<rect x="52" y="74" width="152" height="108" rx="18" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
                    f'<path d="M58 88l70 52 70-52" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round"/>')
        return (f'<rect x="52" y="74" width="152" height="108" rx="18" fill="{fill}" fill-opacity="{opacity}"/>'
                f'<path d="M60 90l68 50 68-50" fill="none" stroke="currentColor" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "person":
        if stroke:
            return (f'<circle cx="128" cy="100" r="36" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
                    f'<path d="M62 202c4-41 31-64 66-64s62 23 66 64" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round"/>')
        return (f'<circle cx="128" cy="100" r="36" fill="{fill}" fill-opacity="{opacity}"/>'
                f'<path d="M62 202c4-41 31-64 66-64s62 23 66 64z" fill="{fill}" fill-opacity="{opacity}"/>')
    if kind == "phone":
        if stroke:
            return f'<path d="M84 58c16-4 30 4 37 20l12 27c4 10 1 20-7 28l-14 13c14 24 34 44 58 58l13-14c8-8 18-11 28-7l27 12c16 7 24 21 20 37-6 24-30 36-54 32-55-9-131-85-140-140-4-24 8-48 32-54z" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linejoin="round"/>'
        return f'<path d="M84 58c16-4 30 4 37 20l12 27c4 10 1 20-7 28l-14 13c14 24 34 44 58 58l13-14c8-8 18-11 28-7l27 12c16 7 24 21 20 37-6 24-30 36-54 32-55-9-131-85-140-140-4-24 8-48 32-54z" fill="{fill}" fill-opacity="{opacity}"/>'
    if kind == "calendar":
        if stroke:
            return (f'<rect x="60" y="64" width="136" height="150" rx="18" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/>'
                    f'<path d="M60 104h136M92 48v34M164 48v34" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round"/>'
                    f'<path d="M88 136h80M88 168h58" fill="none" stroke="{stroke}" stroke-width="{max(4,stroke_width-2)}" stroke-linecap="round"/>')
        return (f'<rect x="60" y="64" width="136" height="150" rx="18" fill="{fill}" fill-opacity="{opacity}"/>'
                f'<path d="M60 104h136" stroke="currentColor" stroke-width="12" opacity="0.35"/>'
                f'<path d="M88 136h80M88 168h58" stroke="currentColor" stroke-width="10" stroke-linecap="round" opacity="0.75"/>'
                f'<rect x="88" y="42" width="14" height="40" rx="7" fill="{fill}" fill-opacity="{opacity}"/><rect x="154" y="42" width="14" height="40" rx="7" fill="{fill}" fill-opacity="{opacity}"/>')
    if kind == "check":
        rows = []
        for idx in range(3):
            y = 98 + idx * 32
            if stroke:
                rows.append(f'<circle cx="90" cy="{y}" r="14" fill="none" stroke="{stroke}" stroke-width="{stroke_width}"/><path d="M116 {y}h70" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round"/>')
            else:
                rows.append(f'<circle cx="90" cy="{y}" r="14" fill="{fill}" fill-opacity="{opacity}"/><path d="M116 {y}h70" stroke="{fill}" stroke-width="11" stroke-linecap="round" opacity="{opacity}"/>')
        return "".join(rows)
    if kind == "heart":
        if stroke:
            return f'<path d="M128 202C72 164 48 133 48 102c0-27 20-46 44-46 16 0 29 8 36 22 7-14 20-22 36-22 24 0 44 19 44 46 0 31-24 62-80 100z" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linejoin="round"/>'
        return f'<path d="M128 202C72 164 48 133 48 102c0-27 20-46 44-46 16 0 29 8 36 22 7-14 20-22 36-22 24 0 44 19 44 46 0 31-24 62-80 100z" fill="{fill}" fill-opacity="{opacity}"/>'
    return ""


# --------------------------- theme renderers ------------------------------

def svg_neon(kind: str) -> str:
    grid_h = "".join(f'<path d="M0 {y}h256" stroke="#3DF5FF" stroke-opacity="{0.20 if y>150 else 0.08}" stroke-width="1.5"/>' for y in (188, 204, 222, 242))
    grid_v = "".join(f'<path d="M{x} 150v106" stroke="#FF3FD8" stroke-opacity="{0.18 if abs(x-128)<90 else 0.08}" stroke-width="1.5"/>' for x in range(0, 257, 32))
    stars = "".join(f'<rect x="{x}" y="{y}" width="3" height="3" fill="{c}" opacity="0.8"/>' for x, y, c in [(48, 38, "#3DF5FF"), (92, 62, "#FF3FD8"), (206, 46, "#3DF5FF"), (44, 118, "#FFD166"), (214, 108, "#FF3FD8")])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0.8" y2="1"><stop offset="0" stop-color="#070018"/><stop offset="0.6" stop-color="#160836"/><stop offset="1" stop-color="#2A0A4A"/></linearGradient>
  <linearGradient id="neon" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3DF5FF"/><stop offset="0.5" stop-color="#B56BFF"/><stop offset="1" stop-color="#FF3FD8"/></linearGradient>
  <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3DF5FF"/><stop offset="1" stop-color="#FF3FD8"/></linearGradient>
  <filter id="glow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="7"/></filter>
  <clipPath id="c"><rect width="256" height="256" rx="56"/></clipPath>
</defs>
<g clip-path="url(#c)">
  <rect width="256" height="256" fill="url(#bg)"/>
  {stars}{grid_h}{grid_v}
  <path d="M0 150h256" stroke="url(#rim)" stroke-width="2" opacity="0.55"/>
  <g filter="url(#glow)" opacity="0.55"><g transform="translate(0 2)">{glyph(kind, fill="url(#neon)")}</g></g>
  <g>{glyph(kind, fill="url(#neon)")}</g>
  <rect x="7" y="7" width="242" height="242" rx="51" fill="none" stroke="url(#rim)" stroke-width="5"/>
  <rect x="12" y="12" width="232" height="232" rx="46" fill="none" stroke="#FFFFFF" stroke-opacity="0.12" stroke-width="1.5"/>
</g>
</svg>'''


def svg_sakura(kind: str) -> str:
    petals = "".join(
        f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#ffffff" fill-opacity="{op}" transform="rotate({rot} {x} {y})"/>'
        for x, y, rx, ry, rot, op in [(34, 42, 15, 25, 35, 0.55), (218, 48, 13, 22, -28, 0.5), (230, 208, 18, 28, 25, 0.45), (32, 212, 16, 26, -35, 0.5), (188, 28, 9, 15, 50, 0.45)]
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0.9" y2="1"><stop offset="0" stop-color="#FFF7FA"/><stop offset="0.48" stop-color="#FFE1EC"/><stop offset="1" stop-color="#FFB7D1"/></linearGradient>
  <linearGradient id="rose" x1="0" y1="0" x2="0.2" y2="1"><stop offset="0" stop-color="#FF8FB3"/><stop offset="0.55" stop-color="#F04D82"/><stop offset="1" stop-color="#B8174F"/></linearGradient>
  <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.72"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
  <filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur in="SourceAlpha" stdDeviation="5"/><feOffset dy="6"/><feComponentTransfer><feFuncA type="linear" slope="0.22"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <clipPath id="c"><rect width="256" height="256" rx="56"/></clipPath>
</defs>
<g clip-path="url(#c)">
  <rect width="256" height="256" fill="url(#bg)"/>
  <circle cx="128" cy="128" r="98" fill="#FFFFFF" fill-opacity="0.22"/>
  {petals}
  <g filter="url(#sh)">{glyph(kind, fill="url(#rose)")}</g>
  <path d="M14 62c0-32 18-48 48-48h132c30 0 48 16 48 48 0 32-28 52-114 58C52 124 14 98 14 62z" fill="url(#glass)"/>
  <rect x="9" y="9" width="238" height="238" rx="50" fill="none" stroke="#FFFFFF" stroke-opacity="0.7" stroke-width="4"/>
</g>
</svg>'''


def svg_clay(kind: str, idx: int) -> str:
    bg, accent = CLAY_PALETTE[idx % len(CLAY_PALETTE)]
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{accent}" fill-opacity="0.22"/>' for x, y, r in [(50, 216, 26), (222, 52, 20), (216, 198, 14)])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg}"/><stop offset="1" stop-color="#FFFFFF"/></linearGradient>
  <linearGradient id="clay" x1="0" y1="0" x2="0.25" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.55" stop-color="#F6F1FF"/><stop offset="1" stop-color="#E4DAF7"/></linearGradient>
  <filter id="clayShadow" x="-35%" y="-35%" width="170%" height="170%">
    <feDropShadow dx="0" dy="8" stdDeviation="7" flood-color="{accent}" flood-opacity="0.35"/>
  </filter>
  <clipPath id="c"><rect width="256" height="256" rx="58"/></clipPath>
</defs>
<g clip-path="url(#c)">
  <rect width="256" height="256" fill="url(#bg)"/>
  {dots}
  <circle cx="128" cy="128" r="92" fill="{accent}" fill-opacity="0.10"/>
  <g filter="url(#clayShadow)">{glyph(kind, fill="url(#clay)")}</g>
  <path d="M24 58c2-22 16-34 42-34h124c28 0 42 12 42 40-40 24-156 24-208-6z" fill="#FFFFFF" fill-opacity="0.36"/>
  <rect x="10" y="10" width="236" height="236" rx="50" fill="none" stroke="#FFFFFF" stroke-opacity="0.6" stroke-width="5"/>
</g>
</svg>'''


PIXEL_PATTERNS = {
    "pin": ["..1111..", ".111111.", "11111111", "111.1111", "1111.111", "11111111", ".111111.", "..1111.."],
    "music": ["...11111", "...11111", "...1..11", "...1..11", "1111..11", "1111.111", "11111111", ".1111.."],
    "flower": ["...11...", "..1111..", ".111111.", "111..111", ".111111.", "..1111..", "...11...", "........"],
    "bubble": [".111111.", "11111111", "11....11", "11....11", "11111111", ".111111.", "..111...", "..11...."],
    "calc": ["11111111", "1......1", "1.1111.1", "1......1", "1.11.111", "1.11.111", "1.11.111", "11111111"],
    "notes": ["11111111", "1......1", "1.1111.1", "1......1", "1.111111", "1......1", "11111111", "........"],
    "clock": ["..1111..", ".111111.", "11.1..11", "11.1..11", "11.111.1", "11111111", ".111111.", "..1111.."],
    "camera": ["...11...", ".111111.", "11111111", "111..111", "11.11.11", "11.11.11", "111..111", ".111111."],
    "compass": ["..1111..", ".111111.", "11..11.1", "11.1..11", "11..1.11", "1.11..11", ".111111.", "..1111.."],
    "weather": ["...11...", ".1.11.1.", "...11...", "1..11..1", ".111111.", "11111111", "1111111.", ".111111."],
    "mail": ["11111111", "11....11", "1.1..1.1", "1..11..1", "1......1", "11111111", "........", "........"],
    "person": ["..1111..", "..1111..", "...11...", "........", ".111111.", "11111111", "11111111", "11....11"],
    "phone": ["..111...", ".1111...", ".11111..", "..11111.", "..111111", "...11111", "....1111", ".....11."],
    "calendar": ["1......1", "11111111", "1......1", "1.11.1.1", "1......1", "1.11.1.1", "1......1", "11111111"],
    "check": ["1......1", "11....11", ".11.111.", "..111...", ".111....", "11.11...", ".....1..", "........"],
    "heart": [".11..11.", "11111111", "11111111", "11111111", ".111111.", "..1111..", "...11...", "........"],
}


def svg_pixel(kind: str) -> str:
    pattern = PIXEL_PATTERNS.get(kind, PIXEL_PATTERNS["flower"])
    cell = 16
    ox, oy = 64, 64
    rects = []
    colors = ["#FFE66D", "#FF6B9A", "#4DE8FF"]
    for r, row in enumerate(pattern):
        for c, ch in enumerate(row):
            if ch == "1":
                color = colors[(r + c) // 3 % len(colors)]
                rects.append(f'<rect x="{ox + c*cell + 6}" y="{oy + r*cell + 6}" width="{cell}" height="{cell}" fill="#080B18" opacity="0.9"/>')
                rects.append(f'<rect x="{ox + c*cell}" y="{oy + r*cell}" width="{cell}" height="{cell}" fill="{color}"/>')
    border = []
    for i in range(0, 256, 16):
        if i == 0 or i >= 240:
            border.append(f'<rect x="{i}" y="0" width="16" height="16" fill="#4DE8FF"/><rect x="{i}" y="240" width="16" height="16" fill="#4DE8FF"/><rect x="0" y="{i}" width="16" height="16" fill="#4DE8FF"/><rect x="240" y="{i}" width="16" height="16" fill="#4DE8FF"/>')
        else:
            col = "#FF6B9A" if (i // 16) % 2 else "#FFE66D"
            border.append(f'<rect x="{i}" y="0" width="16" height="8" fill="{col}"/><rect x="{i}" y="248" width="16" height="8" fill="{col}"/><rect x="0" y="{i}" width="8" height="16" fill="{col}"/><rect x="248" y="{i}" width="8" height="16" fill="{col}"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs><clipPath id="c"><rect width="256" height="256" rx="44"/></clipPath></defs>
<g clip-path="url(#c)">
  <rect width="256" height="256" fill="#111328"/>
  <rect x="16" y="16" width="224" height="224" fill="#181B38"/>
  <rect x="16" y="16" width="224" height="16" fill="#4DE8FF" opacity="0.1"/>
  <rect x="16" y="224" width="224" height="16" fill="#4DE8FF" opacity="0.1"/>
  <rect x="16" y="16" width="16" height="224" fill="#4DE8FF" opacity="0.1"/>
  <rect x="224" y="16" width="16" height="224" fill="#4DE8FF" opacity="0.1"/>
  {''.join(border)}
  {''.join(rects)}
  <rect x="64" y="56" width="128" height="6" fill="#FF6B9A" opacity="0.25"/>
  <rect x="64" y="192" width="128" height="6" fill="#4DE8FF" opacity="0.25"/>
</g>
</svg>'''


def svg_blueprint(kind: str) -> str:
    grid = "".join(f'<path d="M{x} 0v256" stroke="#BFD9FF" stroke-opacity="0.13" stroke-width="1"/>' for x in range(16, 256, 16)) + \
           "".join(f'<path d="M0 {y}h256" stroke="#BFD9FF" stroke-opacity="0.13" stroke-width="1"/>' for y in range(16, 256, 16))
    ticks = "".join(f'<path d="M{x} 20v10M{x} 226v10" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="2"/>' for x in range(32, 241, 32)) + \
            "".join(f'<path d="M20 {y}h10M226 {y}h10" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="2"/>' for y in range(32, 241, 32))
    dashed = '<circle cx="128" cy="128" r="92" fill="none" stroke="#BFD9FF" stroke-opacity="0.28" stroke-width="1.5" stroke-dasharray="5 7"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0A2E75"/><stop offset="0.55" stop-color="#0F439E"/><stop offset="1" stop-color="#0B317E"/></linearGradient>
  <clipPath id="c"><rect width="256" height="256" rx="48"/></clipPath>
</defs>
<g clip-path="url(#c)">
  <rect width="256" height="256" fill="url(#bg)"/>
  {grid}{dashed}{ticks}
  <g>{glyph(kind, fill="none", stroke="#FFFFFF", stroke_width=8)}</g>
  <rect x="8" y="8" width="240" height="240" rx="42" fill="none" stroke="#FFFFFF" stroke-opacity="0.75" stroke-width="3"/>
  <path d="M24 40h60M24 40v28M232 216h-60M232 216v-28" fill="none" stroke="#FFFFFF" stroke-opacity="0.55" stroke-width="2"/>
</g>
</svg>'''


def make_svg(theme_id: str, kind: str, idx: int) -> str:
    if theme_id == "neon-grid":
        return svg_neon(kind)
    if theme_id == "sakura":
        return svg_sakura(kind)
    if theme_id == "clay-pop":
        return svg_clay(kind, idx)
    if theme_id == "pixel-arcade":
        return svg_pixel(kind)
    if theme_id == "blueprint":
        return svg_blueprint(kind)
    raise ValueError(theme_id)


THEMES = [
    ("neon-grid", "Neon Grid", "Synthwave neon outlines, glowing cyan/magenta grids and dark midnight backgrounds."),
    ("sakura", "Sakura", "Soft blush gradients, drifting cherry blossom petals and deep rose glyphs."),
    ("clay-pop", "Clay Pop", "Pastel claymorphism: soft puffed 3D glyphs, gentle shadows and rounded toy-like tiles."),
    ("pixel-arcade", "Pixel Arcade", "8-bit pixel-art badges with chunky arcade borders and colourful pixel glyphs."),
    ("blueprint", "Blueprint", "Deep engineering blue with drafting grids, measurement ticks and crisp white line icons."),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    root = pathlib.Path(args.repo_root).resolve()
    themes_dir = root / "themes"
    themes_dir.mkdir(exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="plug-new-themes-"))
    try:
        manifest = json.loads((root / "themes.json").read_text())
        for theme_id, name, description in THEMES:
            icons: list[tuple[str, pathlib.Path]] = []
            for idx, (bid, _, kind) in enumerate(APPS):
                svg = tmp / f"{theme_id}-{bid}.svg"
                png = tmp / f"{theme_id}-{bid}.png"
                svg.write_text(make_svg(theme_id, kind, idx))
                subprocess.run(["rsvg-convert", "-w", "256", "-h", "256", str(svg), "-o", str(png)], check=True)
                icons.append((bid, png))
            with zipfile.ZipFile(themes_dir / f"{theme_id}.aicon", "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
                for bid, png in icons:
                    zf.write(png, arcname=f"{bid}.png")
            chosen = [png for bid, png in icons if bid in
                      ("com.apple.Maps", "com.apple.Music", "com.apple.mobileslideshow", "com.apple.mobilephone")]
            preview = themes_dir / f"{theme_id}-preview.png"
            fc = ("color=c=0x0B1220:s=480x480[bg];"
                  "[0:v]scale=208:208:flags=lanczos,format=rgba[a];"
                  "[1:v]scale=208:208:flags=lanczos,format=rgba[b];"
                  "[2:v]scale=208:208:flags=lanczos,format=rgba[c];"
                  "[3:v]scale=208:208:flags=lanczos,format=rgba[d];"
                  "[bg][a]overlay=32:32:format=auto[o1];"
                  "[o1][b]overlay=240:32:format=auto[o2];"
                  "[o2][c]overlay=32:240:format=auto[o3];"
                  "[o3][d]overlay=240:240:format=auto[out]")
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-i", str(chosen[0]), "-i", str(chosen[1]), "-i", str(chosen[2]), "-i", str(chosen[3]),
                 "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", str(preview)],
                check=True,
            )
            entry = {
                "id": theme_id, "name": name, "author": "Plug",
                "description": description,
                "file": f"themes/{theme_id}.aicon", "preview": f"themes/{theme_id}-preview.png",
                "iconCount": len(icons), "updatedAt": dt.date.today().isoformat(),
                "titles": {bid: title for bid, title, _ in APPS},
            }
            manifest["themes"] = [t for t in manifest.get("themes", []) if t.get("id") != theme_id]
            # Insert new original themes after Frutiger Aero (or at front).
            insert_at = 1 if manifest["themes"] and manifest["themes"][0].get("id") == "frutiger-aero" else 0
            manifest["themes"].insert(insert_at, entry)
            print(f"built {theme_id}: {len(icons)} icons + preview")
        manifest["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        (root / "themes.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
