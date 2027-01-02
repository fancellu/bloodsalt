#!/bin/sh
# The inner loop: builds the driver, then runs the W3C suites: XPath, XQuery and XSLT. The unit tests and the command line programs, which need
# nothing from that build, run at the same time, and so does `blood lint`. So do the tests of examples/cellar, which has a workspace of its own. Arguments
# go to all of them, for example: sh tools/dev.sh --save
cd "$(dirname "$0")/.." || exit 1
mkdir -p build suite/out
suite=build/suite
case "$(uname -s)" in MINGW* | MSYS* | CYGWIN*) suite=build/suite.exe ;; esac
t0=$(date +%s)
{ blood test > suite/out/unit.log 2>&1; echo "unit tests: $(($(date +%s) - t0)) s" >> suite/out/unit.log; } &
{ blood lint > suite/out/lint.log 2>&1 || echo "lint: these have to go" >> suite/out/lint.log; } &
{ sh tools/cellar.sh test cellar > suite/out/cellar.log 2>&1; echo "cellar: $(($(date +%s) - t0)) s" >> suite/out/cellar.log; } &
{ sh tools/build.sh > suite/out/cli.log 2>&1 || echo failed >> suite/out/cli.log
  for small in bloodpath bloodquery; do
    sh tools/build.sh $small >> suite/out/cli.log 2>&1 || echo failed >> suite/out/cli.log
    # They are small because they have no XSLT, and nobody would see that come back. This is from an error of `xsl:result-document`.
    ! grep -q XTDE1480 "build/$small${suite#build/suite}" || echo "$small: XSLT is inside again, see Outside.languages" >> suite/out/cli.log
  done; } &
if ! blood build suite.main --lto thin -o "$suite" > suite/out/build.log 2>&1; then
  head -60 suite/out/build.log
  wait
  exit 1
fi
echo "build: $(($(date +%s) - t0)) s"
"$suite" qt3 "$@" > suite/out/qt3.log 2>&1 &
"$suite" xslt "$@" > suite/out/xslt.log 2>&1 &
"$suite" xquery "$@" > suite/out/xquery.log 2>&1 &
wait
tail -4 suite/out/unit.log
tail -4 suite/out/cellar.log
grep -v "^ok" suite/out/lint.log | cut -c1-250 | head -20
# Those tests had the engine as it is here. Whoever starts the cellar in its own folder gets the one in its package.lock.
locked=$(sed -n '/name: "salt"/,/}/s/.*commit: "\([0-9a-f]*\)".*/\1/p' examples/cellar/package.lock)
if ! behind=$(git rev-list --count "$locked..HEAD" -- salt 2> /dev/null); then
  echo "cellar: cannot tell how old its engine is, as commit '$locked' is not here"
elif [ "$behind" -gt 0 ]; then
  echo "cellar: its package.lock has an engine that is $behind commit(s) old. After a push: cd examples/cellar && blood pkg update salt"
fi
grep -v "^ok" suite/out/cli.log | head -30
cat suite/out/qt3.log suite/out/xquery.log suite/out/xslt.log
echo "all: $(($(date +%s) - t0)) s"
