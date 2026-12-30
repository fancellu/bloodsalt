#!/bin/sh
# The inner loop: builds the driver, then runs both W3C suites. The unit tests and the command line program, which need
# nothing from that build, run at the same time. Arguments go to both suites, for example: sh tools/dev.sh --save
cd "$(dirname "$0")/.." || exit 1
mkdir -p build suite/out
t0=$(date +%s)
{ blood test > suite/out/unit.log 2>&1; echo "unit tests: $(($(date +%s) - t0)) s" >> suite/out/unit.log; } &
{ sh tools/build.sh > suite/out/cli.log 2>&1 || echo failed >> suite/out/cli.log; } &
if ! blood build suite.main --lto thin -o build/suite.exe > suite/out/build.log 2>&1; then
  head -60 suite/out/build.log
  wait
  exit 1
fi
python tools/stack.py build/suite.exe 1024
echo "build: $(($(date +%s) - t0)) s"
python tools/suite.py qt3 "$@" > suite/out/qt3.log 2>&1 &
python tools/suite.py xslt "$@" > suite/out/xslt.log 2>&1 &
wait
tail -4 suite/out/unit.log
grep -v "^ok" suite/out/cli.log | head -30
cat suite/out/qt3.log suite/out/xslt.log
echo "all: $(($(date +%s) - t0)) s"
