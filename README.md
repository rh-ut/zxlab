# zxlab

Write **Sinclair BASIC** and **Z80 assembler** for the ZX Spectrum 48K and watch the result
in the browser. The editor behaves like the real machine: a line is only accepted when you
press ENTER, and only if the Spectrum's own ROM would accept it.

![The zxlab page: emulator on the left, program list and BASIC editor on the right](docs/zxlab.png)

*Deutsche Fassung: [README.de.md](README.de.md)*

## What is in the box

- **A page with the emulator** ([JSSpeccy 3](https://github.com/gasman/jsspeccy3)), a list of
  your programs and a small IDE for BASIC. Save, and the program is converted to a tape and
  started in the emulator. The page speaks English and German (switch in the header), lets you
  pick the model (48K, 128K, Pentagon) and delete programs; deleted sources go to `trash/`.
- **An instant syntax check that follows the 48K ROM.** Keywords are entered through
  suggestions: type `L` and you are offered `LET`, `LIST`, `LLIST`, `LOAD`, `LPRINT`; type `E`
  and only `LET` remains. Suggestions depend on the position in the line (after `IF a=1` a `t`
  offers only `THEN`). An invalid line is refused with the error position blinking, like the
  `?` of the original editor.
- **A build chain for text files**: `src/*.bas` (via zmakebas) and `src/*.asm` (via sjasmplus)
  become `.tap` files with one `make`. The page reloads a running program after each build.
- **Tools to check your work without a real Spectrum**: `tools/shot.mjs` takes a screenshot of
  the running emulator; `tools/film.py` runs a machine code program in a simulator and writes
  single frames, contact sheets, a WAV or a frame-exact MP4 with border stripes and beeper sound.
- **A demo**, `ut26`: a two-minute intro for the 48K in German (`ut26`) and English (`ut26en`).
  See below.

## Quick start

Linux, macOS or WSL with `bash`, `curl`, `unzip`, `tar` (with xz), `patch`, `make`, a C and a
C++ compiler and `python3`. Node.js is optional (syntax check during `make`; screenshots
need Node.js 20 or newer).
Developed and tested on Linux Mint 22; macOS and WSL are untested.

    git clone <this repository> zxlab
    cd zxlab
    ./setup.sh        # fetches the emulator, builds the assembler and the BASIC converter
    make serve        # http://127.0.0.1:8040/

`setup.sh` downloads three things that are deliberately not part of this repository, each
from its original source, at a pinned version and with a checksum: JSSpeccy 3.2 (which bundles
the Spectrum ROM images), sjasmplus and zmakebas. See [NOTICE.md](NOTICE.md).

If you only want the demo: the ready-made tapes are in [`tapes/`](tapes/) and load in any
Spectrum emulator, or on a real machine.

**The server is a development tool.** It writes the BASIC you save in the page into `src/`
and runs `make`. It listens on `127.0.0.1` only; do not expose it to a network you do not trust.

## Writing programs

**BASIC** – click *Neues BASIC-Programm* in the page, or put a text file in `src/`:

    10 REM hello
    20 PRINT AT 10,8; INK 2;"HELLO SPECTRUM"
    30 PAUSE 0

Keywords may be typed in lower case; `zmakebas` turns them into tokens. The program starts at
its first line.

**Assembler** – a file in `src/` that ends with the tape macro:

            DEVICE ZXSPECTRUM48
            ORG $8000
    start:  ld a,2
            out ($fe),a
            ret
    code_end:
            INCLUDE "lib/tape.inc"
            MAKE_TAPE "red", start, code_end, start

`MAKE_TAPE` writes a classic tape: a BASIC loader (`CLEAR`, `LOAD "" CODE`, `RANDOMIZE USR`)
followed by the code. Assembler sources are read-only in the page, because `INCBIN` could pack
any file of the machine into a tape.

Then `make`. Listings and symbols go to `build/`.

## How the syntax check was verified

`web/basic.mjs` re-implements two things: the tokenisation of zmakebas and the syntax rules of
the 48K ROM (command classes, expression scanning with types and priorities, the PRINT and
INPUT item rules). It contains no ROM code.

To find out whether it really agrees with the machine, `tests/difftest.py` generates valid and
broken lines and lets the real ROM judge them: the ROM is booted in
[SkoolKit](https://skoolkit.ca/)'s Z80 simulator and its own line checker (`LINE-SCAN`, the
routine behind the ENTER key) runs over each line. The last runs covered more than 160,000
lines without an unexplained difference. Three differences are deliberate and documented in
`tests/difftest.py`: unknown backslash sequences are an error, a ROM quirk that accepts `(`
after a long variable name is not copied, and there is no line 0.

    ./setup.sh --dev   # Python venv with SkoolKit etc.
    make test

Only the syntax is checked. A missing variable or a `GO TO` into nowhere is still reported by
the Spectrum itself, at run time.

Along the way four bugs in zmakebas turned up; the fixes are in `tools/patches/`.

## Screenshots and films

    node tools/shot.mjs hello --wait 4            # build/hello.png, from the browser emulator
    tools/venv/bin/python tools/film.py ut26 --sheet build/sheet.png --at 5,20,40,100
    tools/venv/bin/python tools/film.py ut26 --seconds 120 --mp4 build/ut26.mp4

`film.py` works for machine code tapes. It puts the code straight into memory, so it does not
test whether the tape loads; `shot.mjs` does. It does not model ULA contention, so border
effects can sit a few pixels differently than in the browser emulator.

## The demo: ut26

![Scenes from the ut26 intro](docs/ut26.png)

An intro for [untrouble](https://untrouble.de), a UX and software company, within the limits
of a 48K: 256×192 pixels, two colours per 8×8 cell, sound from a single speaker bit.

1. The logo "loads" as if from tape: stripes in the border, the loading noise, the picture
   filling in the order of the screen memory, colours last.
2. A page with a header and a scroller. Each claim starts with a customer's problem in the ROM
   font, which is cut through like the logo, followed by the answer in large type.
3. Numbers counting up (one of them starts in 1982), then a finale with a tune that colours
   the border.

The code is in `src/ut26/intro.asm`; logo, glyphs, texts and tunes are generated by
`tools/ut26_assets.py`. The German texts are from untrouble.de, the English ones are a
translation.

## Known limits

- The syntax check follows the 48K ROM whichever model is selected; the two extra keywords
  of 128 BASIC (`PLAY`, `SPECTRUM`) are refused.
- JSSpeccy 3.2 has a bug that breaks its instant tape loading: when it reads its own loader
  snapshots it takes the "CPU halted" flag from the wrong byte, believes the CPU is halted
  and resumes one byte off after the first interrupt. The visible results are garbage behind
  "Program: name" and, in 48K mode, "5 Out of screen" for tapes whose name has eight or more
  characters. `setup.sh` works around it by adding one padding byte to each loader snapshot;
  `tools/jsspeccy_fix.py` has the details. In an unpatched JSSpeccy such tapes still fail,
  which is why the demo tapes have short names.
- Keywords cannot be used as variable names (`in`, `to`, `at`, `pi` ...): the converter always
  reads them as keywords. The editor says so.
- Tested with Chromium. The emulator needs a click before it plays sound.

## How this was made

zxlab was built in conversation with Claude, Anthropic's AI model, in Claude Code: the idea,
the direction and the testing on a real screen came from a human who learned programming on a
ZX Spectrum; the code, the assembler and the tests were written by Claude. `CLAUDE.md` holds
the working notes of that collaboration (in German) and is a good place to start if you want
to continue the same way.

## Licence

Copyright (C) 2026 Ronald Hartwig.

zxlab is free software: you can redistribute it and/or modify it under the terms of the GNU
General Public License as published by the Free Software Foundation, either version 3 of the
License, or (at your option) any later version. It is distributed in the hope that it will be
useful, but WITHOUT ANY WARRANTY. See [LICENSE](LICENSE).

The untrouble logo and name, the font and everything `setup.sh` downloads have their own
terms: see [NOTICE.md](NOTICE.md).

ZX Spectrum and Sinclair are trademarks of their respective owners. This project is not
affiliated with them.
