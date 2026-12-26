# zxlab: src/*.bas und src/*.asm  ->  web/tapes/*.tap
#
# Nur eine Abkuerzung: gebaut wird mit tools/build.py, das unter Linux, macOS und
# Windows gleich laeuft. Unter Windows ohne make:  py tools\build.py

PY ?= python3

.PHONY: all clean serve test
all:
	@$(PY) tools/build.py

serve:
	@$(PY) tools/serve.py

# Vergleicht die Syntaxpruefung (web/basic.mjs) und den Umwandler (tools/bas2tap.py) mit dem
# echten 48K-ROM, danach den Umwandler mit seinem Vorbild zmakebas. Braucht ./setup.sh --dev.
test:
	tools/venv/bin/python tests/difftest.py 20000 1
	tools/venv/bin/python tests/convtest.py 20000 1

clean:
	@$(PY) tools/build.py --clean
