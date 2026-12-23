#!/usr/bin/env python3
"""Das Original als Schiedsrichter: laesst die Syntaxpruefung des 48K-ROM
(LINE-SCAN, $1B17) ueber eine tokenisierte BASIC-Zeile laufen.

So prueft der Spectrum eine Zeile, wenn man ENTER drueckt. Wir starten das ROM
einmal bis zum Editor, merken uns den Zustand und setzen fuer jede Zeile die
Edit-Zeile von Hand, statt Tasten zu druecken.

Braucht SkoolKit (tools/venv).
"""
import os

try:
    from skoolkit import CSimulator as _Sim
except ImportError:  # pragma: no cover
    _Sim = None
if _Sim is None:
    from skoolkit.simulator import Simulator as _Sim
from skoolkit.simutils import PC, SP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, "web", "jsspeccy", "roms", "48.rom")

EDITOR = 0x0F2C        # Zeileneditor: hier wartet das ROM nach dem Start
LINE_SCAN = 0x1B17     # Syntaxpruefung der Edit-Zeile
AFTER_SCAN = 0x12B7    # Ruecksprung in MAIN-2 nach CALL LINE-SCAN, auch im Fehlerfall
ERR_NR, ERR_SP = 0x5C3A, 0x5C3D
E_LINE, K_CUR, X_PTR = 0x5C59, 0x5C5B, 0x5C5F
WORKSP, STKBOT, STKEND = 0x5C61, 0x5C63, 0x5C65

REPORTS = "0123456789ABCDEFGHIJKLMNOPQR"


def strip_numbers(line):
    """Entfernt die versteckten Zahlen ($0E + 5 Byte) aus einer Programmzeile."""
    out, i = bytearray(), 0
    while i < len(line):
        if line[i] == 0x0E:
            i += 6
        else:
            out.append(line[i])
            i += 1
    return bytes(out)


def shape(line):
    """Zeile mit Platzhaltern statt der versteckten Zahlen, zum Strukturvergleich."""
    out, i = [], 0
    while i < len(line):
        if line[i] == 0x0E:
            out.append(-1)
            i += 6
        else:
            out.append(line[i])
            i += 1
    return tuple(out)


def number_values(line):
    """Die versteckten Zahlen einer Zeile als Python-Zahlen.

    Nur echte Zahlen (hinter einer Ziffer, einem Punkt oder BIN). Die
    Platzhalter hinter den Parametern von DEF FN zaehlen nicht: ihren
    Inhalt setzt der Spectrum erst beim Aufruf der Funktion.
    """
    out, i = [], 0
    while i < len(line):
        if line[i] != 0x0E:
            i += 1
            continue
        if i == 0 or not (0x30 <= line[i - 1] <= 0x39 or line[i - 1] in (0x2E, 0xC4)):
            i += 6
            continue
        e, a, b, c, d = line[i + 1:i + 6]
        if e == 0:                       # kleine ganze Zahl: Vorzeichen, low, high
            v = b + 256 * c
            out.append(float(v - 65536 if a else v))
        else:
            m = ((a | 0x80) << 24 | b << 16 | c << 8 | d) / 2 ** 32
            out.append((-m if a & 0x80 else m) * 2.0 ** (e - 128))
        i += 6
    return out


class Oracle:
    def __init__(self, rom=ROM):
        with open(rom, "rb") as f:
            data = f.read()
        memory = list(data) + [0] * 49152
        sim = _Sim(memory)
        sim.run(0, EDITOR)
        self.sim = sim
        self.memory = sim.memory[:]
        self.registers = sim.registers[:]
        m = self.memory
        self.e_line = m[E_LINE] + 256 * m[E_LINE + 1]
        self.err_sp = m[ERR_SP] + 256 * m[ERR_SP + 1]
        assert self.registers[SP] == self.err_sp, "unerwarteter Stapel nach dem Start"

    def _poke16(self, addr, value):
        self.sim.memory[addr] = value & 255
        self.sim.memory[addr + 1] = value >> 8

    def _peek16(self, addr):
        return self.sim.memory[addr] + 256 * self.sim.memory[addr + 1]

    def check(self, edit_line):
        """edit_line: Zeilennummer als Ziffern, dann die Tokens, ohne $0D.

        Liefert dict(ok, report, pos, line): pos ist die Fehlerstelle als Index
        in edit_line, line die Zeile, wie das ROM sie hinterlaesst (mit Zahlen).
        """
        sim = self.sim
        sim.memory[:] = self.memory
        sim.registers[:] = self.registers
        start = self.e_line
        for i, b in enumerate(edit_line):
            sim.memory[start + i] = b
        end = start + len(edit_line)
        sim.memory[end] = 0x0D
        sim.memory[end + 1] = 0x80
        for var in (WORKSP, STKBOT, STKEND):
            self._poke16(var, end + 2)
        self._poke16(K_CUR, start)
        self._poke16(self.err_sp, AFTER_SCAN)
        sim.run(LINE_SCAN, AFTER_SCAN)

        err = sim.memory[ERR_NR]
        # Zeile zuruecklesen (versteckte Zahlen ueberspringen)
        after, addr = bytearray(), self._peek16(E_LINE)
        base = addr
        x_ptr = self._peek16(X_PTR)
        pos, plain = None, 0
        while True:
            if addr == x_ptr:
                pos = plain
            b = sim.memory[addr]
            if b == 0x0E:
                after.extend(sim.memory[addr:addr + 6])
                addr += 6
                continue
            if b == 0x0D or addr - base > 4000:
                break
            after.append(b)
            addr += 1
            plain += 1
        if err == 0xFF:
            return {"ok": True, "report": None, "pos": None, "line": bytes(after)}
        return {"ok": False, "report": REPORTS[(err + 1) % len(REPORTS)],
                "pos": plain if pos is None else pos, "line": bytes(after)}


def serve():
    """Zeilen als Hex von stdin, je Zeile ein JSON-Urteil auf stdout."""
    import json
    import sys
    oracle = Oracle()
    for raw in sys.stdin:
        r = oracle.check(bytes.fromhex(raw.strip()))
        r["line"] = r["line"].hex()
        sys.stdout.write(json.dumps(r) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    import sys
    if "--serve" in sys.argv:
        serve()
        sys.exit(0)
    import time
    t = time.time()
    o = Oracle()
    print(f"ROM gestartet in {time.time() - t:.2f}s, E_LINE={o.e_line:#06x}, ERR_SP={o.err_sp:#06x}, Simulator={_Sim.__name__}")
    P, LET, FOR, TO, THEN, IF, GOTO = 0xF5, 0xF1, 0xEB, 0xCC, 0xCB, 0xFA, 0xEC
    tests = [
        (b"10" + bytes([P]) + b'"hi"', True),
        (b"10" + bytes([P]) + b'"hi', False),
        (b"10" + bytes([LET]) + b"a=1+2*3", True),
        (b"10" + bytes([LET]) + b"a=1+", False),
        (b"10" + bytes([FOR]) + b"n=1" + bytes([TO]) + b"10", True),
        (b"10" + bytes([FOR]) + b"n=1", False),
        (b"10" + bytes([IF]) + b"a" + bytes([THEN, GOTO]) + b"100", True),
        (b"10" + bytes([IF]) + b"a" + bytes([THEN]) + b"100", False),
        (b"10primt 1", False),
        (b"10", True),
        (b"" + bytes([P]) + b"1", True),
    ]
    t = time.time()
    for line, want in tests:
        r = o.check(line)
        flag = "ok " if r["ok"] == want else "!! "
        print(flag, line, "->", "gueltig" if r["ok"] else f"Fehler {r['report']} an Stelle {r['pos']}", "| danach:", r["line"])
    print(f"{len(tests)} Zeilen in {time.time() - t:.3f}s")
