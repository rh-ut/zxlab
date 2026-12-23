#!/usr/bin/env python3
"""zxlab-Server: liefert web/ aus und nimmt BASIC aus der Mini-IDE entgegen.

  GET /api/source/<name>.bas|.asm   Quelltext aus src/
  PUT /api/source/<name>.bas        speichern und in eine .tap umwandeln
                                    -> JSON {ok, saved, log}

Schreiben geht nur fuer BASIC: zmakebas wandelt blossen Text um. Der Assembler
koennte per INCBIN beliebige Dateien des Rechners in eine Kassette packen, deshalb
sind .asm-Quellen ueber die Seite nur lesbar.

Aufruf: serve.py [port] [host]   (Standard: 8040 auf 127.0.0.1)
"""
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
SRC = os.path.join(ROOT, "src")

# Programmname: hoechstens 10 Zeichen (auf die Kassette kommen davon die ersten 7, siehe Makefile)
SOURCE_URL = re.compile(r"^/api/source/([a-z][a-z0-9_]{0,9})\.(bas|asm)$")
MAX_SOURCE = 64 * 1024
BUILD_LOCK = threading.Lock()


def unprintable(text):
    """Erstes Zeichen, das der Spectrum nicht kennt: (Textzeile, Zeichen) oder None."""
    for number, line in enumerate(text.split("\n"), 1):
        for ch in line:
            if not (32 <= ord(ch) <= 126 or ch == "\t"):
                return number, ch
    return None


def build(name):
    """Baut eine Kassette und danach die Programmliste. Liefert (ok, Meldungen)."""
    steps = (
        ["make", "-s", "--no-print-directory", f"web/tapes/{name}.tap"],
        [sys.executable, "tools/manifest.py"],
    )
    for cmd in steps:
        try:
            done = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired:
            return False, "Der Build hat zu lange gedauert und wurde abgebrochen."
        if done.returncode != 0:
            lines = (done.stdout + done.stderr).splitlines()
            return False, "\n".join(l for l in lines if not l.startswith("make:")).strip()
    return True, ""


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".wasm": "application/wasm",   # noetig fuer WebAssembly.instantiateStreaming
        ".mjs": "text/javascript",
        ".tap": "application/octet-stream",
        ".szx": "application/octet-stream",
        ".rom": "application/octet-stream",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_request(self, code="-", size="-"):
        # Die Seite fragt alle zwei Sekunden die Programmliste ab: nur
        # Schreibzugriffe und Fehler ins Protokoll.
        if self.command != "GET" or (isinstance(code, int) and code >= 400):
            super().log_request(code, size)

    def reply(self, status, body, content_type):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def reply_json(self, status, **payload):
        self.reply(status, json.dumps(payload), "application/json")

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if not path.startswith("/api/"):
            return super().do_GET()
        match = SOURCE_URL.match(path)
        if not match:
            return self.reply(404, "unbekannt\n", "text/plain; charset=utf-8")
        try:
            with open(os.path.join(SRC, f"{match[1]}.{match[2]}"), encoding="utf-8") as f:
                text = f.read()
        except FileNotFoundError:
            return self.reply(404, "nicht gefunden\n", "text/plain; charset=utf-8")
        self.reply(200, text, "text/plain; charset=utf-8")

    def do_PUT(self):
        def refuse(status, message):
            self.reply_json(status, ok=False, saved=False, log=message)

        match = SOURCE_URL.match(self.path)
        if not match:
            return refuse(404, "Ungueltiger Programmname.")
        name, ext = match[1], match[2]
        if ext != "bas":
            return refuse(403, "Ueber die Seite lassen sich nur BASIC-Programme speichern.")
        # Nur die eigene Seite darf schreiben, keine fremde Website im selben Browser.
        if self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none"):
            return refuse(403, "Anfrage von einer fremden Seite abgelehnt.")
        if os.path.exists(os.path.join(SRC, name + ".asm")):
            return refuse(409, f"{name} gibt es schon als Assembler-Programm.")
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return refuse(411, "Content-Length fehlt.")
        if not 0 <= length <= MAX_SOURCE:
            return refuse(413, "Das Programm ist zu gross (mehr als 64 KB).")
        try:
            text = self.rfile.read(length).decode("utf-8")
        except UnicodeDecodeError:
            return refuse(400, "Der Text ist kein gueltiges UTF-8.")
        # Leerzeichen am Zeilenende weg: eine Zeile nur aus Leerzeichen
        # haelt zmakebas sonst fuer eine Zeile ohne Zeilennummer.
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        text = "\n".join(line.rstrip() for line in lines).rstrip("\n") + "\n"

        with BUILD_LOCK:
            target = os.path.join(SRC, name + ".bas")
            tmp = os.path.join(SRC, f".{name}.bas.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(tmp, target)
            bad = unprintable(text)
            if bad:
                ok, log = False, (
                    f"Textzeile {bad[0]}: Das Zeichen {bad[1]!r} gibt es auf dem Spectrum nicht.\n"
                    "Umlaute bitte als ae, oe, ue schreiben."
                )
            else:
                ok, log = build(name)
        self.reply_json(200, ok=ok, saved=True, log=log)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8040
    host = sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1"
    handler = functools.partial(Handler, directory=WEB)
    with http.server.ThreadingHTTPServer((host, port), handler) as httpd:
        print(f"zxlab: http://{host}:{port}/  ({WEB})", flush=True)
        httpd.serve_forever()


if __name__ == "__main__":
    main()
