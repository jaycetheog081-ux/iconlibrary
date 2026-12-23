#!/usr/bin/env python3
"""Build the original Frutiger Aero icon theme for Plug.

All artwork is generated from vector shapes in this script (glossy aqua glass,
bubbles, waves and foliage); no third-party icon artwork is included.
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
    "pin": ("#0EA5E9", "#38BDF8", "#22C55E"),
    "music": ("#06B6D4", "#38BDF8", "#818CF8"),
    "flower": ("#22D3EE", "#34D399", "#FDE68A"),
    "bubble": ("#0EA5E9", "#22D3EE", "#34D399"),
    "calc": ("#14B8A6", "#38BDF8", "#A7F3D0"),
    "notes": ("#65A30D", "#A3E635", "#38BDF8"),
    "clock": ("#0284C7", "#38BDF8", "#7DD3FC"),
    "camera": ("#0891B2", "#22D3EE", "#4ADE80"),
    "compass": ("#2563EB", "#38BDF8", "#34D399"),
    "weather": ("#0EA5E9", "#7DD3FC", "#FDE047"),
    "mail": ("#0284C7", "#38BDF8", "#BAE6FD"),
    "person": ("#0D9488", "#2DD4BF", "#99F6E4"),
    "phone": ("#16A34A", "#4ADE80", "#BBF7D0"),
    "calendar": ("#DC2626", "#FB7185", "#FED7AA"),
    "check": ("#0891B2", "#2DD4BF", "#BEF264"),
    "heart": ("#DB2777", "#FB7185", "#F9A8D4"),
}


def glyph(kind: str) -> str:
    if kind == "pin":
        return """
        <path d="M128 54c-27 0-49 22-49 49 0 37 49 88 49 88s49-51 49-88c0-27-22-49-49-49z" fill="#ffffff" fill-opacity="0.92"/>
        <circle cx="128" cy="103" r="18" fill="#38BDF8"/>
        <circle cx="122" cy="96" r="7" fill="#ffffff" fill-opacity="0.85"/>"""
    if kind == "music":
        return """
        <g fill="#ffffff" fill-opacity="0.94">
          <ellipse cx="96" cy="178" rx="25" ry="18" transform="rotate(-18 96 178)"/>
          <ellipse cx="170" cy="160" rx="25" ry="18" transform="rotate(-18 170 160)"/>
          <rect x="114" y="82" width="11" height="98" rx="5"/>
          <rect x="188" y="64" width="11" height="98" rx="5"/>
          <path d="M114 82l85-18v27l-85 18z"/>
        </g>"""
    if kind == "flower":
        petals = []
        for i in range(6):
            a = i * 60
            petals.append(
                f'<ellipse cx="128" cy="76" rx="27" ry="47" fill="#ffffff" fill-opacity="0.86" '
                f'transform="rotate({a} 128 128)"/>'
            )
        return "".join(petals) + '<circle cx="128" cy="128" r="24" fill="#FDE047" fill-opacity="0.95"/>'
    if kind == "bubble":
        return """
        <path d="M58 74c0-17 14-30 31-30h78c17 0 31 13 31 30v54c0 17-14 30-31 30h-41l-30 27 4-27H89c-17 0-31-13-31-30z"
              fill="#ffffff" fill-opacity="0.93"/>
        <circle cx="98" cy="103" r="9" fill="#38BDF8"/><circle cx="128" cy="103" r="9" fill="#38BDF8"/><circle cx="158" cy="103" r="9" fill="#38BDF8"/>"""
    if kind == "calc":
        return """
        <rect x="70" y="48" width="116" height="160" rx="24" fill="#ffffff" fill-opacity="0.92"/>
        <rect x="86" y="66" width="84" height="30" rx="10" fill="#0EA5E9" fill-opacity="0.55"/>
        <g fill="#0EA5E9" fill-opacity="0.85">
          <circle cx="102" cy="126" r="12"/><circle cx="154" cy="126" r="12"/>
          <circle cx="102" cy="162" r="12"/><circle cx="154" cy="162" r="12"/>
        </g>"""
    if kind == "notes":
        return """
        <rect x="66" y="52" width="124" height="152" rx="22" fill="#ffffff" fill-opacity="0.93"/>
        <g stroke="#22C55E" stroke-width="9" stroke-linecap="round" stroke-opacity="0.8">
          <path d="M92 100h72"/><path d="M92 130h72"/><path d="M92 160h48"/>
        </g>"""
    if kind == "clock":
        return """
        <circle cx="128" cy="128" r="74" fill="#ffffff" fill-opacity="0.92"/>
        <circle cx="128" cy="128" r="62" fill="none" stroke="#38BDF8" stroke-width="6" stroke-opacity="0.6"/>
        <path d="M128 78v54l34 22" fill="none" stroke="#0284C7" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/>"""
    if kind == "camera":
        return """
        <rect x="48" y="82" width="160" height="104" rx="24" fill="#ffffff" fill-opacity="0.92"/>
        <rect x="98" y="64" width="60" height="26" rx="10" fill="#ffffff" fill-opacity="0.92"/>
        <circle cx="128" cy="134" r="38" fill="#0891B2" fill-opacity="0.8"/>
        <circle cx="128" cy="134" r="23" fill="#BAE6FD"/><circle cx="139" cy="123" r="8" fill="#ffffff" fill-opacity="0.9"/>"""
    if kind == "compass":
        ticks = "".join(
            f'<line x1="128" y1="64" x2="128" y2="76" stroke="#0284C7" stroke-width="5" '
            f'stroke-linecap="round" transform="rotate({i*45} 128 128)"/>' for i in range(8)
        )
        return f"""
        <circle cx="128" cy="128" r="78" fill="#ffffff" fill-opacity="0.93"/>
        <circle cx="128" cy="128" r="65" fill="none" stroke="#38BDF8" stroke-width="5" stroke-opacity="0.55"/>
        {ticks}
        <path d="M128 74l15 43-15 43-15-43z" fill="#EF4444"/>
        <path d="M128 182l-15-43 15-22 15 22z" fill="#0EA5E9"/>
        <circle cx="128" cy="128" r="8" fill="#ffffff" stroke="#0284C7" stroke-width="4"/>"""
    if kind == "weather":
        return """
        <circle cx="102" cy="104" r="38" fill="#FDE047"/>
        <g stroke="#FDE047" stroke-width="9" stroke-linecap="round">
          <path d="M102 44v-12"/><path d="M50 104H38"/><path d="M66 68L57 59"/><path d="M138 68l9-9"/>
        </g>
        <path d="M78 168c-18 0-32-13-32-29 0-15 12-27 27-29 6-24 27-40 51-40 27 0 49 20 51 46 15 4 25 17 25 32 0 19-16 34-36 34z"
              fill="#ffffff" fill-opacity="0.93"/>"""
    if kind == "mail":
        return """
        <rect x="52" y="76" width="152" height="108" rx="20" fill="#ffffff" fill-opacity="0.93"/>
        <path d="M60 92l68 52 68-52" fill="none" stroke="#38BDF8" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>"""
    if kind == "person":
        return """
        <circle cx="128" cy="100" r="38" fill="#ffffff" fill-opacity="0.93"/>
        <path d="M58 204c4-43 33-66 70-66s66 23 70 66z" fill="#ffffff" fill-opacity="0.93"/>"""
    if kind == "phone":
        return """
        <path d="M96 58c10 0 17 6 21 16l11 28c4 10 1 19-7 25l-13 10c11 21 28 38 49 49l10-13c6-8 15-11 25-7l28 11c10 4 16 11 16 21 0 27-20 44-47 44-73 0-167-94-167-167 0-27 17-47 44-47z"
              fill="#ffffff" fill-opacity="0.94" transform="translate(18 4) scale(0.86)"/>"""
    if kind == "calendar":
        dots = "".join(
            f'<circle cx="{92 + (i % 3) * 36}" cy="{126 + (i // 3) * 28}" r="8" fill="#0EA5E9" fill-opacity="0.85"/>'
            for i in range(6)
        )
        return f"""
        <rect x="62" y="58" width="132" height="150" rx="22" fill="#ffffff" fill-opacity="0.94"/>
        <rect x="62" y="58" width="132" height="44" rx="22" fill="#F87171" fill-opacity="0.88"/>
        <rect x="62" y="84" width="132" height="18" fill="#F87171" fill-opacity="0.88"/>
        {dots}"""
    if kind == "check":
        return """
        <g fill="#ffffff" fill-opacity="0.93">
          <circle cx="88" cy="94" r="16"/><rect x="116" y="84" width="86" height="18" rx="9"/>
          <circle cx="88" cy="136" r="16"/><rect x="116" y="126" width="70" height="18" rx="9"/>
          <circle cx="88" cy="178" r="16"/><rect x="116" y="168" width="80" height="18" rx="9"/>
        </g>
        <path d="M74 142l12 13 27-30" fill="none" stroke="#16A34A" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>"""
    if kind == "heart":
        return """
        <path d="M128 202C72 164 54 136 54 108c0-24 18-42 41-42 15 0 27 8 33 20 6-12 18-20 33-20 23 0 41 18 41 42 0 28-18 56-74 94z"
              fill="#ffffff" fill-opacity="0.94"/>"""
    return ""


def make_svg(kind: str) -> str:
    c0, c1, c2 = PALETTES[kind]
    bubbles = []
    for (x, y, r) in [(52, 58, 16), (204, 72, 10), (216, 184, 20), (64, 198, 12), (176, 44, 7)]:
        bubbles.append(
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="#ffffff" fill-opacity="0.16" '
            f'stroke="#ffffff" stroke-opacity="0.55" stroke-width="2"/>'
            f'<circle cx="{x - r*0.25:.0f}" cy="{y - r*0.3:.0f}" r="{max(1.5, r*0.22):.1f}" fill="#ffffff" fill-opacity="0.75"/>'
        )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0.9" y2="1">
    <stop offset="0" stop-color="{c0}"/>
    <stop offset="0.55" stop-color="{c1}"/>
    <stop offset="1" stop-color="{c2}"/>
  </linearGradient>
  <radialGradient id="glow" cx="26%" cy="18%" r="72%">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.58"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="glass" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.34"/>
    <stop offset="0.5" stop-color="#ffffff" stop-opacity="0.06"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0.14"/>
  </linearGradient>
  <clipPath id="card"><rect width="256" height="256" rx="56"/></clipPath>
</defs>
<g clip-path="url(#card)">
  <rect width="256" height="256" fill="url(#bg)"/>
  <rect width="256" height="256" fill="url(#glow)"/>
  <path d="M0 190c42-28 82 10 128-8s86-34 128-14v88H0z" fill="#ffffff" fill-opacity="0.10"/>
  <path d="M0 214c46-24 78 8 128-6s88-28 128-12v60H0z" fill="#0EA5E9" fill-opacity="0.16"/>
  {''.join(bubbles)}
  <g>{glyph(kind)}</g>
  <path d="M14 14h228c0 52-26 86-114 92C40 100 14 66 14 14z" fill="url(#glass)"/>
  <rect x="18" y="18" width="220" height="220" rx="46" fill="none" stroke="#ffffff" stroke-opacity="0.32" stroke-width="3"/>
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

        # 2x2 preview montage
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
            "description": "Glossy aqua glass, glossy bubbles, gentle waves and fresh green highlights — an original Frutiger Aero set.",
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
        print(f"built {THEME_ID}: {len(icons)} icons + preview")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
