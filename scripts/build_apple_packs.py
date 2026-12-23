#!/usr/bin/env python3
"""Build iOS-era Apple icon packs for the Plug Icon Library.

Scrapes Apple's app icons from https://www.iosicongallery.com, resolves each
app's bundle ID via the public iTunes lookup API, and writes .aicon archives
(ZIPs of <bundleID>.png at 256x256) plus 2x2 preview PNGs and themes.json
entries into the repository root.

Usage:
    python3 scripts/build_apple_packs.py [--repo-root ..]

Requires: python3 (stdlib), ffmpeg on PATH.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

BASE = "https://www.iosicongallery.com"
CDN = "https://cdn.jim-nielsen.com/icongallery/ios"
UA = {"User-Agent": "PlugIconLibraryBuilder/1.0 (+https://jaycetheog081-ux.github.io/iconlibrary/)"}

# (theme id, display era, year through which latest icons are collected)
PACKS = [
    ("ios-27", "iOS 27", 2026),
    ("ios-26", "iOS 26", 2025),
    ("ios-18", "iOS 18", 2024),
    ("ios-17", "iOS 17", 2023),
    ("ios-16", "iOS 16", 2022),
    ("ios-15", "iOS 15", 2021),
    ("ios-14", "iOS 14", 2020),
    ("ios-13", "iOS 13", 2019),
    ("ios-12", "iOS 12", 2018),
    ("ios-11", "iOS 11", 2017),
    ("ios-10", "iOS 10", 2016),
    ("ios-9", "iOS 9", 2015),
    ("ios-8", "iOS 8", 2014),
    ("ios-7", "iOS 7", 2013),
    ("ios-6", "iOS 6", 2012),
    ("ios-5", "iOS 5", 2011),
]

# Former/alternate App Store bundle IDs that should map to the on-device app.
BUNDLE_ALIASES = {
    "com.apple.shortcuts": "is.workflow.my.app",
}

# Icons whose App Store listings were delisted before the lookup API lost them.
MANUAL_BUNDLES = {
    "iphoto-2012-07-14": "com.apple.iphoto",
    "iphoto-2-2013-10-28": "com.apple.iphoto",
    "music-memos-2016-01-22": "com.apple.musicmemos",
}

TITLE_OVERRIDES = {
    "com.apple.Maps": "Maps",
    "com.apple.Music": "Music",
    "com.apple.tv": "TV",
    "com.apple.Passbook": "Wallet",
    "com.apple.iBooks": "Books",
    "com.apple.podcasts": "Podcasts",
    "com.apple.Health": "Health",
    "com.apple.Fitness": "Fitness",
    "com.apple.news": "News",
    "com.apple.games": "Games",
    "com.apple.sports": "Sports",
    "com.apple.rsvp": "Invites",
    "com.apple.music.classical": "Music Classical",
    "com.apple.artistconnect": "Music for Artists",
    "com.apple.wwdc-Release": "Developer",
    "is.workflow.my.app": "Shortcuts",
    "developer.apple.wwdc-Release": "Developer",
    "com.apple.mobilephone": "Phone",
    "com.apple.mobilemail": "Mail",
    "com.apple.mobilecal": "Calendar",
    "com.apple.mobiletimer": "Clock",
    "com.apple.mobilegarageband": "GarageBand",
    "com.apple.iMovie": "iMovie",
    "com.apple.iCloudDriveApp": "iCloud Drive",
    "com.apple.musicmemos": "Music Memos",
    "com.apple.MobileStore": "iTunes Store",
    "com.apple.MobileSMS": "Messages",
    "com.apple.mobileslideshow": "Photos",
    "com.apple.mobilesafari": "Safari",
    "com.apple.mobilenotes": "Notes",
    "com.apple.calculator": "Calculator",
    "com.apple.mobileme.fmf1": "Find My Friends",
    "com.apple.mobileme.fmip1": "Find My iPhone",
    "com.apple.Holdem": "Texas Hold 'em",
    "com.apple.mobilelogic": "Logic Pro",
    "com.apple.FinalCutApp": "Final Cut Pro",
    "com.apple.FinalCutApp.companion": "Final Cut Camera",
}

# Icons that were merged into a newer app; drop the old bundle once the
# replacement icon exists, so cumulative packs do not contain dead shortcuts.
OBSOLETE = [
    ("com.apple.mobileme.fmip1", "com.apple.findmy", 2020),
    ("com.apple.videos", "com.apple.tv", 2020),
    ("com.apple.iCloudDriveApp", "com.apple.DocumentsApp", 2025),
]


def fetch(url: str, timeout: int = 40) -> bytes:
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise RuntimeError(f"GET {url}: {last}")


def fetch_text(url: str) -> str:
    return fetch(url).decode("utf-8", "replace")


def scrape_apple_listing(cache: pathlib.Path) -> list[dict]:
    cached = cache / "apple_icons.json"
    if cached.is_file():
        raw = json.loads(cached.read_text())
        return [{"href": h, "title": t, "date": d} for h, t, d in raw]

    items: list[dict] = []
    seen = set()
    path = "/developers/apple/"
    for _ in range(30):
        html = fetch_text(BASE + path)
        for m in re.finditer(
            r'<a\s+href="(/icons/[^"]+/)"\s+title="([^"]+)"(.*?)</a>', html, re.S
        ):
            href, title, block = m.groups()
            dm = re.search(r'data-date="([^"]+)"', block)
            date = dm.group(1) if dm else ""
            if href not in seen:
                seen.add(href)
                items.append({"href": href, "title": title, "date": date})
        nm = re.search(r"href='(/developers/apple/md/\d+)'", html)
        if not nm:
            break
        path = nm.group(1)

    cached.write_text(json.dumps([[i["href"], i["title"], i["date"]] for i in items]))
    return items


def scrape_pages(items: list[dict], cache: pathlib.Path) -> list[dict]:
    cached = cache / "apple_pages.json"
    if cached.is_file():
        return json.loads(cached.read_text())

    def one(item: dict) -> dict:
        html = fetch_text(BASE + item["href"])
        appid = re.search(r"apps\.apple\.com/app/id(\d+)", html)
        slug = item["href"].strip("/").split("/")[-1]
        return {
            "href": item["href"],
            "slug": slug,
            "title": item["title"],
            "date": item["date"],
            "appid": appid.group(1) if appid else None,
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        pages = list(pool.map(one, items))
    cached.write_text(json.dumps(pages))
    return pages


def resolve_bundles(pages: list[dict], cache: pathlib.Path) -> dict[str, dict]:
    cached = cache / "itunes_lookup.json"
    if cached.is_file():
        lookup = json.loads(cached.read_text())
    else:
        lookup: dict[str, dict] = {}
        ids = sorted({p["appid"] for p in pages if p.get("appid")})
        for i in range(0, len(ids), 40):
            chunk = ids[i : i + 40]
            url = "https://itunes.apple.com/lookup?" + urllib.parse.urlencode(
                {"id": ",".join(chunk), "country": "us", "entity": "software"}
            )
            data = json.loads(fetch_text(url))
            for res in data.get("results", []):
                lookup[str(res["trackId"])] = {
                    "bundleId": res.get("bundleId"),
                    "trackName": res.get("trackName"),
                }
        cached.write_text(json.dumps(lookup, indent=1))

    for p in pages:
        slug = p["slug"]
        info = lookup.get(str(p.get("appid"))) if p.get("appid") else None
        bid = (info or {}).get("bundleId") or MANUAL_BUNDLES.get(slug)
        if bid:
            bid = BUNDLE_ALIASES.get(bid, bid)
        p["bundleId"] = bid
        p["storeName"] = (info or {}).get("trackName")
    return lookup


def icon_256(slug: str, cache: pathlib.Path) -> pathlib.Path:
    out = cache / "256" / f"{slug}.png"
    if out.is_file() and out.stat().st_size > 0:
        return out
    src = cache / "src" / f"{slug}.png"
    if not src.is_file():
        src.parent.mkdir(parents=True, exist_ok=True)
        raw = None
        for size in ("1024", "512"):
            try:
                raw = fetch(f"{CDN}/{slug}/{size}.png")
                break
            except RuntimeError:
                continue
        if raw is None:
            raise RuntimeError(f"no source image for {slug}")
        src.write_bytes(raw)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(src), "-vf", "scale=256:256:flags=lanczos",
            "-frames:v", "1", str(out),
        ],
        check=True,
    )
    return out


def display_title(p: dict) -> str:
    bid = p["bundleId"]
    return TITLE_OVERRIDES.get(bid) or p.get("title") or p.get("storeName") or bid


def select_for_year(pages: list[dict], year: int) -> list[dict]:
    """Return only icons posted for that exact year/iOS release.

    Packs are intentionally not cumulative: iOS 18 (2024) contains the icons
    from 2024, iOS 17 (2023) the icons from 2023, and so on.
    """
    latest: dict[str, dict] = {}
    for p in pages:
        bid = p.get("bundleId")
        if not bid or not p.get("date"):
            continue
        if int(p["date"][:4]) != year:
            continue
        cur = latest.get(bid)
        if cur is None or p["date"] >= cur["date"]:
            latest[bid] = p
    return sorted(latest.values(), key=lambda p: display_title(p).lower())


def make_preview(icons: list[dict], cache: pathlib.Path, out: pathlib.Path) -> None:
    priority = [
        "com.apple.mobilesafari",
        "com.apple.MobileSMS",
        "com.apple.mobileslideshow",
        "com.apple.mobilephone",
        "com.apple.Music",
        "com.apple.camera",
        "com.apple.mobilemail",
        "com.apple.maps",
        "com.apple.weather",
        "com.apple.mobiletimer",
    ]
    chosen: list[dict] = []
    for bid in priority:
        match = next((p for p in icons if p["bundleId"] == bid), None)
        if match and match not in chosen:
            chosen.append(match)
        if len(chosen) == 4:
            break
    for p in icons:
        if len(chosen) == 4:
            break
        if p not in chosen:
            chosen.append(p)
    if len(chosen) < 4:
        shutil.copy2(icon_256(icons[0]["slug"], cache), out)
        return
    files = [str(icon_256(p["slug"], cache)) for p in chosen]
    fc = (
        "[0:v]scale=208:208[a];[1:v]scale=208:208[b];"
        "[2:v]scale=208:208[c];[3:v]scale=208:208[d];"
        "[a][b]hstack[top];[c][d]hstack[bot];[top][bot]vstack,"
        "pad=480:480:32:32:color=0x0B1220"
    )
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-i", files[0], "-i", files[1], "-i", files[2], "-i", files[3],
         "-filter_complex", fc, "-frames:v", "1", str(out)],
        check=True,
    )


def build_pack(root: pathlib.Path, cache: pathlib.Path, theme_id: str, era: str,
               year: int, pages: list[dict], previews: bool = True) -> dict:
    icons = select_for_year(pages, year)
    if not icons:
        raise RuntimeError(f"no icons for {era} ({year})")
    aicon = root / "themes" / f"{theme_id}.aicon"
    with zipfile.ZipFile(aicon, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in icons:
            zf.write(icon_256(p["slug"], cache), arcname=f"{p['bundleId']}.png")

    preview_name = f"themes/{theme_id}-preview.png"
    if previews:
        make_preview(icons, cache, root / preview_name)

    titles = {}
    for p in icons:
        titles[p["bundleId"]] = display_title(p)

    if year == 2025:
        blurb = "Apple system app icons released in 2025 for the iOS 26 Liquid Glass redesign."
    elif year == 2026:
        blurb = "Apple system app icons updated in 2026 for iOS 27."
    else:
        blurb = f"Apple system app icons released in {year} for the {era} era."
    return {
        "id": theme_id,
        "name": f"{era} Icons",
        "author": "iOS Icon Gallery",
        "description": blurb + " Sourced from iosicongallery.com.",
        "file": f"themes/{theme_id}.aicon",
        "preview": preview_name,
        "iconCount": len(icons),
        "updatedAt": dt.date.today().isoformat(),
        "titles": dict(sorted(titles.items(), key=lambda kv: kv[1].lower())),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--cache", default="")
    args = ap.parse_args()
    root = pathlib.Path(args.repo_root).resolve()
    (root / "themes").mkdir(exist_ok=True)

    cache = pathlib.Path(args.cache) if args.cache else pathlib.Path(
        tempfile.mkdtemp(prefix="plug-apple-packs-")
    )
    cache.mkdir(parents=True, exist_ok=True)
    try:
        items = scrape_apple_listing(cache)
        pages = scrape_pages(items, cache)
        resolve_bundles(pages, cache)
        usable = [p for p in pages if p.get("bundleId")]
        print(f"scraped {len(pages)} Apple icons, {len(usable)} with bundle IDs")

        new_entries = []
        for theme_id, era, year in PACKS:
            entry = build_pack(root, cache, theme_id, era, year, usable)
            new_entries.append(entry)
            print(f"{theme_id}: {entry['iconCount']} icons -> {entry['file']}")

        manifest_path = root / "themes.json"
        manifest = json.loads(manifest_path.read_text())
        new_ids = {e["id"] for e in new_entries}
        old = [t for t in manifest.get("themes", []) if t.get("id") not in new_ids]
        manifest["themes"] = new_entries + old
        manifest["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        print(f"themes.json now has {len(manifest['themes'])} themes")
    finally:
        if not args.cache:
            shutil.rmtree(cache, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
