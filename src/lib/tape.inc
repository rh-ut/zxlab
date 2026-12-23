; zxlab: schreibt eine klassische Kassette (.tap) mit zwei Dateien:
;   1. BASIC-Lader, Zeile 10:  CLEAR first-1: LOAD "" CODE: RANDOMIZE USR entry
;   2. den Maschinencode von first bis last (ohne last)
;
; Aufruf am Ende der Quelle:   MAKE_TAPE "name", first, last, entry
; TAPFILE (der Dateiname der .tap) kommt vom Makefile.

        MACRO MAKE_TAPE tapname, first, last, entry
        ORG $5CCB                       ; hier liegt ein BASIC-Programm im Speicher
.basic: db 0,10                         ; Zeilennummer 10 (High-Byte zuerst)
        dw .lend-.ltext                 ; Laenge der Zeile
.ltext: db $FD                          ; CLEAR
        TAPE_NUMBER first-1
        db ':',$EF,'"','"',$AF          ; : LOAD "" CODE
        db ':',$F9,$C0                  ; : RANDOMIZE USR
        TAPE_NUMBER entry
        db $0D                          ; Zeilenende
.lend:
        EMPTYTAP TAPFILE
        SAVETAP TAPFILE,BASIC,tapname,.basic,.lend-.basic,10
        SAVETAP TAPFILE,CODE,tapname,first,last-first
        ENDM

; Eine Zahl, wie BASIC sie speichert: fuenf Ziffern als Text fuer LIST,
; dahinter $0E und die fuenf Byte, mit denen der Interpreter rechnet.
        MACRO TAPE_NUMBER value
        db '0'+(value)/10000, '0'+(value)/1000%10, '0'+(value)/100%10
        db '0'+(value)/10%10, '0'+(value)%10
        db $0E,0,0
        dw value
        db 0
        ENDM
