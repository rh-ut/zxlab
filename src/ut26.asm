; zxlab: ut26 - das untrouble-Intro, deutsch (Z80-Assembler, sjasmplus)
;
; Laeuft ohne Tastendruck, rund zwei Minuten, dann von vorn. Der Code steht in
; src/ut26/intro.asm, Logo, Schrift, Texte und Toene in src/ut26/assets_de.inc
; (erzeugt von tools/ut26_assets.py).

        DEVICE ZXSPECTRUM48
        ORG $8000

        INCLUDE "ut26/intro.asm"
        INCLUDE "ut26/assets_de.inc"

code_end:

        INCLUDE "lib/tape.inc"
        MAKE_TAPE "ut26", start, code_end, start
