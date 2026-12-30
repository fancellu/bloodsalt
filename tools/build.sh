#!/bin/sh
# Builds the command line program: build/bloodsalt (bloodsalt.exe on Windows).
cd "$(dirname "$0")/.." || exit 1
mkdir -p build
exe=
case "$(uname -s)" in MINGW* | MSYS* | CYGWIN*) exe=.exe ;; esac
blood build bloodsalt.main --lto thin -o "build/bloodsalt$exe"
