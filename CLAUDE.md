# zxlab

ZX-Spectrum-Entwicklung (48K): Claude schreibt Sinclair BASIC und Z80-Assembler,
der Nutzer sieht das Ergebnis im Browser-Emulator (JSSpeccy 3).

- Quellen: `src/*.bas` (zmakebas-Syntax, Autostart ab erster Zeile) und `src/*.asm`
  (sjasmplus; endet mit `INCLUDE "lib/tape.inc"` und `MAKE_TAPE "name", first, last, entry`).
  Jeder Basisname nur einmal. Kein Umlaut im Spectrum-Zeichensatz.
- Bauen: `make` (unter Windows `build.cmd`) schreibt `web/tapes/*.tap` und `index.json`. Listing
  und Symbole in `build/`. Beides ruft nur `tools/build.py` auf; das Skript ist die eine Stelle,
  an der steht, wie gebaut wird, und laeuft unter Linux, macOS und Windows gleich.
- BASIC wandelt `tools/bas2tap.py` um, eine Python-Fassung von zmakebas (gleiches Textformat,
  gleiche Bytes). Assembler uebersetzt sjasmplus aus `tools/bin/`.
- JSSpeccy 3.2 hat einen Fehler beim Sofort-Laden von Kassetten: Es liest in seinen
  Lade-Schnappschuessen das HALT-Flag drei Byte zu weit hinten (runtime/snapshot.js, Offset 37 statt
  34), haelt die CPU faelschlich fuer angehalten und setzt nach dem ersten Interrupt ein Byte neben
  der Spur fort. Folgen: Muell hinter "Program: name", und Kassettennamen ab 8 Zeichen enden im
  48K-Modus in "5 Out of screen". `tools/jsspeccy_fix.py` (vom Setup aufgerufen) haengt dazu ein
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
- Server: `make serve`, unter Windows `serve.cmd` (127.0.0.1:8040). Laeuft er als Dienst, nach
  Aenderungen an `tools/serve.py` neu starten (`systemctl --user restart zxlab`).
- Fremde Teile liegen nicht im Repository: das Setup (`./setup.sh`, unter Windows `setup.cmd`, beide
  rufen `tools/setup.py`) laedt JSSpeccy nach `web/jsspeccy/` und sjasmplus nach `tools/bin/` (unter
  Windows das fertige Programm, sonst aus dem Quelltext gebaut). Mit `--dev` kommen `tools/venv`,
  Playwright und, ausser unter Windows, zmakebas als Vergleich fuer die Tests dazu.
- Leitlinie des Nutzers fuer die IDE: sie soll sich verhalten wie der echte ZX. Eine Zeile wird
  nur mit ENTER uebernommen und nur bei gueltiger Syntax; Schluesselwoerter kommen ueber Vorschlaege.
- `web/basic.mjs` ist die Syntaxpruefung (Tokenisierung wie zmakebas, Regeln wie das 48K-ROM), genutzt
  vom Editor, von `tools/bascheck.mjs` und, wo Node.js vorhanden ist, vom Build. Nach jeder Aenderung
  daran oder an `tools/bas2tap.py`: `make test`. `tests/difftest.py` laesst das echte ROM
  (`tests/oracle.py`, SkoolKit in `tools/venv`) dieselben Zeilen beurteilen, `tests/convtest.py`
  vergleicht bas2tap.py Byte fuer Byte mit zmakebas. Erwartet: 0 Abweichungen; die "bekannten" sind
  in difftest.py begruendet.
- bas2tap.py folgt dem C-Original Schritt fuer Schritt, samt Eigenheiten, damit der Vergleich
  aufgeht: dort nichts "verschoenern". Der Vergleich braucht zmakebas mit dem Patch
  (`tools/patches/zmakebas-zxlab.patch`, vier Fehler: Zahlen in Namen wie a12, DEF FN mit leerer
  Klammer, Endlosschleifen bei 1e999 und bei DEF FN); das Setup mit `--dev` baut es.
- Windows: Es soll ohne WSL, make und Compiler laufen, nur mit Python 3. Deshalb gilt fuer alles,
  was zum normalen Betrieb gehoert (Setup, Build, Server): reines Python aus der
  Standardbibliothek, Pfade mit `os.path`, Dateien mit `encoding="utf-8"` und festen Zeilenenden,
  andere Programme ueber `sys.executable` bzw. mit Liste statt Shell starten. An sjasmplus nur
  relative Pfade mit `/` geben (ein `\` im Dateinamen liest es als Escape-Zeichen). `.cmd`-Dateien
  haben CR LF (`.gitattributes`), alles andere LF. Die `.cmd`-Dateien suchen nur Python und halten
  bei einem Fehler mit `pause` das Fenster offen (fuer den Doppelklick): in Skripten und aus Claude
  heraus besser direkt `python tools\setup.py`, `python tools\build.py`, `python tools\serve.py`.
  Der Server nennt die Dateitypen selbst (`extensions_map`), weil Python unter Windows sonst die
  Registry fragt, und wiederholt Dateioperationen, die dort kurz gesperrt sein koennen
  (`manifest.patiently`).
- Stand Windows: geschrieben und unter Linux geprueft, auf einem echten Windows noch nicht
  gelaufen. Dort zuerst pruefen: `setup.cmd` (Download, Pruefsummen, `tools\bin\sjasmplus.exe
  --version`), ob `tapes\*.tap` und die neu gebauten `web\tapes\*.tap` Byte fuer Byte gleich
  sind, `serve.cmd` (Seite oeffnet sich, hello und ut26 laufen), in der IDE ein Programm anlegen,
  speichern, einen Syntaxfehler speichern, loeschen; dasselbe ohne Node.js im Pfad. Die Tests und
  film.py/shot.mjs sind unter Windows ungeprueft. Was dort auffaellt, hier und in den READMEs
  nachtragen (dort steht bisher, dass Windows noch nicht gelaufen ist).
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
