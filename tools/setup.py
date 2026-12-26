#!/usr/bin/env python3
"""zxlab setup: fetches the third-party parts that are deliberately NOT part of this
repository, each from its original source, at a pinned version and with a checksum:

  JSSpeccy 3.2   emulator (GPL-3.0); its release bundles the Spectrum ROM images
  sjasmplus      Z80 assembler (BSD-3-Clause): on Windows the program from its official
                 release, elsewhere built from its source

Then it builds the demo tapes.

  Linux, macOS:   ./setup.sh [--dev]
  Windows:        setup.cmd [--dev]
  anywhere:       python tools/setup.py [--dev]

--dev additionally sets up what the tests and the film and screenshot tools need:
a Python environment in tools/venv (SkoolKit, numpy, Pillow, ffmpeg), Playwright
(needs Node.js 20 or newer) and, except on Windows, zmakebas as the reference for
tests/convtest.py (public domain, built from source with tools/patches).

Needs Python 3.8 or newer. On Linux and macOS also make and a C++ compiler
(for --dev: a C compiler and patch as well). On Windows nothing else.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WINDOWS = os.name == "nt"
EXE = ".exe" if WINDOWS else ""

JSSPECCY_URL = "https://github.com/gasman/jsspeccy3/releases/download/v3.2/jsspeccy-3.2.zip"
JSSPECCY_SHA = "5434b5565da96a05089491f722c8fbcd8b3b70ab0277746309d2ee1db1fdbcb9"
SJASMPLUS_URL = "https://github.com/z00m128/sjasmplus/releases/download/v1.24.1/sjasmplus-1.24.1-src.tar.xz"
SJASMPLUS_SHA = "d7788d5cfc53170813c0639c68951cba73348209d36ca993e3a6f38be61d356d"
SJASMPLUS_WIN_URL = "https://github.com/z00m128/sjasmplus/releases/download/v1.24.1/sjasmplus-1.24.1.win.zip"
SJASMPLUS_WIN_SHA = "00e8daabdc27903229d9cfe894e3efed371190cbf0348de0553ba291fdbcc2e4"
ZMAKEBAS_COMMIT = "667090faf392e0083bbcf238084dcdd996957285"
ZMAKEBAS_URL = "https://github.com/z00m128/zmakebas/archive/" + ZMAKEBAS_COMMIT + ".tar.gz"
ZMAKEBAS_C_SHA = "64f46fc610c40a90dbb9f103180262e15d10724c6d2ec38a340dca85aea9d1a9"   # zmakebas.c before patching


def path(*parts):
    return os.path.join(ROOT, *parts)


def say(text):
    print("\n== " + text, flush=True)


def die(text):
    sys.exit("setup: " + text)


def need(*tools):
    """Stops with a clear message if none of the given programs is installed."""
    if not any(shutil.which(t) for t in tools):
        die("missing tool: " + " or ".join(tools))


def fetch(url, target):
    """Downloads url to target unless it is there already."""
    if os.path.exists(target) and os.path.getsize(target) > 0:
        return
    part = target + ".part"
    try:
        with urllib.request.urlopen(url, timeout=120) as response, open(part, "wb") as f:
            shutil.copyfileobj(response, f)
    except Exception as error:                   # e.g. a Python without certificates: let curl try
        curl = shutil.which("curl")
        if not curl or subprocess.run([curl, "-fsSL", "--retry", "2", "-o", part, url]).returncode != 0:
            die(f"download failed: {url}\n       ({error})")
    os.replace(part, target)


def check(target, expected):
    digest = hashlib.sha256()
    with open(target, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        die(f"checksum mismatch for {os.path.relpath(target, ROOT)} - not using it")


def fresh(folder):
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)


def unpack_tar(archive, folder):
    """Unpacks a source archive into folder, without the archive's own top folder."""
    fresh(folder)
    base = os.path.realpath(folder)
    with tarfile.open(archive) as tar:
        for member in tar.getmembers():
            parts = member.name.split("/")[1:]
            if not parts or not (member.isfile() or member.isdir()):
                continue
            target = os.path.realpath(os.path.join(base, *parts))
            if target != base and not target.startswith(base + os.sep):
                die("unexpected path in " + os.path.basename(archive))
            if member.isdir():
                os.makedirs(target, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with tar.extractfile(member) as source, open(target, "wb") as f:
                shutil.copyfileobj(source, f)
            os.chmod(target, 0o755 if member.mode & 0o100 else 0o644)


def make(folder, log, jobs=1):
    with open(log, "wb") as f:
        done = subprocess.run(["make", "-C", folder, f"-j{jobs}"], stdout=f, stderr=subprocess.STDOUT)
    if done.returncode != 0:
        die(f"building {os.path.basename(folder)} failed, see {os.path.relpath(log, ROOT)}")


def jsspeccy():
    say("JSSpeccy 3.2 (emulator, GPL-3.0)")
    archive = path("vendor", "dl", "jsspeccy-3.2.zip")
    fetch(JSSPECCY_URL, archive)
    check(archive, JSSPECCY_SHA)
    unpacked = path("vendor", "jsspeccy-3.2")
    fresh(unpacked)
    with zipfile.ZipFile(archive) as z:
        z.extractall(unpacked, [n for n in z.namelist()
                                if not n.startswith("__MACOSX/") and not n.endswith(".DS_Store")])
    web = path("web", "jsspeccy")
    shutil.rmtree(web, ignore_errors=True)
    shutil.copytree(os.path.join(unpacked, "jsspeccy"), web)
    for fn in os.listdir(web):
        if fn.endswith(".map"):
            os.remove(os.path.join(web, fn))
    shutil.copy(os.path.join(unpacked, "COPYING"), os.path.join(web, "COPYING"))
    shutil.copy(os.path.join(unpacked, "favicon.ico"), path("web", "favicon.ico"))
    # Work around a bug in JSSpeccy 3.2's snapshot reader that breaks instant tape loading
    # (one padding byte in each of its loader snapshots, see the tool for the details)
    if subprocess.run([sys.executable, path("tools", "jsspeccy_fix.py")]).returncode != 0:
        die("tools/jsspeccy_fix.py failed")


def sjasmplus():
    say("sjasmplus 1.24.1 (Z80 assembler, BSD-3-Clause)")
    program = path("tools", "bin", "sjasmplus" + EXE)
    if not os.path.exists(program):
        if WINDOWS:
            archive = path("vendor", "dl", "sjasmplus-win.zip")
            fetch(SJASMPLUS_WIN_URL, archive)
            check(archive, SJASMPLUS_WIN_SHA)
            with zipfile.ZipFile(archive) as z:
                inside = [n for n in z.namelist() if n.endswith("/sjasmplus.exe")]
                if len(inside) != 1:
                    die("sjasmplus.exe not found in the release archive")
                with z.open(inside[0]) as source, open(program, "wb") as f:
                    shutil.copyfileobj(source, f)
        else:
            need("make")
            need("c++", "g++", "clang++")
            archive = path("vendor", "dl", "sjasmplus-src.tar.xz")
            fetch(SJASMPLUS_URL, archive)
            check(archive, SJASMPLUS_SHA)
            unpack_tar(archive, path("vendor", "sjasmplus"))
            make(path("vendor", "sjasmplus"), path("vendor", "sjasmplus-build.log"), os.cpu_count() or 2)
            shutil.copy(path("vendor", "sjasmplus", "sjasmplus"), program)
            os.chmod(program, 0o755)
    done = subprocess.run([program, "--version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    lines = done.stdout.decode("utf-8", "replace").strip().splitlines()
    print(lines[0] if lines else "sjasmplus ready")


def zmakebas():
    say("zmakebas (reference for tests/convtest.py, public domain) with the zxlab patch")
    if WINDOWS:
        print("skipped on Windows: it would need a C compiler, and only tests/convtest.py uses it")
        return
    program = path("tools", "bin", "zmakebas")
    if not os.path.exists(program):
        need("make")
        need("cc", "gcc", "clang")
        need("patch")
        archive = path("vendor", "dl", "zmakebas.tar.gz")
        fetch(ZMAKEBAS_URL, archive)
        unpack_tar(archive, path("vendor", "zmakebas"))
        check(path("vendor", "zmakebas", "zmakebas.c"), ZMAKEBAS_C_SHA)
        with open(path("tools", "patches", "zmakebas-zxlab.patch"), "rb") as f:
            if subprocess.run(["patch", "-s", "-p1", "-d", path("vendor", "zmakebas")], stdin=f).returncode != 0:
                die("the patch for zmakebas does not apply")
        make(path("vendor", "zmakebas"), path("vendor", "zmakebas-build.log"))
        shutil.copy(path("vendor", "zmakebas", "zmakebas"), program)
        os.chmod(program, 0o755)
    print("zmakebas ready")


def venv():
    say("Python environment: SkoolKit (ROM tests), numpy, Pillow, ffmpeg (film tool)")
    python = path("tools", "venv", "Scripts", "python.exe") if WINDOWS else path("tools", "venv", "bin", "python")
    if not os.path.exists(python):
        if subprocess.run([sys.executable, "-m", "venv", path("tools", "venv")]).returncode != 0:
            die("could not create tools/venv (on Debian and Ubuntu: install python3-venv)")
    packages = ["skoolkit", "numpy", "pillow", "imageio-ffmpeg"]
    if subprocess.run([python, "-m", "pip", "install", "-q"] + packages).returncode != 0:
        die("installing the Python packages failed")


def playwright():
    # Playwright needs Node.js 20 or newer; without it only tools/shot.mjs is unavailable
    node, npm = shutil.which("node"), shutil.which("npm")
    recent = node and npm and subprocess.run(
        [node, "-e", "process.exit(Number(process.versions.node.split('.')[0]) >= 20 ? 0 : 1)"]).returncode == 0
    if not recent:
        print("Node.js 20+ with npm not found: skipping Playwright (only needed for tools/shot.mjs)")
        return
    say("Playwright (screenshots with tools/shot.mjs)")
    # npm and npx are batch files on Windows, which only the shell can start
    for command in ("npm install --silent", "npx --yes playwright-core install chromium-headless-shell"):
        if subprocess.run(command, shell=True, cwd=path("tools")).returncode != 0:
            print("Playwright could not be installed: tools/shot.mjs will not work, everything else does")
            return


def main(argv):
    unknown = [a for a in argv if a != "--dev"]
    if unknown:
        sys.exit(__doc__)
    if sys.version_info < (3, 8):
        die("Python 3.8 or newer is needed")
    os.makedirs(path("vendor", "dl"), exist_ok=True)
    os.makedirs(path("tools", "bin"), exist_ok=True)
    jsspeccy()
    sjasmplus()
    if "--dev" in argv:
        zmakebas()
        venv()
        playwright()
    say("Building the tapes")
    if subprocess.run([sys.executable, path("tools", "build.py")]).returncode != 0:
        die("building the tapes failed")
    start = "serve.cmd" if WINDOWS else "make serve"
    print(f"""
Done. Start the page with

    {start}          # http://127.0.0.1:8040/

and pick a program on the right. Click into the Spectrum screen first: browsers only
play sound after a click.""")


if __name__ == "__main__":
    main(sys.argv[1:])
