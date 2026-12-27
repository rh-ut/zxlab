#!/usr/bin/env bash
# zxlab for Linux and macOS - the one file to start:  ./start.sh
#
# It checks what is missing (Python 3, and for the first start make and a C++ compiler)
# and says how to install it on this system, fetches the emulator and builds the assembler
# the first time, builds the tapes on every later start, then starts the server and opens
# the page in the browser. If the server is running already, it builds and only opens the
# page. On Windows: start.cmd.
#
#   ./start.sh [port] [host]      default: 8040 on 127.0.0.1
#
# Uses nothing but the shell itself until Python is found.
case "$0" in */*) cd "${0%/*}" || exit 1 ;; esac

have() { command -v "$1" >/dev/null 2>&1; }

ready=1
[ -f web/jsspeccy/jsspeccy.js ] || ready=
[ -x tools/bin/sjasmplus ] || ready=
[ -f web/tapes/index.json ] || ready=

# What is missing? Python always; make and a C++ compiler only once, to build the assembler.
missing=
case "${OSTYPE:-}" in darwin*) mac=1 ;; *) mac= ;; esac
if [ -n "$mac" ] && ! xcode-select -p >/dev/null 2>&1; then
  # Without Apple's command line tools the python3, make and c++ of macOS are only
  # placeholders that open an installer window: do not start them to find out.
  missing="python3"
  [ -n "$ready" ] || missing="python3 make c++"
else
  if ! have python3 || ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' 2>/dev/null; then
    missing="python3"
  fi
  if [ -z "$ready" ]; then
    have make || missing="$missing make"
    have c++ || have g++ || have clang++ || missing="$missing c++"
  fi
fi

# The names of the packages for python3, make and the compiler differ between systems
packages() {
  out=
  for item in $missing; do
    case "$item" in
      python3) out="$out $1" ;;
      make) out="$out $2" ;;
      c++) out="$out $3" ;;
    esac
  done
  echo "${out# }"
}

if [ -n "$missing" ]; then
  echo "zxlab cannot start yet. Missing on this computer:"
  for item in $missing; do
    case "$item" in
      python3) echo "  - Python 3 (3.8 or newer)" ;;
      make) echo "  - make (needed once, to build the assembler)" ;;
      c++) echo "  - a C++ compiler (needed once, to build the assembler)" ;;
    esac
  done
  family=
  [ -r /etc/os-release ] && family=$(. /etc/os-release 2>/dev/null; echo " ${ID:-} ${ID_LIKE:-} ")
  command=
  if [ -n "$mac" ]; then
    command="xcode-select --install"
    note="(Apple's command line tools: they bring Python 3, make and the compiler)"
  else
    note=
    case "$family" in
      *" debian "*|*" ubuntu "*) command="sudo apt install $(packages python3 make g++)" ;;
      *" fedora "*|*" rhel "*|*" centos "*) command="sudo dnf install $(packages python3 make gcc-c++)" ;;
      *" arch "*) command="sudo pacman -S $(packages python make gcc)" ;;
      *" suse "*|*" opensuse "*) command="sudo zypper install $(packages python3 make gcc-c++)" ;;
      *" alpine "*) command="sudo apk add $(packages python3 make g++)" ;;
    esac
  fi
  echo
  if [ -n "$command" ]; then
    echo "Install it with"
    echo
    echo "    $command"
    [ -z "$note" ] || echo "    $note"
    echo
    echo "then start this file again."
  else
    echo "Install it with the package manager of your system, then start this file again."
  fi
  exit 1
fi

if [ -z "$ready" ]; then
  echo "First start: fetching the emulator and building the assembler. This takes a moment"
  echo "and needs the internet."
  if ! python3 tools/setup.py; then
    echo
    echo "The setup did not finish. The lines above say why."
    exit 1
  fi
else
  # The sources may be newer than the tapes (after an update): build before the page opens.
  # A program that does not build must not keep the page from starting.
  if ! python3 tools/build.py; then
    echo
    echo "Not every program could be built. The lines above say why."
    echo "The page starts anyway."
  fi
fi

echo
echo "Starting zxlab. While the server runs here, leave this terminal open;"
echo "Ctrl+C stops it."
echo
exec python3 tools/serve.py --open "$@"
