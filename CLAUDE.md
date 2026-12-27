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
  Demos heissen bewusst kurz (ut26, ut26de), damit sie auch in einem unveraenderten JSSpeccy laden.
- Pruefen im Browser-Emulator: `node tools/shot.mjs <name> [--wait s] [--keys "text{Enter}"] [--page]`
  schreibt `build/<name>.png`. Immer ansehen, bevor etwas als fertig gilt. Fuer Bilder der Seite:
  `--edit "text{Enter}"` tippt ans Ende des Editors (gespeichert wird nichts), `--element selektor`
  nimmt ein Element der Seite auf (`aside`: Liste und Editor, `section`: Emulator und Tastatur),
  `--hide selektor` blendet eines aus, `--query keys` haengt Angaben an die Adresse. Die Bilder der README unter `docs/` entstehen so
  bei jedem Export neu (`tools/export.sh`), `docs/border.png` und `docs/ut26.png` aus film.py:
  ein neues Bild dort eintragen, nicht von Hand nach `docs/` legen.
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
  Servermeldungen in `tools/serve.py`. Neue Texte immer in beiden Sprachen. Englisch ist der
  Standard (Wunsch des Nutzers): in der Seite, solange niemand umschaltet (die Sprache des
  Browsers zaehlt nicht), bei Server (`X-Zxlab-Lang: de` fuer Deutsch), Build und bascheck
  (`ZXLAB_LANG=de`), und in allem, was Werkzeuge ausgeben. Die Beispiele unter `src/` sind
  englisch: Kommentare, Titel und was sie auf dem Spectrum anzeigen; deutsch ist nur das Intro
  `ut26de`. Die Kommentare in den Werkzeugen und in `src/ut26/intro.asm` bleiben deutsch
  (Entscheidung des Nutzers). Die Tests (`tests/difftest.py`) pruefen am deutschen Wortlaut und
  verlangen ihn selbst (`ZXLAB_LANG=de`).
- Leitlinie des Nutzers fuer die Installation: sie soll fuer wenig erfahrene Menschen so einfach
  wie moeglich sein. Unter Windows ist das `start.cmd`: ein Doppelklick sucht Python (und bietet
  die Installation ueber winget an), holt beim ersten Mal Emulator und Assembler, baut bei
  jedem weiteren Start die Kassetten neu (`tools\build.py`; sonst zeigt die Seite nach einem
  Update der Quellen die alten, so am 27.12.2026 geschehen; ein Programm, das sich nicht bauen
  laesst, haelt den Start nicht auf), startet den Server und oeffnet die Seite; laeuft der
  Server schon, baut es und oeffnet nur die Seite. Unter Linux und
  macOS ist es `./start.sh`: es prueft, was fehlt (python3, fuer den ersten Start auch make und
  ein C++-Compiler), nennt den Installationsbefehl fuer das jeweilige System (apt, dnf, pacman,
  zypper, apk, unter macOS `xcode-select --install`) und fuehrt ihn nicht selbst aus (sudo bleibt
  beim Nutzer), ruft beim ersten Mal das Setup auf, baut wie `start.cmd` bei jedem weiteren
  Start die Kassetten neu (`tools/build.py`; ein Fehler dabei haelt den Start nicht auf) und
  startet dann den Server mit `--open`.
  Bis Python gefunden ist, benutzt es nur die Shell selbst. Ohne Desktop (ueber SSH, Rechner ohne
  Bildschirm) startet `--open` keinen Browser, sondern nennt die Adresse (`open_page` in
  `tools/serve.py`). Neue Schritte gehoeren in diese beiden Dateien, nicht als weiterer Handgriff
  in die README.
- Unter dem Bild klappt `<details id="kbd">` die Tastatur des 48K auf (Tabelle `KEYS` in
  `web/index.html`, Texte `kbd_*` in `STR`) samt dem Weg in die Modi K, L, C, E, G, fuer alle, die
  im Emulator statt in der IDE tippen. `?keys` in der URL zeigt sie aufgeklappt. Die Wege sind im
  Emulator nachgetippt (Shift = Caps Shift, Strg = Symbol Shift, beide zusammen = Modus E).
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
  haben CR LF (`.gitattributes`), alles andere LF. Die `.cmd`-Dateien suchen nur Python
  (`tools\findpy.cmd`, das jeden Kandidaten einmal startet: das `python` aus WindowsApps ist ohne
  Installation nur ein Verweis auf den Store) und halten bei einem Fehler mit `pause` das Fenster
  offen (fuer den Doppelklick): in Skripten und aus Claude heraus besser direkt
  `python tools\setup.py`, `python tools\build.py`, `python tools\serve.py`. In der PowerShell und
  wo `NoDefaultCurrentDirectoryInExePath` gesetzt ist, heisst es `.\setup.cmd`.
  Der Server nennt die Dateitypen selbst (`extensions_map`), weil Python unter Windows sonst die
  Registry fragt, und wiederholt Dateioperationen, die dort kurz gesperrt sein koennen
  (`manifest.patiently`). Der Server verlangt seinen Port unter Windows ausdruecklich fuer sich
  (`SO_EXCLUSIVEADDRUSE`): mit dem ueblichen `SO_REUSEADDR` belegen dort zwei Server denselben
  Port, und Anfragen landen beim aelteren.
- Stand Windows (26.12.2026, Windows 11, Python 3.13, Node.js 26): gelaufen sind `setup.cmd` von
  Grund auf (Download, Pruefsummen, sjasmplus), der Build mit und ohne Node.js (`web\tapes\*.tap`
  Byte fuer Byte gleich `tapes\*.tap`), der Server, die Seite (hello, border, ut26 im Emulator),
  in der IDE anlegen, speichern, Syntaxfehler, loeschen, dazu `setup.py --dev`, `shot.mjs`,
  `film.py` und `tests/difftest.py 20000 1` (0 Abweichungen). Nicht gelaufen: `tests/convtest.py`
  (zmakebas fehlt unter Windows), `film.py --mp4`, `tools/export.sh`, die Installation von Python
  aus `start.cmd` auf einem Rechner ohne Python, das Python aus dem Microsoft Store, der
  Doppelklick aus einem entpackten ZIP.
- Stand Linux (26.12.2026, Linux Mint 22.3, Python 3.12, Node.js 22), nach der Windows-Runde:
  gelaufen sind in einem frischen Klon `./start.sh` (Erststart, zweiter Start bei laufendem
  Server, die Hinweise bei fehlenden Programmen), `./setup.sh --dev`, `make` und `make test`
  (difftest 20118 Zeilen, convtest rund 46 000 Texte, je 0 Abweichungen); die gebauten Kassetten
  sind Byte fuer Byte gleich `tapes/*.tap`, also gleich denen von Windows. Dazu `shot.mjs` fuer
  hello, border, ut26 und ut26de, ein film.py-Bogen von ut26, die Seite im Browser (Englisch ohne
  gespeicherte Wahl auch bei deutschem Browser, Umschalten, Tastatur in beiden Sprachen, anlegen,
  Syntaxfehler, speichern, loeschen) und `tools/export.sh`. Nicht gelaufen: macOS ueberhaupt,
  also auch der macOS-Teil von `start.sh` (`xcode-select`); das Oeffnen des Browsers aus
  `start.sh` (der Rechner hat keinen Desktop); andere Distributionen als Mint (deren
  Installationshinweise sind nur mit einer untergeschobenen os-release nachgestellt).
  Am 27.12.2026 dazu, wieder im frischen Klon: `start.sh` baut bei jedem weiteren Start (eine
  fehlende Kassette entsteht neu; eine .bas-Datei mit Fehler wird gemeldet und haelt den Start
  nicht auf, mit Node.js und ohne; ein zweiter Start bei laufendem Server baut und oeffnet nur
  die Seite), und der Start aus dem entpackten ZIP von GitHub.
- Windows und die Daten von ut26: Pillow hat dort kein Raqm und misst einige Glyphen einen Punkt
  anders. `tools/ut26_assets.py` liefert unter Windows deshalb andere `assets_*.inc` als unter
  Linux (gemessen mit Pillow 12.1 und 13.0). Der Build erzeugt sie unter Windows darum nie von
  selbst; von dort erzeugte Daten nicht einchecken. Unter Linux geprueft (Pillow 13.0 mit Raqm):
  mit der freien Schrift entstehen genau die eingecheckten `assets_de.inc` und `assets_en.inc`.
  Schaltet man dort Raqm ab (`ImageFont.truetype(..., layout_engine=ImageFont.Layout.BASIC)`),
  aendern sich 28 bzw. 25 Zeilen, jeweils die Breite einer Glyphe um einen Punkt: Raqm ist also
  die Ursache. Ob das Ergebnis ohne Raqm unter Linux Byte fuer Byte dem von Windows gleicht, ist
  nicht verglichen. Wer die Daten auf allen Systemen gleich haben will, muesste den Generator
  auf `Layout.BASIC` festlegen; das aendert aber die eingecheckten Daten und damit das Bild des
  Intros leicht und ist bewusst nicht geschehen.
- `shot.mjs` sucht den Browser dort, wo Playwright ihn auf dem jeweiligen System ablegt, oder
  unter `PLAYWRIGHT_BROWSERS_PATH`.
- ut26 (das untrouble-Intro): Code in `src/ut26/intro.asm`, je Sprache ein Rahmen (`src/ut26.asm`
  englisch, der Standard, und `src/ut26de.asm` deutsch) und erzeugte Daten (`src/ut26/assets_de.inc`, `assets_en.inc`). Texte, Anordnung
  und Toene stehen in `tools/ut26_assets.py`; nach Aenderungen dort `make`, dann film.py-Bogen ansehen.
  Liegt `assets/ut26/UntroubleCy-ExtraBold.woff2` vor, nimmt der Generator die Hausschrift, sonst die
  freie Outfit. Die Hausschrift ist lizenzpflichtig (supertype): weder die Datei noch damit erzeugte
  Daten oder Kassetten gehoeren in ein oeffentliches Paket.
- Oeffentliches Paket: `tools/export.sh` stellt es unter `dist/zxlab` zusammen (die Liste `FILES`
  dort nennt jede Datei einzeln: neue Dateien eintragen, sonst fehlen sie im Paket; nur eigene Dateien,
  Daten mit freier Schrift neu erzeugt, Pruefung auf private Spuren). Nichts davon veroeffentlichen,
  ohne dass der Nutzer es ausdruecklich freigibt.
- Download-Seite: `docs/index.html` ist die Seite fuer Leute, die zxlab noch nicht haben (was es
  ist, der Download als ZIP, der Start in drei Schritten). GitHub Pages liefert sie aus `docs/`
  auf `main` aus, als https://rh-ut.github.io/zxlab/ (im Repo als Website eingetragen): ein Push
  nach `main` aendert sie also sofort. Wunsch des Nutzers: der Download soll fuer Laien sofort zu finden sein; aus demselben
  Grund steht der ZIP-Link ganz oben in beiden READMEs. Die Seite kommt ohne Skripte aus und laedt
  nichts von fremden Servern (keine Web-Schriften). Sie ist englisch und mit `#de` in der Adresse
  deutsch: beide Fassungen stehen in der Datei, CSS schaltet um, jede Aenderung also zweimal
  machen. Die Schritte dort muessen zum Schnellstart der READMEs passen. Die Bilder daneben
  erzeugt der Export.
- Git: Der Nutzer will seine eigene E-Mail-Adresse nicht in der Historie. Commits tragen seinen
  Namen und die Noreply-Adresse seines GitHub-Kontos. Pull Requests nicht ueber die GitHub-Seite
  und nicht mit `gh pr merge` zusammenfuehren, solange im Konto nicht "Keep my email addresses
  private" eingeschaltet ist: GitHub schreibt sonst die Hauptadresse des Kontos in den
  Merge-Commit (so bei Pull Request 1 geschehen; `main` wurde deshalb am 26.12.2026 neu
  geschrieben, wer noch den alten Stand hat, setzt sein `main` auf `origin/main` zurueck, statt
  zu mergen). Stattdessen lokal mit `git merge --no-ff` zusammenfuehren und pushen; der
  Merge-Commit traegt dabei als Autor und Committer die Projektadresse, die in den vorhandenen
  Merge-Commits steht (`git log --merges -1 --format=%ae main`).
- Dateien in `src/` koennen vom Nutzer stammen (er legt Programme in der IDE an). Nichts loeschen,
  was man nicht selbst in dieser Sitzung angelegt hat.
