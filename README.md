# zxlab

Write **Sinclair BASIC** and **Z80 assembler** for the ZX Spectrum 48K and watch the result
in the browser. The editor behaves like the real machine: a line is only accepted when you
press ENTER, and only if the Spectrum's own ROM would accept it.

**[Download zxlab (ZIP)](https://github.com/rh-ut/zxlab/archive/refs/heads/main.zip)**, unpack it,
then double-click `start.cmd` (Windows) or run `./start.sh` (Linux, macOS). More under
[Quick start](#quick-start).

![The zxlab page: emulator on the left, program list and BASIC editor on the right](docs/zxlab.png)

*Deutsche Fassung: [README.de.md](README.de.md)*

## What is in the box

- **A page with the emulator** ([JSSpeccy 3](https://github.com/gasman/jsspeccy3)), a list of
  your programs and a small IDE for BASIC. Save, and the program is converted to a tape and
  started in the emulator. The page speaks English (the default) and German (switch in the
  header), lets you pick the model (48K, 128K, Pentagon) and delete programs; deleted sources
  go to `trash/`. Below the screen the Spectrum's keyboard can be unfolded, with the way into
  each of its modes (K, L, C, E, G), for typing straight into the emulator. Tapes and snapshots
  from elsewhere (`.tap`, `.tzx`, `.z80`, `.sna`) load through the emulator's own File menu.
- **An instant syntax check that follows the 48K ROM.** Keywords are entered through
  suggestions: type `L` and you are offered `LET`, `LIST`, `LLIST`, `LOAD`, `LPRINT`; type `E`
  and only `LET` remains. Suggestions depend on the position in the line (after `IF a=1` a `t`
  offers only `THEN`). An invalid line is refused with the error position blinking, like the
  `?` of the original editor.
- **A build chain for text files**: `src/*.bas` (via `tools/bas2tap.py`, a Python port of
  zmakebas) and `src/*.asm` (via sjasmplus) become `.tap` files with one command. The page
  reloads a running program after each build.
- **Tools to check your work without a real Spectrum**: `tools/shot.mjs` takes a screenshot of
  the running emulator; `tools/film.py` runs a machine code program in a simulator and writes
  single frames, contact sheets, a WAV or a frame-exact MP4 with border stripes and beeper sound.
- **A demo**, `ut26`: a two-minute intro for the 48K in English (`ut26`) and German (`ut26de`).
  See below.

## A closer look

| The editor refuses what the 48K would refuse, and says why | The Spectrum keyboard and its modes, unfolded below the screen |
|---|---|
| ![The editor with a refused line and the message below it](docs/syntax.png) | ![The keyboard of the 48K with all its legends and the way into the modes K, L, C, E and G](docs/keyboard.png) |

`border`, the assembler example, runs colour stripes through the border:

![The border example: text in the middle, colour stripes all around](docs/border.png)

## Quick start

**Linux and macOS**, the short way: get the files, open a terminal in their folder and run
**`./start.sh`**:

    git clone https://github.com/rh-ut/zxlab.git
    cd zxlab
    ./start.sh

It checks what is missing (Python 3, and for the first start `make` and a C++ compiler,
because the assembler is built from its source) and says how to install it on your system.
The first time it fetches the emulator and builds the assembler, then it starts the server
and opens the page. Later the same command builds the programs again (so the page shows the
current state after an update) and starts the page. Leave the terminal open while you use
the page. The single steps are there as well:

    ./setup.sh        # fetches the emulator, builds the assembler
    make serve        # http://127.0.0.1:8040/

**Windows**, the short way: get the files as a ZIP from GitHub (Code, Download ZIP), unpack
them and double-click **`start.cmd`**. It looks for Python 3 and offers to install it if it
is missing, fetches the emulator and the assembler the first time, then starts the server
and opens the page. Later the same double click builds the programs again (so the page
shows the current state after an update) and starts the page. Windows may ask
whether you really want to run a file from the internet: that is the question to say yes to.
Leave the window open while you use the page.

Windows needs nothing but [Python 3](https://www.python.org/downloads/): no WSL, no compiler.
The single steps are there as well:

    setup.cmd         # fetches the emulator and the assembler
    serve.cmd         # starts the server and opens http://127.0.0.1:8040/
    build.cmd         # what this text calls `make`

In PowerShell write `.\setup.cmd`. In scripts, call Python directly: `python tools\setup.py`,
`python tools\build.py`, `python tools\serve.py`.

Node.js is optional everywhere (it adds the syntax check to the build; screenshots need
Node.js 20 or newer). Developed on Linux Mint 22 and run there and on Windows 11 (Python
3.13, with and without Node.js): setup, build, server, the page with its editor, and the
tools below. macOS is untested, the macOS part of `start.sh` included; on Linux `start.sh` has
only run on a machine without a desktop, so opening the browser from it is untried. Not tried
on Windows yet: installing Python from `start.cmd`
on a machine without it, and the Python from the Microsoft Store.

The setup downloads two things that are deliberately not part of this repository, each from
its original source, at a pinned version and with a checksum: JSSpeccy 3.2 (which bundles the
Spectrum ROM images) and sjasmplus (on Windows the program from its official release,
elsewhere its source). See [NOTICE.md](NOTICE.md).

If you only want the demo: the ready-made tapes are in [`tapes/`](tapes/) and load in any
Spectrum emulator, or on a real machine.

**The server is a development tool.** It writes the BASIC you save in the page into `src/`
and builds the tape. It listens on `127.0.0.1` only; do not expose it to a network you do not trust.

## Writing programs

**BASIC** – click *New BASIC program* in the page, or put a text file in `src/`:

    10 REM hello
    20 PRINT AT 10,8; INK 2;"HELLO SPECTRUM"
    30 PAUSE 0

Keywords may be typed in lower case; the converter turns them into tokens. The program starts at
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

Then `make` (on Windows `build.cmd`). Listings and symbols go to `build/`.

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

The converter `tools/bas2tap.py` is checked from two sides. The ROM test above runs on its
output, so the numbers it hides behind each number in the text are compared with what the ROM
would store. And `tests/convtest.py` compares it byte for byte with zmakebas, the C program it
was ported from, on some 46,000 texts per run.

    ./setup.sh --dev   # Python venv with SkoolKit etc., and zmakebas as the reference
    make test

On Windows: `python tools\setup.py --dev`, then
`tools\venv\Scripts\python tests\difftest.py 20000 1`. The ROM test runs there too; the
comparison with zmakebas needs a C compiler and is left to Linux.

Only the syntax is checked. A missing variable or a `GO TO` into nowhere is still reported by
the Spectrum itself, at run time.

Along the way four bugs in zmakebas turned up; the fixes are in `tools/patches/` and in the
port.

## Screenshots and films

    node tools/shot.mjs hello --wait 4            # build/hello.png, from the browser emulator
    tools/venv/bin/python tools/film.py ut26 --sheet build/sheet.png --at 5,20,40,100
    tools/venv/bin/python tools/film.py ut26 --seconds 120 --mp4 build/ut26.mp4

On Windows the Python of the venv is `tools\venv\Scripts\python`; both tools run there. `film.py` works for
machine code tapes. It puts the code straight into memory, so it does not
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
  characters. The setup works around it by adding one padding byte to each loader snapshot;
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

The untrouble logo and name, the font and everything the setup downloads have their own
terms: see [NOTICE.md](NOTICE.md).

ZX Spectrum and Sinclair are trademarks of their respective owners. This project is not
affiliated with them.
