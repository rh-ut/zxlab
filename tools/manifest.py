#!/usr/bin/env python3
"""Schreibt web/tapes/index.json: die Programmliste fuer die Emulator-Seite.

Prueft dabei die Namen auf den Kassetten: Der Schnell-Lader von JSSpeccy 3.2 scheitert
im 48K-Modus an Namen ab 8 Zeichen ("5 Out of screen" statt des Programms). Das echte
ROM hat damit kein Problem; der Name ist aber nur Zierde, also halten wir ihn kurz.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "web", "tapes")
LANGS = {".bas": "BASIC", ".asm": "Z80-Assembler"}


def title_of(path):
    """Erste Kommentarzeile ('; ...' oder 'nn REM ...') als Titel."""
    with open(path, encoding="utf-8") as f:
        first = f.readline().strip()
    if first.startswith(";"):
        return first.lstrip("; ").strip()
    head, _, rest = first.partition("REM")
    if rest and head.strip().isdigit():
        return rest.strip()
    return ""


def tape_names(path):
    """Die Namen aus den Koepfen einer .tap (BASIC-Lader und Code tragen je einen)."""
    data = open(path, "rb").read()
    names, i = [], 0
    while i + 2 <= len(data):
        n = data[i] + 256 * data[i + 1]
        block = data[i + 2:i + 2 + n]
        if n == 19 and block[0] == 0:
            names.append(block[2:12].decode("latin-1").rstrip())
        i += 2 + n
    return names


def main():
    programs, bad = [], []
    for fn in sorted(os.listdir(SRC)):
        name, ext = os.path.splitext(fn)
        tape = os.path.join(OUT, name + ".tap")
        if ext not in LANGS or not os.path.exists(tape):
            continue
        bad += [f"{name}.tap: Kassettenname \"{n}\" hat mehr als 7 Zeichen"
                for n in tape_names(tape) if len(n) > 7]
        programs.append({
            "name": name,
            "lang": LANGS[ext],
            "title": title_of(os.path.join(SRC, fn)),
            "tape": name + ".tap",
            "file": fn,
            "editable": ext == ".bas",
            "built": int(os.path.getmtime(tape) * 1000),
            "video": os.path.exists(os.path.join(ROOT, "web", "video", name + ".mp4")),
        })
    tmp = os.path.join(OUT, "index.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"programs": programs}, f, indent=1)
    os.replace(tmp, os.path.join(OUT, "index.json"))
    print(f"index.json: {len(programs)} Programm(e)", file=sys.stderr)
    if bad:
        sys.exit("\n".join(bad) + "\nJSSpeccy laedt solche Kassetten nicht (siehe Kopf von tools/manifest.py).")


if __name__ == "__main__":
    main()
