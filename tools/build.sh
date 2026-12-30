#!/bin/sh
# Builds the command line program: build/bloodsalt (bloodsalt.exe on Windows).
cd "$(dirname "$0")/.." || exit 1
mkdir -p build
exe=build/bloodsalt
case "$(uname -s)" in MINGW* | MSYS* | CYGWIN*) exe=build/bloodsalt.exe ;; esac
blood build bloodsalt.main --lto thin -o "$exe" && python tools/stack.py "$exe" 1024
