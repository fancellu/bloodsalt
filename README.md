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
  <a href="#getting-it">Getting it</a> ·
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
build/bloodsalt -xsl:examples/sheets/books.xsl -s:examples/data/books.xml -o:build/books.html title="My books"
build/bloodsalt -q:examples/xqueries/invoices.xq -s:examples/data/books.xml -o:build/invoices.html free-from=20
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

<img src="docs/suites.png" width="100%" alt="Times for Bloodsalt, for Saxon-HE in a JVM that has just started, and for Saxon-HE in a warm JVM. XPath 3.1, 21,975 tests: everything 0.96 s, 3.31 s, 1.22 s. Without the 13 slowest 0.17 s, 2.21 s, 0.61 s. The test in the middle 2.8 µs, 31 µs, 12 µs. XQuery 3.1, 30,087 tests: everything 4.19 s, 7.81 s, 3.79 s. Without the 14 slowest 1.28 s, 5.09 s, 1.80 s. The test in the middle 5.4 µs, 51 µs, 20 µs. XSLT 3.0, 8,220 tests: everything 7.86 s, 27.6 s, 22.7 s. Without the 13 slowest 1.54 s, 7.34 s, 3.53 s. The test in the middle 137 µs, 556 µs, 321 µs.">

This is work that others thought of, and both programs pass all of it. A time is for compiling and running each test on one processor, without reading the catalog and checking the results.
A warm JVM is one that runs the whole suite for the fourth time.

* **Most tests are faster here**, also when Saxon is warm: 97% of those for XPath and XQuery, and 83% of those for XSLT.
* **A few big ones decide the sums.** In XQuery all 30,087 take a warm Saxon 3.8 s and Bloodsalt 4.2 s. Without the 14 slowest it is 1.8 s against 1.3 s.
  In XSLT the slowest ones read hundreds of files, and there it is the other way round.
* **As a command**, Bloodsalt is 2 to 15 times as fast on whole jobs with 8 MB of data. Most of that is the start of the JVM: with next to nothing to do, Saxon takes half a second and Bloodsalt a
  hundredth. In a JVM that keeps running, Saxon is about even there. [These 14 jobs](docs/TOOLS.md#speed-benchmarkpy) have a picture too.
* **Memory:** 100 to 180 MB against 270 to 1,100 MB for those jobs. The JVM takes more than it needs when there is plenty.

Measured on a Ryzen 9 7950X with 64 GB, Windows 11 and Java 25, in January 2027. `python tools/suites.py` does it again, and [TOOLS.md](docs/TOOLS.md#speed-suitespy) says how it is kept fair.
For XQuery there are [whole jobs](docs/XQUERY.md#speed) as well.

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
* Local time: the implicit time zone is UTC, unless you say [`-saxon`](docs/SAXON.md).

## Getting it

[Releases](https://github.com/fancellu/bloodsalt/releases) have the programs for Windows 10 and 11 and for Linux, on x86-64. Each archive has three: `bloodsalt`, and the smaller `bloodquery` and `bloodpath`. They are single files, so put them wherever you like. The
folder `examples` is there too. To try it, go to where you have unpacked it:

```sh
./bloodpath "count(//book)" examples/data/books.xml
```


| | Most computers | Processors without AVX2, from before about 2013 |
| --- | --- | --- |
| Windows | `bloodsalt-VERSION-windows-x64.zip` | `bloodsalt-VERSION-windows-x64-no-avx2.zip` |
| Linux, any distribution | `bloodsalt-VERSION-linux-x64.tar.gz` | `bloodsalt-VERSION-linux-x64-no-avx2.tar.gz` |

On Debian and Ubuntu there is a package, which also runs on every processor:

```sh
cd /tmp
curl -LO https://github.com/fancellu/bloodsalt/releases/download/v0.14.3/bloodsalt_0.14.3_amd64.deb
sudo apt install ./bloodsalt_0.14.3_amd64.deb      # and sudo apt remove bloodsalt takes it off again
cd /usr/share/bloodsalt                             # the folder examples is here
bloodpath "count(//book)" examples/data/books.xml
```

Only root can write in that folder, so [take a copy](docs/CLI.md#options) of the examples to change them. The package does not update itself: a new version is a new download.

A program that stops at once, with an "illegal instruction" on Linux, wants the one on the right. That runs everywhere, and is hardly slower.

**`VCRUNTIME140.dll` was not found?** The programs for Windows need the C++ runtime of Microsoft, which most computers have already. If yours does not, install the
[Visual C++ Redistributable (x64)](https://aka.ms/vc14/vc_redist.x64.exe), or type `winget install Microsoft.VCRedist.2015+.x64`. [Microsoft's page about it](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)
has more. The programs are not signed, so Windows may also warn you about an unknown publisher.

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

The options are Saxon's. These work as they are from the top of this repository, and with a release when you write `./` instead of `build/`:

```sh
build/bloodsalt -xsl:examples/sheets/books.xsl -s:examples/data/books.xml -o:build/books.html title="My books"
build/bloodsalt -xsl:examples/sheets/sales.xsl -it                      # no source: start with xsl:initial-template
build/bloodsalt -s:examples/data/books.xml -xpath:'count(//book)'      # only an XPath expression
```

Two smaller programs have no XSLT inside. `sh tools/build.sh bloodquery` and `sh tools/build.sh bloodpath` make them:

```sh
build/bloodquery 'for $b in //book order by $b/year return $b/title' examples/data/books.xml   # XQuery and XPath: 2.6 MB instead of 3.4
build/bloodpath '//book[year > number($after)]/title' examples/data/books.xml after=1950               # XPath alone: 2.3 MB
```

[More about them](docs/CLI.md#smaller-programs-bloodquery-and-bloodpath).

[docs/CLI.md](docs/CLI.md) has all options, parameters, and how to quote expressions in each shell.

**Old stylesheets that count on Saxon** can have it: `-saxon` does as Saxon does in the few places where it is not as the specification says, and answers `SAXON` when they ask who runs them. [What it changes](docs/SAXON.md).

**Stylesheets are programs.** One that you do not trust can read any file that you can, and write files. Reading from the
web is off until you allow it. [More about that](docs/CLI.md#stylesheets-are-programs).

## What is where

| Folder | What | More |
| --- | --- | --- |
| [`salt/`](salt) | the engine, a library that you can use in your own programs | [SALT.md](docs/SALT.md) |
| [`examples/`](examples) | small programs to copy: HTML, JSON, CSV, XQueries, FpML, DocBook, and the same in Java with Saxon | [EXAMPLES.md](docs/EXAMPLES.md) |
| [`examples/cellar/`](examples/cellar) | a web server with a database, whose pages and drawings are XSLT | [CELLAR.md](docs/CELLAR.md) |
| [`files/`](files) | files, URIs and the web, for our programs | [FILES.md](docs/FILES.md) |
| [`cli/`](cli) | the command line programs, `bloodsalt`, `bloodquery` and `bloodpath` | [CLI.md](docs/CLI.md) |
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
