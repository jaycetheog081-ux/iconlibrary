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
