; zxlab: rainbow border (Z80 assembler, sjasmplus)
;
; Clears the screen, prints text through the ROM routines and then
; lets colour stripes run through the border until a key is pressed.
; After that it returns to BASIC.

        DEVICE ZXSPECTRUM48
        ORG $8000

ATTR_P    EQU $5C8D             ; system variable: permanent colours
BORDCR    EQU $5C48             ; system variable: colours of the lower two lines
ROM_CLS   EQU $0D6B             ; ROM: clear the screen
ROM_CHAN  EQU $1601             ; ROM: open a channel (A = channel number)

start:
        ld a,$47                ; BRIGHT 1, PAPER 0, INK 7
        ld (ATTR_P),a
        ld a,$07                ; below: PAPER 0, INK 7 (otherwise a white bar stays there)
        ld (BORDCR),a
        call ROM_CLS
        ld a,2                  ; channel 2 = upper screen
        call ROM_CHAN
        ld hl,text
.print: ld a,(hl)
        inc hl
        cp $FF                  ; end marker
        jr z,rainbow
        rst $10                 ; ROM: print the character in A
        jr .print

rainbow:
        ld c,0                  ; frame counter
.frame: halt                    ; wait for the next frame (50 Hz)
        inc c
        ld a,c
        rrca
        rrca
        rrca                    ; one colour further every 8 frames
        ld e,a
        ld b,38                 ; 38 stripes of 8 scan lines each
.band:  ld a,e
        and 7
        out ($FE),a             ; set the border colour
        inc e
        inc hl                  ; 6 T-states of padding: one stripe = exactly 1792
        ld hl,67                ; delay loop: 8 scan lines of 224 T-states each
.wait:  dec hl
        ld a,h
        or l
        jr nz,.wait
        djnz .band
        xor a                   ; read all keyboard half-rows
        in a,($FE)
        cpl
        and $1F
        jr z,.frame             ; no key -> next frame
        xor a
        out ($FE),a             ; border black, matching BORDCR
        ret                     ; back to BASIC

text:   db 22,8,5, 16,6, "Z80 ASSEMBLER RUNNING!"
        db 22,10,3, 16,5, "sjasmplus -> .tap -> zxlab"
        db 22,13,8, 16,7, 18,1, " Press any key ", 18,0
        db $FF

code_end:

        INCLUDE "lib/tape.inc"
        MAKE_TAPE "border", start, code_end, start
