#!/usr/bin/env python3
"""bas2tap: Sinclair BASIC as plain text -> .tap, in pure Python.

A port of zmakebas (Russell Marks, 1998, public domain; the z00m128 fork) for the
way zxlab uses it: numbered lines, no labels. The text format is the same:

  10 print "hello"          keywords in any case, one program line per text line
  # comment                 lines starting with # and empty lines are skipped
  20 print "a";\\            a backslash at the end continues on the next text line
  \\a ... \\u                 user defined graphics
  \\*                        the copyright sign
  \\' \\. \\: and "\\ " pairs    block graphics, e.g. \\:' or \\..
  \\{123} \\{0x7f}            any character code
  \\\\ and \\@                  a backslash, an at sign

The result is meant to be the same, byte for byte, as that of zmakebas with the
zxlab patch (tools/patches/zmakebas-zxlab.patch); tests/convtest.py compares the
two. The code therefore follows the C original step by step, quirks included.
Deliberate differences: CR LF line ends are accepted, and a backslash at the very
end of the file is dropped (the original reads past the end of its buffer there).

  bas2tap.py [-a LINE] [-n NAME] [-r] -o OUT IN      IN or OUT may be "-"

  -a LINE   start line for LOAD "" (omit for no autostart)
  -n NAME   name in the tape header, at most 10 characters
  -r        raw: only the program, without the tape framing

Messages are English or, with ZXLAB_LANG=de, German.
"""
import math
import os
import re
import sys

REM, BIN, DEFFN = 234, 196, 206

# In reverse character set order (COPY = 255 downwards), each with an alternative
# spelling. VAL$ and VAL are swapped in this list so that "val$" is found first.
_TOKEN_PAIRS = [
    ("copy", ""), ("return", ""), ("clear", ""), ("draw", ""), ("cls", ""), ("if", ""),
    ("randomize", "randomise"), ("save", ""), ("run", ""), ("plot", ""), ("print", ""),
    ("poke", ""), ("next", ""), ("pause", ""), ("let", ""), ("list", ""), ("load", ""),
    ("input", ""), ("go sub", "gosub"), ("go to", "goto"), ("for", ""), ("rem", ""), ("dim", ""),
    ("continue", ""), ("border", ""), ("new", ""), ("restore", ""), ("data", ""), ("read", ""),
    ("stop", ""), ("llist", ""), ("lprint", ""), ("out", ""), ("over", ""), ("inverse", ""),
    ("bright", ""), ("flash", ""), ("paper", ""), ("ink", ""), ("circle", ""), ("beep", ""),
    ("verify", ""), ("merge", ""), ("close #", "close#"), ("open #", "open#"), ("erase", ""),
    ("move", ""), ("format", ""), ("cat", ""), ("def fn", "deffn"), ("step", ""), ("to", ""),
    ("then", ""), ("line", ""), ("<>", ""), (">=", ""), ("<=", ""), ("and", ""), ("or", ""),
    ("bin", ""), ("not", ""), ("chr$", ""), ("str$", ""), ("usr", ""), ("in", ""), ("peek", ""),
    ("abs", ""), ("sgn", ""), ("sqr", ""), ("int", ""), ("exp", ""), ("ln", ""), ("atn", ""),
    ("acs", ""), ("asn", ""), ("tan", ""), ("cos", ""), ("sin", ""), ("len", ""), ("val$", ""),
    ("code", ""), ("val", ""), ("tab", ""), ("at", ""), ("attr", ""), ("screen$", ""),
    ("point", ""), ("fn", ""), ("pi", ""), ("inkey$", ""), ("rnd", ""), ("play", ""),
    ("spectrum", ""),
]
_SWAP = {176: 174, 174: 176}
TOKENS = []          # (spelling as bytes, character code), in the order they are searched
for _i, (_main, _alt) in enumerate(_TOKEN_PAIRS):
    _code = _SWAP.get(255 - _i, 255 - _i)
    TOKENS += [(_s.encode("ascii"), _code) for _s in (_main, _alt) if _s]

BLOCKS = [b"  ", b" '", b"' ", b"''", b" .", b" :", b"'.", b"':",
          b". ", b".'", b": ", b":'", b"..", b".:", b":.", b"::"]

MAX_PROGRAM = 49152      # the sizes of the original's buffers
MAX_LINE = 49152 - 10

_HEX_FLOAT = re.compile(rb"[+-]?0[xX](?:[0-9a-fA-F]+\.?[0-9a-fA-F]*|\.[0-9a-fA-F]+)(?:[pP][+-]?[0-9]+)?")
_DEC_FLOAT = re.compile(rb"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_C_INT = re.compile(rb"[ \t\n\v\f\r]*([+-]?)(?:0[xX]([0-9a-fA-F]+)|(0[0-7]*)|([1-9][0-9]*))?")

MESSAGES = {
    "nonumber": ("Zeilennummer fehlt", "missing line number"),
    "order": ("Zeilennummer ist nicht groesser als die vorige", "line no. not greater than previous one"),
    "range": ("Zeilennummer ausserhalb von 0 bis 9999", "line no. out of range"),
    "linebig": ("Zeile zu lang", "line too big"),
    "block": ("ungueltige Blockgrafik hinter \\", "invalid block graphics escape"),
    "brace": ("zu \\{ fehlt die schliessende Klammer }", "unclosed brace in eight-bit character code"),
    "code": ("Zeichencode in \\{...} ausserhalb von 0 bis 255", "eight-bit character code out of range"),
    "escape": ("Warnung: unbekannte Folge \\%s, das Zeichen wird uebernommen",
               "warning: unknown escape `%s', inserting literally"),
    "tail": ("Zeile endet mit einem einzelnen \\", "line ends in a single backslash"),
    "bin": ("hinter BIN fehlt eine Binaerzahl", "bad BIN number"),
    "binhex": ("hinter BIN 0x fehlt eine Hexadezimalzahl", "bad BIN 0x... number"),
    "exponent": ("Zahl zu gross oder zu klein fuer den Spectrum", "exponent out of range (number too big)"),
    "progbig": ("Programm zu gross", "program too big!"),
    "nul": ("Nullbyte im Text", "NUL byte in the text"),
}


class BasError(Exception):
    """A text the converter refuses; .line is the number of the text line (0: none)."""

    def __init__(self, line, key, lang=None):
        self.line, self.key = line, key
        english = not (lang or os.environ.get("ZXLAB_LANG", "en")).lower().startswith("de")
        text = MESSAGES[key][1 if english else 0]
        where = ("line %d: " if english else "Textzeile %d: ") % line if line else ""
        super().__init__(where + text)


def _alpha(c):
    return 65 <= c <= 90 or 97 <= c <= 122


def _digit(c):
    return 48 <= c <= 57


def _space(c):
    return c == 32 or 9 <= c <= 13


def strtod(buf, pos):
    """Like C's strtod at buf[pos]: (value, position behind the number)."""
    m = _HEX_FLOAT.match(buf, pos)
    if m:
        try:
            return float.fromhex(m.group().decode("ascii")), m.end()
        except OverflowError:
            return math.inf, m.end()
    m = _DEC_FLOAT.match(buf, pos)
    return float(m.group()), m.end()


def strtoul0(buf, pos):
    """Like C's strtoul(..., NULL, 0) at buf[pos] with a 64-bit unsigned long."""
    sign, hexa, octal, decimal = _C_INT.match(buf, pos).groups()
    value = int(hexa, 16) if hexa else int(octal, 8) if octal else int(decimal) if decimal else 0
    if value > 0xFFFFFFFFFFFFFFFF:
        return 0xFFFFFFFFFFFFFFFF
    return (-value) & 0xFFFFFFFFFFFFFFFF if sign == b"-" else value


def spectrum_number(num):
    """The five bytes the Spectrum keeps behind a number in a program, or None.

    Small whole numbers get the integer form, everything else the floating point
    form. The sign is never stored: the ROM takes it from the '-' in the text."""
    if num != num or math.isinf(num):
        return None
    if num == math.floor(num) and -65535.0 <= num <= 65535.0:
        whole = int(abs(num))
        return bytes((0, 0, whole & 255, whole >> 8, 0))
    num, exp = abs(num), 0
    while num >= 1.0:
        num /= 2.0
        exp += 1
    while num < 0.5:
        num *= 2.0
        exp -= 1
    if exp < -128 or exp > 127:
        return None
    num *= 2.0
    man = 0
    for _ in range(32):
        bit = int(num)
        man = (man << 1) | bit
        num = (num - bit) * 2.0
    if int(num) and man != 0xFFFFFFFF:
        man += 1
    man &= 0x7FFFFFFF
    return bytes((exp + 128, man >> 24, (man >> 16) & 255, (man >> 8) & 255, man & 255))


def _binary(line, pos, textline, lang):
    """The number behind BIN: binary digits or 0x and hex digits. (value, end)."""
    n = len(line)
    while pos < n and _space(line[pos]):
        pos += 1
    if pos >= n or line[pos] not in b"01":
        raise BasError(textline, "bin", lang)
    if pos + 1 < n and line[pos + 1] in b"xX":
        pos += 2
        if pos >= n:                    # "BIN 0x" at the end of a line counts as 0 in the original
            return 0, pos
        if line[pos] not in b"0123456789abcdefABCDEF":
            raise BasError(textline, "binhex", lang)
        end = pos
        while end < n and line[end] in b"0123456789abcdefABCDEF":
            end += 1
        return int(line[pos:end], 16) & 0xFFFFFFFFFFFFFFFF, end
    end = pos
    while end < n and line[end] in b"01":
        end += 1
    return int(line[pos:end], 2) & 0xFFFFFFFFFFFFFFFF, end


def _mark_tokens(line):
    """Replaces keywords in line (a bytearray) by their codes. The room they leave
    is filled with 0x01 bytes, which the caller drops."""
    lcase = bytearray(len(line))
    in_quotes = False
    for i, c in enumerate(line):
        if c == 34:
            in_quotes = not in_quotes
        lcase[i] = 32 if in_quotes and c != 34 else (c + 32 if 65 <= c <= 90 else c)

    def letter(i, limit):
        return 0 <= i < limit and _alpha(lcase[i])

    # REM first: nothing behind it is touched. Only the first "rem" of the line is
    # looked at here; one that follows a word like "premium" is found below instead.
    limit = len(line)
    rem = lcase.find(b"rem")
    if rem >= 0 and not letter(rem - 1, limit) and not letter(rem + 3, limit):
        line[rem + 1] = lcase[rem + 1] = line[rem + 2] = lcase[rem + 2] = 1
        if rem + 3 < limit and lcase[rem + 3] == 32:      # takes one space with it
            line[rem + 3] = lcase[rem + 3] = 1
        limit = rem
    else:
        rem = -1

    for word, code in TOKENS:
        size = len(word)
        symbol = word[0] == 60 or word[1] == 61              # <>, <=, >=
        pos = lcase.find(word, 0, limit)
        while pos >= 0:
            if symbol or (not letter(pos - 1, limit) and not letter(pos + size, limit)):
                line[pos] = lcase[pos] = code
                for f in range(1, size):
                    line[pos + f] = lcase[pos + f] = 1
                f = size
                while pos + f < limit and line[pos + f] == 32:    # takes the spaces behind it
                    line[pos + f] = 1
                    f += 1
                if code == BIN:                                   # BIN goes right in front of its number
                    line[pos] = lcase[pos] = 1
                    line[pos + f - 1] = lcase[pos + f - 1] = code
            pos = lcase.find(word, pos + size, limit)
    if rem >= 0:
        line[rem] = REM


def _convert_line(line, textline, lang, warn):
    """One program line without its number -> the bytes of the line, with the
    hidden numbers and the closing ENTER."""
    line = bytearray(line)
    _mark_tokens(line)
    out = bytearray()
    n = len(line)
    in_rem = in_deffn = in_quotes = in_ident = False
    pos = 0
    while pos < n:
        if len(out) > MAX_LINE:
            raise BasError(textline, "linebig", lang)
        c = line[pos]
        if c == 34:
            in_quotes = not in_quotes
        if c == 1 or c == 9 or (c == 32 and not in_quotes and not in_rem):
            pos += 1
            continue
        if c == DEFFN:
            in_deffn = True
        if c == REM:
            in_rem = True

        if c == 92:                                   # backslash
            if pos + 1 >= n:
                raise BasError(textline, "tail", lang)
            d = line[pos + 1]
            if _alpha(d) and d not in b"VWXYZvwxyz":
                out.append(144 + (d | 32) - 97)
            elif d == 92 or d == 64:
                out.append(d)
            elif d == 42:
                out.append(127)
            elif d in b"'.: ":
                pair = bytes(line[pos + 1:pos + 3])
                if pair not in BLOCKS:
                    raise BasError(textline, "block", lang)
                out.append(128 + BLOCKS.index(pair))
                pos += 1
            elif d == 123:
                close = line.find(b"}", pos + 2)
                if close < 0:
                    raise BasError(textline, "brace", lang)
                value = strtoul0(line, pos + 2)
                if value > 255:
                    raise BasError(textline, "code", lang)
                out.append(value)
                pos = close - 1
            else:
                warn(BasError(textline, "escape", lang).args[0] % chr(d))
                out.append(d)
            pos += 2
            in_ident = False
            continue

        nxt = line[pos + 1] if pos + 1 < n else 0
        nxt2 = line[pos + 2] if pos + 2 < n else 0
        if not in_rem and not in_quotes and not in_ident and (
                _digit(c) or (c in b"-+." and _digit(nxt)) or (c in b"-+" and nxt == 46 and _digit(nxt2))):
            # a number: its text, then the hidden form the Spectrum calculates with
            if pos > 0 and line[pos - 1] == BIN:
                value, end = _binary(line, pos, textline, lang)
                value = float(value)
            else:
                value, end = strtod(line, pos)
            hidden = spectrum_number(value)
            if hidden is None:
                raise BasError(textline, "exponent", lang)
            out += line[pos:end]
            out.append(14)
            out += hidden
            pos = end
            continue

        # spaces that were skipped do not end a name, anything else does
        in_ident = not in_rem and not in_quotes and (_alpha(c) or (in_ident and _digit(c)))
        if in_deffn:
            if c == 61:
                in_deffn = False
            elif c in b",)" and not in_quotes and out and out[-1] != 40:
                out += b"\x0e\0\0\0\0\0"                  # room for the argument of DEF FN
        out.append(c)
        pos += 1
    out.append(13)
    return out


def tokenize(data, lang=None, warn=None):
    """The whole text (bytes) -> the program as the Spectrum stores it."""
    if warn is None:
        def warn(message):
            print(message, file=sys.stderr)
    if b"\0" in data:
        raise BasError(data[:data.index(b"\0")].count(b"\n") + 1, "nul", lang)
    lines = data.replace(b"\r\n", b"\n").split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    program = bytearray()
    index, textline, lastline = 0, 0, -1
    while index < len(lines):
        buf = lines[index]
        index += 1
        textline += 1
        if buf == b"" or buf[:1] == b"#":
            continue
        while buf.endswith(b"\\"):                        # continued on the next text line
            if index >= len(lines):
                buf = buf[:-1]
                break
            buf = buf[:-1] + lines[index]
            index += 1
            textline += 1

        pos = 0
        while pos < len(buf) and _space(buf[pos]):
            pos += 1
        start = pos
        while pos < len(buf) and _digit(buf[pos]):
            pos += 1
        if pos == start:
            raise BasError(textline, "nonumber", lang)
        number = int(buf[start:pos])
        if number <= lastline:
            raise BasError(textline, "order", lang)
        if number > 9999:
            raise BasError(textline, "range", lang)
        lastline = number
        while pos < len(buf) and _space(buf[pos]):
            pos += 1

        body = _convert_line(buf[pos:], textline, lang, warn)
        if len(program) + 4 + len(body) >= MAX_PROGRAM:
            raise BasError(0, "progbig", lang)
        program += bytes((number >> 8, number & 255, len(body) & 255, len(body) >> 8))
        program += body
    return bytes(program)


def tape(program, name="", autostart=None):
    """Wraps a program into the two blocks of a tape file: header and data."""
    def block(flag, payload):
        check = flag
        for b in payload:
            check ^= b
        return (len(payload) + 2).to_bytes(2, "little") + bytes((flag,)) + payload + bytes((check,))

    size = len(program).to_bytes(2, "little")
    start = (0x8000 if autostart is None else autostart).to_bytes(2, "little")
    title = name.encode("latin-1", "replace")[:10].ljust(10)
    return block(0, b"\0" + title + size + start + size) + block(255, program)


def convert(data, name="", autostart=None, lang=None, warn=None):
    """BASIC text (bytes) -> the bytes of a .tap file. Raises BasError."""
    return tape(tokenize(data, lang, warn), name, autostart)


def main(argv):
    name, autostart, raw, out, files = "", None, False, None, []
    args = list(argv)
    while args:
        a = args.pop(0)
        if a in ("-a", "-n", "-o") and not args:
            sys.exit(__doc__)
        if a == "-a":
            value = args.pop(0)
            if not value.isdigit() or int(value) > 9999:
                sys.exit("Auto-start line must be in the range 0 to 9999.")
            autostart = int(value)
        elif a == "-n":
            name = args.pop(0)
        elif a == "-o":
            out = args.pop(0)
        elif a == "-r":
            raw = True
        elif a in ("-h", "--help") or (a.startswith("-") and a != "-"):
            sys.exit(__doc__)
        else:
            files.append(a)
    if out is None or len(files) != 1:
        sys.exit(__doc__)
    if files[0] == "-":
        data = sys.stdin.buffer.read()
    else:
        with open(files[0], "rb") as f:
            data = f.read()
    try:
        program = tokenize(data)
    except BasError as e:
        sys.exit(str(e))
    result = program if raw else tape(program, name, autostart)
    if out == "-":
        sys.stdout.buffer.write(result)
    else:
        with open(out, "wb") as f:
            f.write(result)


if __name__ == "__main__":
    main(sys.argv[1:])
