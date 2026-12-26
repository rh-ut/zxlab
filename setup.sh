#!/usr/bin/env bash
# zxlab setup for Linux and macOS (on Windows: setup.cmd).
#
#   ./setup.sh          emulator + assembler, then builds the demo tapes
#   ./setup.sh --dev    additionally what the tests, the film tool and the screenshots need
#
# The work is done by tools/setup.py; see there for what is fetched and from where.
set -e
cd "$(dirname "$0")"
command -v python3 >/dev/null || { echo "setup: python3 is missing" >&2; exit 1; }
exec python3 tools/setup.py "$@"
