"""Hilfen fuer die Tests: Zeilen mit dem Umwandler (tools/bas2tap.py) tokenisieren und dem ROM vorlegen."""
import os
import sys

from oracle import Oracle, shape, strip_numbers

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import bas2tap  # noqa: E402


def zmakebas_line(text):
    """Eine Quellzeile -> (Zeilennummer, Zeilenbytes ohne $0D) oder (None, Fehlermeldung)."""
    try:
        data = bas2tap.tokenize((text + "\n").encode("latin-1"), warn=lambda message: None)
    except bas2tap.BasError as e:
        return None, str(e)
    if not data:
        return None, "leer"
    number = data[0] * 256 + data[1]
    length = data[2] + 256 * data[3]
    return number, data[4:4 + length - 1]


_oracle = None


def rom_verdict(text):
    """Urteil des ROM ueber eine Quellzeile, so wie zmakebas sie tokenisiert.

    Liefert dict(status, ...): status ist 'ok', 'syntax' (ROM lehnt ab),
    'zmakebas' (Konverter lehnt ab) oder 'mismatch' (ROM nimmt die Zeile an,
    wuerde sie aber anders mit Zahlen versehen als zmakebas).
    """
    global _oracle
    if _oracle is None:
        _oracle = Oracle()
    number, line = zmakebas_line(text)
    if number is None:
        return {"status": "zmakebas", "detail": line}
    plain = strip_numbers(line)
    prefix = str(number).encode()
    r = _oracle.check(prefix + plain)
    if not r["ok"]:
        return {"status": "syntax", "report": r["report"], "pos": r["pos"] - len(prefix), "bytes": plain}
    if shape(r["line"][len(prefix):]) != shape(line):
        return {"status": "mismatch", "bytes": plain, "rom": r["line"][len(prefix):], "zmakebas": line}
    return {"status": "ok", "bytes": plain}


if __name__ == "__main__":
    import sys
    for text in sys.stdin.read().splitlines():
        if not text.strip():
            continue
        v = rom_verdict(text)
        extra = ""
        if v["status"] == "syntax":
            extra = f" {v['report']} @{v['pos']} in {v['bytes']!r}"
        elif v["status"] == "zmakebas":
            extra = " " + v["detail"]
        elif v["status"] == "mismatch":
            extra = f" rom={v['rom']!r} zmakebas={v['zmakebas']!r}"
        print(f"{v['status']:9}{text}{extra}")
