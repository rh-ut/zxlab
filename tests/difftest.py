#!/usr/bin/env python3
"""Vergleicht die Syntaxpruefung der Mini-IDE (web/basic.mjs) mit dem echten ROM.

Jede Testzeile geht zwei Wege:
  1. tools/bas2tap.py (der Umwandler des Builds) -> Tokens -> Syntaxpruefung des
     48K-ROM (tests/oracle.py)
  2. web/basic.mjs (ueber tools/bascheck.mjs --lines)
Gemeldet wird jede Zeile, bei der sich die Urteile oder die Token-Bytes
unterscheiden.

  tools/venv/bin/python tests/difftest.py [anzahl] [startwert]
"""
import json
import os
import queue
import random
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import bas2tap  # noqa: E402
from oracle import number_values, shape, strip_numbers  # noqa: E402

HANG_SECONDS = 5


class RomProcess:
    """Das ROM in einem eigenen Prozess (tests/oracle.py --serve).

    Bleibt es an einer Zeile haengen, wird nur dieser Prozess beendet und
    beim naechsten Aufruf neu gestartet.
    """

    def __init__(self):
        self.proc = None
        self.answers = None

    def start(self):
        self.proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "tests", "oracle.py"), "--serve"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.answers = answers = queue.Queue()
        # Ein eigener Faden liest die Antworten: Warten mit Zeitgrenze geht so auf jedem System.
        threading.Thread(target=lambda out: [answers.put(line) for line in out],
                         args=(self.proc.stdout,), daemon=True).start()

    def check(self, edit_line):
        if self.proc is None:
            self.start()
        self.proc.stdin.write(edit_line.hex().encode() + b"\n")
        self.proc.stdin.flush()
        try:
            answer = self.answers.get(timeout=HANG_SECONDS)
        except queue.Empty:
            self.proc.kill()
            self.proc = None
            return None
        r = json.loads(answer)
        r["line"] = bytes.fromhex(r["line"])
        return r


ORACLE = RomProcess()


def rom_verdict(text):
    try:
        data = bas2tap.tokenize((text + "\n").encode("latin-1"), warn=lambda message: None)
    except bas2tap.BasError as e:
        return {"status": "converter", "detail": str(e)}
    if len(data) < 4:
        return {"status": "blank"}
    number = data[0] * 256 + data[1]
    line = data[4:4 + data[2] + 256 * data[3] - 1]
    plain = strip_numbers(line)
    prefix = str(number).encode()
    r = ORACLE.check(prefix + plain)
    if r is None:
        return {"status": "hang", "bytes": list(plain)}
    if not r["ok"]:
        return {"status": "syntax", "bytes": list(plain), "report": r["report"], "pos": r["pos"] - len(prefix)}
    if shape(r["line"][len(prefix):]) != shape(line):
        return {"status": "mismatch", "bytes": list(plain)}
    # gleiche Stellen, aber rechnet der Spectrum auch mit denselben Werten?
    for rom, ours in zip(number_values(r["line"]), number_values(line)):
        if abs(rom - ours) > 1e-7 * max(abs(rom), abs(ours), 1e-30):
            return {"status": "mismatch", "bytes": list(plain), "detail": f"Zahl {ours!r} statt {rom!r}"}
    return {"status": "ok", "bytes": list(plain)}


def js_verdicts(lines):
    done = subprocess.run(["node", os.path.join(ROOT, "tools", "bascheck.mjs"), "--lines"],
                          input="\n".join(lines).encode("latin-1") + b"\n", capture_output=True, timeout=120,
                          env=dict(os.environ, ZXLAB_LANG="de"))    # the known cases below go by the German wording
    if done.returncode != 0:
        sys.exit("bascheck.mjs: " + done.stderr.decode())
    return [json.loads(l) for l in done.stdout.decode().splitlines()]


# ------------------------------------------------------------ Testzeilen

NUM_VARS = ["a", "b", "n", "x1", "total", "k9z", "i"]
STR_VARS = ["a$", "b$", "z$"]
NUM_FUNCS = ["SIN", "COS", "TAN", "ASN", "ACS", "ATN", "LN", "EXP", "INT", "SQR", "SGN", "ABS", "PEEK", "IN", "USR", "NOT"]
NUMBERS = ["0", "1", "2", "10", "255", "65535", "3.14", ".5", "5.", "1e3", "2E-2", "1.5e+10", "007", "BIN 101", "BIN 0"]
STRINGS = ['"a"', '""', '"hello world"', '"x""y"', '"1+2"', '"FOR TO NEXT"', '"\\a\\{65}"']


class Gen:
    def __init__(self, rnd):
        self.r = rnd

    def pick(self, seq):
        return self.r.choice(seq)

    def num(self, d=0):
        r = self.r
        if d > 2 or r.random() < 0.35:
            return self.pick(NUMBERS + NUM_VARS + NUM_VARS + ["PI", "RND"])
        c = r.randrange(16)
        if c == 0: return "(" + self.num(d + 1) + ")"
        if c == 1: return "-" + self.num(d + 1)
        if c in (2, 3, 4): return self.num(d + 1) + self.pick(["+", "-", "*", "/", "^"]) + self.num(d + 1)
        if c == 5: return self.num(d + 1) + self.pick(["=", "<", ">", "<=", ">=", "<>"]) + self.num(d + 1)
        if c == 6: return self.str(d + 1) + self.pick(["=", "<", ">", "<=", ">=", "<>"]) + self.str(d + 1)
        if c == 7: return self.num(d + 1) + self.pick([" AND ", " OR "]) + self.num(d + 1)
        if c == 8: return self.pick(NUM_FUNCS) + " " + self.arg(self.num(d + 1))
        if c == 9: return self.pick(["LEN", "CODE", "VAL"]) + " " + self.arg(self.str(d + 1))
        if c == 10: return self.pick(["a", "b", "m"]) + "(" + ",".join(self.num(d + 1) for _ in range(r.randint(1, 3))) + ")"
        if c == 11: return self.pick(["ATTR", "POINT"]) + " (" + self.num(d + 1) + "," + self.num(d + 1) + ")"
        if c == 12: return "FN " + self.pick("fgh") + "(" + ",".join(self.any(d + 1) for _ in range(r.randint(0, 2))) + ")"
        if c == 13: return "USR " + self.arg(self.str(d + 1))
        if c == 14: return "+" + self.num(d + 1)
        return "NOT " + self.num(d + 1)

    def str(self, d=0):
        r = self.r
        if d > 2 or r.random() < 0.4:
            return self.pick(STRINGS + STR_VARS + STR_VARS + ["INKEY$"])
        c = r.randrange(11)
        if c == 0: return "(" + self.str(d + 1) + ")"
        if c in (1, 2): return self.str(d + 1) + "+" + self.str(d + 1)
        if c == 3: return self.str(d + 1) + " AND " + self.num(d + 1)
        if c == 4: return self.pick(["CHR$", "STR$"]) + " " + self.arg(self.num(d + 1))
        if c == 5: return "VAL$ " + self.arg(self.str(d + 1))
        if c == 6: return "SCREEN$ (" + self.num(d + 1) + "," + self.num(d + 1) + ")"
        if c == 7: return self.pick(STR_VARS) + "(" + self.slice(d) + ")"
        if c == 8: return self.pick(STRINGS + ["(" + self.str(d + 1) + ")"]) + "(" + self.slice(d, False) + ")"
        if c == 9: return "FN " + self.pick("fgh") + "$(" + ",".join(self.any(d + 1) for _ in range(r.randint(0, 2))) + ")"
        return self.pick(STR_VARS) + "(" + self.num(d + 1) + "," + self.slice(d) + ")"

    def slice(self, d, subs=True):
        c = self.r.randrange(6)
        if c == 0: return ""
        if c == 1: return self.num(d + 1)
        if c == 2: return self.num(d + 1) + " TO " + self.num(d + 1)
        if c == 3: return " TO " + self.num(d + 1)
        if c == 4: return self.num(d + 1) + " TO "
        return " TO "

    def arg(self, text):
        return "(" + text + ")" if self.r.random() < 0.6 else text

    def any(self, d=0):
        return self.num(d) if self.r.random() < 0.5 else self.str(d)

    def var(self):
        r = self.r
        c = r.randrange(7)
        if c < 2: return self.pick(NUM_VARS), "n"
        if c < 4: return self.pick(STR_VARS), "s"
        if c == 4: return self.pick("abm") + "(" + ",".join(self.num(1) for _ in range(r.randint(1, 2))) + ")", "n"
        if c == 5: return self.pick(STR_VARS) + "(" + self.slice(1) + ")", "s"
        return self.pick(STR_VARS) + "(" + self.num(1) + ")(" + self.slice(1, False) + ")", "s"

    def colour(self):
        return self.pick(["INK", "PAPER", "FLASH", "BRIGHT", "INVERSE", "OVER"]) + " " + self.num(1)

    def print_item(self):
        c = self.r.randrange(9)
        if c == 0: return "AT " + self.num(1) + "," + self.num(1)
        if c == 1: return "TAB " + self.num(1)
        if c == 2: return self.colour()
        if c == 3: return "#" + self.num(2)
        if c == 4: return ""
        return self.any()

    def print_list(self):
        out = ""
        for _ in range(self.r.randint(0, 4)):
            out += self.print_item() + self.pick([";", ",", "'", ";", ""])
        return out

    def input_list(self):
        out = ""
        for _ in range(self.r.randint(1, 4)):
            c = self.r.randrange(6)
            if c == 0: item = "(" + self.print_list() + ")"
            elif c == 1: item = "LINE " + self.var()[0]
            elif c == 2: item = self.print_item()
            else: item = self.var()[0]
            out += item + self.pick([";", ",", "'", ";"])
        return out if self.r.random() < 0.5 else out[:-1]

    def statement(self, d=0):
        r = self.r
        c = r.randrange(40)
        if c == 0:
            v, t = self.var()
            return "LET " + v + "=" + (self.num() if t == "n" else self.str())
        if c == 1: return "PRINT " + self.print_list()
        if c == 2: return "LPRINT " + self.print_list()
        if c == 3: return "INPUT " + self.input_list()
        if c == 4 and d < 2: return "IF " + self.num() + " THEN " + self.statement(d + 1)
        if c == 5:
            s = "FOR " + self.pick("ijn") + "=" + self.num() + " TO " + self.num()
            return s + (" STEP " + self.num() if r.random() < 0.4 else "")
        if c == 6: return "NEXT " + self.pick("ijn")
        if c == 7: return self.pick(["GO TO", "GOTO", "GO SUB", "GOSUB", "PAUSE", "BORDER", "CLOSE #", "CLOSE#"]) + " " + self.num()
        if c == 8: return self.pick(["POKE", "BEEP", "OUT"]) + " " + self.num() + "," + self.num()
        if c == 9: return self.pick(["RUN", "RANDOMIZE", "RANDOMISE", "CLEAR", "RESTORE"]) + (" " + self.num() if r.random() < 0.6 else "")
        if c == 10: return self.pick(["NEW", "STOP", "CONTINUE", "CLS", "RETURN", "COPY", "CAT"])
        if c == 11: return "DIM " + self.pick(["a", "b$", "m"]) + "(" + ",".join(self.num(1) for _ in range(r.randint(1, 3))) + ")"
        if c == 12: return "READ " + ",".join(self.var()[0] for _ in range(r.randint(1, 3)))
        if c == 13: return "DATA " + ",".join(self.any() for _ in range(r.randint(1, 4)))
        if c == 14:
            p = ",".join(self.pick(["x", "y", "s$", "t$"]) for _ in range(r.randint(0, 3)))
            return "DEF FN " + self.pick(["f", "g"]) + "(" + p + ")=" + self.num()
        if c == 15:
            p = ",".join(self.pick(["x", "y", "s$"]) for _ in range(r.randint(0, 2)))
            return "DEF FN " + self.pick(["f", "g"]) + "$(" + p + ")=" + self.str()
        if c == 16: return self.pick(["LIST", "LLIST"]) + self.pick(["", " " + self.num(), " #" + self.num(2), " #" + self.num(2) + "," + self.num(), " #" + self.num(2) + ";" + self.num()])
        if c == 17: return self.pick(["SAVE", "LOAD", "VERIFY", "MERGE"]) + " " + self.str() + self.pick(["", "", " CODE", " CODE " + self.num(), " CODE " + self.num() + "," + self.num(), " SCREEN$", " DATA a()", " DATA b$()", " LINE " + self.num()])
        if c in (18, 19):
            pre = "".join(self.colour() + self.pick([";", ","]) for _ in range(r.randint(0, 2)))
            cmd = self.pick(["PLOT", "DRAW", "CIRCLE"])
            n = {"PLOT": 2, "DRAW": r.choice([2, 3]), "CIRCLE": 3}[cmd]
            return cmd + " " + pre + ",".join(self.num() for _ in range(n))
        if c == 20: return self.colour()
        if c == 21: return self.pick(["OPEN #", "OPEN#"]) + self.num() + "," + self.str()
        if c == 22: return self.pick(["FORMAT", "ERASE"]) + " " + self.str()
        if c == 23: return "MOVE " + self.str() + "," + self.str()
        if c == 24: return "REM " + self.pick(["nur ein Kommentar", 'PRINT "x": GO TO 10', "1e999 \\a", ""])
        if c == 25: return ""
        v, t = self.var()
        return self.pick(["PRINT ", "LET " + v + "="]) + (self.num() if t == "n" else self.str())

    def line(self):
        return ": ".join(self.statement() for _ in range(self.r.choice([1, 1, 1, 2, 3])))


POOL = (["PRINT", "LET", "IF", "THEN", "FOR", "TO", "STEP", "NEXT", "GO TO", "GO SUB", "INPUT", "DIM", "READ",
         "DATA", "DEF FN", "FN", "AND", "OR", "NOT", "AT", "TAB", "LINE", "INK", "PAPER", "CODE", "SCREEN$",
         "INKEY$", "CHR$", "STR$", "VAL", "VAL$", "LEN", "SIN", "INT", "RND", "PI", "USR", "BIN", "REM", "PLOT",
         "DRAW", "CIRCLE", "SAVE", "LOAD", "POKE", "PEEK", "CLS", "STOP", "RUN", "LIST", "OPEN #", "CLOSE #",
         "ATTR", "POINT", "IN", "OUT", "BEEP", "BORDER", "RETURN", "RESTORE", "MERGE", "VERIFY", "play"]
        + list("()(),,;;::'#$==<>+-*/^.\"") + ["<=", ">=", "<>", "a", "b$", "n", "x1", "total", "a$", "a(", "b$("]
        + NUMBERS + STRINGS)


def lexemes(text):
    import re
    return re.findall(r'"(?:[^"]|"")*"|[A-Za-z][A-Za-z0-9]*\$?|\d*\.?\d+(?:[eE][+-]?\d+)?|<=|>=|<>|\S', text)


def mutate(rnd, text):
    m = text.split(" ", 1)
    number, body = m[0], (m[1] if len(m) > 1 else "")
    lx = lexemes(body)
    for _ in range(rnd.choice([1, 1, 1, 2, 3])):
        if not lx:
            lx = [rnd.choice(POOL)]
            continue
        k = rnd.randrange(len(lx))
        c = rnd.randrange(5)
        if c == 0: del lx[k]
        elif c == 1: lx.insert(k, rnd.choice(POOL))
        elif c == 2: lx[k] = rnd.choice(POOL)
        elif c == 3: lx.insert(k, lx[k])
        elif len(lx) > 1:
            j = rnd.randrange(len(lx))
            lx[k], lx[j] = lx[j], lx[k]
    out = ""
    for piece in lx:
        out += piece + ("" if rnd.random() < 0.25 else " ")
    return number + " " + out.rstrip()


def corpus():
    path = os.path.join(ROOT, "tests", "corpus.txt")
    if not os.path.exists(path):
        return []
    with open(path, encoding="latin-1") as f:
        return [l.rstrip("\n") for l in f if l.strip() and not l.startswith("##")]


def main():
    numbers = [int(a) for a in sys.argv[1:] if a.isdigit()]
    count = numbers[0] if numbers else 4000
    seed = numbers[1] if len(numbers) > 1 else 1
    rnd = random.Random(seed)
    gen = Gen(rnd)
    lines = corpus()
    fixed = len(lines)
    while len(lines) < fixed + count:
        text = str(rnd.choice([1, 10, 100, 9999])) + " " + gen.line()
        if rnd.random() < 0.5:
            text = mutate(rnd, text)
        if "\n" in text or not text.strip():
            continue
        lines.append(text)

    if "--dump" in sys.argv:
        print("\n".join(lines))
        return
    js = js_verdicts(lines)
    assert len(js) == len(lines), (len(js), len(lines))
    stats = {"ok": 0, "syntax": 0, "mismatch": 0, "converter": 0, "blank": 0, "hang": 0}
    false_pos, false_neg, token_diff, hangs = [], [], [], []
    known = 0
    for text, j in zip(lines, js):
        r = rom_verdict(text)
        stats[r["status"]] += 1
        if r["status"] == "blank":
            continue
        if r["status"] == "hang":
            hangs.append((text, bytes(r["bytes"])))
        # Ein \\ am Zeilenende behandelt die IDE bewusst als Fehler (keine Fortsetzungszeilen).
        # Zeilen mit \\, die die IDE ohnehin ablehnt, kommen nie beim Konverter an.
        if ("bytes" in r and j["bytes"] is not None and r["bytes"] != j["bytes"]
                and not (not j["ok"] and "\\" in text)):
            token_diff.append((text, r["bytes"], j["bytes"]))
        if r["status"] == "ok" and not j["ok"]:
            # Zwei bekannte, gewollte Abweichungen:
            #  - \-Folgen prueft die IDE strenger als zmakebas (das nur warnt),
            #  - das ROM nimmt "(" hinter einem langen Variablennamen als
            #    Rechenzeichen hin (ein Fehler im ROM), die IDE nicht.
            #  - Zeile 0 gibt es auf dem Spectrum nicht (das ROM fuehrt sie sofort aus).
            if "\\" in j["message"] or j["romQuirk"] or j["message"].startswith("Zeilennummern gehen"):
                known += 1
            else:
                false_pos.append((text, j["message"]))
        elif r["status"] != "ok" and j["ok"]:
            false_neg.append((text, r["status"] + " " + r.get("detail", r.get("report", ""))))

    print(f"{len(lines)} Zeilen ({fixed} feste, Startwert {seed}): ROM nimmt {stats['ok']} an, "
          f"lehnt {stats['syntax']} ab; Umwandler lehnt {stats['converter']} ab; "
          f"{stats['mismatch']} mit abweichenden Zahlen; {known} bekannte Abweichungen.")
    for title, items in (("IDE lehnt ab, ROM nimmt an", false_pos), ("IDE nimmt an, ROM lehnt ab", false_neg),
                         ("Token-Bytes verschieden", token_diff), ("ROM bleibt haengen", hangs)):
        print(f"\n{title}: {len(items)}")
        for item in items[:25]:
            print("   ", *item, sep="  ")
    sys.exit(1 if (false_pos or false_neg or token_diff) else 0)


if __name__ == "__main__":
    main()
