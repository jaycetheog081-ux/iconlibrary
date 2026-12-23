# Plug Icon Library

Community **`.aicon`** icon themes for [Plug](https://github.com/cobradagoat/plug), served at:

**https://jaycetheog081-ux.github.io/iconlibrary**

Plug's **Icon Themer → Import .aicon / icon theme → Community** tab fetches
[`themes.json`](themes.json) live each time it opens/refreshes, so any newly
published theme appears in the app immediately.

## Theme format

An `.aicon` file is a ZIP archive containing PNG icons named by bundle ID:

```text
com.apple.Maps.png
com.apple.Music.png
com.apple.mobileslideshow.png
```

PNG icons are read at 256×256 and installed by Plug as profile-less WebClips.

## Publish a theme

1. Create a ZIP of your `<bundleID>.png` files and rename it to `<id>.aicon`.
2. Upload it to [`themes/`](themes/) along with a square preview PNG.
3. Add an entry to [`themes.json`](themes.json):

```json
{
  "id": "your-theme",
  "name": "Your Theme",
  "author": "Your Name",
  "description": "Short description shown in Plug and on this site.",
  "file": "themes/your-theme.aicon",
  "preview": "themes/your-theme-preview.png",
  "iconCount": 8,
  "updatedAt": "2026-12-23",
  "titles": {
    "com.apple.Maps": "Maps"
  }
}
```

You can do this entirely from GitHub's mobile web upload UI. A push/PR runs
the validation workflow to check `themes.json`, the `.aicon` archive, and
bundle-ID-named PNGs.

## Bundled starter themes

- **Aurora** — cyan/indigo gradients
- **Mono** — monochrome minimal icons
- **Ember** — warm orange/crimson gradients

## Bundled iOS era packs

The library includes Apple system icon packs for **iOS 5 through iOS 27**
(`ios-5` ... `ios-18`, `ios-26`, `ios-27`), collected from
[Apple icons on iOS Icon Gallery](https://www.iosicongallery.com/developers/apple/).
Each pack takes the newest icon per app as of that year and maps App Store IDs to
on-device bundle IDs using the public iTunes lookup API.

Rebuild them with:

```bash
python3 scripts/build_apple_packs.py --repo-root .
```

Requires `ffmpeg` (for 256×256 downsizing and 2×2 preview montages).

## Expanded iOS packs + extra themes

Each iOS pack (iOS 5 through iOS 27) now contains a much larger, year-exact
stock icon set collected from public archives:

- **iOS 27** — official current App Store artwork for Apple apps
- **iOS 18** — IPSW-extracted iOS 18 icon masters (`HaloRage/ios18-square-app-icons`)
- **iOS 17/16/15/14** — `iosiconrepo/icons16`, `Lost-Entrepreneur439/ios-15-icons` and iOS 13-era art for extra apps
- **iOS 13/12** — `aroundsketch/Apple-App-Icons` iOS 13 artwork renders
- **iOS 11** — `nateansel/iOS-11-icons` plus iOS 10 SVG gaps
- **iOS 10** — `troy351/iOS10-SVG-ICONS`
- **iOS 9–7** — `smartiphone7/ios-7-theme`
- **iOS 6–5** — `MariahWest/ClassicLook`

Rebuild them with `python3 scripts/expand_ios_packs.py --repo-root .`.

Five additional original themes are included:

- **Frutiger Aero** — skeuomorphic aqua glass with detailed 3D objects
- **Neon Grid** — synthwave neon outlines and cyan/magenta grid
- **Sakura** — blush gradients and cherry blossom petals
- **Clay Pop** — pastel claymorphism
- **Pixel Arcade** — 8-bit pixel-art badges
- **Blueprint** — engineering blue with schematic line icons

Rebuild the new themes with `python3 scripts/build_new_themes.py --repo-root .`.
