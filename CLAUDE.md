# zxlab

ZX-Spectrum-Entwicklung (48K): Claude schreibt Sinclair BASIC und Z80-Assembler,
der Nutzer sieht das Ergebnis im Browser-Emulator (JSSpeccy 3).

- Quellen: `src/*.bas` (zmakebas-Syntax, Autostart ab erster Zeile) und `src/*.asm`
  (sjasmplus; endet mit `INCLUDE "lib/tape.inc"` und `MAKE_TAPE "name", first, last, entry`).
  Jeder Basisname nur einmal. Kein Umlaut im Spectrum-Zeichensatz.
- Bauen: `make` schreibt `web/tapes/*.tap` und `index.json`. Listing und Symbole in `build/`.
- JSSpeccy 3.2 hat einen Fehler beim Sofort-Laden von Kassetten: Es liest in seinen
  Lade-Schnappschuessen das HALT-Flag drei Byte zu weit hinten (runtime/snapshot.js, Offset 37 statt
  34), haelt die CPU faelschlich fuer angehalten und setzt nach dem ersten Interrupt ein Byte neben
  der Spur fort. Folgen: Muell hinter "Program: name", und Kassettennamen ab 8 Zeichen enden im
  48K-Modus in "5 Out of screen". `tools/jsspeccy_fix.py` (von setup.sh aufgerufen) haengt dazu ein
  Nullbyte an den Z80R-Block jedes Schnappschusses in `web/jsspeccy/tapeloaders/`. Ohne die
  Umgehung bricht `tools/manifest.py` bei Kassettennamen ueber 7 Zeichen ab. Die Kassetten des
  Demos heissen bewusst kurz (ut26, ut26en), damit sie auch in einem unveraenderten JSSpeccy laden.
- Pruefen im Browser-Emulator: `node tools/shot.mjs <name> [--wait s] [--keys "text{Enter}"] [--page]`
  schreibt `build/<name>.png`. Immer ansehen, bevor etwas als fertig gilt.
- Pruefen im Zeitraffer (nur Maschinencode): `tools/venv/bin/python tools/film.py <name> --sheet
  build/bogen.png --at 1,5,10` rechnet im SkoolKit-Simulator und schreibt Einzelbilder, Kontaktbogen,
  WAV oder MP4 (`--mp4`). `--watch symbol` meldet Werte aus `build/<name>.sym` je Bild. film.py legt
  den Code direkt in den Speicher: ob die Kassette wirklich laedt, zeigt nur shot.mjs.
- Die Seite laedt ein laufendes Programm nach jedem Build von selbst neu.
- Mini-IDE in der Seite: der Nutzer bearbeitet `src/*.bas` selbst im Browser
  (`PUT /api/source/<name>.bas` in `tools/serve.py` speichert und baut). Vor dem Aendern
  einer .bas-Datei also den aktuellen Stand lesen. `.asm` ist dort absichtlich nur lesbar
  (INCBIN koennte Dateien des Rechners in eine Kassette packen). Loeschen in der Liste
  (`DELETE /api/source/...`) verschiebt die Quelle nach `trash/`, nichts geht verloren.
- Die Seite ist zweisprachig (Deutsch/Englisch, Umschalter im Kopf): Texte in `STR` in
  `web/index.html`, Meldungen der Syntaxpruefung als `T(deutsch, englisch)` in `web/basic.mjs`,
  Servermeldungen in `tools/serve.py`. Neue Texte immer in beiden Sprachen. Die Tests
  (`tests/difftest.py`) verlassen sich auf den deutschen Wortlaut als Standard.
- Das Modell (48K, 128K, Pentagon) waehlt man im Kopf der Seite; die Syntaxpruefung folgt
  immer dem 48K-ROM. `?machine=128` und `?lang=en` in der URL helfen beim Testen.
- Server: `make serve` (127.0.0.1:8040). Laeuft er als Dienst, nach Aenderungen an
  `tools/serve.py` neu starten (`systemctl --user restart zxlab`).
- Fremde Teile liegen nicht im Repository: `./setup.sh` laedt JSSpeccy (nach `web/jsspeccy/`) und baut
  sjasmplus und zmakebas nach `tools/bin/`; `./setup.sh --dev` richtet zusaetzlich `tools/venv` ein.
- Leitlinie des Nutzers fuer die IDE: sie soll sich verhalten wie der echte ZX. Eine Zeile wird
  nur mit ENTER uebernommen und nur bei gueltiger Syntax; Schluesselwoerter kommen ueber Vorschlaege.
- `web/basic.mjs` ist die Syntaxpruefung (Tokenisierung wie zmakebas, Regeln wie das 48K-ROM), genutzt
  vom Editor, von `tools/bascheck.mjs` und von `make`. Nach jeder Aenderung daran `make test`:
  `tests/difftest.py` laesst das echte ROM (`tests/oracle.py`, SkoolKit in `tools/venv`) dieselben
  Zeilen beurteilen. Erwartet: 0 Abweichungen; die "bekannten" sind in difftest.py begruendet.
- zmakebas ist gepatcht (`tools/patches/zmakebas-zxlab.patch`, vier Fehler: Zahlen in Namen wie a12,
  DEF FN mit leerer Klammer, Endlosschleifen bei 1e999 und bei DEF FN). setup.sh wendet den Patch an.
- ut26 (das untrouble-Intro): Code in `src/ut26/intro.asm`, je Sprache ein Rahmen (`src/ut26.asm`,
  `src/ut26en.asm`) und erzeugte Daten (`src/ut26/assets_de.inc`, `assets_en.inc`). Texte, Anordnung
  und Toene stehen in `tools/ut26_assets.py`; nach Aenderungen dort `make`, dann film.py-Bogen ansehen.
  Liegt `assets/ut26/UntroubleCy-ExtraBold.woff2` vor, nimmt der Generator die Hausschrift, sonst die
  freie Outfit. Die Hausschrift ist lizenzpflichtig (supertype): weder die Datei noch damit erzeugte
  Daten oder Kassetten gehoeren in ein oeffentliches Paket.
- Oeffentliches Paket: `tools/export.sh` stellt es unter `dist/zxlab` zusammen (nur eigene Dateien,
  Daten mit freier Schrift neu erzeugt, Pruefung auf private Spuren). Nichts davon veroeffentlichen,
  ohne dass der Nutzer es ausdruecklich freigibt.
- Dateien in `src/` koennen vom Nutzer stammen (er legt Programme in der IDE an). Nichts loeschen,
  was man nicht selbst in dieser Sitzung angelegt hat.
