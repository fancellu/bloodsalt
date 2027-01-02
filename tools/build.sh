#!/bin/sh
# Builds the command line program: build/bloodsalt (bloodsalt.exe on Windows). `bloodpath` or `bloodquery` as the first word builds one of
# the smaller ones instead: for XPath alone, or for XQuery and XPath.
# `--target linux-x64` or `--target musl` makes one for Linux on any system.
cd "$(dirname "$0")/.." || exit 1
name=bloodsalt entry=bloodsalt.main
if [ "$1" = bloodpath ] || [ "$1" = bloodquery ]; then
  name=$1 entry=bloodsalt.$1.main
  shift
  if [ $# -gt 0 ]; then exec python tools/cross.py "$entry" "$@"; fi
fi
if [ $# -gt 0 ]; then exec python tools/cross.py "$@"; fi
mkdir -p build
exe=
case "$(uname -s)" in MINGW* | MSYS* | CYGWIN*) exe=.exe ;; esac
blood build "$entry" --lto thin -o "build/$name$exe"
