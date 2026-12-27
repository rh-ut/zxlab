# zxlab

**Sinclair BASIC** und **Z80-Assembler** für den ZX Spectrum 48K schreiben und das Ergebnis
im Browser sehen. Der Editor verhält sich wie das Original: Eine Zeile wird erst mit ENTER
übernommen, und nur, wenn das ROM des Spectrum sie annehmen würde.

**[zxlab herunterladen (ZIP)](https://github.com/rh-ut/zxlab/archive/refs/heads/main.zip)**,
entpacken, dann `start.cmd` doppelt anklicken (Windows) oder `./start.sh` aufrufen (Linux, macOS).
Näheres unter [Schnellstart](#schnellstart).

![Die zxlab-Seite: links der Emulator, rechts Programmliste und BASIC-Editor](docs/zxlab.de.png)

*English version: [README.md](README.md)*

## Was dabei ist

- **Eine Seite mit dem Emulator** ([JSSpeccy 3](https://github.com/gasman/jsspeccy3)), einer
  Liste der eigenen Programme und einer kleinen IDE für BASIC. Speichern wandelt das Programm
  in eine Kassette um und startet es im Emulator. Die Seite gibt es englisch (der Standard) und
  deutsch (Umschalter im Kopf), das Modell ist wählbar (48K, 128K, Pentagon), Programme lassen
  sich löschen; gelöschte Quellen wandern nach `trash/`. Unter dem Bild lässt sich die Tastatur
  des Spectrum aufklappen, samt dem Weg in jeden ihrer Modi (K, L, C, E, G), für alle, die
  direkt im Emulator tippen. Kassetten und Schnappschüsse von anderswo (`.tap`, `.tzx`, `.z80`,
  `.sna`) lädt man über das File-Menü des Emulators.
- **Eine Sofort-Syntaxprüfung nach den Regeln des 48K-ROM.** Schlüsselwörter kommen über
  Vorschläge: Nach `L` erscheinen `LET`, `LIST`, `LLIST`, `LOAD`, `LPRINT`, nach `E` bleibt nur
  `LET`. Die Vorschläge richten sich nach der Stelle in der Zeile (nach `IF a=1` bietet `t` nur
  `THEN` an). Eine ungültige Zeile wird abgelehnt, die Fehlerstelle blinkt wie das `?` des
  Originals.
- **Eine Build-Kette für Textdateien**: Aus `src/*.bas` (über `tools/bas2tap.py`, eine
  Python-Fassung von zmakebas) und `src/*.asm` (über sjasmplus) macht ein Befehl
  `.tap`-Dateien. Die Seite lädt ein laufendes Programm nach jedem Build neu.
- **Werkzeuge zum Prüfen ohne echten Spectrum**: `tools/shot.mjs` fotografiert den laufenden
  Emulator; `tools/film.py` lässt Maschinencode in einem Simulator laufen und schreibt
  Einzelbilder, Kontaktbögen, WAV oder ein bildgenaues MP4 mit Border-Streifen und Ton.
- **Ein Demo**, `ut26`: ein Zwei-Minuten-Intro für den 48K auf Englisch (`ut26`) und Deutsch
  (`ut26de`). Siehe unten.

## Näher hingesehen

| Der Editor lehnt ab, was der 48K ablehnen würde, und sagt warum | Die Tastatur des Spectrum und ihre Modi, unter dem Bild aufgeklappt |
|---|---|
| ![Der Editor mit einer abgelehnten Zeile und der Meldung darunter](docs/syntax.de.png) | ![Die Tastatur des 48K mit allen Beschriftungen und dem Weg in die Modi K, L, C, E und G](docs/keyboard.de.png) |

`border`, das Assembler-Beispiel, lässt Farbstreifen durch den Rahmen laufen:

![Das Beispiel border: Text in der Mitte, Farbstreifen ringsum](docs/border.png)

## Schnellstart

**Linux und macOS**, der kurze Weg: die Dateien holen, in ihrem Ordner ein Terminal öffnen und
**`./start.sh`** aufrufen:

    git clone https://github.com/rh-ut/zxlab.git
    cd zxlab
    ./start.sh

Die Datei prüft, was fehlt (Python 3 und für den ersten Start `make` und ein C++-Compiler,
weil der Assembler aus seinem Quelltext gebaut wird), und sagt, wie man es auf dem eigenen
System installiert. Beim ersten Mal lädt sie den Emulator und baut den Assembler, dann startet
sie den Server und öffnet die Seite. Später baut derselbe Aufruf die Programme neu (damit die
Seite nach einem Update den aktuellen Stand zeigt) und startet die Seite. Das Terminal bleibt
offen, solange man die Seite benutzt. Die einzelnen Schritte gibt es auch:

    ./setup.sh        # lädt den Emulator, baut den Assembler
    make serve        # http://127.0.0.1:8040/

**Windows**, der kurze Weg: die Dateien als ZIP von GitHub holen (Code, Download ZIP),
entpacken und **`start.cmd`** doppelt anklicken. Die Datei sucht Python 3 und bietet an, es
zu installieren, falls es fehlt, lädt beim ersten Mal den Emulator und den Assembler, startet
dann den Server und öffnet die Seite. Später baut derselbe Doppelklick die Programme neu
(damit die Seite nach einem Update den aktuellen Stand zeigt) und startet die Seite.
Windows fragt unter Umständen nach, ob eine Datei aus dem Internet wirklich laufen soll: das
ist die Frage, die man bejaht. Das Fenster bleibt offen, solange man die Seite benutzt.

Windows braucht nichts außer [Python 3](https://www.python.org/downloads/): kein WSL, keinen
Compiler. Die einzelnen Schritte gibt es auch:

    setup.cmd         # lädt den Emulator und den Assembler
    serve.cmd         # startet den Server und öffnet http://127.0.0.1:8040/
    build.cmd         # was dieser Text `make` nennt

In der PowerShell heißt es `.\setup.cmd`. In Skripten besser Python direkt aufrufen:
`python tools\setup.py`, `python tools\build.py`, `python tools\serve.py`.

Node.js ist überall optional (es ergänzt den Build um die Syntaxprüfung; Screenshots brauchen
Node.js 20 oder neuer). Entwickelt unter Linux Mint 22, gelaufen dort und unter Windows 11
(Python 3.13, mit und ohne Node.js): Setup, Build, Server, die Seite mit ihrem Editor und die
Werkzeuge weiter unten. macOS ist ungetestet, auch der macOS-Teil von `start.sh`; unter Linux
lief `start.sh` nur auf einem Rechner ohne Desktop, das Öffnen des Browsers ist dort also
unerprobt. Unter Windows noch nicht ausprobiert: die
Installation von Python aus `start.cmd` auf einem Rechner ohne Python, und das Python aus dem
Microsoft Store.

Das Setup lädt zwei Dinge nach, die bewusst nicht in diesem Repository liegen, jeweils von
der Originalquelle, in fester Version und mit Prüfsumme: JSSpeccy 3.2 (bringt die ROM-Abbilder
des Spectrum mit) und sjasmplus (unter Windows das Programm aus der offiziellen
Veröffentlichung, sonst den Quelltext). Siehe [NOTICE.md](NOTICE.md).

Wer nur das Demo sehen will: Die fertigen Kassetten liegen in [`tapes/`](tapes/) und laufen in
jedem Spectrum-Emulator und auf einem echten Gerät.

**Der Server ist ein Entwicklungswerkzeug.** Er schreibt das in der Seite gespeicherte BASIC
nach `src/` und baut die Kassette. Er lauscht nur auf `127.0.0.1`; nicht in ein Netz stellen,
dem man nicht traut.

## Programme schreiben

**BASIC** – in der Seite auf *Neues BASIC-Programm* klicken oder eine Textdatei nach `src/`
legen:

    10 REM hallo
    20 PRINT AT 10,8; INK 2;"HALLO SPECTRUM"
    30 PAUSE 0

Schlüsselwörter dürfen klein geschrieben sein; der Umwandler macht Tokens daraus. Das Programm
startet mit seiner ersten Zeile. Der Zeichensatz des Spectrum kennt keine Umlaute.

**Assembler** – eine Datei in `src/`, die mit dem Kassetten-Makro endet:

            DEVICE ZXSPECTRUM48
            ORG $8000
    start:  ld a,2
            out ($fe),a
            ret
    code_end:
            INCLUDE "lib/tape.inc"
            MAKE_TAPE "rot", start, code_end, start

`MAKE_TAPE` schreibt eine klassische Kassette: einen BASIC-Lader (`CLEAR`, `LOAD "" CODE`,
`RANDOMIZE USR`) und dahinter den Code. Assembler-Quellen sind in der Seite nur lesbar, weil
`INCBIN` beliebige Dateien des Rechners in eine Kassette packen könnte.

Danach `make` (unter Windows `build.cmd`). Listing und Symbole landen in `build/`.

## Wie die Syntaxprüfung abgesichert ist

`web/basic.mjs` bildet zwei Dinge nach: die Tokenisierung von zmakebas und die Syntaxregeln
des 48K-ROM (Befehlsklassen, Ausdrücke mit Typen und Prioritäten, die Regeln für PRINT und
INPUT). ROM-Code enthält es nicht.

Ob das wirklich mit der Maschine übereinstimmt, prüft `tests/difftest.py`: Es erzeugt gültige
und kaputte Zeilen und lässt das echte ROM urteilen. Dazu startet das ROM im Z80-Simulator von
[SkoolKit](https://skoolkit.ca/), und seine eigene Zeilenprüfung (`LINE-SCAN`, die Routine
hinter der ENTER-Taste) läuft über jede Zeile. Die letzten Läufe umfassten über 160.000 Zeilen
ohne unerklärte Abweichung. Drei Abweichungen sind gewollt und in `tests/difftest.py`
begründet: Unbekannte `\`-Folgen sind ein Fehler, eine ROM-Eigenheit (Klammer direkt hinter
einem langen Variablennamen) wird nicht nachgebaut, und es gibt keine Zeile 0.

Der Umwandler `tools/bas2tap.py` wird von zwei Seiten geprüft. Der ROM-Test oben läuft über
seine Ausgabe; so werden auch die Zahlen, die er hinter jeder Zahl im Text versteckt, mit dem
verglichen, was das ROM ablegen würde. Und `tests/convtest.py` vergleicht ihn Byte für Byte
mit zmakebas, dem C-Programm, aus dem er übertragen wurde, an rund 46.000 Texten je Lauf.

    ./setup.sh --dev   # Python-venv mit SkoolKit usw. und zmakebas als Vergleich
    make test

Unter Windows: `python tools\setup.py --dev`, dann
`tools\venv\Scripts\python tests\difftest.py 20000 1`. Der ROM-Test läuft auch dort; der
Vergleich mit zmakebas braucht einen C-Compiler und bleibt Linux überlassen.

Geprüft wird nur die Syntax. Eine fehlende Variable oder ein `GO TO` ins Leere meldet
weiterhin erst der Spectrum, zur Laufzeit.

Nebenbei fielen vier Fehler in zmakebas auf; die Korrekturen liegen in `tools/patches/` und
stecken in der Python-Fassung.

## Screenshots und Filme

    node tools/shot.mjs hello --wait 4            # build/hello.png, aus dem Browser-Emulator
    tools/venv/bin/python tools/film.py ut26 --sheet build/bogen.png --at 5,20,40,100
    tools/venv/bin/python tools/film.py ut26 --seconds 120 --mp4 build/ut26.mp4

Unter Windows heißt das Python des venv `tools\venv\Scripts\python`; beide Werkzeuge laufen
dort. `film.py` arbeitet mit
Maschinencode-Kassetten. Es legt den Code direkt in den Speicher,
prüft also nicht, ob die Kassette lädt; das tut `shot.mjs`. Die Verzögerungen durch die ULA
(Contention) sind nicht nachgebildet, Border-Effekte können daher ein paar Punkte anders
liegen als im Browser-Emulator.

## Das Demo: ut26

![Szenen aus dem Intro ut26](docs/ut26.png)

Ein Intro für [untrouble](https://untrouble.de), ein Unternehmen für UX und Software, im
Rahmen eines 48K: 256×192 Punkte, zwei Farben je 8×8-Feld, Ton über ein einziges
Lautsprecher-Bit.

1. Das Logo „lädt“ wie von Kassette: Streifen im Border, Ladegeräusch, das Bild füllt sich in
   der Reihenfolge des Bildspeichers, die Farben kommen zuletzt.
2. Eine Seite mit Kopfzeile und Laufschrift. Jeder Claim beginnt mit dem Problem eines Kunden
   in der ROM-Schrift, das wie das Logo durchgeschnitten wird; darauf folgt die Antwort in
   großer Schrift.
3. Zahlen, die hochzählen (eine davon beginnt 1982), dann ein Finale mit einer Melodie, die
   den Border färbt.

Der Code steht in `src/ut26/intro.asm`; Logo, Glyphen, Texte und Töne erzeugt
`tools/ut26_assets.py`. Die deutschen Texte stammen von untrouble.de, die englischen sind
eine Übersetzung.

## Bekannte Grenzen

- Die Syntaxprüfung folgt dem 48K-ROM, egal welches Modell gewählt ist; die zwei zusätzlichen
  Schlüsselwörter des 128-BASIC (`PLAY`, `SPECTRUM`) lehnt sie ab.
- JSSpeccy 3.2 hat einen Fehler, der sein Sofort-Laden von Kassetten stört: Beim Einlesen
  der eigenen Lade-Schnappschüsse nimmt es das Flag „CPU angehalten“ aus dem falschen Byte,
  hält die CPU für angehalten und setzt nach dem ersten Interrupt ein Byte neben der Spur
  fort. Sichtbar wird das als Müll hinter „Program: name“ und, im 48K-Modus, als „5 Out of
  screen“ bei Kassetten mit Namen ab acht Zeichen. Das Setup umgeht das mit einem Füllbyte in
  jedem Lade-Schnappschuss; `tools/jsspeccy_fix.py` beschreibt die Einzelheiten. In einem
  unveränderten JSSpeccy scheitern solche Kassetten weiterhin, deshalb heißen die Kassetten
  des Demos kurz.
- Schlüsselwörter gehen nicht als Variablennamen (`in`, `to`, `at`, `pi` ...): Der Konverter
  liest sie immer als Schlüsselwort. Der Editor weist darauf hin.
- Getestet mit Chromium. Der Emulator braucht einen Klick, bevor er Ton ausgibt.

## Wie das entstanden ist

zxlab entstand im Gespräch mit Claude, dem KI-Modell von Anthropic, in Claude Code: Idee,
Richtung und das Ausprobieren am Bildschirm kamen von einem Menschen, der auf einem ZX
Spectrum programmieren gelernt hat; Code, Assembler und Tests hat Claude geschrieben.
`CLAUDE.md` enthält die Arbeitsnotizen dieser Zusammenarbeit und ist ein guter Einstieg, wenn
man genauso weitermachen möchte.

## Lizenz

Copyright (C) 2026 Ronald Hartwig.

zxlab ist freie Software: Weitergabe und Änderung sind unter den Bedingungen der GNU General
Public License erlaubt, wie von der Free Software Foundation veröffentlicht, in Version 3 der
Lizenz oder (nach Wahl) jeder späteren Version. Die Veröffentlichung erfolgt in der Hoffnung,
dass sie nützlich ist, aber OHNE JEDE GEWÄHRLEISTUNG. Siehe [LICENSE](LICENSE).

Für Logo und Namen von untrouble, die Schrift und alles, was das Setup nachlädt, gelten
eigene Bedingungen: siehe [NOTICE.md](NOTICE.md).

ZX Spectrum und Sinclair sind Marken ihrer jeweiligen Inhaber. Dieses Projekt steht in keiner
Verbindung zu ihnen.
