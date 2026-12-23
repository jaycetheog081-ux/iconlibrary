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
