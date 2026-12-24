#!/usr/bin/env python3
"""Convert FREE Havoc theme packages into Plug .aicon archives.

Only packages whose Havoc tier is TIER_0 (free) are included. Each theme
package is downloaded from the Havoc repository, its main .theme/IconBundles
folder is read, and 256x256 PNG icons are written as <bundleID>.png inside a
ZIP .aicon archive. Previews are 480x480 2x2 grids generated with ffmpeg.

Usage:
  convert_havoc_themes.py --debs DIR     # use already downloaded .deb files
  convert_havoc_themes.py --download     # fetch free themes from havoc.app
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import pathlib
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
import zipfile

# Havoc sku -> (package id, main theme folder, extra deb filename for the
# package id stored in Packages). N95ThemePack and N95ThemePackV2 are free but
# are N95 icon-shape/widget overlay bundles, not app icon themes, so they are
# excluded.
FREE_THEMES = [
    ("violawhite", "Viola White", "bossgfx", "Viola White.theme",
     "The simple, modern & beautiful white version of Viola."),
    ("kraf", "Kraf", "cachetes092", "Kraf.theme",
     "A colorful and fun iOS icon theme."),
    ("lollipoptheme", "Lollipop", "Thenatis", "Lollipop.theme",
     "A vibrant, glossy and colorful iOS icon theme."),
    ("modern", "modernOS", "nebula", "modernOS.theme",
     "Colorful, happy, modern icons."),
    ("oxyg3n", "Oxyg3n", "cachetes092", "Oxyg3n.theme",
     "A colorful and playful icon theme for iOS."),
    ("col0rant", "Col0rant", "cachetes092", "Col0rant.theme",
     "An eye-catching, colorful icon theme."),
    ("666", "Morandi", "rowandesign", "Morandi.theme",
     "Muted, artistic Morandi-palette app icons."),
    ("zeze", "ZEZE", "23Aaron", "ZEZE.theme",
     "A tropical icon theme with bold colors."),
    ("miso", "Miso", "ty_ios", "Icons.theme",
     "Cute cartoon glyph icons with soft pastel colors."),
    ("vivacity", "Vivacity", "Thenatis", "Vivacity.theme",
     "A vibrant, glossy theme to light up your device."),
    ("felicitypro", "Felicity Pro", "xerus", "Felicity Pro.theme",
     "A more colorful and detailed look for iOS."),
    ("taffy", "Taffy", "stevsarm", "Taffy Icons.theme",
     "Warm, soft candy-colored icons."),
    ("epiphany", "Epiphany", "cyrex", "epiphany.theme",
     "Flat, minimal and elegant icons."),
    ("junipero", "Junipero", "xerus", "Junipero.theme",
     "A polished, colorful theme with crisp glyphs."),
]

# Free Havoc packages that are not app icon themes (kept for documentation).
SKIPPED_FREE = {
    "n95themepack": "N95ThemePack — N95 icon-shape overlay bundles, not app icons",
    "n95themepackv2": "N95ThemePackV2 — N95 icon-shape overlay bundles, not app icons",
}

MAX_ICONS = 300

# Common bundle IDs get friendly names in Plug's importer. Anything else falls
# back to Plug's own friendly-name formatter.
KNOWN_TITLES = {
    "com.apple.AppStore": "App Store", "com.apple.Bridge": "Watch",
    "com.apple.DocumentsApp": "Files", "com.apple.Fitness": "Fitness",
    "com.apple.Health": "Health", "com.apple.Home": "Home",
    "com.apple.Maps": "Maps", "com.apple.Music": "Music",
    "com.apple.Preferences": "Settings", "com.apple.shortcuts": "Shortcuts",
    "com.apple.mobilecal": "Calendar", "com.apple.camera": "Camera",
    "com.apple.mobiletimer": "Clock", "com.apple.MobileAddressBook": "Contacts",
    "com.apple.weather": "Weather", "com.apple.mobilemail": "Mail",
    "com.apple.mobilenotes": "Notes", "com.apple.mobilephone": "Phone",
    "com.apple.mobilesafari": "Safari", "com.apple.MobileSMS": "Messages",
    "com.apple.mobileslideshow": "Photos", "com.apple.reminders": "Reminders",
    "com.apple.calculator": "Calculator", "com.apple.Passbook": "Wallet",
    "com.apple.news": "News", "com.apple.tv": "TV", "com.apple.MobileStore": "iTunes Store",
    "com.apple.podcasts": "Podcasts", "com.apple.facetime": "FaceTime",
    "com.apple.iBooks": "Books", "com.apple.Translate": "Translate",
    "com.apple.measure": "Measure", "com.apple.findmy": "Find My",
    "com.apple.mobileme.fmf1": "Find My Friends", "com.apple.tips": "Tips",
    "com.apple.files": "Files", "com.apple.weather.widget": "Weather",
}
POPULAR_IDS = [
    "com.apple.mobilesafari", "com.apple.mobilephone", "com.apple.MobileSMS",
    "com.apple.MobileAddressBook", "com.apple.mobilemail", "com.apple.Maps",
    "com.apple.mobileslideshow", "com.apple.camera", "com.apple.mobilecal",
    "com.apple.mobiletimer", "com.apple.weather", "com.apple.mobilenotes",
    "com.apple.reminders", "com.apple.calculator", "com.apple.Music",
    "com.apple.AppStore", "com.apple.Health", "com.apple.Preferences",
    "com.apple.DocumentsApp", "com.apple.shortcuts", "com.apple.Passbook",
    "com.apple.facetime", "com.apple.podcasts", "com.apple.tv",
    "net.whatsapp.WhatsApp", "com.burbn.instagram", "com.facebook.Facebook",
    "com.facebook.Messenger", "ph.telegra.Telegraph", "com.atebits.Tweetie2",
    "com.zhiliaoapp.musically", "com.google.ios.youtube", "com.google.Maps",
    "com.spotify.client", "com.netflix.Netflix", "com.toyopagroup.picaboo",
    "com.burbn.instagram.threads", "com.hammerandchisel.discord",
    "com.reddit.Reddit", "com.google.ios.youtube", "com.google.chrome.ios",
    "com.google.Gmail", "com.google.Drive", "com.google.Photos",
    "com.microsoft.Office.Outlook", "com.microsoft.skydrive",
    "com.microsoft.officemobile", "com.microsoft.teams", "com.microsoft.msedge",
    "com.amazon.Amazon", "com.ebay.iphone", "com.ubercab.UberClient",
    "com.ubercab.UberEats", "com.dd.DoorDash", "com.didiglobal.passenger",
    "com.airbnb.app", "com.pinterest", "com.linkedin.LinkedIn",
    "com.zhiliaoapp.musically", "com.tencent.xin", "com.tencent.mqq",
    "com.alipay.iphoneclient", "com.taobao.taobao4iphone",
    "com.autonavi.amap", "com.baidu.map", "com.sina.weibo",
    "com.netease.cloudmusic", "com.tencent.QQMusic", "com.xingin.discover",
]


def fetch_free_index(cache: pathlib.Path) -> dict[str, str]:
    """Return {package_id: filename} for FREE Havoc Themes from Packages."""
    url = "https://havoc.app/Packages"
    req = urllib.request.Request(url, headers={"User-Agent": "Sileo/2.0"})
    text = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    cache.write_text(text)
    out: dict[str, str] = {}
    for para in text.split("\n\n"):
        fields = {}
        for line in para.splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                fields[k.strip()] = v.strip()
        pid = fields.get("Package", "")
        fn = fields.get("Filename", "")
        if pid and fn and "iphoneos-arm64" in fn:
            out[pid] = fn
    return out


def lookup_sku_package_id(sku: str) -> str:
    req = urllib.request.Request(f"https://havoc.app/package/{sku}", headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    m = re.search(r'"packageId":"([^"]+)"', html)
    if not m:
        raise RuntimeError(f"could not resolve package id for {sku}")
    return m.group(1)


def download_deb(sku: str, out_dir: pathlib.Path) -> pathlib.Path:
    dest = out_dir / f"{sku}.deb"
    if dest.exists() and dest.stat().st_size > 10000:
        return dest
    override = {
        "violawhite": "api/download/package/61fc719257c005d8f9996836/com.bousrih.violawhite_1.8_iphoneos-arm64.deb",
        "felicitypro": "api/download/package/6456d857fd175b7b49aba4fb/com.xandesign.felicitypro_4.1_iphoneos-arm64.deb",
    }
    if sku in override:
        fn = override[sku]
    else:
        pid = lookup_sku_package_id(sku)
        index = fetch_free_index(out_dir / "Packages")
        # Case-insensitive package id fallback.
        fn = index.get(pid) or next(
            (v for k, v in index.items() if k.lower() == pid.lower()), None)
        if not fn:
            raise RuntimeError(f"{sku}: package {pid} not found in Havoc Packages")
    req = urllib.request.Request("https://havoc.app/" + fn, headers={"User-Agent": "Sileo/2.0"})
    with urllib.request.urlopen(req, timeout=240) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    return dest


def extract_deb(deb: pathlib.Path, dest: pathlib.Path) -> pathlib.Path:
    """Minimal .deb extractor: ar archive -> data.tar.{gz,xz,zst}."""
    raw = deb.read_bytes()
    if not raw.startswith(b"!<arch>\n"):
        raise RuntimeError(f"{deb} is not an ar archive")
    off = 8
    data: bytes | None = None
    while off + 60 <= len(raw):
        header = raw[off:off + 60]
        name = header[:16].decode("ascii", "replace").strip().rstrip("/")
        try:
            size = int(header[48:58].decode("ascii").strip())
        except ValueError:
            break
        body = raw[off + 60:off + 60 + size]
        off += 60 + size + (size % 2)
        if name.startswith("data.tar"):
            data = body
            break
    if data is None:
        raise RuntimeError(f"{deb} has no data.tar member")
    buf = io.BytesIO(data)
    if data[:2] == b"\x1f\x8b":
        tf = tarfile.open(fileobj=buf, mode="r:gz")
    elif data[:6] == b"\xfd7zXZ\x00":
        tf = tarfile.open(fileobj=buf, mode="r:xz")
    else:
        raise RuntimeError(f"{deb}: unsupported compression {data[:6]!r}")
    with tf:
        tf.extractall(dest, filter="data")
    return dest


def png_size(path: pathlib.Path) -> tuple[int, int]:
    head = path.read_bytes()[:24]
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        return (0, 0)
    return (int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big"))


def bundle_id_from_name(name: str) -> str | None:
    stem = name[:-4] if name.lower().endswith(".png") else name
    stem = re.sub(r"(_large|-large)", "", stem, flags=re.I)
    stem = re.sub(r"@[23]x$", "", stem, flags=re.I)
    stem = re.sub(r"~(iphone|ipad)$", "", stem, flags=re.I)
    stem = stem.strip()
    if " " in stem or "/" in stem or ":" in stem or not stem:
        return None
    if "." not in stem or stem.startswith("."):
        return None
    if len(stem) < 4 or len(stem) > 160:
        return None
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*\.[A-Za-z0-9._-]+", stem):
        return None
    return stem


def collect_icons(iconbundles: pathlib.Path) -> dict[str, pathlib.Path]:
    """Pick the best source PNG for each bundle ID in an IconBundles folder."""
    best: dict[str, tuple[int, pathlib.Path]] = {}
    for p in sorted(iconbundles.iterdir()):
        if not p.is_file() or not p.name.lower().endswith(".png"):
            continue
        bid = bundle_id_from_name(p.name)
        if not bid:
            continue
        w, h = png_size(p)
        if w == 0:
            continue
        score = w * h + (100000 if "-large" in p.name else 0)
        prev = best.get(bid)
        if prev is None or score > prev[0]:
            best[bid] = (score, p)
    return {bid: p for bid, (_, p) in best.items()}


def resize_png(src: pathlib.Path, dst: pathlib.Path, size: int = 256) -> None:
    w, h = png_size(src)
    if (w, h) == (size, size):
        shutil.copyfile(src, dst)
        return
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
        "-vf", f"scale={size}:{size}:flags=lanczos",
        "-frames:v", "1", str(dst),
    ], check=True)


def pick_preview(icons: dict[str, pathlib.Path]) -> list[pathlib.Path]:
    chosen: list[pathlib.Path] = []
    for bid in POPULAR_IDS:
        if bid in icons and icons[bid] not in chosen:
            chosen.append(icons[bid])
        if len(chosen) == 4:
            return chosen
    for bid in sorted(icons):
        if icons[bid] not in chosen:
            chosen.append(icons[bid])
        if len(chosen) == 4:
            break
    return chosen


def build_preview(chosen: list[pathlib.Path], out: pathlib.Path) -> None:
    if len(chosen) < 4:
        raise RuntimeError("need four icons for preview")
    fc = (
        "color=c=0x0B1220:s=480x480[bg];"
        + "".join(f"[{i}:v]scale=208:208:flags=lanczos,format=rgba[s{i}];" for i in range(4))
        + "[bg][s0]overlay=32:32:format=auto[o1];"
        + "[o1][s1]overlay=240:32:format=auto[o2];"
        + "[o2][s2]overlay=32:240:format=auto[o3];"
        + "[o3][s3]overlay=240:240:format=auto[out]"
    )
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for p in chosen:
        cmd += ["-i", str(p)]
    cmd += ["-filter_complex", fc, "-map", "[out]", "-frames:v", "1", str(out)]
    subprocess.run(cmd, check=True)


def select_icons(icons: dict[str, pathlib.Path]) -> list[str]:
    """Choose up to MAX_ICONS: Apple system apps + popular apps first."""
    ids = list(icons)
    if len(ids) <= MAX_ICONS:
        return sorted(ids)
    priority = []
    for bid in POPULAR_IDS + [b for b in sorted(ids) if b.startswith("com.apple.")]:
        if bid in icons and bid not in priority:
            priority.append(bid)
    for bid in sorted(ids):
        if bid not in priority:
            priority.append(bid)
    return priority[:MAX_ICONS]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--debs", help="Directory containing cached <sku>.deb files")
    ap.add_argument("--download", action="store_true", help="Download free .deb packages from havoc.app")
    ap.add_argument("--only", help="Comma-separated sku list")
    args = ap.parse_args()
    root = pathlib.Path(args.repo_root).resolve()
    themes_dir = root / "themes"
    themes_dir.mkdir(exist_ok=True)
    deb_dir = pathlib.Path(args.debs).resolve() if args.debs else pathlib.Path(tempfile.mkdtemp(prefix="havoc-debs-"))
    deb_dir.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="plug-havoc-"))
    only = set(args.only.split(",")) if args.only else None
    try:
        manifest = json.loads((root / "themes.json").read_text())
        for sku, name, author, theme_dir, blurb in FREE_THEMES:
            if only and sku not in only:
                continue
            deb = deb_dir / f"{sku}.deb"
            if not deb.exists():
                if not args.download:
                    raise SystemExit(f"missing {deb}; pass --download or --debs DIR")
                deb = download_deb(sku, deb_dir)
            extract_root = tmp / sku
            extract_deb(deb, extract_root)
            theme_path = None
            for candidate in extract_root.rglob("*.theme"):
                if candidate.is_dir() and candidate.name == theme_dir:
                    theme_path = candidate
                    break
            if theme_path is None:
                matches = [p for p in extract_root.rglob("*.theme") if p.is_dir() and p.name.lower() == theme_dir.lower()]
                theme_path = matches[0] if matches else None
            if theme_path is None:
                raise SystemExit(f"{sku}: theme folder {theme_dir!r} not found")
            iconbundles = theme_path / "IconBundles"
            if not iconbundles.is_dir():
                raise SystemExit(f"{sku}: no IconBundles in {theme_path}")
            all_icons = collect_icons(iconbundles)
            selected = select_icons(all_icons)
            stage = tmp / f"{sku}-out"
            stage.mkdir(exist_ok=True)
            staged: list[tuple[str, pathlib.Path]] = []
            for bid in selected:
                dst = stage / f"{bid}.png"
                resize_png(all_icons[bid], dst, 256)
                staged.append((bid, dst))
            if len(staged) < 4:
                raise SystemExit(f"{sku}: only {len(staged)} valid icons")
            theme_id = f"havoc-{sku}" if sku != "666" else "havoc-morandi"
            aicon = themes_dir / f"{theme_id}.aicon"
            with zipfile.ZipFile(aicon, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
                for bid, png in staged:
                    zf.write(png, arcname=f"{bid}.png")
            preview = themes_dir / f"{theme_id}-preview.png"
            chosen = pick_preview({bid: png for bid, png in staged})
            build_preview(chosen, preview)
            titles = {bid: KNOWN_TITLES[bid] for bid, _ in staged if bid in KNOWN_TITLES}
            desc = f"{blurb} Free Havoc theme by {author}, converted to .aicon."
            entry = {
                "id": theme_id,
                "name": name,
                "author": f"{author} · Havoc",
                "description": desc,
                "file": f"themes/{theme_id}.aicon",
                "preview": f"themes/{theme_id}-preview.png",
                "iconCount": len(staged),
                "updatedAt": dt.date.today().isoformat(),
                "source": f"https://havoc.app/package/{sku}",
                "license": f"Free Havoc theme by {author}. Icons remain the property of their author; converted for personal use with attribution.",
                "titles": titles,
            }
            manifest["themes"] = [t for t in manifest.get("themes", []) if t.get("id") != theme_id]
            # Place Havoc themes before the year-exact iOS packs, after original themes.
            insert_at = len(manifest["themes"])
            for i, t in enumerate(manifest["themes"]):
                if str(t.get("id", "")).startswith("ios-"):
                    insert_at = i
                    break
            manifest["themes"].insert(insert_at, entry)
            print(f"built {theme_id}: {len(staged)}/{len(all_icons)} icons, "
                  f"aicon={aicon.stat().st_size/1e6:.1f}MB, preview={preview.stat().st_size/1024:.0f}KB")
        manifest["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        (root / "themes.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if not args.debs:
            shutil.rmtree(deb_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
