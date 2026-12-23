# zxlab: src/*.bas und src/*.asm  ->  web/tapes/*.tap
# Jeder Dateiname darf nur einmal vorkommen (hello.bas und hello.asm kollidieren).

SJASM    := tools/bin/sjasmplus
ZMAKEBAS := tools/bin/zmakebas
NODE     := $(shell command -v node 2>/dev/null)
OUT      := web/tapes
BUILD    := build

BAS  := $(wildcard src/*.bas)
ASM  := $(wildcard src/*.asm)
TAPS := $(BAS:src/%.bas=$(OUT)/%.tap) $(ASM:src/%.asm=$(OUT)/%.tap)

.PHONY: all clean serve test
all: $(OUT)/index.json

$(OUT)/index.json: $(TAPS) tools/manifest.py
	python3 tools/manifest.py

# Sinclair BASIC: Autostart ab der ersten Zeile.
# Der Name auf der Kassette hat hoechstens 7 Zeichen: Ab 8 scheitert der Schnell-Lader
# von JSSpeccy 3.2 im 48K-Modus ("5 Out of screen"); tools/manifest.py prueft das.
# Erst in eine Zwischendatei: schlaegt der Build fehl, bleibt die letzte gute Kassette.
# Wo node vorhanden ist, laeuft vorher dieselbe Syntaxpruefung wie in der Mini-IDE.
$(OUT)/%.tap: src/%.bas | $(OUT)
ifneq ($(NODE),)
	$(NODE) tools/bascheck.mjs $<
endif
	$(ZMAKEBAS) -a 1 -n "$$(printf '%.7s' '$*')" -o $@.tmp $<
	mv $@.tmp $@

# Z80-Assembler: die Quelle endet mit  MAKE_TAPE ... (src/lib/tape.inc)
$(OUT)/%.tap: src/%.asm src/lib/tape.inc | $(OUT) $(BUILD)
	$(SJASM) --nologo --msg=war --fullpath --inc=src \
		-DTAPFILE='"$@.tmp"' --lst=$(BUILD)/$*.lst --sym=$(BUILD)/$*.sym $<
	mv $@.tmp $@

# ut26 (das untrouble-Intro, deutsch und englisch): gemeinsamer Code plus erzeugte Daten
# je Sprache (Logo, Schrift, Texte, Toene).
$(OUT)/ut26.tap: src/ut26/intro.asm src/ut26/assets_de.inc
$(OUT)/ut26en.tap: src/ut26/intro.asm src/ut26/assets_en.inc
# Neu erzeugt werden sie nur, wo tools/venv (Pillow) eingerichtet ist; sonst gelten die mitgelieferten.
ifneq ($(wildcard tools/venv/bin/python),)
src/ut26/assets_de.inc src/ut26/assets_en.inc &: tools/ut26_assets.py $(wildcard assets/ut26/*)
	tools/venv/bin/python tools/ut26_assets.py
endif

$(OUT) $(BUILD):
	mkdir -p $@

serve:
	python3 tools/serve.py

# Vergleicht die Syntaxpruefung (web/basic.mjs) mit dem echten 48K-ROM.
test:
	tools/venv/bin/python tests/difftest.py 20000 1

clean:
	rm -rf $(BUILD) $(OUT)
