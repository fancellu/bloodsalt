#!/bin/sh
# Builds the command line program: build/bloodsalt (bloodsalt.exe on Windows). `--target linux-x64` or `--target musl` makes one for
# Linux on any system.
cd "$(dirname "$0")/.." || exit 1
if [ $# -gt 0 ]; then exec python tools/cross.py "$@"; fi
mkdir -p build
exe=
case "$(uname -s)" in MINGW* | MSYS* | CYGWIN*) exe=.exe ;; esac
blood build bloodsalt.main --lto thin -o "build/bloodsalt$exe"
