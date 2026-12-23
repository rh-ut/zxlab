; zxlab: Regenbogen-Border (Z80-Assembler, sjasmplus)
;
; Loescht den Bildschirm, schreibt Text ueber die ROM-Routinen und
; laesst dann Farbstreifen durch den Border wandern, bis eine Taste
; gedrueckt wird. Danach geht es zurueck nach BASIC.

        DEVICE ZXSPECTRUM48
        ORG $8000

ATTR_P    EQU $5C8D             ; Systemvariable: permanente Farben
BORDCR    EQU $5C48             ; Systemvariable: Farben der unteren zwei Zeilen
ROM_CLS   EQU $0D6B             ; ROM: Bildschirm loeschen
ROM_CHAN  EQU $1601             ; ROM: Kanal oeffnen (A = Kanalnummer)

start:
        ld a,$47                ; BRIGHT 1, PAPER 0, INK 7
        ld (ATTR_P),a
        ld a,$07                ; unten: PAPER 0, INK 7 (sonst bleibt dort ein weisser Balken)
        ld (BORDCR),a
        call ROM_CLS
        ld a,2                  ; Kanal 2 = oberer Bildschirm
        call ROM_CHAN
        ld hl,text
.print: ld a,(hl)
        inc hl
        cp $FF                  ; Endemarke
        jr z,rainbow
        rst $10                 ; ROM: Zeichen in A ausgeben
        jr .print

rainbow:
        ld c,0                  ; Bildzaehler
.frame: halt                    ; auf den naechsten Bildaufbau warten (50 Hz)
        inc c
        ld a,c
        rrca
        rrca
        rrca                    ; alle 8 Bilder eine Farbe weiter
        ld e,a
        ld b,38                 ; 38 Streifen zu je 8 Rasterzeilen
.band:  ld a,e
        and 7
        out ($FE),a             ; Borderfarbe setzen
        inc e
        inc hl                  ; 6 T-States Ausgleich: ein Streifen = genau 1792
        ld hl,67                ; Warteschleife: 8 Rasterzeilen zu je 224 T-States
.wait:  dec hl
        ld a,h
        or l
        jr nz,.wait
        djnz .band
        xor a                   ; alle Tastatur-Halbreihen abfragen
        in a,($FE)
        cpl
        and $1F
        jr z,.frame             ; keine Taste -> naechstes Bild
        xor a
        out ($FE),a             ; Border schwarz, passend zu BORDCR
        ret                     ; zurueck nach BASIC

text:   db 22,8,5, 16,6, "Z80-ASSEMBLER LAEUFT!"
        db 22,10,4, 16,5, "sjasmplus -> .tap -> zxlab"
        db 22,13,8, 16,7, 18,1, " Taste druecken ", 18,0
        db $FF

code_end:

        INCLUDE "lib/tape.inc"
        MAKE_TAPE "border", start, code_end, start
