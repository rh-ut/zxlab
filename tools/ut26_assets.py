#!/usr/bin/env python3
"""Erzeugt src/ut26/assets_de.inc und assets_en.inc fuer das untrouble-Intro (ut26 englisch, ut26de deutsch).

Aus assets/ut26/ (Logo von untrouble.de und eine Schrift) werden Spectrum-Daten:
das Logo als Bitmap, drei Schriftgroessen als Glyphentabellen (nur die Zeichen, die
die Texte brauchen), grosse Ziffern, alle Texte mit ihrer Anordnung, die Toene und der
Kassettenkopf - einmal je Sprache.

    tools/venv/bin/python tools/ut26_assets.py [--free] [--preview build/ut26-schrift.png]

Die deutschen Texte stammen von untrouble.de (Stand 23.12.2026), die englischen sind
eine Uebersetzung. Braucht Pillow (tools/venv).
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets", "ut26")
OUT_DIR = os.path.join(ROOT, "src", "ut26")
# Schrift: die Hausschrift von untrouble, wenn sie vorliegt (sie ist lizenzpflichtig und liegt
# deshalb NICHT im oeffentlichen Paket), sonst die freie "Outfit" (SIL Open Font License) in
# fast gleicher Staerke und Laufweite. --free erzwingt die freie Schrift.
BRAND_FONT = (os.path.join(ASSETS, "UntroubleCy-ExtraBold.woff2"), None)
FREE_FONT = (os.path.join(ASSETS, "Outfit[wght].ttf"), 800)
FONT = FREE_FONT if "--free" in sys.argv or not os.path.exists(BRAND_FONT[0]) else BRAND_FONT


def load_font(size):
    f = ImageFont.truetype(FONT[0], size)
    if FONT[1]:
        f.set_variation_by_axes([FONT[1]])
    return f


K = 8                    # so viel groesser wird gerendert, dann flaechig verkleinert
TRACK = -0.02            # Laufweite wie auf der Website (letter-spacing: -.02em)

# ------------------------------------------------------------------ Texte

# Deutsch: Wortlaut von untrouble.de (Stand 23.12.2026).
# Englisch: eine Uebersetzung fuer die englische Fassung, NICHT von der Website (die ist nur deutsch).
TEXTS = {
    "de": dict(
        sub=["Software, UX und KI", "für komplexe Organisationen."],
        hero=["Komplexe", "Software.", "Einfach", "gemacht."],
        sect=["Erst das Problem,", "dann die Leistung."],
        # Paare: (Problem in ROM-Schrift, Antwort in Hausschrift), je zwei oder drei Zeilen
        pairs=[
            (["Unsere Software ist zu", "kompliziert geworden"],
             ["Konzepte auf Evidenz", "statt auf Annahmen."]),
            (["Das Designsystem landet nicht", "in der Software"],
             ["Designsysteme,", "die in der Software", "ankommen."]),
            (["Das UX-Konzept ist gut,", "die Umsetzung nicht"],
             ["UX und Code", "aus einem Team."]),
            (["Wir sollen „etwas mit KI", "machen“ – aber was hilft", "wirklich?"],
             ["KI, die Antworten", "belegt."]),
            (["Barrierefreiheit wird erst", "am Ende geprüft"],
             ["Barrierefreiheit", "von Anfang an."]),
        ],
        # Zahlen: (Text darueber, Text darunter) zu 13, 2016, 41 und 8
        stats=[("", "Personen"), ("seit", "inhabergeführt"), ("", "Referenzen"), ("in", "Branchen")],
        steps=["Verstehen,", "gestalten,", "umsetzen."],
        fin=["Komplexe Software.", "Einfach gemacht."],
        scroll=(
            "untrouble +++ Software, UX und KI für komplexe Organisationen +++ "
            "Wir bauen und erneuern die Software, mit der unsere Kunden täglich arbeiten +++ "
            "UX Research +++ UX-Konzeption +++ UX Enablement +++ "
            "Designsysteme und Komponentenbibliotheken +++ Softwareentwicklung +++ "
            "Digitale Barrierefreiheit +++ KI für Fachprozesse und Verwaltung +++ "
            "Beratung und Analyse +++ Modernisierung bestehender Software und Fachverfahren +++ "
            "Öffentlicher Dienst +++ B2B-Softwarehersteller +++ Maschinenbau und Elektrotechnik +++ "
            "Schwerpunkte, keine Grenzen +++ "
            "Projekte sind die Evidenz für alles, was wir über uns sagen +++ "
            "UX, Softwareentwicklung und Research in einem Team +++ inhabergeführt, seit 2016 +++ "
            "untrouble.de +++ "
            "Dieses Intro läuft auf einem ZX Spectrum 48K: Z80 mit 3,5 MHz, 48 KB RAM, 15 Farben, 1 Bit Ton +++ "
        ),
    ),
    "en": dict(
        sub=["Software, UX and AI", "for complex organizations."],
        hero=["Complex", "software.", "Made", "simple."],
        sect=["First the problem,", "then the service."],
        pairs=[
            (["Our software has become", "too complicated"],
             ["Concepts based", "on evidence,", "not assumptions."]),
            (["The design system never", "makes it into the software"],
             ["Design systems", "that make it into", "the software."]),
            (["The UX concept is good,", "the implementation is not"],
             ["UX and code", "from one team."]),
            (["We are supposed to “do", "something with AI” – but", "what really helps?"],
             ["AI that backs up", "its answers."]),
            (["Accessibility is only", "checked at the end"],
             ["Accessibility", "from the start."]),
        ],
        stats=[("", "people"), ("since", "owner-managed"), ("", "references"), ("in", "industries")],
        steps=["Understand,", "design,", "implement."],
        fin=["Complex software.", "Made simple."],
        scroll=(
            "untrouble +++ Software, UX and AI for complex organizations +++ "
            "We build and renew the software our clients work with every day +++ "
            "UX research +++ UX concept design +++ UX enablement +++ "
            "Design systems and component libraries +++ Software development +++ "
            "Digital accessibility +++ AI for specialist processes and public administration +++ "
            "Consulting and analysis +++ Modernizing existing software and specialist applications +++ "
            "Public sector +++ B2B software vendors +++ Mechanical and electrical engineering +++ "
            "Focus areas, not limits +++ "
            "Projects are the evidence for everything we say about ourselves +++ "
            "UX, software development and research in one team +++ owner-managed, since 2016 +++ "
            "untrouble.de +++ "
            "This intro runs on a ZX Spectrum 48K: Z80 at 3.5 MHz, 48 KB RAM, 15 colours, 1-bit sound +++ "
        ),
    ),
}

# Zahlen: Ziffern, Startwert, Schritte, Bilder je Schritt. 1982 ist das Jahr des Spectrum.
STATS = [(2, "0000", 13, 3), (4, "1982", 34, 1), (2, "0000", 41, 1), (1, "0000", 8, 5)]


def big_texts(t):
    """(Name, Groesse, Text) aller Zeilen in Hausschrift."""
    out = [("sub1", "s", t["sub"][0]), ("sub2", "s", t["sub"][1])]
    out += [(f"hero{i + 1}", "xl", line) for i, line in enumerate(t["hero"])]
    out += [(f"sect{i + 1}", "l", line) for i, line in enumerate(t["sect"])]
    for n, (_, answer) in enumerate(t["pairs"]):
        out += [(f"a{n + 1}_{i + 1}", "l", line) for i, line in enumerate(answer)]
    for n, (top, bottom) in enumerate(t["stats"]):
        out += [(f"st{n + 1}_top", "l", top)] if top else []
        out += [(f"st{n + 1}_bottom", "l", bottom)]
    out += [(f"step{i + 1}", "xl", line) for i, line in enumerate(t["steps"])]
    out += [(f"fin{i + 1}", "l", line) for i, line in enumerate(t["fin"])]
    out += [("url", "s", "untrouble.de")]
    return out


def small_texts(t):
    out = [("bytes", "Bytes: untrouble"), ("head_url", "untrouble.de")]
    out += [(f"p{n + 1}", "\n".join(problem)) for n, (problem, _) in enumerate(t["pairs"])]
    return out


# Eigene Zeichen fuer die kleine Schrift, im Raster des ROM-Zeichensatzes (Codes ab 128)
OWN_GLYPHS = {
    "ä": "28 00 38 04 3C 44 3C 00",
    "ö": "28 00 38 44 44 44 38 00",
    "ü": "28 00 44 44 44 44 38 00",
    "Ä": "24 00 3C 42 7E 42 42 00",
    "Ö": "24 00 3C 42 42 42 3C 00",
    "Ü": "24 00 42 42 42 42 3C 00",
    "ß": "00 38 44 58 44 44 58 40",
    "„": "00 00 00 00 00 24 24 48",
    "“": "00 12 24 24 00 00 00 00",
    "”": "00 24 24 48 00 00 00 00",
    "–": "00 00 00 00 7E 00 00 00",
}

# ------------------------------------------------------------------ Logo


def logo_raster(scale, left, top, w, h):
    """Logo in Spectrum-Aufloesung: scale = Bildpunkte je SVG-Einheit, left/top = Lage der Oberkante links."""
    big = Image.open(os.path.join(ASSETS, "logo-3200.png")).convert("L")   # 10 Punkte je SVG-Einheit
    k = 10 / scale
    x0, y0 = 175 - left * k, 192 - top * k                                  # Logo beginnt bei (17.5, 19.2)
    src = big.transform((w * 8, h * 8), Image.AFFINE, (k / 8, 0, x0, 0, k / 8, y0),
                        resample=Image.BICUBIC, fillcolor=255)
    return src.reduce(8).point(lambda v: 255 if v < 128 else 0)             # Tinte = 255


def rows_of(im):
    """Bild (Tinte = 255) als Liste von Byte-Zeilen."""
    w, h = im.size
    px = im.load()
    out = []
    for y in range(h):
        row = []
        for bx in range((w + 7) // 8):
            v = 0
            for b in range(8):
                x = bx * 8 + b
                if x < w and px[x, y]:
                    v |= 0x80 >> b
            row.append(v)
        out.append(row)
    return out


# ------------------------------------------------------------------ Schrift


class Font:
    def __init__(self, name, px):
        self.name, self.px = name, px
        self.font = load_font(px * K)
        self.glyphs, self.order = {}, []

    def glyph(self, ch):
        if ch in self.glyphs:
            return self.glyphs[ch]
        adv = round(self.font.getlength(ch) / K + TRACK * self.px)
        g = dict(adv=adv, xoff=0, yoff=0, w=0, h=0, wpx=0, rows=[])
        if ch != " ":
            pad = self.px
            im = Image.new("L", (3 * pad * K, 3 * pad * K), 255)
            ImageDraw.Draw(im).text((pad * K, 2 * pad * K), ch, font=self.font, fill=0, anchor="ls")
            sm = im.reduce(K).point(lambda v: 255 if v < 128 else 0)
            left, top, right, bottom = sm.getbbox()
            rows = rows_of(sm.crop((left, top, right, bottom)))
            g.update(xoff=left - pad, yoff=top - 2 * pad, w=len(rows[0]), h=len(rows), wpx=right - left, rows=rows)
        self.glyphs[ch] = g
        self.order.append(ch)
        return g

    def encode(self, text):
        for ch in text:
            self.glyph(ch)
        return [self.order.index(ch) + 1 for ch in text]

    def extent(self, text):
        """(Vorschub, linker Tintenrand, rechter Tintenrand, oben, unten) relativ zu Stift und Grundlinie."""
        pen, lo, hi, top, bottom = 0, 999, -999, 999, -999
        for ch in text:
            g = self.glyph(ch)
            if g["w"]:
                lo, hi = min(lo, pen + g["xoff"]), max(hi, pen + g["xoff"] + g["wpx"])
                top, bottom = min(top, g["yoff"]), max(bottom, g["yoff"] + g["h"])
            pen += g["adv"]
        return pen, lo, hi, top, bottom


def digits(px, cell):
    """Grosse Ziffern als feste Zellen (cell Byte breit), alle gleich hoch."""
    font = load_font(px * K)
    ims, top, bottom = [], 999, 0
    for d in "0123456789":
        im = Image.new("L", (3 * px * K, 3 * px * K), 255)
        ImageDraw.Draw(im).text((px * K, 2 * px * K), d, font=font, fill=0, anchor="ls")
        sm = im.reduce(K).point(lambda v: 255 if v < 128 else 0)
        box = sm.getbbox()
        ims.append((sm, box))
        top, bottom = min(top, box[1]), max(bottom, box[3])
    out, widest = [], 0
    for sm, (left, _, right, _) in ims:
        widest = max(widest, right - left)
        canvas = Image.new("L", (cell * 8, bottom - top), 0)
        canvas.paste(sm.crop((left, top, right, bottom)), ((cell * 8 - (right - left)) // 2, 0))
        out.append(rows_of(canvas))
    if widest > cell * 8:
        raise SystemExit(f"Ziffern {px}px sind {widest} breit, Zelle hat nur {cell * 8}")
    return out, bottom - top, widest


# ------------------------------------------------------------------ Ton

NOTES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
CLOCK = 3500000
FRAME_T = 69888
TUNE_BUDGET = 59000      # so lange klingt ein Ton pro Bild (T-States); der Rest bleibt fuer Bild und ROM


def midi(name):
    return NOTES[name[:-1]] + 12 * (int(name[-1]) + 1)


def freq(name):
    return 440.0 * 2 ** ((midi(name) - 69) / 12)


def tone_params(half):
    """Sucht M, H, L fuer die Tonschleife: Halbwelle = 40 + M*(15 + 13*H) + 16*L T-States."""
    best = None
    for m in range(1, 9):
        for l in range(1, 17):
            h = round((half - 40 - 16 * l) / m / 13 - 15 / 13)
            for hh in (h - 1, h, h + 1):
                if 1 <= hh <= 255:
                    t = 40 + m * (15 + 13 * hh) + 16 * l
                    if best is None or abs(t - half) < abs(best[0] - half):
                        best = (t, m, hh, l)
        if best and abs(best[0] - half) < 0.51:
            break
    return best


def burst(hz, budget):
    """(M, H, L, D) fuer einen Tonstoss von hoechstens budget T-States; D = Zahl der Halbwellen (gerade)."""
    t, m, h, l = tone_params(CLOCK / (2 * hz))
    d = max(2, min(254, 2 * int(budget / (2 * t))))
    return m, h, l, d, t


def tune(spec):
    """spec: Liste aus (Note oder None, Bilder). Jede Note klingt ein Bild kuerzer, damit sie abgesetzt ist."""
    out = []
    for note, frames in spec:
        if note is None:
            out.append((None, frames))
        elif frames <= 2:
            out.append((note, frames))
        else:
            out += [(note, frames - 1), (None, 1)]
    return out


LOGO_TUNE = tune([("C5", 4), ("E5", 4), ("G5", 4), ("C6", 4), ("E6", 4), ("G6", 4), ("C7", 16),
                  (None, 2), ("G6", 4), ("C7", 26)])

CHORDS = {
    "Am": ["A4", "C5", "E5", "A5", "C6"],
    "F": ["F4", "A4", "C5", "F5", "A5"],
    "C": ["C5", "E5", "G5", "C6", "E6"],
    "G": ["G4", "B4", "D5", "G5", "B5"],
}
PATTERN = [0, 2, 3, 2, 4, 2, 3, 2, 0, 2, 3, 2, 4, 3, 2, 1]
STEP = 6                 # Bilder je Sechzehntel
FINALE_TUNE = tune(
    [(CHORDS[c][i], STEP) for c in ["Am", "F", "C", "G", "Am", "F", "C", "G"] for i in PATTERN]
    + [(n, 4) for n in ["C5", "E5", "G5", "C6", "E6", "G6"]] + [("C7", 44)])

# Borderfarbe je Tonname im Finale: Grundton A gelb wie der Akzent der Website
# Zupfer unter den Claims: dieselbe Akkordfolge wie im Finale, aber nur ein kurzer
# Tonstoss alle BG_STEP Bilder (so machten es Spiele, die Musik und Bild zugleich brauchten)
BG_CHORDS = [["E5", "A5", "C6", "E6"], ["F5", "A5", "C6", "F6"], ["E5", "G5", "C6", "E6"], ["D5", "G5", "B5", "D6"]]
BG_PATTERN = [0, 1, 2, 3, 2, 1, 2, 1]
BG_STEP = 12
BG_BUDGET = 18000

STRIPE = {"A": 6, "C": 5, "E": 4, "F": 3, "G": 2, "B": 1, "D": 7}


def sfx(parts):
    """parts: Liste aus (Hz, T-States Dauer) je Bild -> Liste aus (M, H, L, D)."""
    return [burst(hz, t)[:4] for hz, t in parts]


SFX = {
    "key": sfx([(1900, 2200)]),
    "key2": sfx([(1500, 2800)]),
    "count": sfx([(2400, 2600)]),
    "blip": sfx([(660, 6500)]),
    "zip": sfx([(500 * (2600 / 500) ** (i / 7), 11000) for i in range(8)]),
    "bling": sfx([(freq("E6"), 14000)] * 3 + [(freq("A6"), 14000)] * 5),
}

# ------------------------------------------------------------------ Ausgabe


def db(values, per=16, indent="        "):
    lines = []
    for i in range(0, len(values), per):
        lines.append(indent + "db " + ",".join(f"${v & 255:02X}" for v in values[i:i + per]))
    return "\n".join(lines)


def small_encode(text):
    out = []
    own = list(OWN_GLYPHS)
    for ch in text:
        if ch == "\n":
            out.append(1)
        elif ch in own:
            out.append(128 + own.index(ch))
        elif 32 <= ord(ch) < 127:
            out.append(ord(ch))
        else:
            raise SystemExit(f"Zeichen {ch!r} fehlt in der kleinen Schrift")
    return out


def build(lang, preview=None):
    t = TEXTS[lang]
    out_path = os.path.join(OUT_DIR, f"assets_{lang}.inc")
    o = [f"; Erzeugt von tools/ut26_assets.py (Sprache: {lang}, Schrift: {os.path.basename(FONT[0])})"
         " - nicht von Hand aendern.", ""]

    # Logo gross: 256 x 40, zentriert; Reihenfolge wie beim Laden vom Band
    # (erst die oberste Pixelzeile jeder Zeichenzeile, dann die zweite ...)
    big = logo_raster(5 / 6, 9.25, 0.3, 256, 40)
    rows = rows_of(big)
    assert all(r[0] == 0 and r[31] == 0 for r in rows), "Logo ragt in die Randspalten"
    o.append("; Logo 256 x 40 in Ladereihenfolge: 8 Durchgaenge x 5 Zeichenzeilen x 32 Byte")
    o.append("logo_data:")
    for p in range(8):
        for r in range(5):
            o.append(db(rows[r * 8 + p], 32))
    small = logo_raster(0.42, 0, 0, 120, 20)
    srows = rows_of(small)
    o += ["", "; Logo klein: 15 Byte x 20 Zeilen", "LOGO_S_W EQU 15", "LOGO_S_H EQU 20", "logo_small:"]
    o += [db(r, 15) for r in srows]

    # Schriften und Texte
    fonts = {"xl": Font("xl", 32), "l": Font("l", 24), "s": Font("s", 16)}
    texts, report = [], []
    for name, size, text in big_texts(t):
        f = fonts[size]
        codes = f.encode(text)
        adv, lo, hi, top, bottom = f.extent(text)
        if hi - lo > 248:
            raise SystemExit(f"[{lang}] Text {text!r} ist {hi - lo} Punkte breit (hoechstens 248)")
        texts.append((name, codes, adv, lo, hi))
        report.append(f"; {name:12} {size:2} Breite {hi - lo:3} Tinte {top:+3}..{bottom:+3}  {text}")
    for f in fonts.values():
        o += ["", f"; Schrift {f.name}: {f.px} Punkt, {len(f.order)} Zeichen",
              f"font_{f.name}:"]
        o.append("        dw " + ",".join(f"f{f.name}_{i + 1}" for i in range(len(f.order))))
        for i, ch in enumerate(f.order):
            g = f.glyphs[ch]
            o.append(f"f{f.name}_{i + 1}:  db {g['adv']},{g['xoff'] & 255},{g['yoff'] & 255},{g['w']},{g['h']}"
                     f"    ; {ch!r}")
            for row in g["rows"]:
                o.append(db(row))
    o += ["", "; Texte in grosser Schrift (Codes = Platz in der Schrifttabelle, 0 = Ende)"] + report
    for name, codes, adv, lo, hi in texts:
        o.append(f"txt_{name}:  db " + ",".join(str(c) for c in codes) + ",0")
        o.append(f"txt_{name}_X EQU {(256 - (hi + lo)) // 2}      ; Stift fuer mittige Ausgabe")

    # Grosse Ziffern
    drows, dh, widest = digits(64, 5)
    o += ["", f"; Ziffern 64 Punkt in Zellen von 5 Byte (breiteste Ziffer {widest} Punkte)",
          "DIG_W   EQU 5", f"DIG_H   EQU {dh}", "digits_xxl:"]
    for d in range(10):
        o.append(f"        ; {d}")
        o += [db(r, 5) for r in drows[d]]

    # Kleine Schrift
    o += ["", "; Eigene Zeichen der kleinen Schrift (Codes 128...): " + " ".join(OWN_GLYPHS), "own_font:"]
    for ch, hexes in OWN_GLYPHS.items():
        o.append(db([int(x, 16) for x in hexes.split()]))
    o += ["", "; Texte in kleiner Schrift (1 = neue Zeile, 0 = Ende)"]
    for name, text in small_texts(t):
        if max(len(line) for line in text.split("\n")) > 31:
            raise SystemExit(f"[{lang}] Zeile zu lang (hoechstens 31 Zeichen): {text!r}")
        o.append(f"txs_{name}:")
        o.append(db(small_encode(text) + [0]))
    o += ["", f"; Laufschrift, {len(t['scroll'])} Zeichen", "scroll_text:", db(small_encode(t["scroll"]) + [0], 32)]

    # Paare: Problemtext, Zeilen, Grundlinie der ersten Antwortzeile, bis zu drei Antwortzeilen.
    # Die Antwortzeilen stehen 32 Punkte auseinander und beginnen auf einer Zeichenzeile,
    # damit die letzte ohne Farbkonflikt gelb werden kann.
    o += ["", "; Paare: Problemtext, Problemzeilen, Grundlinie der ersten Antwort, drei Zeiger auf Antwortzeilen",
          "pair_table:"]
    base = {(2, 2): 106, (2, 3): 98, (3, 2): 114}
    for n, (problem, answer) in enumerate(t["pairs"]):
        key = (len(problem), len(answer))
        if key not in base:
            raise SystemExit(f"[{lang}] Paar {n + 1}: {key[0]} Problem- und {key[1]} Antwortzeilen passen nicht ins Bild")
        ptrs = [f"txt_a{n + 1}_{i + 1}" for i in range(len(answer))] + ["0"] * (3 - len(answer))
        o.append(f"        dw txs_p{n + 1} : db {key[0]},{base[key]} : dw {','.join(ptrs)}")
    o.append("        dw 0")
    o += ["", "; Zahlen: Ziffern, Startwert, Schritte, Bilder je Schritt, Text darueber, Text darunter", "stat_table:"]
    for n, ((ndig, start, steps, pace), (top, bottom)) in enumerate(zip(STATS, t["stats"])):
        o.append(f"        db {ndig}, {','.join(start)}, {steps},{pace} : dw "
                 f"{f'txt_st{n + 1}_top' if top else '0'},txt_st{n + 1}_bottom")
    o.append("        db 0")

    # Toene
    names = sorted({n for n, _ in LOGO_TUNE + FINALE_TUNE if n}, key=midi)
    o += ["", f"; Notentabelle: M, H, L, Halbwellen je Bild, Border-Maske. Budget {TUNE_BUDGET} T-States.", "note_table:"]
    for i, n in enumerate(names):
        m, h, l, d, tt = burst(freq(n), TUNE_BUDGET)
        err = 1200 * math.log2((CLOCK / (2 * tt)) / freq(n))
        o.append(f"        db {m},{h},{l},{d},${0x10 | STRIPE[n[:-1]]:02X}"
                 f"    ; {i + 1:2} {n:3} {freq(n):7.1f} Hz, Halbwelle {tt} T, {err:+.1f} Cent, {d * tt} T")
    for label, seq in (("tune_logo", LOGO_TUNE), ("tune_finale", FINALE_TUNE)):
        total = sum(fr for _, fr in seq)
        o += ["", f"; {label}: {total} Bilder = {total / 50:.2f} s (Note, Bilder; 0 = Pause, $FF = Ende)", f"{label}:"]
        o.append(db([v for n, fr in seq for v in ((names.index(n) + 1) if n else 0, fr)] + [0xFF], 16))
    pl = sorted({n for c in BG_CHORDS for n in c}, key=midi)
    o += ["", f"; Zupfer: M, H, L, Halbwellen fuer einen Stoss von hoechstens {BG_BUDGET} T-States",
          f"BG_STEP EQU {BG_STEP}", "pluck_table:"]
    for i, n in enumerate(pl):
        m, h, l, d, tt = burst(freq(n), BG_BUDGET)
        o.append(f"        db {m},{h},{l},{d}    ; {i + 1:2} {n:3} {freq(n):7.1f} Hz, {d // 2} Schwingungen, {d * tt} T")
    o += ["bg_seq:", db([pl.index(c[i]) + 1 for c in BG_CHORDS for i in BG_PATTERN] + [0], 8)]
    o += ["", "; Geraeusche: je Bild ein Tonstoss (M, H, L, Halbwellen), M = 0 beendet"]
    for label, parts in SFX.items():
        o.append(f"sfx_{label}:")
        o.append(db([v for p in parts for v in p] + [0], 4))

    # Kassettenkopf, wie ihn SAVE "untrouble" SCREEN$ schreiben wuerde (nur fuer den Klang)
    head = [0x00, 0x03] + list(b"untrouble ") + [0x00, 0x1B, 0x00, 0x40, 0x00, 0x80]
    chk = 0
    for v in head:
        chk ^= v
    o += ["", "; Kassettenkopf (Flag, Typ 3 = Bytes, Name, Laenge, Start, -, Pruefsumme)", "tape_header:", db(head + [chk], 19)]

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:     # LF, auch unter Windows
        f.write("\n".join(o) + "\n")
    size = sum(len(l.split("db ")[1].split(";")[0].split(",")) for l in o if l.strip().startswith("db "))
    print(f"{os.path.relpath(out_path, ROOT)}: rund {size} Byte; Schriften " +
          ", ".join(f"{f.name}={len(f.order)}" for f in fonts.values()) +
          f"; Laufschrift {len(t['scroll'])} Zeichen")

    if preview:
        # Kontrollbild: alle Texte so, wie der Spectrum sie setzt
        lines = [(fonts[s], tx) for _, s, tx in big_texts(t)]
        hgt = sum(f.px + 8 for f, _ in lines) + 60 + dh + 10
        im = Image.new("L", (256, hgt), 0)
        im.paste(big, (0, 0))
        im.paste(small, (8, 44))
        y = 70
        for d in range(6):
            dimg = Image.new("L", (40, dh), 0)
            px = dimg.load()
            for yy, row in enumerate(drows[[1, 3, 2, 0, 4, 8][d]]):
                for bx, v in enumerate(row):
                    for b in range(8):
                        if v & (0x80 >> b):
                            px[bx * 8 + b, yy] = 255
            im.paste(dimg, (d * 40, y))
        y += dh + 8
        px = im.load()
        for f, tx in lines:
            base_y, pen = y + f.px, 4
            for ch in tx:
                g = f.glyph(ch)
                for yy, row in enumerate(g["rows"]):
                    for bx, v in enumerate(row):
                        for b in range(8):
                            xx, yv = pen + g["xoff"] + bx * 8 + b, base_y + g["yoff"] + yy
                            if v & (0x80 >> b) and 0 <= xx < 256 and 0 <= yv < hgt:
                                px[xx, yv] = 255
                pen += g["adv"]
            y += f.px + 8
        path = preview.replace(".png", f"-{lang}.png")
        im.resize((512, hgt * 2), Image.NEAREST).save(path)
        print(path)


def main():
    preview = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
    for lang in TEXTS:
        build(lang, preview)
    for label, seq in (("Fanfare", LOGO_TUNE), ("Finale", FINALE_TUNE)):
        print(f"  {label}: {sum(fr for _, fr in seq) / 50:.2f} s")


if __name__ == "__main__":
    main()
