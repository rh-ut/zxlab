#!/usr/bin/env python3
"""zxlab-Server: liefert web/ aus und nimmt BASIC aus der Mini-IDE entgegen.

  GET    /api/source/<name>.bas|.asm   Quelltext aus src/
  PUT    /api/source/<name>.bas        speichern und in eine .tap umwandeln
                                       -> JSON {ok, saved, log}
  DELETE /api/source/<name>.bas|.asm   Programm aus der Liste nehmen: die Quelle
                                       wandert nach trash/, die Kassette wird entfernt
                                       -> JSON {ok, log, trash}

Meldungen kommen englisch oder, mit dem Kopf "X-Zxlab-Lang: de", deutsch.

Schreiben geht nur fuer BASIC: der Umwandler (tools/bas2tap.py) liest blossen Text.
Der Assembler koennte per INCBIN beliebige Dateien des Rechners in eine Kassette
packen, deshalb sind .asm-Quellen ueber die Seite nur lesbar.

Laeuft unter Linux, macOS und Windows; gebaut wird mit tools/build.py.

Aufruf: serve.py [port] [host] [--open]   (Standard: 8040 auf 127.0.0.1;
        --open zeigt die Seite gleich im Browser)
"""
import functools
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from manifest import patiently  # noqa: E402  (Dateioperationen, die unter Windows kurz blockiert sein koennen)
WEB = os.path.join(ROOT, "web")
SRC = os.path.join(ROOT, "src")
TRASH = os.path.join(ROOT, "trash")

# Name wie auf der Kassette: hoechstens 10 Zeichen
SOURCE_URL = re.compile(r"^/api/source/([a-z][a-z0-9_]{0,9})\.(bas|asm)$")
# Geraetenamen von Windows: als Dateiname dort nicht benutzbar. Ueberall abgelehnt,
# damit ein Projekt auf jedem System dasselbe Verhalten zeigt.
RESERVED = {"con", "prn", "aux", "nul"} | {f"{p}{n}" for p in ("com", "lpt") for n in range(10)}
MAX_SOURCE = 64 * 1024
BUILD_LOCK = threading.Lock()


def unprintable(text):
    """Erstes Zeichen, das der Spectrum nicht kennt: (Textzeile, Zeichen) oder None."""
    for number, line in enumerate(text.split("\n"), 1):
        for ch in line:
            if not (32 <= ord(ch) <= 126 or ch == "\t"):
                return number, ch
    return None


def build(name, lang="en"):
    """Baut eine Kassette (name) und danach die Programmliste. Liefert (ok, Meldungen)."""
    cmd = [sys.executable, os.path.join(ROOT, "tools", "build.py"), name or "--manifest"]
    # ZXLAB_LANG: Sprache der Meldungen. Die Ausgabe kommt als UTF-8, auch unter Windows.
    env = dict(os.environ, ZXLAB_LANG=lang, PYTHONIOENCODING="utf-8")
    try:
        done = subprocess.run(cmd, cwd=ROOT, capture_output=True, timeout=60, env=env)
    except subprocess.TimeoutExpired:
        return False, ("The build took too long and was stopped." if lang == "en"
                       else "Der Build hat zu lange gedauert und wurde abgebrochen.")
    if done.returncode != 0:
        lines = done.stderr.decode("utf-8", "replace").replace("\r\n", "\n").splitlines()
        return False, "\n".join(l for l in lines if not l.startswith("index.json:")).strip()
    return True, ""


class Handler(http.server.SimpleHTTPRequestHandler):
    # Die Typen stehen hier ausdruecklich: Python fragt sonst das System, und unter Windows
    # liefert die Registry fuer .js mitunter text/plain. Module und Worker laedt der Browser
    # dann nicht.
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".wasm": "application/wasm",   # noetig fuer WebAssembly.instantiateStreaming
        ".mjs": "text/javascript",
        ".js": "text/javascript",
        ".html": "text/html",
        ".css": "text/css",
        ".json": "application/json",
        ".png": "image/png",
        ".ico": "image/x-icon",
        ".svg": "image/svg+xml",
        ".mp4": "video/mp4",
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
            return self.reply(404, "unknown\n", "text/plain; charset=utf-8")
        try:
            with open(os.path.join(SRC, f"{match[1]}.{match[2]}"), encoding="utf-8") as f:
                text = f.read()
        except FileNotFoundError:
            return self.reply(404, "not found\n", "text/plain; charset=utf-8")
        self.reply(200, text, "text/plain; charset=utf-8")

    def lang(self):
        return "de" if self.headers.get("X-Zxlab-Lang", "").lower().startswith("de") else "en"

    def foreign(self):
        """Nur die eigene Seite darf schreiben und loeschen, keine fremde Website im selben Browser."""
        return self.headers.get("Sec-Fetch-Site", "same-origin") not in ("same-origin", "none")

    def do_DELETE(self):
        en = self.lang() == "en"
        match = SOURCE_URL.match(self.path)
        if not match:
            return self.reply_json(404, ok=False, log="Invalid program name." if en else "Ungueltiger Programmname.")
        if self.foreign():
            return self.reply_json(403, ok=False, log="Request from a foreign site refused." if en
                                   else "Anfrage von einer fremden Seite abgelehnt.")
        name, ext = match[1], match[2]
        source = os.path.join(SRC, f"{name}.{ext}")
        with BUILD_LOCK:
            if not os.path.isfile(source):
                return self.reply_json(404, ok=False, log=f"{name}.{ext} does not exist." if en
                                       else f"{name}.{ext} gibt es nicht.")
            # Nichts geht verloren: die Quelle wandert mit Zeitstempel in den Papierkorb.
            os.makedirs(TRASH, exist_ok=True)
            kept = f"{name}.{time.strftime('%Y%m%d-%H%M%S')}.{ext}"
            patiently(os.replace, source, os.path.join(TRASH, kept))
            for leftover in (os.path.join(WEB, "tapes", name + ".tap"),
                             os.path.join(ROOT, "build", name + ".lst"),
                             os.path.join(ROOT, "build", name + ".sym")):
                if os.path.exists(leftover):
                    patiently(os.remove, leftover)
            ok, log = build(None, self.lang())
        self.reply_json(200, ok=ok, log=log, trash="trash/" + kept)

    def do_PUT(self):
        en = self.lang() == "en"

        def refuse(status, german, english):
            self.reply_json(status, ok=False, saved=False, log=english if en else german)

        match = SOURCE_URL.match(self.path)
        if not match:
            return refuse(404, "Ungueltiger Programmname.", "Invalid program name.")
        name, ext = match[1], match[2]
        if ext != "bas":
            return refuse(403, "Ueber die Seite lassen sich nur BASIC-Programme speichern.",
                          "Only BASIC programs can be saved through the page.")
        if name in RESERVED:
            return refuse(400, f"Den Namen {name} gibt es unter Windows als Geraet, bitte einen anderen waehlen.",
                          f"The name {name} is a device name on Windows, please choose another one.")
        if self.foreign():
            return refuse(403, "Anfrage von einer fremden Seite abgelehnt.", "Request from a foreign site refused.")
        if os.path.exists(os.path.join(SRC, name + ".asm")):
            return refuse(409, f"{name} gibt es schon als Assembler-Programm.",
                          f"{name} already exists as an assembler program.")
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return refuse(411, "Content-Length fehlt.", "Content-Length is missing.")
        if not 0 <= length <= MAX_SOURCE:
            return refuse(413, "Das Programm ist zu gross (mehr als 64 KB).", "The program is too large (more than 64 KB).")
        try:
            text = self.rfile.read(length).decode("utf-8")
        except UnicodeDecodeError:
            return refuse(400, "Der Text ist kein gueltiges UTF-8.", "The text is not valid UTF-8.")
        # Leerzeichen am Zeilenende weg: eine Zeile nur aus Leerzeichen
        # haelt der Umwandler sonst fuer eine Zeile ohne Zeilennummer.
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        text = "\n".join(line.rstrip() for line in lines).rstrip("\n") + "\n"

        with BUILD_LOCK:
            target = os.path.join(SRC, name + ".bas")
            tmp = os.path.join(SRC, f".{name}.bas.tmp")
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:     # LF, auch unter Windows
                f.write(text)
            patiently(os.replace, tmp, target)
            bad = unprintable(text)
            if bad and en:
                ok, log = False, (f"Text line {bad[0]}: The Spectrum has no character {bad[1]!r}.\n"
                                  "Only plain ASCII works here.")
            elif bad:
                ok, log = False, (
                    f"Textzeile {bad[0]}: Das Zeichen {bad[1]!r} gibt es auf dem Spectrum nicht.\n"
                    "Umlaute bitte als ae, oe, ue schreiben."
                )
            else:
                ok, log = build(name, self.lang())
        self.reply_json(200, ok=ok, saved=True, log=log)


class Server(http.server.ThreadingHTTPServer):
    # Unter Windows heisst SO_REUSEADDR: ein zweiter Server darf denselben Port belegen, und
    # keiner merkt es. Dort also abschalten und den Port ausdruecklich fuer sich verlangen.
    allow_reuse_address = os.name != "nt"

    def server_bind(self):
        if os.name == "nt":
            import socket
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def is_zxlab(url):
    """Antwortet unter url schon ein zxlab-Server?"""
    import urllib.request
    try:
        with urllib.request.urlopen(url + "tapes/index.json", timeout=3) as response:
            return "programs" in json.loads(response.read().decode("utf-8"))
    except (OSError, ValueError):
        return False


def open_page(url):
    """Zeigt die Seite im Browser. Ohne Desktop (Linux ueber SSH, ein Rechner ohne Bildschirm)
    wuerde Python einen Textbrowser im Terminal starten oder nichts tun: dann nur die Adresse nennen."""
    desktop = (os.name == "nt" or sys.platform == "darwin"
               or os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    if not desktop:
        print(f"zxlab: no desktop here, please open {url} in a browser yourself / "
              f"kein Desktop: {url} bitte selbst im Browser oeffnen", flush=True)
        return
    import webbrowser
    webbrowser.open(url)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    port = int(args[0]) if args else 8040
    host = args[1] if len(args) > 1 else "127.0.0.1"
    if not os.path.isdir(os.path.join(WEB, "jsspeccy")):
        sys.exit("zxlab: The emulator is missing. Please run the setup first "
                 "(start.cmd or setup.cmd on Windows, ./start.sh or ./setup.sh elsewhere).\n"
                 "zxlab: Der Emulator fehlt noch. Bitte zuerst das Setup ausfuehren "
                 "(start.cmd oder setup.cmd unter Windows, sonst ./start.sh oder ./setup.sh).")
    handler = functools.partial(Handler, directory=WEB)
    try:
        httpd = Server((host, port), handler)
    except OSError as error:
        url = f"http://{host}:{port}/"
        if "--open" in sys.argv and is_zxlab(url):
            # Ein zweiter Doppelklick: der Server laeuft schon, also nur die Seite zeigen
            print(f"zxlab: already running, opening {url}", flush=True)
            open_page(url)
            return
        sys.exit(f"zxlab: port {port} is not available / Port {port} ist nicht frei ({error}).\n"
                 f"       Is the server running already? / Laeuft der Server schon?")
    with httpd:
        url = f"http://{host}:{port}/"
        print(f"zxlab: {url}  ({WEB})", flush=True)
        if "--open" in sys.argv:
            threading.Timer(0.5, open_page, [url]).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
