# Notices

## zxlab

Copyright (C) 2026 Ronald Hartwig. Licensed under the GNU General Public License,
version 3 or later; see `LICENSE`.

`tools/bas2tap.py`, the BASIC converter, is a Python port of zmakebas by Russell Marks (1998,
public domain; maintained at https://github.com/z00m128/zmakebas), including the fixes for
four bugs found in it. `tools/patches/zmakebas-zxlab.patch` contains the same fixes for the C
original. The patch may be used without any restriction, like zmakebas itself.

`web/basic.mjs` and the tests re-implement the *behaviour* of the Spectrum's BASIC line
checker. They contain no code from the ROM.

## Not in this repository: downloaded by the setup

Nothing in this list is redistributed here. The setup (`setup.sh`, on Windows `setup.cmd`)
fetches each item from its original source at a pinned version and verifies a checksum.

| What | Author | Licence | Source |
|---|---|---|---|
| JSSpeccy 3.2, the emulator | Matt Westcott | GPL-3.0 | https://github.com/gasman/jsspeccy3 (release v3.2) |
| sjasmplus 1.24.1, the assembler | aprisobal and contributors | BSD-3-Clause; bundles Lua and other parts under their own licences | https://github.com/z00m128/sjasmplus (release v1.24.1: on Windows the program from the Windows archive, elsewhere built from the source archive) |

JSSpeccy is installed into `web/jsspeccy/` on your machine with its licence text. Two things
differ from the release: its source map is left out, and one padding byte is added to each of
its loader snapshots in `tapeloaders/` to work around a loading bug (`tools/jsspeccy_fix.py`).

**Spectrum ROMs.** The JSSpeccy release contains images of the Sinclair ZX Spectrum ROMs.
These are copyright Amstrad. In 1999 Amstrad stated that emulator authors may distribute
them, provided the copyright messages are not altered and nothing is charged for them, and
that Amstrad retains the copyright. zxlab uses the 48K ROM only, through JSSpeccy, and for
the tests in `tests/`. The JSSpeccy release also contains Pentagon and TR-DOS ROM images;
zxlab does not use them.

## Not in this repository: installed by the setup with `--dev`

zmakebas (Russell Marks, public domain; https://github.com/z00m128/zmakebas, commit 667090f),
built from its source with the patch above as the reference for `tests/convtest.py`; not on
Windows. SkoolKit (Richard Dymond, GPL-3.0), NumPy (BSD-3-Clause), Pillow (MIT-CMU), imageio-ffmpeg
(BSD-2-Clause; it downloads an FFmpeg binary, GPL), playwright-core (Apache-2.0) and the
Chromium build Playwright downloads.

## In this repository under their own terms

**Outfit** (`assets/ut26/Outfit[wght].ttf`), Copyright 2021 The Outfit Project Authors, SIL
Open Font License 1.1; the licence is in `assets/ut26/Outfit-OFL.txt`. The glyph bitmaps in
`src/ut26/assets_de.inc`, `src/ut26/assets_en.inc` and in the `ut26` tapes are rendered from
this font.

**The untrouble logo and name** (`assets/ut26/logo.svg`, `logo-3200.png`, and their bitmaps in
the generated data and tapes) are a brand of rhaug GmbH. They are included so that the demo
can be built, run and passed on unchanged. The GPL does not cover them and grants no right to
use them for anything else. The German claims in the demo are quoted from untrouble.de.

The original intro, and the video made from it, use untrouble's house typeface, a licensed
font. Neither that font nor any data rendered from it is part of this repository.

## Trademarks

ZX Spectrum and Sinclair are trademarks of their respective owners. zxlab is a hobby project
and is not affiliated with or endorsed by them.
