; ut26: das untrouble-Intro fuer den ZX Spectrum 48K - gemeinsamer Code beider Sprachen.
; Eingebunden von src/ut26.asm (englisch) und src/ut26de.asm (deutsch).
;
; Laeuft ohne Tastendruck und beginnt nach rund zwei Minuten von vorn:
;   1. Das Logo "laedt" wie von Kassette: Streifen im Border, Ladegeraeusch,
;      das Bild fuellt sich in der Reihenfolge des Bildspeichers.
;   2. Fanfare, Glanz ueber dem Logo, Untertitel.
;   3. Eine "Seite" mit Kopfzeile und Laufschrift: Claims von untrouble.de,
;      erst das Problem (rot, ROM-Schrift), dann die Antwort (Hausschrift).
;      Darunter zupft leise die Akkordfolge des Finales.
;   4. Zahlen, Dreischritt, Schlussbild mit Musik und Farbstreifen.
;
; Alles bleibt im Rahmen eines 48K: 256x192 Punkte, zwei Farben je 8x8-Feld,
; Ton nur ueber das eine Lautsprecher-Bit. Logo, Schriften, Texte und Toene
; erzeugt tools/ut26_assets.py je Sprache nach src/ut26/assets_de.inc und assets_en.inc;
; dort stehen auch die Tabellen pair_table und stat_table.

LOGO_ROW        EQU 9           ; Zeichenzeile des grossen Logos im Ladebild
FIN_ROW         EQU 3           ; ... und im Schlussbild
CONTENT_ROW     EQU 3           ; Inhalt der "Seite": Zeichenzeilen 3 bis 21
CONTENT_ROWS    EQU 19
SCROLL_ROW      EQU 22          ; Laufschrift: Zeichenzeilen 22 und 23

WHITE   EQU $47                 ; Attribute: BRIGHT, Papier schwarz
YELLOW  EQU $46
RED     EQU $42
CYAN    EQU $45
GREY    EQU $07
DIM     EQU $41                 ; blau: ein erledigtes Problem

; Farbe eines Rechtecks aus Zeichenfeldern
        MACRO ATTR a_row, a_col, a_rows, a_cols, a_value
        ld de,0+(a_row)*256+(a_col)
        ld bc,0+(a_rows)*256+(a_cols)
        ld a,a_value
        call attr_rect
        ENDM

; Text in grosser Schrift: Stift links bei a_x, Grundlinie a_base
        MACRO BIG a_font, a_x, a_base, a_text
        ld hl,a_font
        ld (font),hl
        ld hl,0+(a_base)*256+(a_x)
        ld (penx),hl
        ld hl,a_text
        call type_big
        ENDM

        MACRO PAUSE a_frames
        ld bc,a_frames
        call wait
        ENDM

        MACRO SOUND a_sfx
        ld hl,a_sfx
        ld (sfx_ptr),hl
        ENDM

; ============================================================ Ablauf

start:  di
        ld sp,0                 ; eigener Stapel ganz oben; BASIC sehen wir nicht wieder
        xor a
        out ($fe),a
        ei                      ; Interrupt-Modus 1 bleibt: das ROM zaehlt die Bilder (IY nicht anfassen)

again:  xor a
        ld (scene),a
        call sc_loader
        call sc_logo
        call sc_page
        call sc_hero
        call sc_section
        call sc_pairs
        call sc_stats
        call sc_steps
        call sc_finale
        jr again

; ------------------------------------------------------------ 1: Laden

sc_loader:
        ld hl,scene
        inc (hl)
        ld a,7
        out ($fe),a
        ld a,$38                ; schwarz auf weiss wie nach dem Einschalten
        call cls
        PAUSE 40
        di                      ; ab hier zaehlt jeder T-State
        ld de,1900              ; Vorton zum Kopf, rund 1,2 s
        call ld_pilot
        call ld_sync
        ld hl,tape_header
        push hl
        exx
        pop de
        ld hl,scratch
        ld b,19
        exx
        call ld_block
        ld a,7
        out ($fe),a
        ei
        ld hl,txs_bytes         ; so meldet das ROM einen gefundenen Kopf
        ld de,$0100
        call print_small
        PAUSE 45
        di
        ld de,1600              ; Vorton zu den Daten
        call ld_pilot
        call ld_sync
        ; Bildpunkte in der Reihenfolge des Bildspeichers: erst die oberste
        ; Pixelzeile jeder Zeichenzeile, dann die zweite ...
        exx
        ld de,logo_data
        exx
        ld ixh,0                ; Pixelzeile 0..7
.pass:  ld ixl,0                ; Zeichenzeile des Logos 0..4
.row:   ld a,ixl
        add a,LOGO_ROW
        ld l,a
        and $18
        or $40
        or ixh
        ld h,a
        ld a,l
        and 7
        rrca
        rrca
        rrca
        ld l,a
        push hl
        exx
        pop hl
        ld b,32
        exx
        call ld_block
        inc ixl
        ld a,ixl
        cp 5
        jr nz,.row
        inc ixh
        ld a,ixh
        cp 8
        jr nz,.pass
        ; Farben: 24 Zeilen von oben nach unten. Alles wird schwarz, das Logo weiss.
        exx
        ld hl,$5800
        exx
        ld ixl,0
.arow:  ld hl,attr_black
        ld a,ixl
        sub LOGO_ROW
        cp 5
        jr nc,.blk
        ld hl,attr_logo
.blk:   push hl
        exx
        pop de
        ld b,32
        exx
        call ld_block
        inc ixl
        ld a,ixl
        cp 24
        jr nz,.arow
        xor a
        out ($fe),a
        ei
        ret

; Vorton: DE Halbwellen zu 2173 T-States (ROM: 2168), Border rot/cyan
ld_pilot:
        ld c,$02
.p:     ld a,c
        xor $17
        ld c,a
        out ($fe),a
        ld b,163
.d:     djnz .d
        dec de
        ld a,d
        or e
        jr nz,.p
        ret

; Zwei kurze Flanken (667 und 735 T-States), danach blau/gelb fuer die Daten
ld_sync:
        ld a,c
        xor $17
        ld c,a
        out ($fe),a
        ld b,49
.d1:    djnz .d1
        ld a,c
        xor $17
        ld c,a
        out ($fe),a
        ld b,52
.d2:    djnz .d2
        ld a,c
        xor $03                 ; rot -> blau, cyan -> gelb; Lautsprecher bleibt
        ld c,a
        ret

; B' Bytes von DE' senden und nach HL' schreiben (wie der Lader: erst hoeren, dann sehen)
ld_block:
        exx
        ld a,(de)
        inc de
        exx
        ld e,a
        call send_byte
        ld a,e
        exx
        ld (hl),a
        inc hl
        dec b
        exx
        jr nz,ld_block
        ret

; E als acht Bit senden, hoechstes zuerst. Null = zwei Flanken zu 855, Eins = zu 1710 T-States.
send_byte:
        ld d,8
.bit:   rlc e
        ld b,64
        jr nc,.go
        ld b,129
.go:    ld a,c
        xor $17
        ld c,a
        out ($fe),a
        ld a,b
.d1:    djnz .d1
        ld b,a
        ld a,c
        xor $17
        ld c,a
        out ($fe),a
        dec b
        dec b
        dec b
.d2:    djnz .d2
        dec d
        jr nz,.bit
        ret

; ------------------------------------------------------------ 2: Logo

sc_logo:
        ld hl,scene
        inc (hl)
        ld d,1                  ; die Meldung ist jetzt schwarz auf schwarz: Punkte entfernen
        ld b,1
        call blinds_clear
        PAUSE 20
        ld hl,$5800+LOGO_ROW*32
        ld (shine_base),hl
        xor a
        ld (shine_x),a
        ld hl,shine
        ld (tune_cb),hl
        ld a,$10                ; nur Ton, der Border bleibt schwarz
        ld (tune_and),a
        ld hl,tune_logo
        call play_tune
        ATTR LOGO_ROW,0,5,32,WHITE
        PAUSE 15
        ATTR 15,0,6,32,GREY
        ld a,2
        ld (type_wait),a
        BIG font_s,txt_sub1_X,138,txt_sub1
        BIG font_s,txt_sub2_X,158,txt_sub2
        PAUSE 130
        ld d,0
        ld b,24
        call blinds_clear
        PAUSE 10
        ret

; Ein Lichtstreifen wandert schraeg ueber das Logo (laeuft einmal pro Bild)
shine:  ld a,(shine_x)
        inc a
        cp 60
        jr c,.ok
        xor a
.ok:    ld (shine_x),a
        ld hl,(shine_base)
        ld b,5
.row:   ld d,a
        ld c,YELLOW
        call .set
        ld a,d
        sub 4
        ld c,WHITE
        call .set
        ld a,d
        dec a                   ; jede Zeile eine Spalte weiter links: schraeg wie der Schnitt
        ld de,32
        add hl,de
        djnz .row
        ret
.set:   cp 32
        ret nc
        push hl
        add a,l
        ld l,a
        ld (hl),c
        pop hl
        ret

; ------------------------------------------------------------ 3: Seite

sc_page:
        ld hl,scene
        inc (hl)
        ATTR 0,0,24,32,WHITE
        ATTR 1,19,1,12,YELLOW
        ; kleines Logo, Spalte fuer Spalte
        ld c,0
.col:   push bc
        ld a,c
        inc a
        add a,a
        add a,a
        add a,a
        ld c,a
        ld b,2
        call pix_addr
        ex de,hl
        pop bc
        push bc
        ld hl,logo_small
        ld b,0
        add hl,bc
        ld b,LOGO_S_H
.row:   ld a,(hl)
        ld (de),a
        push bc
        ld bc,LOGO_S_W
        add hl,bc
        pop bc
        call down_de
        djnz .row
        pop bc
        call frame
        inc c
        ld a,c
        cp LOGO_S_W
        jr nz,.col
        ; Adresse rechts
        ld hl,txs_head_url
        ld de,$0113
        call type_small
        ; Linie unter dem Kopf
        ld hl,$4741
        ld b,30
.line:  ld (hl),$FF
        inc l
        bit 0,l
        call z,frame
        djnz .line
        ; Laufschrift
        ld hl,scroll_text
        ld (sc_ptr),hl
        xor a
        ld (sc_bits),a
        ATTR SCROLL_ROW,0,2,32,CYAN
        ATTR SCROLL_ROW,0,2,1,DIM
        ATTR SCROLL_ROW,31,2,1,DIM
        ATTR SCROLL_ROW,1,2,1,$05
        ATTR SCROLL_ROW,30,2,1,$05
        ld a,1
        ld (scroll_on),a
        PAUSE 25
        ld hl,bg_seq            ; ab jetzt zupft es leise im Takt
        ld (bg_ptr),hl
        ld a,1
        ld (bg_count),a
        ld (bg_on),a
        ret

sc_hero:
        ld hl,scene
        inc (hl)
        ATTR 12,0,9,32,YELLOW
        ld a,3
        ld (type_wait),a
        BIG font_xl,8,56,txt_hero1
        BIG font_xl,8,90,txt_hero2
        PAUSE 15
        BIG font_xl,8,124,txt_hero3
        BIG font_xl,8,158,txt_hero4
        SOUND sfx_bling
        PAUSE 260
        ; weiter mit content_clear

; Inhalt der Seite wegwischen, Farben zurueck auf weiss
content_clear:
        ld d,CONTENT_ROW
        ld b,CONTENT_ROWS
        call blinds_clear
        ATTR CONTENT_ROW,0,CONTENT_ROWS,32,WHITE
        ret

sc_section:
        ld hl,scene
        inc (hl)
        ATTR 7,0,4,32,RED
        ATTR 11,0,5,32,YELLOW
        ld a,2
        ld (type_wait),a
        BIG font_l,8,80,txt_sect1
        PAUSE 10
        BIG font_l,8,116,txt_sect2
        PAUSE 150
        jr content_clear

; Fuenf Paare: Problem in ROM-Schrift, Schnitt, Antwort in Hausschrift
sc_pairs:
        ld ix,pair_table
.next:  ld l,(ix+0)
        ld h,(ix+1)
        ld a,h
        or l
        ret z
        push hl
        ld hl,scene
        inc (hl)
        ld a,(ix+2)             ; Zeilen des Problems, doppelt hoch
        add a,a
        ld b,a
        ld c,32
        ld de,5*256
        ld a,RED
        call attr_rect
        pop hl
        ld de,5*256+1
        call type_small2
        PAUSE 65
        ld b,(ix+2)             ; ein Schnitt durch jede Zeile
        ld c,5*8+11
.cut:   push bc
        SOUND sfx_zip
        ld b,c
        call cut
        pop bc
        ld a,c
        add a,16
        ld c,a
        djnz .cut
        ld a,(ix+2)             ; das Problem tritt zurueck
        add a,a
        ld b,a
        ld c,32
        ld de,5*256
        ld a,DIM
        call attr_rect
        PAUSE 12
        ld a,2
        ld (type_wait),a
        ld a,(ix+3)
        ld (peny),a
        push ix
        pop hl
        ld de,4
        add hl,de               ; HL -> Zeiger auf die Antwortzeilen
        ld b,3
.ans:   ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,d
        or e
        jr z,.done
        push hl
        push bc
        ld a,b                  ; letzte Zeile? Dann gelb.
        dec a
        jr z,.last
        ld a,(hl)
        inc hl
        or (hl)
        jr nz,.white
.last:  push de
        ld a,(peny)
        sub 18
        rrca
        rrca
        rrca
        and $1F
        ld d,a
        ld e,0
        ld bc,4*256+32
        ld a,YELLOW
        call attr_rect
        pop de
.white: ld hl,font_l
        ld (font),hl
        ld a,8
        ld (penx),a
        ex de,hl
        call type_big
        ld a,(peny)
        add a,32
        ld (peny),a
        PAUSE 6
        pop bc
        pop hl
        djnz .ans
.done:  SOUND sfx_bling
        PAUSE 190
        call content_clear
        ld de,10
        add ix,de
        jp .next


; Der Schnitt aus dem Logo: ein drei Punkte hohes Band, das nach rechts ansteigt.
; B = y am linken Rand
cut:    ld c,0
.col:   push bc
        ld a,c
        srl a
        srl a
        neg
        add a,b
        ld b,a
        ld a,c
        add a,a
        add a,a
        add a,a
        ld c,a
        call pix_addr
        ex de,hl
        ld b,3
.l:     xor a
        ld (de),a
        call down_de
        djnz .l
        pop bc
        inc c
        ld a,c
        and 3
        call z,frame
        ld a,c
        cp 32
        jr nz,.col
        ret

; Vier Zahlen, die hochzaehlen
sc_stats:
        ld ix,stat_table
.next:  ld a,(ix+0)
        or a
        ret z
        ld (num_len),a
        ld hl,scene
        inc (hl)
        ATTR 8,0,7,32,YELLOW
        push ix
        pop hl
        inc hl
        ld de,num_buf
        ld bc,4
        ldir
        ld a,2
        ld (type_wait),a
        ld l,(ix+7)
        ld h,(ix+8)
        ld a,h
        or l
        jr z,.notop
        ld de,54*256+8
        call .label
.notop: ld a,4
        ld hl,num_len
        sub (hl)
        call num_draw
        PAUSE 10
        ld b,(ix+5)
.count: push bc
        call num_inc
        call num_draw
        SOUND sfx_count
        ld c,(ix+6)
        ld b,0
        call wait
        pop bc
        djnz .count
        PAUSE 8
        ld l,(ix+9)
        ld h,(ix+10)
        ld de,148*256+8
        call .label
        SOUND sfx_bling
        PAUSE 80
        call content_clear
        ld de,11
        add ix,de
        jp .next
.label: ld (penx),de
        ld de,font_l
        ld (font),de
        jp type_big


; Zahl um eins erhoehen; liefert in A die vorderste geaenderte Stelle (0..3)
num_inc:
        ld hl,num_buf+3
        ld a,3
.l:     inc (hl)
        ld e,a
        ld a,(hl)
        cp 10
        ld a,e
        ret c
        ld (hl),0
        dec hl
        dec a
        jr .l

; Stellen ab Nummer A (0..3) neu zeichnen
num_draw:
        ld c,a
        ld a,(num_len)
        ld b,a
        ld a,4
        sub b
        cp c
        jr nc,.from             ; nie vor der ersten sichtbaren Stelle beginnen
        ld a,c
.from:  ld c,a                  ; C = erste zu zeichnende Stelle
.l:     ld a,c
        cp 4
        ret nc
        push bc
        ld e,a
        ld d,0
        ld hl,num_buf
        add hl,de
        ld a,(num_len)          ; Spalte = 1 + (Stelle - (4 - Laenge)) * DIG_W
        add a,c
        sub 4
        ld e,a
        add a,a
        add a,a
        add a,e
        inc a
        ld e,a
        ld d,66
        ld a,(hl)
        call draw_digit
        pop bc
        inc c
        jr .l

sc_steps:
        ld hl,scene
        inc (hl)
        ATTR 14,0,5,32,YELLOW
        ld a,3
        ld (type_wait),a
        BIG font_xl,8,62,txt_step1
        PAUSE 12
        BIG font_xl,8,100,txt_step2
        PAUSE 12
        BIG font_xl,8,138,txt_step3
        SOUND sfx_bling
        PAUSE 170
        jp content_clear

; ------------------------------------------------------------ 4: Schluss

sc_finale:
        ld hl,scene
        inc (hl)
        xor a
        ld (scroll_on),a
        ld (bg_on),a
        ld d,0
        ld b,24
        call blinds_clear
        ATTR 0,0,24,32,WHITE
        PAUSE 15
        ld d,FIN_ROW            ; das Logo baut sich noch einmal auf, diesmal schnell
        ld a,3
        call draw_logo
        PAUSE 20
        ATTR 15,0,4,32,YELLOW
        ld a,2
        ld (type_wait),a
        BIG font_l,txt_fin1_X,106,txt_fin1
        PAUSE 8
        BIG font_l,txt_fin2_X,138,txt_fin2
        PAUSE 15
        BIG font_s,txt_url_X,172,txt_url
        PAUSE 12
        ld hl,$5800+FIN_ROW*32
        ld (shine_base),hl
        ld a,40
        ld (shine_x),a
        ld hl,shine
        ld (tune_cb),hl
        ld a,$17                ; Musik faerbt den Border
        ld (tune_and),a
        ld hl,tune_finale
        call play_tune
        ATTR FIN_ROW,0,5,32,WHITE
        PAUSE 110
        ld d,0
        ld b,24
        call blinds_clear
        PAUSE 40
        ret

; Grosses Logo ab Zeichenzeile D; A = Bilder Pause je Durchgang (0 = sofort)
draw_logo:
        ld (.pause+1),a
        ld hl,logo_data
        ld c,0
.pass:  push de
        ld b,5
.row:   push bc
        push de
        ld a,d
        and 7
        rrca
        rrca
        rrca
        ld e,a
        ld a,d
        and $18
        or $40
        or c
        ld d,a
        ld bc,32
        ldir
        pop de
        pop bc
        inc d
        djnz .row
        pop de
.pause: ld a,0
        or a
        jr z,.nop
        push bc
        push hl
        SOUND sfx_blip
        pop hl
        ld c,a
        ld b,0
        call wait
        pop bc
.nop:   inc c
        ld a,c
        cp 8
        jr nz,.pass
        ret

; ============================================================ Werkzeuge

; Ein Bild weiter: auf den Bildwechsel warten, dann Laufschrift und Geraeusch.
; Erhaelt HL, DE, BC, IX.
frame:  halt
        push hl
        push de
        push bc
        ld hl,(fcount)
        inc hl
        ld (fcount),hl
        ld a,(scroll_on)
        or a
        call nz,scroller
        call sfx_tick
        pop bc
        pop de
        pop hl
        ret

; BC Bilder warten
wait:   call frame
        dec bc
        ld a,b
        or c
        jr nz,wait
        ret

; Bildschirm loeschen, A = Attribut
cls:    ld hl,$4000
        ld de,$4001
        ld bc,6143
        ld (hl),0
        ldir
        ld hl,$5800
        ld de,$5801
        ld bc,767
        ld (hl),a
        ldir
        ret

; Rechteck einfaerben: D = Zeile, E = Spalte, B = Zeilen, C = Spalten, A = Attribut
attr_rect:
        ex af,af'
        ld a,d
        and 7
        rrca
        rrca
        rrca
        or e
        ld l,a
        ld a,d
        rrca
        rrca
        rrca
        and 3
        or $58
        ld h,a
        ex af,af'
        ld de,32
.row:   push hl
        push bc
        ld b,c
.col:   ld (hl),a
        inc hl
        djnz .col
        pop bc
        pop hl
        add hl,de
        djnz .row
        ret

; B Zeichenzeilen ab Zeile D wegwischen: in acht Bildern, Pixelzeile fuer Pixelzeile
blinds_clear:
        ld c,0
.pass:  push bc
        push de
.row:   ld a,d
        and $18
        or $40
        or c
        ld h,a
        ld a,d
        and 7
        rrca
        rrca
        rrca
        ld l,a
        xor a
        DUP 32
        ld (hl),a
        inc l
        EDUP
        inc d
        djnz .row
        pop de
        pop bc
        call frame
        inc c
        ld a,c
        cp 8
        jr nz,.pass
        ret

; Bildadresse: B = y, C = x  ->  HL, A = x & 7
pix_addr:
        ld a,b
        and 7
        or $40
        ld h,a
        ld a,b
        rra
        rra
        rra
        and $18
        or h
        ld h,a
        ld a,b
        rla
        rla
        and $E0
        ld l,a
        ld a,c
        rra
        rra
        rra
        and $1F
        or l
        ld l,a
        ld a,c
        and 7
        ret

; DE eine Pixelzeile nach unten
down_de:
        inc d
        ld a,d
        and 7
        ret nz
        ld a,e
        add a,32
        ld e,a
        ret c
        ld a,d
        sub 8
        ld d,a
        ret

; ---------------- kleine Schrift (ROM-Zeichensatz, eigene Umlaute ab Code 128)

; A = Zeichen -> HL = seine acht Bytes (veraendert DE bei eigenen Zeichen)
glyph_addr:
        cp 128
        jr nc,.own
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld a,h
        add a,$3C
        ld h,a
        ret
.own:   sub 128
        ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,own_font
        add hl,de
        ret

; A = Zeichen an Zeile D, Spalte E (einfache Hoehe). Erhaelt DE.
put_char:
        push de
        push de
        call glyph_addr
        pop de
        ld a,d
        and $18
        or $40
        ld b,a
        ld a,d
        and 7
        rrca
        rrca
        rrca
        or e
        ld e,a
        ld d,b
        ld b,8
.l:     ld a,(hl)
        ld (de),a
        inc hl
        inc d
        djnz .l
        pop de
        ret

; A = Zeichen doppelt hoch und fett in den Zeilen D und D+1, Spalte E. Erhaelt DE.
put_char2:
        push de
        push de
        call glyph_addr
        pop de
        call .half
        inc d
        call .half
        pop de
        ret
.half:  push de
        ld a,d
        and $18
        or $40
        ld b,a
        ld a,d
        and 7
        rrca
        rrca
        rrca
        or e
        ld e,a
        ld d,b
        ld b,4
.l:     ld a,(hl)
        inc hl
        ld c,a                  ; fett: die Glyphe noch einmal einen Punkt weiter rechts
        srl a
        or c
        ld (de),a
        inc d
        ld (de),a
        inc d
        djnz .l
        pop de
        ret

; Text ab HL sofort ausgeben: Zeile D, Spalte E
print_small:
        ld a,(hl)
        inc hl
        or a
        ret z
        push hl
        call put_char
        pop hl
        inc e
        jr print_small

; Text tippen, einfache Hoehe: alle zwei Bilder ein Zeichen
type_small:
        ld a,(hl)
        inc hl
        or a
        ret z
        push hl
        call put_char
        SOUND sfx_key
        pop hl
        inc e
        call frame
        call frame
        jr type_small

; Text tippen, doppelte Hoehe: ein Zeichen pro Bild; Code 1 = neue Zeile
type_small2:
        ld a,e
        ld (.col+1),a
.next:  ld a,(hl)
        inc hl
        or a
        ret z
        cp 1
        jr nz,.chr
        inc d
        inc d
.col:   ld e,0
        jr .next
.chr:   push hl
        call put_char2
        pop hl
        inc e
        bit 0,e
        jr z,.quiet
        push hl
        SOUND sfx_key2
        pop hl
.quiet: call frame
        jr .next

; ---------------- grosse Schrift (Hausschrift als Glyphentabelle)

; Text ab HL in der Schrift (font) setzen; Stift (penx), Grundlinie (peny).
; (type_wait) = Bilder je Zeichen, 0 = alles sofort
type_big:
        ld a,(hl)
        inc hl
        or a
        ret z
        push hl
        call draw_glyph
        ld a,(type_wait)
        or a
        jr z,.next
        ld c,a
        ld b,0
        SOUND sfx_key
        call wait
.next:  pop hl
        jr type_big

; Glyphe A zeichnen und den Stift weiterruecken. Die Glyphe liegt bytebuendig vor
; und wird beim Zeichnen um x & 7 Punkte nach rechts geschoben.
draw_glyph:
        dec a
        ld l,a
        ld h,0
        add hl,hl
        ld de,(font)
        add hl,de
        ld a,(hl)
        inc hl
        ld h,(hl)
        ld l,a                  ; HL = Glyphe: Vorschub, x-Versatz, y-Versatz, Breite, Hoehe, Daten
        ld a,(penx)
        ld c,a
        add a,(hl)
        ld (penx),a
        inc hl
        ld a,c
        add a,(hl)
        ld c,a                  ; C = x
        inc hl
        ld a,(peny)
        add a,(hl)
        ld b,a                  ; B = y
        inc hl
        ld a,(hl)               ; Breite in Byte; 0 = Leerzeichen
        inc hl
        or a
        ret z
        ld (.width+1),a
        ld a,(hl)
        inc hl
        ex de,hl                ; DE = Daten
        push af
        call pix_addr
        push hl
        ld l,a                  ; A = x & 7: so viele der acht Schiebeschritte ueberspringen
        ld h,0
        ld bc,.shift
        add hl,bc
        ld (.jump+1),hl
        exx
        pop de                  ; DE' = Anfang der Bildzeile
        exx
        pop af
        ld b,a                  ; B = Zeilen
.row:   exx
        ld h,d
        ld l,e
        exx
.width: ld c,0
.byte:  ld a,(de)
        inc de
        ld l,a
        ld h,0
.jump:  jp .shift
.shift: DUP 8
        add hl,hl
        EDUP
        ld a,h                  ; linker Teil
        exx
        or (hl)
        ld (hl),a
        inc l
        exx
        ld a,l                  ; rechter Teil, bleibt fuer das naechste Byte stehen
        exx
        or (hl)
        ld (hl),a
        exx
        dec c
        jr nz,.byte
        exx
        call down_de
        exx
        djnz .row
        ret

; Grosse Ziffer A an Byte-Spalte E, Pixelzeile D
draw_digit:
        ld hl,digits_xxl
        ld bc,DIG_W*DIG_H
        or a
        jr z,.got
.mul:   add hl,bc
        dec a
        jr nz,.mul
.got:   push hl
        ld b,d
        ld a,e
        add a,a
        add a,a
        add a,a
        ld c,a
        call pix_addr
        ex de,hl
        pop hl
        ld a,DIG_H
.row:   ex af,af'
        push de
        ld bc,DIG_W
        ldir
        pop de
        call down_de
        ex af,af'
        dec a
        jr nz,.row
        ret

; ---------------- Laufschrift: doppelt hoch, zwei Punkte pro Bild

scroller:
        call .step
        call .step
        ld hl,$50C0             ; jede gerade Pixelzeile in die ungerade darunter kopieren
        call .copy4
        ld hl,$50E0
.copy4: ld a,4
.copy:  ld d,h
        ld e,l
        inc d
        ld bc,32
        ldir
        ld bc,$0200-32
        add hl,bc
        dec a
        jr nz,.copy
        ret
.step:  ld a,(sc_bits)
        or a
        jr nz,.have
        ld hl,(sc_ptr)          ; naechstes Zeichen holen
        ld a,(hl)
        or a
        jr nz,.char
        ld hl,scroll_text
        ld a,(hl)
.char:  inc hl
        ld (sc_ptr),hl
        call glyph_addr
        ld de,sc_buf
        ld bc,8
        ldir
        ld a,8
.have:  dec a
        ld (sc_bits),a
        ld de,sc_buf
        ld hl,$50DF
        call .four
        ld hl,$50FF
.four:  ld b,4
.line:  ex de,hl
        sla (hl)                ; naechster Punkt der Glyphenzeile ins Carry
        inc hl
        ex de,hl
        ld c,l
        DUP 32
        rl (hl)                 ; ... und von rechts durch die Bildzeile schieben
        dec l
        EDUP
        ld l,c
        inc h
        inc h
        djnz .line
        ret

; ---------------- Ton

; Tonstoss. E = M, H = H, L = L, D = Zahl der Halbwellen, C = Portwert vorher.
; Eine Halbwelle dauert 40 + M*(15 + 13*H) + 16*L T-States.
tone:   ld a,c
.mask:  xor $10
        ld c,a
        out ($fe),a
        ld a,e
.outer: ld b,h
.d1:    djnz .d1
        dec a
        jr nz,.outer
        ld b,l
.d2:    dec b
        jr nz,.d2
        dec d
        jr nz,tone
        ret

; Geraeusche: pro Bild ein Eintrag (M, H, L, Halbwellen) ab (sfx_ptr); M = 0 heisst Ruhe.
; Danach, wenn (bg_on) gesetzt ist, alle BG_STEP Bilder ein gezupfter Ton aus bg_seq.
sfx_tick:
        ld a,$10
        ld (tone.mask+1),a
        ld hl,(sfx_ptr)
        ld a,(hl)
        or a
        jr z,.pluck
        call .burst
        ld (sfx_ptr),hl
.pluck: ld a,(bg_on)
        or a
        ret z
        ld hl,bg_count
        dec (hl)
        ret nz
        ld (hl),BG_STEP
        ld hl,(bg_ptr)
        ld a,(hl)
        or a
        jr nz,.note
        ld hl,bg_seq
        ld a,(hl)
.note:  inc hl
        ld (bg_ptr),hl
        dec a
        add a,a
        add a,a
        ld l,a
        ld h,0
        ld de,pluck_table
        add hl,de
.burst: ld e,(hl)               ; vier Byte ab HL spielen; HL zeigt danach auf den naechsten Eintrag
        inc hl
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld h,b
        ld l,c
        ld c,0
        call tone
        xor a
        out ($fe),a
        pop hl
        ret

; Tonfolge ab HL spielen: (Note, Bilder)-Paare, Note 0 = Pause, $FF = Ende.
; Pro Bild klingt der Ton rund 59000 T-States; danach laeuft die Routine in (tune_cb).
; (tune_and) = $10: nur Ton; $17: der Ton faerbt auch den Border.
play_tune:
        ld (tune_ptr),hl
        xor a
        ld (tune_left),a
.frame: halt
        ld a,(tune_left)
        or a
        jr nz,.go
        ld hl,(tune_ptr)
        ld a,(hl)
        inc hl
        cp $FF
        ret z
        ld (tune_note),a
        ld a,(hl)
        inc hl
        ld (tune_ptr),hl
.go:    dec a
        ld (tune_left),a
        ld a,(tune_note)
        or a
        jr z,.rest
        ld l,a                  ; Tabelle: 5 Byte je Note
        ld h,0
        ld d,h
        ld e,l
        add hl,hl
        add hl,hl
        add hl,de
        ld de,note_table-5
        add hl,de
        ld e,(hl)
        inc hl
        ld b,(hl)
        inc hl
        ld c,(hl)
        inc hl
        ld d,(hl)
        inc hl
        ld a,(tune_and)
        and (hl)
        ld (tone.mask+1),a
        ld h,b
        ld l,c
        ld c,0
        call tone
        xor a
        out ($fe),a
.rest:  ld hl,(tune_cb)
        call .jphl
        jr .frame
.jphl:  jp (hl)

; ============================================================ Daten

sfx_none:       db 0
sfx_ptr:        dw sfx_none
bg_on:          db 0            ; 1 = Zupfer laufen
bg_count:       db 1
bg_ptr:         dw bg_seq
fcount:         dw 0            ; gezaehlte Bilder (fuer tools/film.py)
scene:          db 0
scroll_on:      db 0
sc_ptr:         dw scroll_text
sc_bits:        db 0
sc_buf:         ds 8
font:           dw 0
penx:           db 0
peny:           db 0            ; muss direkt hinter penx stehen
type_wait:      db 2
num_len:        db 0
num_buf:        ds 4
shine_x:        db 0
shine_base:     dw 0
tune_ptr:       dw 0
tune_cb:        dw 0
tune_left:      db 0
tune_note:      db 0
tune_and:       db $10
scratch:        ds 19
attr_black:     ds 32,$00
attr_logo:      ds 32,WHITE

