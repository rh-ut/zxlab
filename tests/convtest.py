#!/usr/bin/env python3
"""Vergleicht tools/bas2tap.py mit seinem Vorbild zmakebas (mit dem zxlab-Patch).

Beide wandeln dieselben Texte um; gemeldet wird jeder Text, bei dem sich das Urteil
(angenommen oder abgelehnt) oder auch nur ein Byte der Kassette unterscheidet.
Geprueft werden die Zeilen aus tests/difftest.py, die Programme in src/, eine Liste
heikler Faelle, zufaelliger Zeichensalat und mehrzeilige Texte mit Kommentaren,
Leerzeilen und Fortsetzungszeilen.

zmakebas liegt nur vor, wo `setup --dev` es gebaut hat (nicht auf Windows): fehlt es,
endet der Test ohne Fehler.

  tools/venv/bin/python tests/convtest.py [anzahl] [startwert]
"""
import glob
import os
import random
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bas2tap  # noqa: E402
from difftest import Gen, corpus, mutate  # noqa: E402

ZMAKEBAS = os.path.join(ROOT, "tools", "bin", "zmakebas")

# Faelle, die der Zufall selten trifft: Zahlenformen, BIN, DEF FN, REM, \-Folgen, Rohbytes
TRICKY = [
    b"10 let a=0x1F+0X10+0x.8+0x1p4+0x1.8p-2+0x+0xg",
    b"10 let a=1e38+1e-38+1.7e38+4e-39+0.1+.1+1.+1.e2+1e+1e++2",
    b"10 let a=-5+-.5+-0.5++5-+5--5",
    b"10 let a=65535+65536+-65535+-65536+65535.5+16777216+4294967295+4294967296",
    b"10 let a=0.5+0.25+0.75+1/3+3.14159265358979+2.718281828459045+1e10+123456789012",
    b"10 let a=1e999", b"10 let a=1e-999", b"10 let a=1e39", b"10 let a=3e-39", b"10 let a=2.9e-39",
    b"10 let a=bin 0+bin 1+bin 101+BIN 11111111+bin 0x1f+bin 0XFF+bin    11",
    b"10 let a=bin 2", b"10 let a=bin 0x", b"10 let a=bin -1", b"10 let a=bin a", b"10 let a=bin",
    b"10 let a=bin " + b"1" * 70,
    b"10 def fn a(x,y$)=x+len y$: def fn b()=1: deffn c(x)=x*2",
    b"10 def fn a(x", b"10 def fn a(x)", b"10 def fn a(", b"10 def fn a(x, y )", b'10 def fn a(x)=")": print (1),(2)',
    b"10 rem hello print 1 + 2", b"10 let premium=1: rem print 5", b"10 REM  two spaces", b"10 remark: rem x",
    b"10 print 1: rem", b"10 rem", b"10 rem\\a\\{65}\\*", b"10 print \"rem\": rem \"print\" 5",
    b"10 let a12=5: let a1b2=a12+1: let x1=2e3: let b 1=2",
    b"10 goto 100: go to 200: gosub 300: go sub 400: go  to 5",
    b"10 randomise 5: randomize 6: close #3: close#3: open #4,\"s\": open# 5,\"k\"",
    b"10 if a<>b and a>=c or a<=d then print val$ \"1\"; val \"2\";screen$ (0,0);inkey$;chr$ 65;str$ 1",
    b"10 print \"\\a\\u\\A\\U\\*\\\\\\@\\{1}\\{0x41}\\{065}\\{255}\\{ 12}\\{+7}\"",
    b"10 print \"\\' \\ '\\''\\ .\\ :\\'.\\':\\. \\.'\\: \\:'\\..\\.:\\:.\\::\\  \"",
    b"10 print \"\\v\"", b"10 print \"\\{256}\"", b"10 print \"\\{-1}\"", b"10 print \"\\{12\"", b"10 print \"\\'x\"",
    b"10 print \"\\{}\"", b"10 print \"\\{x}\"", b"10 print \"\\{-0}\"", b"10 print \"\\{99999999999999999999999}\"",
    b"10 print \"\\", b"10 print \\a;\\{200}; \\::", b"10 print \"a\\ \"",
    b"10 print \"unclosed 5 print", b"10 print \"a\"\"b\";\"\"; 5",
    b"10\tprint\t1\t+\t2", b"   10   print   1", b"10", b"10 ", b"10print1", b"010 print 1",
    b"10 print \xea 5 print", b"10 let a=\xc4 5", b"10 print \x01\x01 5", b"10 print \"\xfc\xe4\" + \xce a(x)=1",
    b"10 print 1e5to 2: for i=1to 10step 2: next i",
    b"10 print 5 5: let a = 1 2 . 5", b"10 print 1.2.3+1..2+.+..5",
    b"10 printat 1,2;\"x\": print at1,2;tab3;ink2;\"y\"",
    b"10 let or=1: let ton=2: let toto=3: let bin1=4",
    b"99999 print 1", b"10000 print 1", b"9999 print 1", b"0 print 1", b"print 1", b"-1 print 1", b"1e1 print 1",
]


def zmakebas(data):
    """(angenommen, Bytes) oder None, wenn zmakebas haengt."""
    try:
        done = subprocess.run([ZMAKEBAS, "-a", "1", "-n", "probe", "-o", "/dev/stdout"], input=data,
                              capture_output=True, timeout=5)
    except subprocess.TimeoutExpired:
        return None
    return (done.returncode == 0, done.stdout if done.returncode == 0 else b"")


def ours(data):
    try:
        return (True, bas2tap.convert(data, "probe", 1, warn=lambda message: None))
    except bas2tap.BasError:
        return (False, b"")


def undefined(data):
    """Texte, bei denen das Original ueber das Ende seines Puffers hinaus liest."""
    text = data.replace(b"\r\n", b"\n")
    if not text.endswith(b"\n"):
        return text.endswith(b"\\")
    return text.endswith(b"\\\\\n")


def salad(rnd):
    parts = ["print", "let", "rem", "bin", "def fn", "deffn", "go to", "goto", "val$", "val", "to", "or", "and",
             "<>", "<=", ">=", "screen$", "close #", "a", "b1", "x$", "e", "E", "x", "X", "p", "0x", "0", "1", "7",
             "10", "255", "65536", ".", "..", "+", "-", "=", "(", ")", ",", ";", ":", "\"", "\"", " ", " ", "  ",
             "\t", "\\", "\\\\", "\\a", "\\{", "}", "{", "'", "\\:", "\\ ", "@", "#", "$", "*", "/",
             "\x01", "\xea", "\xc4", "\xce", "\xff", "\x80"]
    text = "".join(rnd.choice(parts) for _ in range(rnd.randint(1, 14)))
    return (str(rnd.choice([1, 10, 9999])) + rnd.choice([" ", "", "  "]) + text).encode("latin-1")


def programs(rnd, lines, count):
    """Mehrzeilige Texte: aufsteigende Nummern, dazwischen Kommentare, Leerzeilen, Fortsetzungen."""
    for _ in range(count):
        out, number = [], 0
        for _ in range(rnd.randint(2, 12)):
            kind = rnd.random()
            if kind < 0.08:
                out.append(b"")
            elif kind < 0.16:
                out.append(b"# " + rnd.choice(lines).split(b" ", 1)[-1])
            else:
                number += rnd.choice([1, 1, 5, 10, 100])
                if rnd.random() < 0.03:
                    number -= rnd.choice([1, 5, 200])          # auch einmal falsche Reihenfolge
                body = rnd.choice(lines).split(b" ", 1)[-1]
                if rnd.random() < 0.2 and len(body) > 4:        # Fortsetzungszeile mitten im Text
                    cut = rnd.randrange(1, len(body))
                    body = body[:cut] + b"\\\n" + body[cut:]
                out.append(str(max(number, 0)).encode() + b" " + body)
        ending = rnd.choice([b"\n", b"\n", b"\n", b""])
        yield b"\n".join(out) + ending


def main():
    if not os.path.exists(ZMAKEBAS):
        print("convtest: tools/bin/zmakebas fehlt (nur mit setup --dev, nicht auf Windows) - uebersprungen")
        return
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()]
    count = numbers[0] if numbers else 4000
    seed = numbers[1] if len(numbers) > 1 else 1
    rnd = random.Random(seed)
    gen = Gen(rnd)

    lines = [l.encode("latin-1") for l in corpus()]
    fixed = len(lines)
    while len(lines) < fixed + count:
        text = str(rnd.choice([1, 10, 100, 9999])) + " " + gen.line()
        if rnd.random() < 0.5:
            text = mutate(rnd, text)
        if "\n" not in text and text.strip():
            lines.append(text.encode("latin-1"))

    cases = [("src/" + os.path.basename(p), open(p, "rb").read()) for p in sorted(glob.glob(os.path.join(ROOT, "src", "*.bas")))]
    cases += [("heikel", t + b"\n") for t in TRICKY]
    cases += [("Zeile", l + b"\n") for l in lines]
    cases += [("Salat", salad(rnd) + b"\n") for _ in range(count)]
    cases += [("Programm", p) for p in programs(rnd, lines, count // 4)]
    cases += [("CR LF", p.replace(b"\n", b"\r\n")) for p in programs(rnd, lines, count // 20)]

    accepted = refused = skipped = hung = 0
    diffs = []
    for kind, data in cases:
        if undefined(data):
            skipped += 1
            continue
        # CR LF kennt das Original nur im Textmodus von Windows: es bekommt denselben Text mit LF
        theirs = zmakebas(data.replace(b"\r\n", b"\n"))
        if theirs is None:
            hung += 1
            diffs.append((kind, data, "zmakebas haengt"))
            continue
        mine = ours(data)
        if mine != theirs:
            what = "Urteil" if mine[0] != theirs[0] else "Bytes"
            diffs.append((kind, data, f"{what}: zmakebas {'ok' if theirs[0] else 'lehnt ab'}, bas2tap {'ok' if mine[0] else 'lehnt ab'}"))
        elif mine[0]:
            accepted += 1
        else:
            refused += 1

    print(f"{len(cases)} Texte (Startwert {seed}): {accepted} gleich umgewandelt, {refused} von beiden abgelehnt, "
          f"{skipped} uebersprungen (im Original undefiniert).")
    print(f"\nAbweichungen: {len(diffs)}")
    for kind, data, what in diffs[:40]:
        print("   ", kind, repr(data)[:160], what, sep="  ")
    sys.exit(1 if diffs else 0)


if __name__ == "__main__":
    main()
