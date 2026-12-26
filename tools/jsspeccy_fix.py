#!/usr/bin/env python3
"""Umgehung fuer einen Fehler von JSSpeccy 3.2 beim Sofort-Laden von Kassetten.

JSSpeccy laedt Kassetten "sofort": Es startet einen Schnappschuss, in dem der Spectrum
gerade LOAD "" ausfuehrt (tapeloaders/tape_*.szx), und ueberspringt dann die Laderoutine
des ROM. Beim Einlesen dieses Schnappschusses liest JSSpeccy das Flag "CPU steht auf HALT"
an der falschen Stelle: im Block Z80R bei Offset 37 statt 34 (runtime/snapshot.js). Der
Block ist nur 37 Byte lang, Offset 37 ist also schon das erste Zeichen des naechsten
Blocks. Das ist in allen fuenf Lade-Schnappschuessen das "S" von "SPCR", und dessen Bit 1
ist gesetzt: JSSpeccy haelt die CPU fuer angehalten, obwohl sie es nicht ist.

Die Folge zeigt sich beim ersten Interrupt nach dem Laden. Fuer eine angehaltene CPU zaehlt
JSSpeccy die Ruecksprungadresse um eins weiter, das Programm laeuft danach also ein Byte
neben der Spur weiter. Je nachdem, welcher Befehl gerade lief, erscheint Muell auf dem
Bildschirm, "Program: name" steht doppelt da, oder das Laden endet mit "5 Out of screen"
(zuverlaessig bei Kassettennamen ab 8 Zeichen im 48K-Modus).

Abhilfe ohne Eingriff in den Code von JSSpeccy: An jeden Z80R-Block wird ein Nullbyte
angehaengt (Laenge 38 statt 37). An Offset 37 steht dann eine Null, das Flag bleibt aus.
Geprueft mit 20 Kassetten und Namen von 1 bis 10 Zeichen.

    python3 tools/jsspeccy_fix.py            anwenden (macht nichts, wenn schon geschehen)
    python3 tools/jsspeccy_fix.py --check    Exit 0, wenn die Umgehung aktiv ist
"""
import glob
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOADERS = os.path.join(ROOT, "web", "jsspeccy", "tapeloaders", "*.szx")


def z80r(data, path):
    """Lage des Blocks Z80R: (Offset der Laengenangabe, Laenge)."""
    i = data.find(b"Z80R")
    if not data.startswith(b"ZXST") or i < 0:
        raise SystemExit(f"{path}: not an SZX snapshot with a Z80R block")
    return i + 4, struct.unpack_from("<I", data, i + 4)[0]


def fixed(path):
    data = open(path, "rb").read()
    at, length = z80r(data, path)
    return length > 37 and not data[at + 4 + 37] & 2


def main():
    files = sorted(glob.glob(LOADERS))
    if "--check" in sys.argv:
        sys.exit(0 if files and all(fixed(f) for f in files) else 1)
    if not files:
        raise SystemExit("web/jsspeccy/tapeloaders is missing: run the setup first")
    for path in files:
        name = os.path.basename(path)
        if fixed(path):
            print(f"{name}: workaround is already in place")
            continue
        data = bytearray(open(path, "rb").read())
        at, length = z80r(data, path)
        if length != 37:
            raise SystemExit(f"{name}: Z80R block has {length} bytes instead of 37 (another JSSpeccy?) - nothing changed")
        data[at + 4 + 37:at + 4 + 37] = b"\x00"
        struct.pack_into("<I", data, at, 38)
        with open(path, "wb") as f:
            f.write(data)
        print(f"{name}: Z80R block extended by one zero byte")


if __name__ == "__main__":
    main()
