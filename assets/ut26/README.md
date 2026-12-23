# Assets of the ut26 demo

| File | What | Terms |
|---|---|---|
| `logo.svg`, `logo-3200.png` | the untrouble logo (the PNG is the SVG rendered 3200 px wide by `tools/ut26_logo.mjs`) | brand of rhaug GmbH, see `NOTICE.md`; not covered by the GPL |
| `Outfit[wght].ttf` | Outfit, a geometric sans by The Outfit Project Authors | SIL Open Font License 1.1, see `Outfit-OFL.txt` |

`tools/ut26_assets.py` turns these into Spectrum data (`src/ut26/assets_de.inc`, `assets_en.inc`):
the logo as a bitmap, three sizes of the font as glyph tables, all texts, the tunes.

The original intro was made with untrouble's house typeface. That font is licensed and
therefore not in this repository; the generator uses it only if the file is present locally,
otherwise Outfit at weight 800, which matches it closely in weight and width.
