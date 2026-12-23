#!/usr/bin/env python3
"""zxlab-Film: laesst eine Maschinencode-Kassette im SkoolKit-Simulator laufen
und macht daraus Einzelbilder, einen Kontaktbogen, Ton (WAV) und ein Video (MP4).

Der Simulator rechnet viel schneller als ein echter Spectrum. So laesst sich ein
Zwei-Minuten-Ablauf in Sekunden pruefen, und das Video ist bildgenau: 50 Bilder
pro Sekunde, Border-Streifen aus den OUT-Zeitpunkten, Ton aus dem Lautsprecher-Bit.

    tools/venv/bin/python tools/film.py untrouble --mp4 web/video/untrouble.mp4
    tools/venv/bin/python tools/film.py untrouble --sheet build/bogen.png --at 1,5,10,20
    tools/venv/bin/python tools/film.py untrouble --png build/bild.png --at 12.5

Grenzen: keine Speicher-/Port-Verzoegerung durch die ULA (Contention), das Bild
wird einmal pro Bildwechsel aus dem Speicher gelesen, keine Tastatur.
Braucht tools/venv (skoolkit, numpy, pillow, imageio-ffmpeg).
"""
import argparse
import os
import struct
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw

try:
    from skoolkit import CSimulator as Sim
except ImportError:  # pragma: no cover
    Sim = None
if Sim is None:
    from skoolkit.simulator import Simulator as Sim
from skoolkit.simutils import PC, SP, T, IFF

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = os.path.join(ROOT, "web", "jsspeccy", "roms", "48.rom")
EDITOR = 0x0F2C                 # hier wartet das ROM nach dem Einschalten
FRAME_T, LINE_T = 69888, 224    # T-States pro Bild und pro Rasterzeile
FIRST_PIXEL_T = 14336           # T-State des ersten Bildpunkts (Zeile 64)
FPS, RATE, OVER = 50, 48000, 4
W, H, BX, BY = 320, 240, 32, 24  # sichtbares Bild mit Border wie in JSSpeccy

_n, _b = 0xD7, 0xFF
PALETTE = np.array(
    [(0, 0, 0), (0, 0, _n), (_n, 0, 0), (_n, 0, _n), (0, _n, 0), (0, _n, _n), (_n, _n, 0), (_n, _n, _n),
     (0, 0, 0), (0, 0, _b), (_b, 0, 0), (_b, 0, _b), (0, _b, 0), (0, _b, _b), (_b, _b, 0), (_b, _b, _b)],
    dtype=np.uint8)

# Bildspeicher: Zeile y liegt bei ((y & 0xC0) << 5) | ((y & 0x38) << 2) | ((y & 7) << 8)
_y = np.arange(192)
ROW_OFFSET = ((_y & 0xC0) << 5) | ((_y & 0x38) << 2) | ((_y & 7) << 8)
PIXEL_INDEX = ROW_OFFSET[:, None] + np.arange(32)[None, :]
# Fuer jeden sichtbaren Punkt: zu welchem T-State im Bild malt ihn der Strahl?
_ly, _lx = np.mgrid[0:H, 0:W]
BEAM_T = FIRST_PIXEL_T + (_ly - BY) * LINE_T + (_lx - BX) // 2


def read_tape(path):
    """Liefert (Startadresse, Code, Einsprung) aus einer .tap mit BASIC-Lader und CODE-Block."""
    data = open(path, "rb").read()
    blocks, i = [], 0
    while i + 2 <= len(data):
        n = struct.unpack_from("<H", data, i)[0]
        blocks.append(data[i + 2:i + 2 + n])
        i += 2 + n
    start = code = entry = None
    for k, b in enumerate(blocks[:-1]):
        if len(b) == 19 and b[0] == 0 and b[1] == 3:           # Kopf einer CODE-Datei
            start = b[14] + 256 * b[15]
            code = blocks[k + 1][1:-1]
        if len(b) == 19 and b[0] == 0 and b[1] == 0:           # BASIC: RANDOMIZE USR nnnnn suchen
            body = blocks[k + 1]
            j = body.find(b"\xf9\xc0")
            if j >= 0:
                digits = bytes(c for c in body[j + 2:j + 7] if 48 <= c <= 57)
                entry = int(digits)
    if code is None:
        raise SystemExit(f"{path}: kein CODE-Block gefunden (film.py kann nur Maschinencode-Kassetten)")
    return start, code, entry if entry is not None else start


def read_symbols(name):
    syms = {}
    path = os.path.join(ROOT, "build", name + ".sym")
    if os.path.exists(path):
        for line in open(path):
            parts = line.replace(":", " ").split()
            if len(parts) >= 3 and parts[1].upper() == "EQU":
                try:
                    syms[parts[0]] = int(parts[2], 16)
                except ValueError:
                    pass
    return syms


class Ports:
    """Merkt sich jede Ausgabe auf Port $FE mit ihrem Zeitpunkt."""

    def __init__(self):
        self.events = []            # (T absolut, Wert)
        self.border = 7             # erwartet der Simulator an seinem Tracer

    def write_port(self, registers, port, value, offset=11):
        if port % 2 == 0:
            self.events.append((registers[T] + offset, value))

    def read_port(self, registers, port):
        return 0xFF                 # keine Taste gedrueckt, kein Band


class Machine:
    def __init__(self, tape):
        rom = open(ROM, "rb").read()
        sim = Sim(list(rom) + [0] * 49152)
        sim.run(0, EDITOR)          # einschalten bis zur Eingabezeile (Interrupts sind dann an)
        start, code, entry = read_tape(tape)
        m, r = sim.memory, sim.registers
        m[start:start + len(code)] = list(code)
        r[SP] = start - 2           # wie nach CLEAR start-1; ein RET fuehrt in die Hauptschleife des ROM
        m[start - 2], m[start - 1] = 0xA9, 0x12   # $12A9 MAIN-1
        r[PC] = entry
        r[2], r[3] = entry >> 8, entry & 255      # USR legt die Adresse in BC
        self.sim, self.ports = sim, Ports()
        sim.set_tracer(self.ports)
        self.t0 = (r[T] // FRAME_T + 1) * FRAME_T  # Film beginnt am naechsten Bildwechsel
        self.border = 7
        self.frames = []            # je Bild: (Bildspeicher, Border am Anfang, Ereignisse)
        self.speaker = []           # T-State jedes Lautsprecher-Wechsels, relativ zu t0
        self._spk = 0
        if r[T] < self.t0:
            sim.trace(None, -1, 0, self.t0, True, None, None, None, None, None)
            for _, v in self.ports.events:
                self.border = v & 7
            self.ports.events.clear()

    def run(self, nframes, watch=None):
        sim, m = self.sim, self.sim.memory
        for _ in range(nframes):
            k = len(self.frames)
            start = self.t0 + k * FRAME_T
            sim.trace(None, -1, 0, start + FRAME_T, True, None, None, None, None, None)
            ev = [(t - start, v) for t, v in self.ports.events]
            self.ports.events.clear()
            self.frames.append((bytes(m[16384:23296]), self.border, ev, watch(m) if watch else None))
            for t, v in ev:
                self.border = v & 7
                if (v & 16) != self._spk:
                    self._spk = v & 16
                    self.speaker.append(start - self.t0 + t)

    def image(self, k):
        """Bild k als Palettenindex-Feld (H x W)."""
        scr, border, ev, _ = self.frames[k]
        line = np.empty(FRAME_T + 64, dtype=np.uint8)
        pos, col = 0, border
        for t, v in ev:
            t = min(max(t, 0), len(line))
            line[pos:t] = col
            pos, col = max(pos, t), v & 7
        line[pos:] = col
        img = line[BEAM_T]
        raw = np.frombuffer(scr, dtype=np.uint8)
        bits = np.unpackbits(raw[:6144][PIXEL_INDEX], axis=1).astype(bool)
        attr = raw[6144:].reshape(24, 32)
        bright = (attr & 0x40) >> 3
        ink, paper = (attr & 7) | bright, ((attr >> 3) & 7) | bright
        if (k // 16) % 2:                       # FLASH: alle 16 Bilder vertauschen
            flash = (attr & 0x80) != 0
            ink, paper = np.where(flash, paper, ink), np.where(flash, ink, paper)
        ink = np.repeat(np.repeat(ink, 8, 0), 8, 1)
        paper = np.repeat(np.repeat(paper, 8, 0), 8, 1)
        img[BY:BY + 192, BX:BX + 256] = np.where(bits, ink, paper)
        return img

    def rgb(self, k, scale=1):
        a = PALETTE[self.image(k)]
        if scale > 1:
            a = np.repeat(np.repeat(a, scale, 0), scale, 1)
        return a

    def audio(self):
        """Lautsprecher-Bit als 16-Bit-Mono: Flaechenmittel bei 4-facher Rate, Tiefpass, Abtastung."""
        n = len(self.frames) * (RATE // FPS) * OVER
        per = FRAME_T / (RATE // FPS * OVER)          # T-States je Zwischenwert
        diff = np.zeros(n + 2)
        if self.speaker:
            p = np.array(self.speaker, dtype=np.float64) / per
            i = np.minimum(p.astype(np.int64), n - 1)
            frac = p - i
            sign = np.where(np.arange(len(p)) % 2 == 0, 1.0, -1.0)   # abwechselnd an, aus
            np.add.at(diff, i, sign * (1 - frac))
            np.add.at(diff, i + 1, sign * frac)
        level = np.cumsum(diff)[:n]
        taps = 16 * OVER + 1
        x = np.arange(taps) - (taps - 1) / 2
        fir = np.sinc(x / OVER * 0.9) * np.hamming(taps)
        fir /= fir.sum()
        y = np.convolve(level, fir, mode="same")[::OVER]
        # Gleichanteil entfernen (gleitender Mittelwert ueber 40 ms), damit Pausen still sind
        win = RATE // 25
        c = np.cumsum(np.concatenate([[0.0], np.pad(y, (win // 2, win - win // 2), mode="edge")]))
        y = y - (c[win:win + len(y)] - c[:len(y)]) / win
        return np.clip(y * 0.45 * 32767, -32767, 32767).astype("<i2")


def write_wav(path, samples):
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(samples.tobytes())


def write_sheet(machine, path, times, cols, scale):
    cells = []
    for t in times:
        k = min(int(round(t * FPS)), len(machine.frames) - 1)
        im = Image.fromarray(machine.rgb(k, scale))
        d = ImageDraw.Draw(im)
        label = f"{t:.2f}s"
        d.rectangle((0, 0, 6 * len(label) + 4, 11), fill=(0, 0, 0))
        d.text((2, 0), label, fill=(255, 255, 255))
        cells.append(im)
    cols = min(cols, len(cells))
    rows = (len(cells) + cols - 1) // cols
    cw, ch = cells[0].size
    sheet = Image.new("RGB", (cols * cw + (cols - 1) * 4, rows * ch + (rows - 1) * 4), (60, 60, 60))
    for i, im in enumerate(cells):
        sheet.paste(im, ((i % cols) * (cw + 4), (i // cols) * (ch + 4)))
    sheet.save(path)


def write_mp4(machine, path, scale, wav, first=0):
    """H.264 und AAC; jedes Spectrum-Pixel wird ein scharfes Quadrat aus scale x scale Punkten."""
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    n = len(machine.frames) - first
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", wav,
           "-vf", f"scale={W * scale}:{H * scale}:flags=neighbor",
           "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for k in range(first, first + n):
        p.stdin.write(machine.rgb(k).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg ist gescheitert")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("name", help="Programmname (web/tapes/<name>.tap) oder Pfad zu einer .tap")
    ap.add_argument("--seconds", type=float, help="Laufzeit in Sekunden")
    ap.add_argument("--skip", type=int, default=0, help="so viele Bilder am Anfang des Videos weglassen")
    ap.add_argument("--at", default="", help="Zeitpunkte in Sekunden, mit Komma; a-b:s fuer eine Reihe")
    ap.add_argument("--sheet", help="Kontaktbogen (PNG) mit den Bildern zu --at")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--png", help="Einzelbild(er) zu --at; bei mehreren wird die Zeit angehaengt")
    ap.add_argument("--scale", type=int, default=None, help="Vergroesserung (Standard: Video 4, Bilder 2)")
    ap.add_argument("--wav", help="Ton als WAV")
    ap.add_argument("--mp4", help="Video mit Ton")
    ap.add_argument("--watch", default="", help="Symbole (aus build/<name>.sym), deren 16-Bit-Wert je Bild notiert wird")
    args = ap.parse_args()

    tape = args.name if args.name.endswith(".tap") else os.path.join(ROOT, "web", "tapes", args.name + ".tap")
    name = os.path.splitext(os.path.basename(tape))[0]
    times = []
    for part in filter(None, args.at.split(",")):
        if ":" in part:
            span, step = part.split(":")
            a, b = map(float, span.split("-"))
            times += list(np.arange(a, b + 1e-9, float(step)))
        else:
            times.append(float(part))
    seconds = args.seconds if args.seconds else (max(times) + 0.04 if times else 10)

    syms = read_symbols(name)
    watched = [s for s in args.watch.split(",") if s]
    for s in watched:
        if s not in syms:
            raise SystemExit(f"Symbol {s} fehlt in build/{name}.sym")
    watch = (lambda m: tuple(m[syms[s]] + 256 * m[syms[s] + 1] for s in watched)) if watched else None

    machine = Machine(tape)
    machine.run(int(round(seconds * FPS)), watch)
    print(f"{len(machine.frames)} Bilder ({len(machine.frames) / FPS:.2f} s), "
          f"{len(machine.speaker)} Lautsprecher-Wechsel")
    if watched:
        # Jede Aenderung des ersten Symbols melden, dazu die uebrigen als Stand und Zuwachs
        prev, mark = None, None
        rows = [f[3] for f in machine.frames] + [None]
        for k, row in enumerate(rows):
            if row is None or prev is None or row[0] != prev[0]:
                if mark is not None:
                    k0, r0 = mark
                    last = rows[k - 1]
                    extra = "  ".join(f"{s}: +{(b - a) % 65536}" for s, a, b in zip(watched[1:], r0[1:], last[1:]))
                    print(f"  {k0 / FPS:7.2f} s  {watched[0]}={r0[0]:<3} {k - k0:5} Bilder  {extra}")
                mark = (k, row)
            prev = row

    if args.sheet and times:
        write_sheet(machine, args.sheet, times, args.cols, args.scale or 1)
        print(args.sheet)
    if args.png and times:
        for t in times:
            k = min(int(round(t * FPS)), len(machine.frames) - 1)
            path = args.png if len(times) == 1 else args.png.replace(".png", f"-{t:07.2f}.png")
            Image.fromarray(machine.rgb(k, args.scale or 2)).save(path)
            print(path)
    wav = args.wav
    if args.mp4 and not wav:
        wav = os.path.join(ROOT, "build", name + ".wav")
    if wav:
        write_wav(wav, machine.audio()[args.skip * (RATE // FPS):])
        print(wav)
    if args.mp4:
        os.makedirs(os.path.dirname(os.path.abspath(args.mp4)), exist_ok=True)
        write_mp4(machine, args.mp4, args.scale or 4, wav, args.skip)
        print(args.mp4, f"{os.path.getsize(args.mp4) / 1e6:.1f} MB")
    return machine


if __name__ == "__main__":
    main()
