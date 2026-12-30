#!/bin/sh
# Builds the command line program: build/bloodsalt (bloodsalt.exe on Windows, where it also gets a bigger stack).
cd "$(dirname "$0")/.." || exit 1
mkdir -p build
case "$(uname -s)" in
MINGW* | MSYS* | CYGWIN*) blood build bloodsalt.main --lto thin -o build/bloodsalt.exe && blood run stack.main -- build/bloodsalt.exe 1024 ;;
*) blood build bloodsalt.main --lto thin -o build/bloodsalt ;;
esac
