#!/usr/bin/env python3
"""Build the original Frutiger Aero icon theme for Plug.

All artwork is generated from vector shapes in this script. The style is
deliberately skeuomorphic: glossy glass orbs, beveled rims, metallic rings,
wet highlights, soft drop shadows and detailed 3D objects on aqua skies.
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

THEME_ID = "frutiger-aero"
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

PALETTES = {
    "pin": ("#0369A1", "#0EA5E9", "#3DDC97"),
    "music": ("#075985", "#22D3EE", "#818CF8"),
    "flower": ("#0E7490", "#22D3EE", "#34D399"),
    "bubble": ("#047857", "#22C55E", "#4ADE80"),
    "calc": ("#115E59", "#14B8A6", "#5EEAD4"),
    "notes": ("#3F6212", "#84CC16", "#38BDF8"),
    "clock": ("#075985", "#38BDF8", "#7DD3FC"),
    "camera": ("#155E75", "#06B6D4", "#4ADE80"),
    "compass": ("#1D4ED8", "#38BDF8", "#34D399"),
    "weather": ("#0284C7", "#38BDF8", "#7DD3FC"),
    "mail": ("#0369A1", "#38BDF8", "#BAE6FD"),
    "person": ("#0F766E", "#2DD4BF", "#99F6E4"),
    "phone": ("#166534", "#4ADE80", "#BBF7D0"),
    "calendar": ("#9F1239", "#FB7185", "#FDBA74"),
    "check": ("#0E7490", "#2DD4BF", "#BEF264"),
    "heart": ("#9D174D", "#FB7185", "#F9A8D4"),
}

DEFS = """
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0.15" y2="1">
    <stop offset="0" stop-color="__C0__"/>
    <stop offset="0.48" stop-color="__C1__"/>
    <stop offset="1" stop-color="__C2__"/>
  </linearGradient>
  <radialGradient id="skyGlow" cx="22%" cy="14%" r="78%">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.72"/>
    <stop offset="0.5" stop-color="#DFFBFF" stop-opacity="0.16"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="topGloss" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.62"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="white3d" x1="0" y1="0" x2="0.1" y2="1">
    <stop offset="0" stop-color="#FFFFFF"/>
    <stop offset="0.5" stop-color="#F0FBFF"/>
    <stop offset="0.78" stop-color="#BFE6F5"/>
    <stop offset="1" stop-color="#7FBFD8"/>
  </linearGradient>
  <radialGradient id="glassOrb" cx="34%" cy="26%" r="78%">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.95"/>
    <stop offset="0.35" stop-color="#B9F4FF" stop-opacity="0.65"/>
    <stop offset="0.75" stop-color="#2BC7F2" stop-opacity="0.48"/>
    <stop offset="1" stop-color="#046B99" stop-opacity="0.75"/>
  </radialGradient>
  <linearGradient id="metal" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#FFFFFF"/>
    <stop offset="0.22" stop-color="#D7E3EA"/>
    <stop offset="0.48" stop-color="#FFFFFF"/>
    <stop offset="0.72" stop-color="#8FA4B0"/>
    <stop offset="1" stop-color="#EEF6FA"/>
  </linearGradient>
  <linearGradient id="metalV" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF"/>
    <stop offset="0.5" stop-color="#C9D8E1"/>
    <stop offset="1" stop-color="#7C919E"/>
  </linearGradient>
  <linearGradient id="water" x1="0" y1="0" x2="0.2" y2="1">
    <stop offset="0" stop-color="#8BEAFF"/>
    <stop offset="0.45" stop-color="#22B8F0"/>
    <stop offset="1" stop-color="#0369A1"/>
  </linearGradient>
  <linearGradient id="leaf" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#D9FF9E"/>
    <stop offset="0.45" stop-color="#6EE05A"/>
    <stop offset="1" stop-color="#12833C"/>
  </linearGradient>
  <linearGradient id="green3d" x1="0" y1="0" x2="0.1" y2="1">
    <stop offset="0" stop-color="#D8FFE4"/>
    <stop offset="0.28" stop-color="#6CEB8E"/>
    <stop offset="0.7" stop-color="#1FB85A"/>
    <stop offset="1" stop-color="#0B6B37"/>
  </linearGradient>
  <linearGradient id="red3d" x1="0" y1="0" x2="0.1" y2="1">
    <stop offset="0" stop-color="#FFD1C9"/>
    <stop offset="0.32" stop-color="#FF7A6B"/>
    <stop offset="0.72" stop-color="#E3263D"/>
    <stop offset="1" stop-color="#8F0B2C"/>
  </linearGradient>
  <linearGradient id="pink3d" x1="0" y1="0" x2="0.1" y2="1">
    <stop offset="0" stop-color="#FFE3EE"/>
    <stop offset="0.3" stop-color="#FF8FB8"/>
    <stop offset="0.72" stop-color="#E11D6B"/>
    <stop offset="1" stop-color="#8A0B3B"/>
  </linearGradient>
  <linearGradient id="yellow3d" x1="0" y1="0" x2="0.15" y2="1">
    <stop offset="0" stop-color="#FFFDE7"/>
    <stop offset="0.32" stop-color="#FFE45C"/>
    <stop offset="0.75" stop-color="#FFB000"/>
    <stop offset="1" stop-color="#C76A00"/>
  </linearGradient>
  <linearGradient id="paper3d" x1="0" y1="0" x2="0.1" y2="1">
    <stop offset="0" stop-color="#FFFFFF"/>
    <stop offset="0.7" stop-color="#F4FCFF"/>
    <stop offset="1" stop-color="#C9E7F2"/>
  </linearGradient>
  <linearGradient id="leather" x1="0" y1="0" x2="0.2" y2="1">
    <stop offset="0" stop-color="#3BD4D4"/>
    <stop offset="0.5" stop-color="#0E8F9E"/>
    <stop offset="1" stop-color="#075668"/>
  </linearGradient>
  <linearGradient id="bevelLight" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.85"/>
    <stop offset="0.45" stop-color="#FFFFFF" stop-opacity="0.15"/>
    <stop offset="1" stop-color="#001F2E" stop-opacity="0.45"/>
  </linearGradient>
  <radialGradient id="bubble" cx="35%" cy="30%" r="70%">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.72"/>
    <stop offset="0.45" stop-color="#C9F7FF" stop-opacity="0.22"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0.04"/>
  </radialGradient>
  <filter id="shadow" x="-40%" y="-40%" width="180%" height="180%">
    <feGaussianBlur in="SourceAlpha" stdDeviation="5"/>
    <feOffset dx="0" dy="7" result="offsetblur"/>
    <feComponentTransfer><feFuncA type="linear" slope="0.42"/></feComponentTransfer>
    <feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="soft" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="6"/>
  </filter>
  <linearGradient id="shine" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#FFFFFF" stop-opacity="0.85"/>
    <stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.15"/>
    <stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
  </linearGradient>
</defs>
"""


def backdrop(kind: str) -> str:
    c0, c1, c2 = PALETTES[kind]
    bubbles = []
    for (x, y, r) in [(42, 62, 15), (210, 58, 9), (224, 190, 18), (48, 204, 11), (176, 38, 6), (196, 118, 5)]:
        bubbles.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#bubble)" stroke="#FFFFFF" '
            f'stroke-opacity="0.55" stroke-width="1.6"/>'
            f'<ellipse cx="{x - r*0.28:.0f}" cy="{y - r*0.34:.0f}" rx="{max(1.8, r*0.30):.1f}" '
            f'ry="{max(1.2, r*0.18):.1f}" fill="#FFFFFF" fill-opacity="0.85"/>'
        )
    leaves = ""
    if kind in ("flower", "notes", "check", "pin", "bubble", "weather"):
        leaves = f"""
        <path d="M-8 236C36 194 74 196 104 244C60 262 18 258 -8 236z" fill="url(#leaf)" opacity="0.55"/>
        <path d="M264 232C228 188 190 192 158 246C202 266 240 260 264 232z" fill="url(#leaf)" opacity="0.45"/>
        <path d="M-4 226C36 200 64 204 86 236" fill="none" stroke="#EAFFD0" stroke-opacity="0.5" stroke-width="3"/>
        """
    return f"""
    <rect width="256" height="256" fill="url(#bg)"/>
    <rect width="256" height="256" fill="url(#skyGlow)"/>
    <path d="M0 184c44-26 82 8 128-8s86-30 128-10v90H0z" fill="#FFFFFF" fill-opacity="0.12"/>
    <path d="M0 208c48-22 82 10 128-4s86-24 128-8v60H0z" fill="#0B6E99" fill-opacity="0.18"/>
    {leaves}
    {''.join(bubbles)}
    <rect x="7" y="7" width="242" height="242" rx="52" fill="none" stroke="#003B57" stroke-opacity="0.45" stroke-width="7"/>
    <rect x="11" y="11" width="234" height="234" rx="48" fill="none" stroke="#FFFFFF" stroke-opacity="0.42" stroke-width="3"/>
    <path d="M14 62C14 29 32 14 63 14h130c31 0 49 15 49 48 0 36-30 58-114 64C58 132 14 108 14 62z" fill="url(#topGloss)"/>
    """


def glyph(kind: str) -> str:
    if kind == "pin":
        return """
        <g filter="url(#shadow)">
          <circle cx="128" cy="128" r="72" fill="url(#metalV)"/>
          <circle cx="128" cy="128" r="63" fill="url(#water)"/>
          <path d="M84 112c9-19 27-28 42-23 11 4 12 15 25 12 15-3 21 6 25 17 5 13-6 22-22 25-13 3-15 14-29 13-14-1-16 11-31 7-17-4-19-35-10-51z" fill="url(#leaf)"/>
          <path d="M153 148c12-2 26 4 34 15 4 8-2 15-12 13-11-2-17 6-28 3-8-2-6-9-10-15-4-5 4-14 16-16z" fill="url(#leaf)"/>
          <ellipse cx="106" cy="88" rx="36" ry="18" fill="url(#shine)" transform="rotate(-22 106 88)"/>
          <circle cx="128" cy="128" r="63" fill="none" stroke="#003C5A" stroke-opacity="0.35" stroke-width="2"/>
        </g>
        <g filter="url(#shadow)">
          <path d="M128 62c-25 0-45 20-45 45 0 35 45 83 45 83s45-48 45-83c0-25-20-45-45-45z" fill="url(#red3d)" stroke="#7A1020" stroke-width="2"/>
          <circle cx="128" cy="107" r="17" fill="#FFF6F1"/>
          <circle cx="123" cy="101" r="6" fill="#FFFFFF"/>
          <ellipse cx="112" cy="84" rx="12" ry="7" fill="#FFFFFF" fill-opacity="0.55" transform="rotate(-25 112 84)"/>
        </g>"""
    if kind == "music":
        return """
        <g filter="url(#shadow)">
          <circle cx="128" cy="132" r="76" fill="url(#glassOrb)" stroke="#0A6E9C" stroke-opacity="0.45" stroke-width="2"/>
          <ellipse cx="98" cy="84" rx="34" ry="16" fill="url(#shine)" transform="rotate(-24 98 84)"/>
        </g>
        <g filter="url(#shadow)">
          <ellipse cx="93" cy="171" rx="27" ry="20" fill="url(#white3d)" stroke="#4E9FBE" stroke-width="2" transform="rotate(-18 93 171)"/>
          <ellipse cx="169" cy="153" rx="27" ry="20" fill="url(#white3d)" stroke="#4E9FBE" stroke-width="2" transform="rotate(-18 169 153)"/>
          <path d="M112 82l88-19v104c0 5-4 9-10 10v-75l-66 14v78c0 5-4 9-10 10V94z" fill="url(#white3d)" stroke="#4E9FBE" stroke-width="2"/>
          <path d="M114 86l82-18" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" stroke-opacity="0.9"/>
          <ellipse cx="86" cy="165" rx="10" ry="5" fill="#FFFFFF" fill-opacity="0.8" transform="rotate(-18 86 165)"/>
          <ellipse cx="162" cy="147" rx="10" ry="5" fill="#FFFFFF" fill-opacity="0.8" transform="rotate(-18 162 147)"/>
        </g>"""
    if kind == "flower":
        petals = []
        for i in range(8):
            petals.append(
                f'<g transform="rotate({i * 45} 128 128)" filter="url(#shadow)">'
                f'<ellipse cx="128" cy="75" rx="29" ry="49" fill="url(#white3d)" stroke="#5DB7D0" stroke-width="2"/>'
                f'<ellipse cx="128" cy="64" rx="11" ry="20" fill="#FFFFFF" fill-opacity="0.75"/>'
                f'</g>'
            )
        return "".join(petals) + """
        <g filter="url(#shadow)">
          <circle cx="128" cy="128" r="31" fill="url(#yellow3d)" stroke="#B96C00" stroke-width="2"/>
          <ellipse cx="118" cy="116" rx="11" ry="7" fill="#FFFFFF" fill-opacity="0.75"/>
        </g>"""
    if kind == "bubble":
        return """
        <g filter="url(#shadow)">
          <path d="M56 78c0-20 16-36 36-36h72c20 0 36 16 36 36v50c0 20-16 36-36 36h-39l-35 32 5-32H92c-20 0-36-16-36-36z"
                fill="url(#green3d)" stroke="#0A6B3A" stroke-width="3"/>
          <path d="M66 76c4-15 15-23 31-23h62c14 0 24 6 29 17-26 14-73 21-122 20z" fill="#FFFFFF" fill-opacity="0.34"/>
          <ellipse cx="96" cy="60" rx="25" ry="8" fill="#FFFFFF" fill-opacity="0.45"/>
          <circle cx="96" cy="103" r="10" fill="#0A7A45" opacity="0.55"/>
          <circle cx="128" cy="103" r="10" fill="#0A7A45" opacity="0.55"/>
          <circle cx="160" cy="103" r="10" fill="#0A7A45" opacity="0.55"/>
          <circle cx="93" cy="100" r="4" fill="#FFFFFF" fill-opacity="0.7"/>
          <circle cx="125" cy="100" r="4" fill="#FFFFFF" fill-opacity="0.7"/>
          <circle cx="157" cy="100" r="4" fill="#FFFFFF" fill-opacity="0.7"/>
        </g>"""
    if kind == "calc":
        keys = []
        for r in range(3):
            for c in range(3):
                x = 88 + c * 40
                y = 113 + r * 33
                keys.append(
                    f'<circle cx="{x}" cy="{y}" r="14" fill="url(#glassOrb)" stroke="#075E6E" stroke-width="2"/>'
                    f'<ellipse cx="{x-4}" cy="{y-5}" rx="6" ry="3.5" fill="#FFFFFF" fill-opacity="0.82"/>'
                )
        return f"""
        <g filter="url(#shadow)">
          <rect x="66" y="42" width="124" height="172" rx="25" fill="url(#metal)" stroke="#4C6572" stroke-width="3"/>
          <rect x="75" y="52" width="106" height="152" rx="19" fill="url(#leather)" stroke="#064F5C" stroke-width="2"/>
          <rect x="82" y="62" width="92" height="35" rx="8" fill="#04353F" stroke="#0A6E7D" stroke-width="2"/>
          <path d="M86 68h38l-22 25h-16z" fill="#FFFFFF" fill-opacity="0.12"/>
          <text x="164" y="88" text-anchor="end" font-family="Helvetica, Arial, sans-serif" font-weight="bold" font-size="26" fill="#B9FFF4">128</text>
          {''.join(keys)}
          <ellipse cx="98" cy="48" rx="24" ry="4" fill="#FFFFFF" fill-opacity="0.65"/>
        </g>"""
    if kind == "notes":
        return """
        <g filter="url(#shadow)">
          <rect x="62" y="48" width="132" height="164" rx="17" fill="url(#leather)" stroke="#064E5C" stroke-width="3"/>
          <rect x="72" y="58" width="112" height="144" rx="8" fill="url(#paper3d)" stroke="#74B6C9" stroke-width="2"/>
          <g stroke="#7CC8E4" stroke-width="2" stroke-opacity="0.7">
            <path d="M84 112h88"/><path d="M84 134h88"/><path d="M84 156h88"/><path d="M84 178h62"/>
          </g>
          <path d="M72 84h112" stroke="#20B6D6" stroke-width="3" stroke-opacity="0.65"/>
          <g fill="url(#metalV)" stroke="#5E7480" stroke-width="2">
            <rect x="84" y="42" width="10" height="28" rx="5"/>
            <rect x="105" y="42" width="10" height="28" rx="5"/>
            <rect x="126" y="42" width="10" height="28" rx="5"/>
            <rect x="147" y="42" width="10" height="28" rx="5"/>
            <rect x="168" y="42" width="10" height="28" rx="5"/>
          </g>
          <path d="M164 170l34-22c3 12-3 22-15 28-7 3-13 2-19-6z" fill="url(#leaf)" stroke="#166534" stroke-width="2"/>
          <path d="M172 171c8-1 15-6 20-14" fill="none" stroke="#F2FFD9" stroke-width="2" stroke-linecap="round"/>
        </g>"""
    if kind == "clock":
        ticks = "".join(
            f'<line x1="128" y1="66" x2="128" y2="{80 if i % 2 == 0 else 76}" stroke="#0C5C82" '
            f'stroke-width="{5 if i % 2 == 0 else 3}" stroke-linecap="round" transform="rotate({i * 30} 128 128)"/>'
            for i in range(12)
        )
        return f"""
        <g filter="url(#shadow)">
          <circle cx="128" cy="128" r="84" fill="url(#metal)" stroke="#4E6572" stroke-width="3"/>
          <circle cx="128" cy="128" r="70" fill="#E9FBFF" stroke="#0B5F85" stroke-width="3"/>
          <circle cx="128" cy="128" r="66" fill="url(#water)" opacity="0.28"/>
          {ticks}
          <path d="M128 78v54l35 22" fill="none" stroke="#FFFFFF" stroke-width="12" stroke-linecap="round" stroke-linejoin="round" opacity="0.45"/>
          <path d="M128 78v54l35 22" fill="none" stroke="#0B4F70" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>
          <path d="M128 128l-6-38" stroke="#D62E2E" stroke-width="6" stroke-linecap="round"/>
          <circle cx="128" cy="128" r="8" fill="url(#wheelCenter)" stroke="#0B4F70" stroke-width="2"/>
          <path d="M78 80c18-22 44-32 72-29-34 5-59 20-72 42z" fill="#FFFFFF" fill-opacity="0.5"/>
        </g>"""
    if kind == "camera":
        return """
        <g filter="url(#shadow)">
          <rect x="40" y="76" width="176" height="118" rx="26" fill="url(#metal)" stroke="#415866" stroke-width="3"/>
          <rect x="92" y="58" width="66" height="32" rx="12" fill="url(#metal)" stroke="#415866" stroke-width="3"/>
          <rect x="58" y="86" width="140" height="98" rx="20" fill="url(#leather)" stroke="#07505F" stroke-width="2"/>
          <circle cx="128" cy="135" r="46" fill="url(#metalV)" stroke="#2B4350" stroke-width="3"/>
          <circle cx="128" cy="135" r="35" fill="#073747" stroke="#A8D8E8" stroke-width="2"/>
          <circle cx="128" cy="135" r="25" fill="url(#glassOrb)" stroke="#062B38" stroke-width="2"/>
          <circle cx="128" cy="135" r="10" fill="#04212C"/>
          <ellipse cx="113" cy="117" rx="17" ry="9" fill="#FFFFFF" fill-opacity="0.65" transform="rotate(-25 113 117)"/>
          <circle cx="190" cy="102" r="9" fill="url(#yellow3d)" stroke="#9A6300" stroke-width="2"/>
          <rect x="60" y="94" width="24" height="16" rx="5" fill="#FFF7D6" fill-opacity="0.85"/>
        </g>"""
    if kind == "compass":
        ticks = "".join(
            f'<line x1="128" y1="64" x2="128" y2="{78 if i % 2 == 0 else 74}" stroke="#0C5C82" '
            f'stroke-width="{4 if i % 2 == 0 else 2.4}" stroke-linecap="round" transform="rotate({i * 30} 128 128)"/>'
            for i in range(12)
        )
        return f"""
        <g filter="url(#shadow)">
          <circle cx="128" cy="128" r="86" fill="url(#metal)" stroke="#3F5866" stroke-width="3"/>
          <circle cx="128" cy="128" r="71" fill="#F2FDFF" stroke="#0A5C82" stroke-width="3"/>
          <circle cx="128" cy="128" r="67" fill="url(#glassOrb)" opacity="0.4"/>
          {ticks}
          <g transform="rotate(38 128 128)">
            <path d="M128 68l16 49-16 54-16-54z" fill="url(#red3d)" stroke="#7A1020" stroke-width="2"/>
            <path d="M128 60l11 32-11-6-11 6z" fill="#FFF4F0"/>
            <path d="M128 188l-11-40 11 6 11-6z" fill="#E9FAFF"/>
          </g>
          <circle cx="128" cy="128" r="9" fill="url(#yellow3d)" stroke="#7C5A00" stroke-width="2"/>
          <ellipse cx="93" cy="86" rx="30" ry="13" fill="#FFFFFF" fill-opacity="0.48" transform="rotate(-28 93 86)"/>
        </g>"""
    if kind == "weather":
        rays = "".join(
            f'<line x1="84" y1="96" x2="84" y2="{74 if i % 2 == 0 else 82}" stroke="#FFF2A6" '
            f'stroke-width="7" stroke-linecap="round" transform="rotate({i * 30} 84 96)"/>'
            for i in range(12)
        )
        return f"""
        <g filter="url(#shadow)">
          {rays}
          <circle cx="84" cy="96" r="38" fill="url(#yellow3d)" stroke="#C07A00" stroke-width="2"/>
          <ellipse cx="72" cy="80" rx="15" ry="9" fill="#FFFFFF" fill-opacity="0.6" transform="rotate(-25 72 80)"/>
        </g>
        <g filter="url(#shadow)">
          <path d="M78 184c-22 0-38-15-38-34 0-18 14-32 32-34 7-27 31-45 58-45 32 0 57 23 60 54 19 4 31 19 31 37 0 22-19 38-43 38z"
                fill="url(#white3d)" stroke="#5A9CB8" stroke-width="3"/>
          <path d="M62 150c8-15 22-23 39-22 9-22 30-35 52-31 21 4 38 18 46 38-32 11-91 20-137 15z" fill="#FFFFFF" fill-opacity="0.62"/>
          <path d="M96 188l-3 11M128 190l-3 12M160 188l-3 11" stroke="#B9F2FF" stroke-width="5" stroke-linecap="round"/>
        </g>"""
    if kind == "mail":
        return """
        <g filter="url(#shadow)">
          <rect x="46" y="72" width="164" height="120" rx="18" fill="url(#white3d)" stroke="#4E94B3" stroke-width="3"/>
          <path d="M46 86c0-8 6-14 14-14h136c8 0 14 6 14 14L128 158z" fill="url(#glassOrb)" opacity="0.6"/>
          <path d="M50 84l78 70 78-70" fill="none" stroke="#1C8DB8" stroke-width="5" stroke-linejoin="round" stroke-linecap="round" opacity="0.75"/>
          <path d="M56 188l70-62 70 62" fill="none" stroke="#7EC4DD" stroke-width="3" opacity="0.55"/>
          <rect x="88" y="44" width="80" height="62" rx="6" fill="url(#paper3d)" stroke="#7BB7CD" stroke-width="2" transform="rotate(-3 128 75)"/>
          <path d="M100 60h54M100 74h44M100 88h50" stroke="#5AB4D4" stroke-width="4" stroke-linecap="round" opacity="0.65" transform="rotate(-3 128 75)"/>
          <circle cx="128" cy="156" r="19" fill="url(#red3d)" stroke="#7A1020" stroke-width="2"/>
          <ellipse cx="122" cy="149" rx="6" ry="4" fill="#FFFFFF" fill-opacity="0.7"/>
        </g>"""
    if kind == "person":
        return """
        <g filter="url(#shadow)">
          <rect x="56" y="44" width="150" height="172" rx="19" fill="url(#leather)" stroke="#064A5A" stroke-width="3"/>
          <rect x="72" y="58" width="120" height="144" rx="12" fill="#0A7F8F" stroke="#D6FFFF" stroke-opacity="0.35" stroke-width="2"/>
          <rect x="80" y="66" width="104" height="128" rx="9" fill="#075E6C" stroke="#053E48" stroke-width="2"/>
          <g fill="url(#white3d)" stroke="#3C8BA1" stroke-width="2">
            <circle cx="132" cy="112" r="27"/>
            <path d="M88 190c2-35 20-53 44-53s42 18 44 53z"/>
          </g>
          <ellipse cx="123" cy="101" rx="9" ry="5" fill="#FFFFFF" fill-opacity="0.7" transform="rotate(-20 123 101)"/>
          <g fill="url(#metalV)" stroke="#526A76" stroke-width="2">
            <rect x="44" y="60" width="30" height="11" rx="5.5"/>
            <rect x="44" y="88" width="30" height="11" rx="5.5"/>
            <rect x="44" y="116" width="30" height="11" rx="5.5"/>
            <rect x="44" y="144" width="30" height="11" rx="5.5"/>
            <rect x="44" y="172" width="30" height="11" rx="5.5"/>
          </g>
        </g>"""
    if kind == "phone":
        return """
        <g transform="rotate(-6 128 128)" filter="url(#shadow)">
          <path d="M67 73c-9-15-5-31 8-38 12-7 28-2 39 10l17 19c9 10 9 24 0 34l-11 11c9 19 28 40 49 52l11-11c10-9 24-9 34 0l19 17c12 11 17 27 10 39-7 13-23 17-38 8-37-21-83-63-108-104-11-17-21-36-30-37z"
                fill="url(#green3d)" stroke="#0A5E32" stroke-width="3"/>
          <path d="M74 65c8-8 20-6 32 5l18 20c6 7 6 15 0 22l-17 17c17 28 46 57 74 73l16-16c7-7 16-7 23 0l19 18c8 8 10 17 6 24-6 8-15 9-25 3-35-20-78-60-101-98-11-17-17-35-15-49 1-8 4-14 10-19z"
                fill="#EAFFD9" fill-opacity="0.16"/>
          <path d="M75 57c15-4 25 4 35 17" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" stroke-opacity="0.6"/>
          <path d="M150 150c24 21 51 40 76 50" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" stroke-opacity="0.28"/>
        </g>"""
    if kind == "calendar":
        cells = "".join(
            f'<rect x="{86 + (i % 5) * 20}" y="{124 + (i // 5) * 24}" width="12" height="12" rx="3" fill="#BFE6F7" opacity="0.8"/>'
            for i in range(15)
        )
        return f"""
        <g filter="url(#shadow)">
          <rect x="58" y="62" width="140" height="158" rx="18" fill="url(#paper3d)" stroke="#5D9FB8" stroke-width="3"/>
          <path d="M58 80c0-10 8-18 18-18h104c10 0 18 8 18 18v30H58z" fill="url(#red3d)" stroke="#7A1020" stroke-width="3"/>
          <path d="M64 76c4-6 10-8 18-8h100c6 0 11 3 15 9-36 8-93 10-133 5z" fill="#FFFFFF" fill-opacity="0.24"/>
          <text x="128" y="100" text-anchor="middle" font-family="Helvetica, Arial, sans-serif" font-weight="bold" font-size="20" fill="#FFF7F4">DEC</text>
          <text x="128" y="170" text-anchor="middle" font-family="Helvetica, Arial, sans-serif" font-weight="bold" font-size="66" fill="#16749B">23</text>
          <path d="M60 190h136" stroke="#8FCBE2" stroke-width="2"/>
          <path d="M166 202c12 12 22 17 32 12v6c0 5-4 9-9 9h-30z" fill="#B9E3F2" stroke="#6CAAC3" stroke-width="2"/>
          <g fill="url(#metalV)" stroke="#4A616E" stroke-width="2.5">
            <rect x="84" y="42" width="15" height="42" rx="7.5"/>
            <rect x="157" y="42" width="15" height="42" rx="7.5"/>
          </g>
          <ellipse cx="88" cy="47" rx="4" ry="6" fill="#FFFFFF" fill-opacity="0.8"/>
          <ellipse cx="161" cy="47" rx="4" ry="6" fill="#FFFFFF" fill-opacity="0.8"/>
        </g>"""
    if kind == "check":
        rows = []
        for idx in range(3):
            y = 112 + idx * 32
            rows.append(
                f'<circle cx="94" cy="{y}" r="14" fill="url(#green3d)" stroke="#0A6B3A" stroke-width="2"/>'
                f'<circle cx="94" cy="{y}" r="8" fill="#F4FFF7" opacity="0.9"/>'
                f'<path d="M88 {y}l4 5 8-10" fill="none" stroke="#18A34A" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="M118 {y}h64" stroke="#4EA9C7" stroke-width="6" stroke-linecap="round" opacity="0.55"/>'
            )
        return f"""
        <g filter="url(#shadow)">
          <rect x="58" y="56" width="140" height="160" rx="16" fill="url(#paper3d)" stroke="#4F9AB5" stroke-width="3"/>
          <rect x="58" y="56" width="140" height="34" rx="16" fill="url(#leather)" stroke="#064A5A" stroke-width="3"/>
          <g fill="url(#metalV)" stroke="#4C6572" stroke-width="2">
            <rect x="80" y="40" width="12" height="32" rx="6"/>
            <rect x="104" y="40" width="12" height="32" rx="6"/>
            <rect x="128" y="40" width="12" height="32" rx="6"/>
            <rect x="152" y="40" width="12" height="32" rx="6"/>
            <rect x="176" y="40" width="12" height="32" rx="6"/>
          </g>
          {''.join(rows)}
        </g>"""
    if kind == "heart":
        return """
        <g filter="url(#shadow)">
          <circle cx="128" cy="126" r="78" fill="url(#glassOrb)" opacity="0.55" stroke="#FFFFFF" stroke-opacity="0.5" stroke-width="2"/>
          <path d="M128 202C72 164 48 133 48 102c0-27 20-46 44-46 16 0 29 8 36 22 7-14 20-22 36-22 24 0 44 19 44 46 0 31-24 62-80 100z"
                fill="url(#pink3d)" stroke="#7A0B34" stroke-width="3"/>
          <path d="M92 74c-19 3-30 16-30 34 0 16 8 31 22 47 3-35 12-61 33-79-8-4-16-5-25-2z" fill="#FFFFFF" fill-opacity="0.34"/>
          <ellipse cx="98" cy="88" rx="17" ry="9" fill="#FFFFFF" fill-opacity="0.55" transform="rotate(-32 98 88)"/>
          <path d="M62 132h34l10-18 14 36 12-26 8 8h54" fill="none" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        </g>"""


def make_svg(kind: str) -> str:
    c0, c1, c2 = PALETTES[kind]
    defs = DEFS.replace("__C0__", c0).replace("__C1__", c1).replace("__C2__", c2)
    # Clock/compass center jewel uses a shared radial gradient.
    extra = """
    <radialGradient id="wheelCenter" cx="35%" cy="30%" r="70%">
      <stop offset="0" stop-color="#FFFFFF"/>
      <stop offset="0.5" stop-color="#FFD95A"/>
      <stop offset="1" stop-color="#C27A00"/>
    </radialGradient>
    """
    defs = defs.replace("</defs>", extra + "</defs>")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
{defs}
<defs><clipPath id="card"><rect width="256" height="256" rx="56"/></clipPath></defs>
<g clip-path="url(#card)">
  {backdrop(kind)}
  {glyph(kind)}
</g>
</svg>'''


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    root = pathlib.Path(args.repo_root).resolve()
    themes_dir = root / "themes"
    themes_dir.mkdir(exist_ok=True)

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="frutiger-aero-"))
    try:
        icons: list[tuple[str, pathlib.Path]] = []
        for bundle_id, title, kind in APPS:
            svg = tmp / f"{bundle_id}.svg"
            png = tmp / f"{bundle_id}.png"
            svg.write_text(make_svg(kind))
            subprocess.run(
                ["rsvg-convert", "-w", "256", "-h", "256", str(svg), "-o", str(png)],
                check=True,
            )
            icons.append((bundle_id, png))

        aicon = themes_dir / f"{THEME_ID}.aicon"
        with zipfile.ZipFile(aicon, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for bundle_id, png in icons:
                zf.write(png, arcname=f"{bundle_id}.png")

        chosen = [png for bid, png in icons if bid in
                  ("com.apple.Maps", "com.apple.Music", "com.apple.mobileslideshow", "com.apple.mobilephone")]
        if len(chosen) < 4:
            chosen = [png for _, png in icons[:4]]
        preview = themes_dir / f"{THEME_ID}-preview.png"
        fc = (
            "[0:v]scale=208:208[a];[1:v]scale=208:208[b];"
            "[2:v]scale=208:208[c];[3:v]scale=208:208[d];"
            "[a][b]hstack[top];[c][d]hstack[bot];[top][bot]vstack,"
            "pad=480:480:32:32:color=0x0B1220"
        )
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(chosen[0]), "-i", str(chosen[1]), "-i", str(chosen[2]), "-i", str(chosen[3]),
             "-filter_complex", fc, "-frames:v", "1", str(preview)],
            check=True,
        )

        manifest_path = root / "themes.json"
        manifest = json.loads(manifest_path.read_text())
        entry = {
            "id": THEME_ID,
            "name": "Frutiger Aero",
            "author": "Plug",
            "description": "Skeuomorphic Frutiger Aero: beveled aqua glass, metallic rims, wet highlights, soft drop shadows and detailed 3D objects.",
            "file": f"themes/{THEME_ID}.aicon",
            "preview": f"themes/{THEME_ID}-preview.png",
            "iconCount": len(icons),
            "updatedAt": dt.date.today().isoformat(),
            "titles": {bid: title for bid, title, _ in APPS},
        }
        manifest["themes"] = [t for t in manifest.get("themes", []) if t.get("id") != THEME_ID]
        manifest["themes"].insert(0, entry)
        manifest["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        print(f"built {THEME_ID}: {len(icons)} skeuomorphic icons + preview")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
