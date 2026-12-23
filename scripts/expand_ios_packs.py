#!/usr/bin/env python3
"""Expand the year-specific iOS icon packs from public archive sources.

Sources used:
  * iOS 27  — current official Apple App Store artwork via the iTunes lookup API
  * iOS 18  — HaloRage/ios18-square-app-icons (IPSW extracted iOS 18 masters)
  * iOS 17/16 — iosiconrepo/icons16 ZIP + Lost-Entrepreneur439/ios-15-icons
  * iOS 15/14 — Lost-Entrepreneur439/ios-15-icons (+ iOS 13 art for extra apps)
  * iOS 13/12 — aroundsketch/Apple-App-Icons (iOS 13 artwork renders)
  * iOS 11  — nateansel/iOS-11-icons contact sheet (+ iOS 10 SVGs for gaps)
  * iOS 10  — troy351/iOS10-SVG-ICONS
  * iOS 9–7 — smartiphone7/ios-7-theme
  * iOS 6–5 — MariahWest/ClassicLook + pixdoet/ios6-icons

Existing icons are preserved; new icons overwrite matching bundle IDs. A
reduced 256x256 PNG is written for every entry and each pack gets a preview.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import lzma
import pathlib
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
import zipfile

RAW = "https://raw.githubusercontent.com"
UA = {"User-Agent": "PlugIconLibrary/1.0 (ios pack builder)"}

TITLES = {
    "com.apple.AppStore": "App Store", "com.apple.iBooks": "Books",
    "com.apple.calculator": "Calculator", "com.apple.mobilecal": "Calendar",
    "com.apple.camera": "Camera", "com.apple.mobiletimer": "Clock",
    "com.apple.compass": "Compass", "com.apple.MobileAddressBook": "Contacts",
    "com.apple.facetime": "FaceTime", "com.apple.DocumentsApp": "Files",
    "com.apple.findmy": "Find My", "com.apple.Fitness": "Fitness",
    "com.apple.freeform": "Freeform", "com.apple.Home": "Home",
    "com.apple.Magnifier": "Magnifier", "com.apple.mobilemail": "Mail",
    "com.apple.Maps": "Maps", "com.apple.measure": "Measure",
    "com.apple.MobileSMS": "Messages", "com.apple.Music": "Music",
    "com.apple.news": "News", "com.apple.mobilenotes": "Notes",
    "com.apple.mobileslideshow": "Photos", "com.apple.podcasts": "Podcasts",
    "com.apple.reminders": "Reminders", "com.apple.mobilesafari": "Safari",
    "com.apple.Preferences": "Settings", "is.workflow.my.app": "Shortcuts",
    "com.apple.tips": "Tips", "com.apple.Translate": "Translate",
    "com.apple.mobilephone": "Phone", "com.apple.Passbook": "Wallet",
    "com.apple.MobileStore": "iTunes Store", "com.apple.tv": "TV",
    "com.apple.videos": "Videos", "com.apple.weather": "Weather",
    "com.apple.VoiceMemos": "Voice Memos", "com.apple.Bridge": "Watch",
    "com.apple.mobilegarageband": "GarageBand", "com.apple.iMovie": "iMovie",
    "com.apple.Keynote": "Keynote", "com.apple.Numbers": "Numbers",
    "com.apple.Pages": "Pages", "com.apple.Playgrounds": "Swift Playgrounds",
    "com.apple.RealityComposer": "Reality Composer", "com.apple.Health": "Health",
    "com.apple.mobileme.fmf1": "Find My Friends",
    "com.apple.mobileme.fmip1": "Find My iPhone",
    "com.apple.musicmemos": "Music Memos",
    "com.apple.musicapps.remote": "Remote", "com.apple.Remote": "Remote",
    "com.apple.itunesu": "iTunes U", "com.apple.store.Jolly": "Apple Store",
    "com.apple.business-essentials": "Apple Business Essentials",
    "com.apple.sports": "Apple Sports", "com.apple.rsvp": "Apple Invites",
    "com.apple.journal": "Journal", "com.apple.Passwords": "Passwords",
    "com.apple.games": "Games", "com.apple.music.classical": "Music Classical",
    "com.apple.artistconnect": "Music for Artists",
    "com.apple.supportapp": "Apple Support",
    "com.apple.GenerativePlaygroundApp": "Image Playground",
    "com.apple.FinalCutApp": "Final Cut Pro",
    "com.apple.FinalCutApp.companion": "Final Cut Camera",
    "com.apple.TestFlight": "TestFlight",
    "com.apple.AppStoreConnect": "App Store Connect",
    "com.apple.Photo-Booth": "Photo Booth", "com.apple.classroom": "Classroom",
    "com.apple.clips": "Clips",
    "com.apple.airport.mobileairportutility": "AirPort Utility",
    "com.apple.gamecenter": "Game Center",
    "com.apple.appleseed.FeedbackAssistant": "Feedback Assistant",
    "com.apple.maps.bogota-surveyp": "Indoor Survey",
    "com.apple.Schoolwork": "Schoolwork", "com.apple.schoolwork": "Schoolwork",
    "com.apple.MusicMemos": "Music Memos",
}

PACK_ORDER = ["ios-27", "ios-26", "ios-18", "ios-17", "ios-16", "ios-15",
              "ios-14", "ios-13", "ios-12", "ios-11", "ios-10", "ios-9",
              "ios-8", "ios-7", "ios-6", "ios-5"]

IOS7_STOCK = [
    "com.apple.AppStore", "com.apple.Bridge", "com.apple.DocumentsApp",
    "com.apple.Health", "com.apple.Home", "com.apple.Maps",
    "com.apple.MobileAddressBook", "com.apple.MobileSMS", "com.apple.MobileStore",
    "com.apple.Music", "com.apple.Passbook", "com.apple.Preferences",
    "com.apple.VoiceMemos", "com.apple.calculator", "com.apple.camera",
    "com.apple.compass", "com.apple.findmy", "com.apple.iBooks",
    "com.apple.measure", "com.apple.mobilemail", "com.apple.mobileme.fmip1",
    "com.apple.mobilenotes", "com.apple.mobilephone", "com.apple.mobilesafari",
    "com.apple.mobileslideshow", "com.apple.mobiletimer", "com.apple.news",
    "com.apple.podcasts", "com.apple.reminders", "com.apple.shortcuts",
    "com.apple.stocks", "com.apple.tips", "com.apple.videos",
    "com.apple.weather",
]

AROUND_MAP = {
    "Activity": "com.apple.Fitness", "AppStore": "com.apple.AppStore",
    "AppleStore": "com.apple.store.Jolly", "AppleTV": "com.apple.tv",
    "Books": "com.apple.iBooks", "Calculator": "com.apple.calculator",
    "Calendar": "com.apple.mobilecal", "Camera": "com.apple.camera",
    "Classroom": "com.apple.classroom", "Clips": "com.apple.clips",
    "Clock": "com.apple.mobiletimer", "Compass": "com.apple.compass",
    "Contacts": "com.apple.MobileAddressBook", "FaceTime": "com.apple.facetime",
    "Files": "com.apple.DocumentsApp", "FindMy": "com.apple.findmy",
    "Health": "com.apple.Health", "Home": "com.apple.Home",
    "Keynote": "com.apple.Keynote", "LogicRemote": "com.apple.musicapps.remote",
    "Mail": "com.apple.mobilemail", "Maps": "com.apple.Maps",
    "Measure": "com.apple.measure", "Messages": "com.apple.MobileSMS",
    "Music": "com.apple.Music", "MusicMemos": "com.apple.musicmemos",
    "News": "com.apple.news", "Notes": "com.apple.mobilenotes",
    "Numbers": "com.apple.Numbers", "Pages": "com.apple.Pages",
    "Phone": "com.apple.mobilephone", "Photos": "com.apple.mobileslideshow",
    "Podcasts": "com.apple.podcasts", "RealityComposer": "com.apple.RealityComposer",
    "Reminders": "com.apple.reminders", "Remote": "com.apple.Remote",
    "Safari": "com.apple.mobilesafari", "Settings": "com.apple.Preferences",
    "Stocks": "com.apple.stocks", "Support": "com.apple.supportapp",
    "SwiftPlaygrounds": "com.apple.Playgrounds", "TestFlight": "com.apple.TestFlight",
    "Tips": "com.apple.tips", "Videos": "com.apple.videos",
    "VoiceMemos": "com.apple.VoiceMemos", "Wallet": "com.apple.Passbook",
    "Weather": "com.apple.weather", "iMovie": "com.apple.iMovie",
    "iTunesStore": "com.apple.MobileStore", "iTunesU": "com.apple.itunesu",
}

IOS16_MAP = {
    "App Store": "com.apple.AppStore", "Books": "com.apple.iBooks",
    "Calendar": "com.apple.mobilecal", "Camera": "com.apple.camera",
    "FaceTime": "com.apple.facetime", "Files": "com.apple.DocumentsApp",
    "Find My": "com.apple.findmy", "Fitness": "com.apple.Fitness",
    "Freeform": "com.apple.freeform", "Home": "com.apple.Home",
    "Magnifier": "com.apple.Magnifier", "Mail": "com.apple.mobilemail",
    "Maps": "com.apple.Maps", "Messages": "com.apple.MobileSMS",
    "Music": "com.apple.Music", "News": "com.apple.news",
    "Notes": "com.apple.mobilenotes", "Photos": "com.apple.mobileslideshow",
    "Podcasts": "com.apple.podcasts", "Reminders": "com.apple.reminders",
    "Safari": "com.apple.mobilesafari", "Settings": "com.apple.Preferences",
    "Shortcuts": "is.workflow.my.app", "Tips": "com.apple.tips",
    "Translate": "com.apple.Translate",
}

IOS10_MAP = {
    "AppStore": "com.apple.AppStore", "AppleStore": "com.apple.store.Jolly",
    "Calculator": "com.apple.calculator", "Calendar": "com.apple.mobilecal",
    "Camera": "com.apple.camera", "Clock": "com.apple.mobiletimer",
    "Compass": "com.apple.compass", "Contacts": "com.apple.MobileAddressBook",
    "FaceTime": "com.apple.facetime",
    "FindMyFriends": "com.apple.mobileme.fmf1",
    "FindMyiPhone": "com.apple.mobileme.fmip1",
    "GarageBand": "com.apple.mobilegarageband", "Health": "com.apple.Health",
    "Home": "com.apple.Home", "Keynote": "com.apple.Keynote",
    "Mail": "com.apple.mobilemail", "Maps": "com.apple.Maps",
    "Messages": "com.apple.MobileSMS", "Music": "com.apple.Music",
    "News": "com.apple.news", "Notes": "com.apple.mobilenotes",
    "Numbers": "com.apple.Numbers", "Pages": "com.apple.Pages",
    "Phone": "com.apple.mobilephone", "Photos": "com.apple.mobileslideshow",
    "Podcasts": "com.apple.podcasts", "Reminders": "com.apple.reminders",
    "Safari": "com.apple.mobilesafari", "Settings": "com.apple.Preferences",
    "Stocks": "com.apple.stocks", "TV": "com.apple.tv", "Tips": "com.apple.tips",
    "Videos": "com.apple.videos", "VoiceMemos": "com.apple.VoiceMemos",
    "Wallet": "com.apple.Passbook", "Watch": "com.apple.Bridge",
    "Weather": "com.apple.weather", "iBooks": "com.apple.iBooks",
    "iMovie": "com.apple.iMovie", "iTunesStore": "com.apple.MobileStore",
    "iTunesU": "com.apple.itunesu",
}

IOS11_CELLS = [
    ("Files", "com.apple.DocumentsApp"), ("App Store", "com.apple.AppStore"),
    ("TV", "com.apple.tv"), ("Calculator", "com.apple.calculator"),
    ("Home", "com.apple.Home"),
    ("Phone", "com.apple.mobilephone"), ("Mail", "com.apple.mobilemail"),
    ("News", "com.apple.news"), ("FaceTime", "com.apple.facetime"),
    ("Clips", "com.apple.clips"),
    ("Maps", "com.apple.Maps"), ("Wallet", "com.apple.Passbook"),
    ("Workflow", "is.workflow.my.app"), ("Contacts", "com.apple.MobileAddressBook"),
    ("Notes", "com.apple.mobilenotes"),
    ("Reminders", "com.apple.reminders"), ("Tips", "com.apple.tips"),
    ("iTunes Store", "com.apple.MobileStore"), ("Photos", "com.apple.mobileslideshow"),
    ("Camera", "com.apple.camera"),
    ("Voice Memos", "com.apple.VoiceMemos"), ("Weather", "com.apple.weather"),
    ("Stocks", "com.apple.stocks"), ("Calendar", "com.apple.mobilecal"),
    ("Find My Friends", "com.apple.mobileme.fmf1"),
    ("Health", "com.apple.Health"), ("Clock", "com.apple.mobiletimer"),
    ("Books", "com.apple.iBooks"), ("Messages", "com.apple.MobileSMS"),
    ("Podcasts", "com.apple.podcasts"),
    ("Watch", "com.apple.Bridge"), ("Find My iPhone", "com.apple.mobileme.fmip1"),
]

HALO_MANUAL = {
    "Apple Business": "com.apple.business-essentials",
    "Apple Sports": "com.apple.sports",
    "Apple Store": "com.apple.store.Jolly",
    "Final Cut Camera": "com.apple.FinalCutApp.companion",
    "Final Cut Pro": "com.apple.FinalCutApp",
    "GarageBand": "com.apple.mobilegarageband",
    "Image Playground": "com.apple.GenerativePlaygroundApp",
    "Keynote": "com.apple.Keynote",
    "Music Classical": "com.apple.music.classical",
    "Numbers": "com.apple.Numbers",
    "Pages": "com.apple.Pages",
    "TestFlight": "com.apple.TestFlight",
    "iMovie": "com.apple.iMovie",
}


class Fetch:
    def __init__(self, cache: pathlib.Path):
        self.cache = cache
        cache.mkdir(parents=True, exist_ok=True)

    def bytes(self, url: str) -> bytes:
        key = hashlib.sha256(url.encode()).hexdigest()
        path = self.cache / key
        if path.is_file():
            return path.read_bytes()
        last = None
        for _ in range(3):
            try:
                req = urllib.request.Request(url, headers=UA)
                data = urllib.request.urlopen(req, timeout=45).read()
                path.write_bytes(data)
                return data
            except Exception as exc:  # noqa: BLE001
                last = exc
        raise RuntimeError(f"GET {url}: {last}")

    def text(self, url: str) -> str:
        return self.bytes(url).decode("utf-8", "replace")


def q(s: str) -> str:
    return urllib.parse.quote(s)


def to_png(src: pathlib.Path, dst: pathlib.Path, crop: tuple[int, int, int, int] | None = None,
           mask: pathlib.Path | None = None) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    vf = []
    if crop:
        x, y, w, h = crop
        vf.append(f"crop={w}:{h}:{x}:{y}")
    if mask:
        # Scale the source first, then let alphamerge attach the rounded mask.
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-i", str(mask)]
        filters = []
        if crop:
            filters.append(f"[0:v]crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]},scale=256:256[img]")
        else:
            filters.append("[0:v]scale=256:256[img]")
        filters.append("[1:v]scale=256:256[mask]")
        filters.append("[img][mask]alphamerge[out]")
        cmd += ["-filter_complex", ";".join(filters), "-map", "[out]", "-frames:v", "1", str(dst)]
        subprocess.run(cmd, check=True)
        return
    vf.append("scale=256:256:flags=lanczos")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
         "-vf", ",".join(vf), "-frames:v", "1", str(dst)],
        check=True,
    )


def crop_rounded(src: pathlib.Path, dst: pathlib.Path,
                 crop: tuple[int, int, int, int], size: int = 256) -> None:
    """Crops, scales and applies an anti-aliased rounded-square alpha mask."""
    x, y, w, h = crop
    raw = subprocess.check_output([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(src),
        "-vf", f"crop={w}:{h}:{x}:{y},scale={size}:{size}:flags=lanczos",
        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgba", "-",
    ])
    buf = bytearray(raw)
    radius = size * 0.223
    for py in range(size):
        for px in range(size):
            alpha = 1.0
            cx = px + 0.5
            cy = py + 0.5
            corners = [
                (radius, radius),
                (size - radius, radius),
                (radius, size - radius),
                (size - radius, size - radius),
            ]
            for j, (ox, oy) in enumerate(corners):
                # Only check the corner quadrant this pixel belongs to.
                in_x = cx < radius if j in (0, 2) else cx > size - radius
                in_y = cy < radius if j in (0, 1) else cy > size - radius
                if in_x and in_y:
                    dist = ((cx - ox) ** 2 + (cy - oy) ** 2) ** 0.5
                    alpha = max(0.0, min(1.0, radius - dist + 0.5))
                    break
            i = (py * size + px) * 4
            buf[i + 3] = int(round(255 * alpha))
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{size}x{size}", "-i", "-",
        "-frames:v", "1", str(dst),
    ], input=bytes(buf), check=True)


def rounded_mask(path: pathlib.Path, size: int, radius: int) -> pathlib.Path:
    svg = path.with_suffix(".svg")
    svg.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
        f'<rect width="{size}" height="{size}" rx="{radius}" ry="{radius}" fill="#ffffff"/></svg>'
    )
    subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size), str(svg), "-o", str(path)], check=True)
    return path


def title_for(bundle_id: str) -> str:
    if bundle_id in TITLES:
        return TITLES[bundle_id]
    last = bundle_id.split(".")[-1]
    return last


def load_pack(root: pathlib.Path, theme_id: str, tmp: pathlib.Path) -> dict[str, bytes]:
    """Loads an existing pack as bundleID -> PNG bytes."""
    zpath = root / "themes" / f"{theme_id}.aicon"
    result: dict[str, bytes] = {}
    if not zpath.is_file():
        return result
    dest = tmp / f"existing-{theme_id}"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with zipfile.ZipFile(zpath) as zf:
        for name in zf.namelist():
            if name.lower().endswith(".png") and "/" not in name and not name.startswith("._"):
                result[name[:-4]] = zf.read(name)
    return result


def add_png(icons: dict[str, bytes], bundle_id: str, data: bytes) -> None:
    icons[bundle_id] = data


def download_png(fetch: Fetch, icons: dict[str, bytes], bundle_id: str, url: str,
                 tmp: pathlib.Path) -> bool:
    try:
        raw = fetch.bytes(url)
    except Exception:  # noqa: BLE001
        return False
    src = tmp / f"{hashlib.sha1(url.encode()).hexdigest()}.img"
    src.write_bytes(raw)
    dst = tmp / f"{hashlib.sha1(url.encode()).hexdigest()}.png"
    try:
        to_png(src, dst)
        icons[bundle_id] = dst.read_bytes()
        return True
    except Exception:  # noqa: BLE001
        return False


def process_into(fetch: Fetch, icons: dict[str, bytes], src: pathlib.Path, bundle_id: str,
                 out_tmp: pathlib.Path, crop: tuple[int, int, int, int] | None = None,
                 mask: pathlib.Path | None = None) -> None:
    dst = out_tmp / f"{bundle_id}-{src.suffix.lstrip('.')}.png"
    to_png(src, dst, crop=crop, mask=mask)
    add_png(icons, bundle_id, dst.read_bytes())


def fetch_parallel(fetch: Fetch, requests: list[tuple[str, str, pathlib.Path]],
                   icons: dict[str, bytes], tmp: pathlib.Path) -> None:
    def one(item: tuple[str, str, pathlib.Path]) -> tuple[str, bytes] | None:
        bid, url, _ = item
        try:
            raw = fetch.bytes(url)
        except Exception:  # noqa: BLE001
            return None
        src = tmp / f"{hashlib.sha1((bid + url).encode()).hexdigest()}.img"
        src.write_bytes(raw)
        dst = src.with_suffix(".png")
        try:
            to_png(src, dst)
            return bid, dst.read_bytes()
        except Exception:  # noqa: BLE001
            return None
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for result in pool.map(one, requests):
            if result:
                icons[result[0]] = result[1]


# --------------------------- sources -------------------------------------

def source_ios27(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    pages = json.loads((tmp.parent / "cache" / "apple_pages.json").read_text()) if False else None
    # Use the cached pages/lookup from build_apple_packs if available, else fetch listing.
    appids = set()
    cache_dir = tmp.parent / "cache"
    if (cache_dir / "apple_pages.json").is_file():
        for p in json.loads((cache_dir / "apple_pages.json").read_text()):
            if p.get("appid"):
                appids.add(str(p["appid"]))
    if not appids:
        # Minimal known Apple stock app IDs used by the official App Store artwork.
        appids = {"1146562112", "1146560473", "1584215428", "1108187390",
                  "1108187098", "915056765", "1069513131", "1110145109",
                  "1108185179", "1110145091", "1242545199", "1232058109",
                  "1160481993", "1584215688", "1069511488", "1067456176",
                  "1108187803", "1146562108", "1584216193", "1069509450",
                  "375380948", "408709785", "6443742539", "6469552837"}
    results: dict[str, str] = {}
    ids = sorted(appids)
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        url = "https://itunes.apple.com/lookup?" + urllib.parse.urlencode(
            {"id": ",".join(chunk), "country": "us", "entity": "software"}
        )
        try:
            data = json.loads(fetch.text(url))
        except Exception:  # noqa: BLE001
            continue
        for res in data.get("results", []):
            bid = res.get("bundleId")
            art = res.get("artworkUrl512") or res.get("artworkUrl100")
            if bid and art and bid not in results:
                results[bid] = art
    icons: dict[str, bytes] = {}
    reqs = [(bid, art, tmp) for bid, art in results.items()]
    fetch_parallel(fetch, reqs, icons, tmp)
    return icons


def source_ios18(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    base = RAW + "/HaloRage/ios18-square-app-icons/main"
    manifest = fetch.text(f"{base}/MANIFEST.tsv").splitlines()
    src_dir = tmp.parent / "repos" / "halo"
    icons: dict[str, bytes] = {}
    use_local = (src_dir / ".git").exists()
    reqs: list[tuple[str, str, pathlib.Path]] = []
    for line in manifest[1:]:
        parts = line.split("\t")
        if len(parts) < 6 or parts[1] != "OK":
            continue
        name, note = parts[0], parts[5]
        m = re.search(r"(com\.apple\.[A-Za-z0-9.\-]+)", note)
        bid = m.group(1) if m else HALO_MANUAL.get(name)
        if not bid:
            continue
        if use_local:
            try:
                raw = subprocess.check_output(
                    ["git", "-C", str(src_dir), "show", f"HEAD:icons/{name}.png"]
                )
            except subprocess.CalledProcessError:
                continue
            src = tmp / f"halo-{bid}.png"
            src.write_bytes(raw)
            dst = tmp / f"halo-{bid}-out.png"
            try:
                to_png(src, dst)
                icons[bid] = dst.read_bytes()
            except Exception:  # noqa: BLE001
                pass
        else:
            reqs.append((bid, f"{base}/icons/{q(name)}.png", tmp))
    if reqs:
        fetch_parallel(fetch, reqs, icons, tmp)
    return icons


def source_ios16_zip(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    icons: dict[str, bytes] = {}
    cache = tmp.parent / "ios16"
    if not cache.exists() or not any(cache.rglob("*.*")):
        cache.mkdir(parents=True, exist_ok=True)
        url = RAW + "/iosiconrepo/icons16/main/" + q("iOS 16 Icons.zip")
        zpath = tmp / "icons16.zip"
        zpath.write_bytes(fetch.bytes(url))
        with zipfile.ZipFile(zpath) as zf:
            zf.extractall(cache)
    best: dict[str, tuple[int, pathlib.Path]] = {}
    for p in cache.rglob("*"):
        if not p.is_file() or "__MACOSX" in p.parts:
            continue
        if p.suffix.lower() not in (".png", ".webp", ".jpg", ".jpeg"):
            continue
        stem = p.stem
        bid = IOS16_MAP.get(stem)
        if not bid:
            continue
        try:
            from pathlib import Path
            size = p.stat().st_size
        except Exception:  # noqa: BLE001
            continue
        if bid not in best or size > best[bid][0]:
            best[bid] = (size, p)
    for bid, (_, p) in best.items():
        try:
            process_into(fetch, icons, p, bid, tmp)
        except Exception:  # noqa: BLE001
            pass
    return icons


def source_ios15(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    base = RAW + "/Lost-Entrepreneur439/ios-15-icons/main/" + q("Library/Themes/iOS 15 Icons.theme/IconBundles")
    reqs = [(bid, f"{base}/{bid}-large.png", tmp) for bid in IOS7_STOCK]
    # use actual bundle list from the package where available
    extra = ["com.apple.Translate", "com.apple.appleseed.FeedbackAssistant",
             "com.apple.gamecenter", "com.apple.mobileme.fmf1", "com.apple.tv",
             "com.apple.videos", "com.apple.findmy", "com.apple.Health",
             "com.apple.DocumentsApp", "com.apple.measure"]
    for bid in extra:
        if not any(r[0] == bid for r in reqs):
            reqs.append((bid, f"{base}/{bid}-large.png", tmp))
    icons: dict[str, bytes] = {}
    fetch_parallel(fetch, reqs, icons, tmp)
    return icons


def source_aroundsketch(fetch: Fetch, tmp: pathlib.Path, names: list[str]) -> dict[str, bytes]:
    base = RAW + "/aroundsketch/Apple-App-Icons/master/Dribbble/Apple"
    src_dir = tmp.parent / "repos" / "aroundsketch"
    use_local = (src_dir / ".git").exists()
    icons: dict[str, bytes] = {}
    for name in names:
        bid = AROUND_MAP.get(name)
        if not bid:
            continue
        raw = None
        if use_local:
            try:
                raw = subprocess.check_output(
                    ["git", "-C", str(src_dir), "show", f"HEAD:Dribbble/Apple/{name}/800.jpg"]
                )
            except subprocess.CalledProcessError:
                raw = None
        if raw is None:
            try:
                raw = fetch.bytes(f"{base}/{q(name)}/800.jpg")
            except Exception:  # noqa: BLE001
                continue
        src = tmp / f"around-{name}.jpg"
        src.write_bytes(raw)
        dst = tmp / f"around-{bid}.png"
        try:
            # The artwork render is 800x600 with a 340x340 icon centred at (400, 300).
            to_png(src, dst, crop=(250, 150, 300, 300))
            icons[bid] = dst.read_bytes()
        except Exception:  # noqa: BLE001
            pass
    return icons


def source_ios7(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    base = RAW + "/smartiphone7/ios-7-theme/main/" + q("Library/Themes/iO.theme/IconBundles")
    src_dir = tmp.parent / "repos" / "ios7"
    use_local = (src_dir / ".git").exists()
    icons: dict[str, bytes] = {}
    reqs = []
    for bid in IOS7_STOCK:
        if use_local:
            try:
                raw = subprocess.check_output(
                    ["git", "-C", str(src_dir), "show", f"HEAD:Library/Themes/iO.theme/IconBundles/{bid}-large.png"]
                )
            except subprocess.CalledProcessError:
                continue
            src = tmp / f"ios7-{bid}.png"
            src.write_bytes(raw)
            dst = tmp / f"ios7-{bid}-out.png"
            try:
                to_png(src, dst)
                icons[bid] = dst.read_bytes()
            except Exception:  # noqa: BLE001
                pass
        else:
            reqs.append((bid, f"{base}/{bid}-large.png", tmp))
    if reqs:
        fetch_parallel(fetch, reqs, icons, tmp)
    return icons


def source_ios10(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    base = RAW + "/troy351/iOS10-SVG-ICONS/gh-pages/images/icon"
    src_dir = tmp.parent / "repos" / "ios10"
    use_local = (src_dir / ".git").exists()
    icons: dict[str, bytes] = {}
    for name, bid in IOS10_MAP.items():
        raw = None
        if use_local:
            try:
                raw = subprocess.check_output(
                    ["git", "-C", str(src_dir), "show", f"HEAD:images/icon/{name}.svg"]
                )
            except subprocess.CalledProcessError:
                raw = None
        if raw is None:
            try:
                raw = fetch.bytes(f"{base}/{name}.svg")
            except Exception:  # noqa: BLE001
                continue
        svg = tmp / f"ios10-{name}.svg"
        svg.write_bytes(raw)
        dst = tmp / f"ios10-{bid}.png"
        try:
            subprocess.run(["rsvg-convert", "-w", "256", "-h", "256", str(svg), "-o", str(dst)], check=True)
            icons[bid] = dst.read_bytes()
        except Exception:  # noqa: BLE001
            pass
    return icons


def source_ios11(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    icons: dict[str, bytes] = {}
    sheet = tmp / "ios11_Icons.png"
    local = tmp.parent / "ios11_Icons.png"
    if local.is_file():
        shutil.copy2(local, sheet)
    else:
        sheet.write_bytes(fetch.bytes(RAW + "/nateansel/iOS-11-icons/master/Icons.png"))
    # The 960x1320 sheet uses a regular grid: icons are 120x120 at
    # (60 + 180*col, 60 + 180*row). Reapply the rounded mask with clean alpha.
    for index, (_, bid) in enumerate(IOS11_CELLS):
        col, row = index % 5, index // 5
        crop = (60 + col * 180, 60 + row * 180, 120, 120)
        dst = tmp / f"ios11-{bid}.png"
        try:
            crop_rounded(sheet, dst, crop)
            icons[bid] = dst.read_bytes()
        except Exception:  # noqa: BLE001
            pass
    return icons


def source_classic6(fetch: Fetch, tmp: pathlib.Path) -> dict[str, bytes]:
    icons: dict[str, bytes] = {}
    src_dir = tmp.parent / "classic6"
    if not (src_dir / "Library/Themes/ClassicLook.theme/IconBundles").is_dir():
        deb = tmp / "classic6.deb"
        deb.write_bytes(fetch.bytes(RAW + "/MariahWest/ClassicLook/main/com.mariah.ClassicLook_1.2.2_iphoneos-arm.deb"))
        d = deb.read_bytes()
        off = 8
        data = None
        while off + 60 <= len(d):
            hdr = d[off:off + 60]
            name = hdr[:16].decode(errors="ignore").strip()
            try:
                size = int(hdr[48:58].decode().strip())
            except ValueError:
                break
            off += 60
            payload = d[off:off + size]
            off += size + (size % 2)
            if name.startswith("data.tar"):
                if name.endswith(".xz"):
                    data = lzma.decompress(payload)
                elif name.endswith(".gz"):
                    import gzip
                    data = gzip.decompress(payload)
                else:
                    data = payload
        if data is None:
            return icons
        tar = tmp / "classic6.tar"
        tar.write_bytes(data)
        src_dir.mkdir(parents=True, exist_ok=True)
        subprocess.run(["tar", "-xf", str(tar), "-C", str(src_dir)], check=True)
    bundle_dir = src_dir / "Library/Themes/ClassicLook.theme/IconBundles"
    for p in sorted(bundle_dir.glob("com.apple.*-large.png")):
        bid = p.name[:-len("-large.png")]
        if bid == "com.apple.nike":
            continue
        dst = tmp / f"classic6-{bid}.png"
        try:
            to_png(p, dst)
            icons[bid] = dst.read_bytes()
        except Exception:  # noqa: BLE001
            pass
    # Fix a couple of legacy filename spellings.
    for old, new in [("com.apple.tv.png", "com.apple.tv"), ("com.apple.itunesu", "com.apple.itunesu")]:
        if old in icons and old != new:
            icons[new] = icons.pop(old)
    return icons


# --------------------------- pack writer --------------------------------

def write_pack(root: pathlib.Path, theme_id: str, era: str, year: int,
               icons: dict[str, bytes], tmp: pathlib.Path, source_note: str) -> dict:
    themes = root / "themes"
    themes.mkdir(exist_ok=True)
    ordered = sorted(icons.items(), key=lambda kv: title_for(kv[0]).lower())
    aicon = themes / f"{theme_id}.aicon"
    with zipfile.ZipFile(aicon, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for bid, data in ordered:
            zf.writestr(f"{bid}.png", data)
    # preview 2x2 montage of the pack's most recognisable icons
    priority = ["com.apple.mobilesafari", "com.apple.MobileSMS",
                "com.apple.mobileslideshow", "com.apple.mobilephone",
                "com.apple.Music", "com.apple.camera", "com.apple.MobileAddressBook"]
    chosen: list[tuple[str, bytes]] = []
    for bid in priority:
        if bid in icons and len(chosen) < 4:
            chosen.append((bid, icons[bid]))
    for bid, data in ordered:
        if len(chosen) == 4:
            break
        if all(b != bid for b, _ in chosen):
            chosen.append((bid, data))
    preview = themes / f"{theme_id}-preview.png"
    if len(chosen) >= 4:
        paths = []
        for i, (bid, data) in enumerate(chosen[:4]):
            p = tmp / f"prev-{theme_id}-{i}.png"
            p.write_bytes(data)
            paths.append(str(p))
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
             "-i", paths[0], "-i", paths[1], "-i", paths[2], "-i", paths[3],
             "-filter_complex", fc, "-map", "[out]", "-frames:v", "1", str(preview)],
            check=True,
        )
    return {
        "id": theme_id, "name": f"{era} Icons", "author": "Community Archives",
        "description": f"{source_note} Year-exact {era} ({year}) stock icon collection with {len(ordered)} icons.",
        "file": f"themes/{theme_id}.aicon", "preview": f"themes/{theme_id}-preview.png",
        "iconCount": len(ordered), "updatedAt": dt.date.today().isoformat(),
        "titles": {bid: title_for(bid) for bid, _ in ordered},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-root", default=str(pathlib.Path(__file__).resolve().parent.parent))
    ap.add_argument("--cache", default="")
    args = ap.parse_args()
    root = pathlib.Path(args.repo_root).resolve()
    base_tmp = pathlib.Path(args.cache) if args.cache else pathlib.Path(tempfile.mkdtemp(prefix="plug-ios-expand-"))
    base_tmp.mkdir(parents=True, exist_ok=True)
    fetch = Fetch(base_tmp / "downloads")
    tmp = base_tmp / "work"
    tmp.mkdir(exist_ok=True)
    try:
        print("fetching sources…")
        ios27 = source_ios27(fetch, tmp)
        ios18 = source_ios18(fetch, tmp)
        ios16 = source_ios16_zip(fetch, tmp)
        ios15 = source_ios15(fetch, tmp)
        ios10 = source_ios10(fetch, tmp)
        ios11 = source_ios11(fetch, tmp)
        ios7 = source_ios7(fetch, tmp)
        classic = source_classic6(fetch, tmp)
        names = ["Activity", "AppStore", "AppleStore", "AppleTV", "Books", "Calculator",
                 "Calendar", "Camera", "Classroom", "Clips", "Clock", "Compass",
                 "Contacts", "FaceTime", "Files", "FindMy", "Health", "Home",
                 "Keynote", "LogicRemote", "Mail", "Maps", "Measure", "Messages",
                 "Music", "MusicMemos", "News", "Notes", "Numbers", "Pages", "Phone",
                 "Photos", "Podcasts", "RealityComposer", "Reminders", "Remote",
                 "Safari", "Settings", "Stocks", "Support", "SwiftPlaygrounds",
                 "TestFlight", "Tips", "Videos", "VoiceMemos", "Wallet", "Weather",
                 "iMovie", "iTunesStore", "iTunesU"]
        ios13 = source_aroundsketch(fetch, tmp, names)
        print("fetched:", {k: len(v) for k, v in [
            ("27", ios27), ("18", ios18), ("16", ios16), ("15", ios15),
            ("13", ios13), ("11", ios11), ("10", ios10), ("7", ios7), ("6", classic)]})

        packs: dict[str, dict[str, bytes]] = {}
        for tid in PACK_ORDER:
            packs[tid] = load_pack(root, tid, tmp)

        # iOS 27: official current App Store artwork + 2026 gallery updates.
        packs["ios-27"].update(ios27)
        # iOS 18: full IPSW-extracted iOS 18 masters.
        packs["ios-18"].update(ios18)
        # iOS 17/16: iOS 16 archive + iOS 15 stock icons for unchanged apps.
        ios17 = dict(ios16)
        for bid, data in ios15.items():
            ios17.setdefault(bid, data)
        packs["ios-16"].update(ios17)
        packs["ios-17"].update(ios17)
        # iOS 15/14: iOS 15 stock icons, plus iOS 13 art for extra apps in 14.
        packs["ios-15"].update(ios15)
        ios14 = dict(ios15)
        for bid, data in ios13.items():
            ios14.setdefault(bid, data)
        packs["ios-14"].update(ios14)
        # iOS 13: iOS 13 artwork renders; iOS 12: same era minus post-12 apps.
        packs["ios-13"].update(ios13)
        ios12 = {bid: data for bid, data in ios13.items()
                 if bid not in ("com.apple.findmy", "com.apple.RealityComposer")}
        packs["ios-12"].update(ios12)
        # iOS 11: iOS 11 contact-sheet reproductions + iOS 10 SVG gaps.
        ios11_full = dict(ios10)
        ios11_full.update(ios11)
        packs["ios-11"].update(ios11_full)
        # iOS 10: SVG set.
        packs["ios-10"].update(ios10)
        # iOS 9/8/7: iOS 7 icon set.
        for tid in ("ios-9", "ios-8", "ios-7"):
            packs[tid].update(ios7)
        # iOS 6/5: classic iOS 6 icons; iOS 5 without Passbook/News.
        packs["ios-6"].update(classic)
        ios5 = {bid: data for bid, data in classic.items()
                if bid not in ("com.apple.Passbook", "com.apple.news")}
        packs["ios-5"].update(ios5)

        meta = {
            "ios-27": ("iOS 27", 2026, "Official App Store artwork for iOS 27 / 2026 Apple apps."),
            "ios-26": ("iOS 26", 2025, "Apple's 2025 iOS 26 Liquid Glass system app icons."),
            "ios-18": ("iOS 18", 2024, "IPSW-extracted iOS 18 system app icon masters."),
            "ios-17": ("iOS 17", 2023, "iOS 17-era stock app icons collected from community archives."),
            "ios-16": ("iOS 16", 2022, "iOS 16 and iOS 15 stock app icons collected from community archives."),
            "ios-15": ("iOS 15", 2021, "iOS 15 stock app icons extracted from a community theme."),
            "ios-14": ("iOS 14", 2020, "iOS 14-era stock app icons collected from community archives."),
            "ios-13": ("iOS 13", 2019, "iOS 13 stock app artwork from Apple App Icon renders."),
            "ios-12": ("iOS 12", 2018, "iOS 12-era stock app icons from community archives."),
            "ios-11": ("iOS 11", 2017, "iOS 11 stock app icons plus iOS 10 SVG gaps."),
            "ios-10": ("iOS 10", 2016, "iOS 10 default app icons rendered from SVG sources."),
            "ios-9": ("iOS 9", 2015, "iOS 9-era iOS 7-style stock app icons."),
            "ios-8": ("iOS 8", 2014, "iOS 8-era iOS 7-style stock app icons."),
            "ios-7": ("iOS 7", 2013, "iOS 7 stock app icons from a community theme."),
            "ios-6": ("iOS 6", 2012, "Classic skeuomorphic iOS 6 stock app icons."),
            "ios-5": ("iOS 5", 2011, "Classic iOS 5-era stock app icons."),
        }
        manifest_path = root / "themes.json"
        manifest = json.loads(manifest_path.read_text())
        existing = {t["id"]: t for t in manifest.get("themes", [])}
        new_entries = []
        for tid in PACK_ORDER:
            era, year, note = meta[tid]
            icons = packs[tid]
            entry = write_pack(root, tid, era, year, icons, tmp, note)
            new_entries.append(entry)
            print(f"{tid}: {entry['iconCount']} icons")
        other = [t for t in manifest.get("themes", []) if t.get("id") not in PACK_ORDER]
        manifest["themes"] = new_entries + other
        manifest["updated"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        print("done; total themes", len(manifest["themes"]))
    finally:
        if not args.cache:
            shutil.rmtree(base_tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
