#!/usr/bin/env bash
# Install MicroPython's standard-library type stubs into typings/ for the editor (gitignored).
# stubs/ (committed) holds the vex module and the firmware's frozen modules.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MPY_STUBS="micropython-unix-stubs==1.29.0.post1"  # matches the firmware's MicroPython v1.29.0

uv pip install -q --target "$ROOT/typings" --exclude-newer "1 week" "$MPY_STUBS"
echo ">> stubs installed in typings/"
