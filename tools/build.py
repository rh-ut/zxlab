#!/usr/bin/env python3
"""zxlab build: src/*.bas and src/*.asm -> web/tapes/*.tap and the program list.

  build.py              build every tape that is older than its sources
  build.py NAME ...     build these programs now, whether they changed or not
  build.py --manifest   only rewrite the program list (web/tapes/index.json)
  build.py --clean      remove everything that was built

Runs the same way on Linux, macOS and Windows; `make` is only a shortcut to it.
BASIC is converted by tools/bas2tap.py, assembler by sjasmplus (tools/bin/, fetched
by setup). Where Node.js is installed, BASIC first goes through the same syntax check
as in the page. Listing and symbols of assembler programs land in build/.

A tape is written to a temporary file first: if a build fails, the last good tape stays.
Messages are English or, with ZXLAB_LANG=de, German.
"""
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import bas2tap  # noqa: E402
import manifest  # noqa: E402

SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "web", "tapes")
BUILD = os.path.join(ROOT, "build")
EXE = ".exe" if os.name == "nt" else ""
SJASMPLUS = os.path.join(ROOT, "tools", "bin", "sjasmplus" + EXE)
INCLUDE = re.compile(r"""^\s*(?:INCLUDE|INCBIN|BINARY|INSERT)\s+["'<]([^"'>]+)["'>]""", re.I | re.M)


def english():
    return not os.environ.get("ZXLAB_LANG", "en").lower().startswith("de")


def say(german, english_text):
    return english_text if english() else german


class BuildError(Exception):
    pass


def venv_python():
    """The Python of the optional development environment (setup --dev), or None."""
    for parts in (("bin", "python"), ("Scripts", "python.exe")):
        path = os.path.join(ROOT, "tools", "venv", *parts)
        if os.path.exists(path):
            return path
    return None


def run(cmd):
    """Runs a tool in the project folder. Returns (exit code, its output as text)."""
    done = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return done.returncode, done.stdout.decode("utf-8", "replace").replace("\r\n", "\n").strip()


def sources():
    """{name: extension} for every program in src/. A name may exist only once."""
    found = {}
    for fn in sorted(os.listdir(SRC)):
        name, ext = os.path.splitext(fn)
        if ext not in (".bas", ".asm") or not os.path.isfile(os.path.join(SRC, fn)):
            continue
        if name in found:
            raise BuildError(say(f"{name}.bas und {name}.asm: jeder Name darf nur einmal vorkommen.",
                                 f"{name}.bas and {name}.asm: each name may exist only once."))
        found[name] = ext
    return found


def asm_files(path, seen=None):
    """An assembler source and everything it includes, recursively."""
    seen = set() if seen is None else seen
    path = os.path.normpath(path)
    if path in seen or not os.path.isfile(path):
        return seen
    seen.add(path)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return seen
    for ref in INCLUDE.findall(text):
        for base in (os.path.dirname(path), SRC, ROOT):
            if os.path.isfile(os.path.join(base, ref)):
                asm_files(os.path.join(base, ref), seen)
                break
    return seen


def newer(target, deps):
    """Is one of deps newer than target, or target missing?"""
    if not os.path.exists(target):
        return True
    stamp = os.path.getmtime(target)
    return any(os.path.exists(d) and os.path.getmtime(d) > stamp for d in deps)


def dependencies(name, ext):
    if ext == ".bas":
        return [os.path.join(SRC, name + ".bas"), os.path.join(ROOT, "tools", "bas2tap.py")]
    return sorted(asm_files(os.path.join(SRC, name + ".asm")))


def replace(tmp, target):
    """Moves the finished file into place. On Windows this fails for a moment while the
    server is just sending the old tape; manifest.patiently tries again."""
    manifest.patiently(os.replace, tmp, target)


def build_bas(name):
    source = os.path.join(SRC, name + ".bas")
    node = shutil.which("node")
    if node:                                   # the same syntax check as in the page
        code, output = run([node, "tools/bascheck.mjs", "src/" + name + ".bas"])
        if code != 0:
            raise BuildError(output)
    with open(source, "rb") as f:
        data = f.read()
    warnings = []
    try:
        tap = bas2tap.convert(data, name, 1, warn=warnings.append)
    except bas2tap.BasError as e:
        raise BuildError(f"src/{name}.bas: {e}")
    for w in warnings:
        print(f"src/{name}.bas: {w}", file=sys.stderr)
    tmp = os.path.join(OUT, name + ".tap.tmp")
    with open(tmp, "wb") as f:
        f.write(tap)
    replace(tmp, os.path.join(OUT, name + ".tap"))


def build_asm(name):
    if not os.path.exists(SJASMPLUS):
        raise BuildError(say("Der Assembler fehlt (tools/bin/sjasmplus): bitte zuerst das Setup ausfuehren.",
                             "The assembler is missing (tools/bin/sjasmplus): please run the setup first."))
    # Relative paths with forward slashes on every system: sjasmplus reads a backslash
    # inside the quoted file name as the start of an escape sequence.
    tmp = f"web/tapes/{name}.tap.tmp"
    code, output = run([SJASMPLUS, "--nologo", "--msg=war", "--fullpath", "--inc=src",
                        f'-DTAPFILE="{tmp}"', f"--lst=build/{name}.lst", f"--sym=build/{name}.sym",
                        f"src/{name}.asm"])
    if code != 0 or not os.path.exists(os.path.join(ROOT, tmp)):
        if os.path.exists(os.path.join(ROOT, tmp)):
            os.remove(os.path.join(ROOT, tmp))
        raise BuildError(output or say(f"src/{name}.asm: Es ist keine Kassette entstanden (fehlt MAKE_TAPE am Ende?).",
                                       f"src/{name}.asm: no tape was written (is MAKE_TAPE missing at the end?)."))
    if output:
        print(output, file=sys.stderr)
    replace(os.path.join(ROOT, tmp), os.path.join(OUT, name + ".tap"))


def demo_assets():
    """The generated data of the ut26 intro (logo, font, texts, tunes). Only rebuilt where the
    development environment with Pillow exists; otherwise the files that come with the project stand.
    Never on Windows: Pillow measures a few glyphs one pixel differently there (its Windows build
    lacks the Raqm text layout), so the data would differ from what the project ships. To make
    them there anyway, start tools/ut26_assets.py by hand."""
    if os.name == "nt":
        return
    python = venv_python()
    generator = os.path.join(ROOT, "tools", "ut26_assets.py")
    folder = os.path.join(ROOT, "assets", "ut26")
    if not python or not os.path.exists(generator) or not os.path.isdir(folder):
        return
    deps = [generator] + [os.path.join(folder, fn) for fn in os.listdir(folder)]
    targets = [os.path.join(SRC, "ut26", f"assets_{lang}.inc") for lang in ("de", "en")]
    if any(newer(t, deps) for t in targets):
        code, output = run([python, generator])
        if code != 0:
            raise BuildError(output)


def clean():
    for folder in (BUILD, OUT):
        shutil.rmtree(folder, ignore_errors=True)


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    if "--clean" in argv:
        clean()
        return 0
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(BUILD, exist_ok=True)
    wanted = [a for a in argv if not a.startswith("-")]
    failed = False
    try:
        found = sources()
        if "--manifest" not in argv:
            demo_assets()
            for name in wanted:
                if name not in found:
                    raise BuildError(say(f"src/{name}.bas oder src/{name}.asm gibt es nicht.",
                                         f"There is no src/{name}.bas or src/{name}.asm."))
            for name in wanted or sorted(found):
                ext = found[name]
                target = os.path.join(OUT, name + ".tap")
                if not wanted and not newer(target, dependencies(name, ext)):
                    continue
                try:
                    (build_bas if ext == ".bas" else build_asm)(name)
                    print(f"{name}.tap", flush=True)
                except BuildError as e:
                    print(e, file=sys.stderr)
                    failed = True
    except BuildError as e:
        print(e, file=sys.stderr)
        failed = True
    try:
        manifest.main()
    except SystemExit as e:
        if e.code not in (None, 0):
            print(e.code, file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
