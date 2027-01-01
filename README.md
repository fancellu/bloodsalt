<p align="center">
  <img src="docs/banner.png" width="100%" alt="Bloodsalt: an XSLT 3.0, XQuery 3.1 and XPath 3.1 processor written in Blood. No JVM, no libxml, one program of 3 MB. Passes 38,441 W3C tests: every one that Saxon-HE passes. In letters cut from red hatching: below, a template that turns blood into three grains of salt, and at the top right a small XQuery that doubles numbers, groups them and counts.">
</p>

<p align="center">
  <b>Saxon's answers, without the JVM.</b>
</p>

<p align="center">
  <a href="https://github.com/anomalyco/blood"><img alt="Written in Blood 0.0.30" src="https://img.shields.io/badge/blood-0.0.30-dc1f3a?style=flat-square&labelColor=161616"></a>
  <a href="#how-well-does-it-work"><img alt="XSLT 3.0: 8,222 of 8,222 tests" src="https://img.shields.io/badge/XSLT%203.0-8%2C222%20of%208%2C222-dc1f3a?style=flat-square&labelColor=161616"></a>
  <a href="#how-well-does-it-work"><img alt="XPath 3.1: 22,001 of 22,001 tests" src="https://img.shields.io/badge/XPath%203.1-22%2C001%20of%2022%2C001-dc1f3a?style=flat-square&labelColor=161616"></a>
  <a href="#how-well-does-it-work"><img alt="XQuery 3.1: 30,116 of 30,116 tests" src="https://img.shields.io/badge/XQuery%203.1-30%2C116%20of%2030%2C116-dc1f3a?style=flat-square&labelColor=161616"></a>
  <a href="LICENSE"><img alt="MPL 2.0 licence" src="https://img.shields.io/badge/licence-MPL%202.0-dc1f3a?style=flat-square&labelColor=161616"></a>
</p>

<p align="center">
  <a href="#how-well-does-it-work">How well it works</a> ·
  <a href="#java-against-blood">Speed</a> ·
  <a href="#building">Building</a> ·
  <a href="#build-time">Build time</a> ·
  <a href="docs/CLI.md">Using it</a> ·
  <a href="docs/SALT.md">As a library</a> ·
  <a href="docs/EXAMPLES.md">Examples</a> ·
  <a href="docs/PLAN.md">Design</a>
</p>

An XSLT 3.0, XQuery 3.1 and XPath 3.1 processor written in [Blood](https://github.com/anomalyco/blood), modelled on
[Saxon-HE](https://github.com/Saxonica/Saxon-HE) 13.1. It is one program without dependencies: no JVM, no libxml.

```
bloodsalt -xsl:books.xsl -s:books.xml -o:books.html title="My books"
bloodsalt -q:cheap.xq    -s:books.xml -o:cheap.html max=10
```

> [!WARNING]
> **This is alpha software.** XSLT and XPath went from an empty directory to passing all tests in about seven hours, and XQuery took an afternoon more. It passes every W3C test that
> Saxon-HE passes, but nobody has used it in earnest yet, and there will be odd cases that no test covers. The library can
> change with every version, and so can Blood, which is pre-alpha itself. Do not bet your business on it. If something
> comes out differently than with Saxon, please [open an issue](https://github.com/fancellu/bloodsalt/issues) with a small
> stylesheet and document that show it.

## How well does it work?

The measure is Saxon itself. Saxon-HE 13.1's own drivers ran the W3C test suites on the development machine, and
Bloodsalt is scored on the tests that Saxon-HE passes:

| W3C suite | Saxon-HE 13.1 passes | Bloodsalt passes of those |
| --- | --- | --- |
| XSLT 3.0 (`xslt30-test`) | 8,222 | 8,222 (100%) |
| XPath 3.1 (`qt3tests`) | 22,001 | 22,001 (100%) |
| XQuery 3.1 (`qt3tests`) | 30,116 | 30,116 (100%) |

Most tests for XPath are tests for XQuery too. Each counted once, that is 38,441 tests.

Error codes must match too. [docs/SUITE.md](docs/SUITE.md) says how strict the comparison is.

The same transformations and XQueries with both programs, on the samples of SaxonC and Saxon, our own examples, a DocBook article, and 268 XQueries that are made to hurt, give the same
output in all 332 cases where Saxon gives a result, apart from generated IDs, times, version names and the order of
namespace declarations. Where both fail, 14 of 155 errors have another code.

### Java against Blood

<img src="docs/speed.png" width="100%" alt="Seconds for Bloodsalt, for Saxon-HE as a command, and for Saxon-HE in a warm JVM. xsl:number: 0.09 s, 1.31 s, 0.63 s. path() of nodes: 0.09 s, 0.81 s, 0.18 s. group and add up: 0.12 s, 0.84 s, 0.12 s. accumulator: 0.13 s, 0.86 s, 0.17 s. xsl:iterate and maps: 0.17 s, 1.10 s, 0.23 s. regular expressions: 0.14 s, 0.87 s, 0.19 s. recursive function: 0.15 s, 0.95 s, 0.14 s. keys: 0.13 s, 0.80 s, 0.12 s. xsl:merge: 0.15 s, 0.90 s, 0.15 s. copy and indent: 0.16 s, 0.78 s, 0.16 s. copy with templates: 0.17 s, 0.77 s, 0.19 s. sort: 0.20 s, 0.90 s, 0.17 s. 18 million comparisons: 0.98 s, 2.00 s, 1.39 s. five lines, no data: 0.012 s, 0.51 s, 0.001 s.">

Each time is for the whole job: read the files, compile the stylesheet, transform, and write the result. Both write the same.

* **As a command**, Bloodsalt is 2 to 15 times as fast. Most of that is the start of the JVM: with next to nothing to do,
  Saxon takes half a second and Bloodsalt a hundredth.
* **In a JVM that keeps running**, Saxon is about even. It is ahead where a stylesheet only calculates, as the JVM turns
  that into machine code (`f:fib(30)` takes about half as long there), and for many tiny jobs, which a new process can never
  beat.
* **Memory:** 100 to 180 MB against 270 to 1,100 MB. The JVM takes more than it needs when there is plenty.

Measured on a Ryzen 9 7950X with 64 GB, Windows 11 and Java 25, in December 2026. `python tools/benchmark.py` does it again:
the stylesheets are in [`tools/benchmark`](tools/benchmark). [XQueries](docs/XQUERY.md#speed) are about the same, and joins are faster.

#### Sixty thousand small jobs

Those are 14 stylesheets of ours. The W3C suites are work that others thought of, and both programs pass all of it. Here is how long the engines take for
it on one processor: compiling and running each test, without reading the catalog and checking the results.

| Suite | Tests | Bloodsalt | Saxon, first time | Saxon, warm |
| --- | --- | --- | --- | --- |
| XPath 3.1 | 21,975 | **1.1 s** | 3.3 s | 1.4 s |
| without the 13 slowest | | **0.17 s** | 2.3 s | 0.67 s |
| XQuery 3.1 | 30,087 | 5.4 s | 7.9 s | **4.3 s** |
| without the 14 slowest | | **1.3 s** | 5.2 s | 2.1 s |
| XSLT 3.0 | 8,220 | **8.6 s** | 32 s | 26 s |
| without the 13 slowest | | **1.6 s** | 8.0 s | 4.0 s |

* **Most tests are faster here**, also when Saxon is warm, which is when it runs the whole suite for the fourth time in one JVM: 97% of those for XPath and XQuery, and 83% of those for XSLT.
  In the middle, an XPath takes 3 µs and not 13, an XQuery 5 and not 24, and a stylesheet 145 and not 372.
* **A few big ones decide the sums.** In XQuery one test changes a map with 420,000 entries 840,000 times, which takes 1.7 s here and 0.5 s with Saxon. Without it, Saxon would not be ahead.
  In XSLT the slowest ones read hundreds of files, and there it is the other way round.

`python tools/suites.py` measures it, and [TOOLS.md](docs/TOOLS.md#speed-suitespy) says how it is kept fair.

### What is there

Templates, modes, packages, accumulators, `xsl:iterate`, `xsl:merge`, `xsl:try`, `xsl:evaluate`, `fn:transform`, maps,
arrays, higher-order functions, JSON, all output methods, character maps, DTDs, decimal formats, `format-date` and so on.
All of [XQuery](docs/XQUERY.md) that Saxon-HE has: FLWOR with grouping and windows, constructors, modules, `try`, `switch` and `typeswitch`.
Version 1.0 behaviour of XSLT is there too, with `exsl:node-set`. XInclude works for whole documents and text, without `xpointer`.

### What is not

* Schema-awareness and streaming. Saxon-HE does not have them either; `streamable="yes"` is accepted and changes nothing.
* XQuery Update, the drafts of XSLT and XQuery 4.0, and extension functions in Java or Blood.
* Reading from the web without being told to. `-net:on` allows it, with `curl`, because the TLS in Blood's own packages is
  not audited yet.
* The full Unicode Collation Algorithm. `http://www.w3.org/2013/collation/UCA` compares by base letter, accent and case,
  without the tailoring for languages. With `fallback=no`, which asks for the exact algorithm, it is an error, as in
  Saxon-HE.
* Local time: the implicit time zone is UTC.

## Building

You need Blood 0.0.30 with what it needs itself (Clang 16 or later; for Linux and macOS on ARM Clang 18, or Apple's Clang 17).

```sh
sh tools/build.sh          # build/bloodsalt, or build/bloodsalt.exe
sh tools/dev.sh            # and all tests, when the W3C suites are next to this folder
```

`blood test` runs the unit tests, and `blood test -k xquery --list` shows which there are for XQuery: [more about that](docs/SUITE.md#unit-tests).

Windows is where this was made. On Linux (Ubuntu 24.04, x86-64) it builds with the same script and passes the same tests. Nobody
has tried macOS yet.

### For Linux, on Windows

```sh
sh tools/build.sh --target linux-x64      # build/linux-x64/bloodsalt
sh tools/build.sh --target musl           # build/musl/bloodsalt, which also runs on Alpine and in an empty container
```

That takes no Linux, no Docker and no installation, only Python 3 besides Blood and Clang. [How it works](docs/TOOLS.md#for-linux-on-windows-crosspy), and how to do
it with a program of your own.

### Build time

<img src="docs/build-time.png" width="100%" alt="Build times of the Windows program. tools/build.sh with nothing cached: 8.5 s. Clean debug build: 5.1 s. Release after one edit: 3.4 s, 2.5 times faster than a clean one. Debug after one edit: 1.3 s, 4 times faster. Debug with nothing changed: 0.39 s, 13 times faster.">

That was with 30,000 lines of Blood. With XQuery there are 2,400 more in the engine, and a clean release build takes 9.3 s. "Release" is with `--lto thin`, as `tools/build.sh` does it. The "one edit" changes a constant in the engine. Measured on a Ryzen 9 7950X (16 cores)
in December 2026, with Blood 0.0.29 and the precompiled standard library that comes with it.

Blood keeps compiled code outside this folder, so deleting `build/` does not make the next build a clean one. Give it an
empty cache instead (`cygpath` is for Windows, leave it out elsewhere):

```sh
export BLOOD_CACHE_DIR="$(cygpath -w "$(mktemp -d)")"
time sh tools/build.sh
rm -r "$BLOOD_CACHE_DIR"; unset BLOOD_CACHE_DIR
```

## Using it

The options are Saxon's.

```sh
bloodsalt -xsl:books.xsl -s:books.xml -o:books.html title="My books"
bloodsalt -xsl:report.xsl -it                          # no source: start with xsl:initial-template
bloodsalt -s:books.xml -xpath:'count(//book)'          # only an XPath expression
```

[docs/CLI.md](docs/CLI.md) has all options, parameters, and how to quote expressions in each shell.

**Stylesheets are programs.** One that you do not trust can read any file that you can, and write files. Reading from the
web is off until you allow it. [More about that](docs/CLI.md#stylesheets-are-programs).

## What is where

| Folder | What | More |
| --- | --- | --- |
| [`salt/`](salt) | the engine, a library that you can use in your own programs | [SALT.md](docs/SALT.md) |
| [`examples/`](examples) | small programs to copy: HTML, JSON, CSV, XQueries, FpML, DocBook, and the same in Java with Saxon | [EXAMPLES.md](docs/EXAMPLES.md) |
| [`examples/cellar/`](examples/cellar) | a web server with a database, whose pages and drawings are XSLT | [CELLAR.md](docs/CELLAR.md) |
| [`files/`](files) | files, URIs and the web, for the two programs | [FILES.md](docs/FILES.md) |
| [`cli/`](cli) | the command line program | [CLI.md](docs/CLI.md) |
| [`suite/`](suite) | runs the W3C test suites | [SUITE.md](docs/SUITE.md) |
| [`tools/`](tools) | scripts to build, test and compare | [TOOLS.md](docs/TOOLS.md) |

[docs/PLAN.md](docs/PLAN.md) has the design and its reasons, and [docs/XQUERY.md](docs/XQUERY.md) those of XQuery. [AGENTS.md](AGENTS.md) is for working on the code: the rules
of the engine, and what we learned about Blood.

## Licence

[Mozilla Public License 2.0](LICENSE), the licence of Saxon-HE, from which behaviour and some algorithms were taken.
Saxonica has nothing to do with this project. The W3C test suites are not included, only the names of the tests with
Saxon's results. The time zones come from the IANA database, which is in the public domain.

The DocBook stylesheets in [examples/docbook](examples/docbook) belong to their authors, under [a licence of their own](examples/docbook/COPYING), which is like that of MIT.

The pictures follow the look of [blood-lang.org](https://blood-lang.org) and use its typefaces,
[OpenMono](docs/style/fonts/OpenMono-OFL.txt) and [Anton](docs/style/fonts/Anton-OFL.txt), both under the SIL Open Font
License. The program contains neither.
