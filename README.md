# Bloodsalt

An XSLT 3.0 and XPath 3.1 processor written in [Blood](https://github.com/anomalyco/blood), modelled on
[Saxon-HE](https://github.com/Saxonica/Saxon-HE) 13.1. It is one program without dependencies: no JVM, no libxml.

```
bloodsalt -xsl:books.xsl -s:books.xml -o:books.html title="My books"
```

## How well does it work?

The measure is Saxon itself. Saxon-HE 13.1's own drivers ran the W3C test suites on the development machine, and
Bloodsalt is scored on the tests that Saxon-HE passes:

| W3C suite | Saxon-HE 13.1 passes | Bloodsalt passes of those |
| --- | --- | --- |
| XSLT 3.0 (`xslt30-test`) | 8,222 | 8,222 (100%) |
| XPath 3.1 (`qt3tests`) | 22,001 | 22,001 (100%) |

Error codes must match too. [docs/SUITE.md](docs/SUITE.md) says how strict the comparison is.

The same transformations with both programs, on the samples of SaxonC and Saxon and a DocBook article, give the same
output in all 102 cases where Saxon gives a result, apart from generated IDs, times, version names and the order of
namespace declarations. Where both fail, 14 of 107 errors have another code.

It starts at once and is quick: 13 small benchmarks on a document of 60,000 orders (8 MB) take 0.1 to 0.5 seconds each,
apart from one that is quadratic by nature (5 seconds in both). Saxon-HE takes 1 to 4 seconds for the same, most of it to start the JVM. A
JVM that is already warm would do far better than that.

### What is there

Templates, modes, packages, accumulators, `xsl:iterate`, `xsl:merge`, `xsl:try`, `xsl:evaluate`, `fn:transform`, maps,
arrays, higher-order functions, JSON, all output methods, character maps, DTDs, decimal formats, `format-date` and so on.
Version 1.0 behaviour is there too, with `exsl:node-set`. XInclude works for whole documents and text, without `xpointer`.

### What is not

* Schema-awareness and streaming. Saxon-HE does not have them either; `streamable="yes"` is accepted and changes nothing.
* XQuery, XSLT 4.0 drafts, and extension functions in Java.
* Reading from the web without being told to. `-net:on` allows it, with `curl`, because the TLS in Blood's own packages is
  not audited yet.
* The full Unicode Collation Algorithm. `http://www.w3.org/2013/collation/UCA` compares by base letter, accent and case,
  without the tailoring for languages. With `fallback=no`, which asks for the exact algorithm, it is an error, as in
  Saxon-HE.
* Local time: the implicit time zone is UTC.

## Building

You need Blood 0.0.28 with what it needs itself (Clang 16 or later).

```sh
sh tools/build.sh          # build/bloodsalt, or build/bloodsalt.exe
sh tools/dev.sh            # and all tests, when the W3C suites are next to this folder
```

On Windows the script also gives the program a bigger stack, because deep recursion in a stylesheet is deep recursion
here. On other systems use `ulimit -s` if a stylesheet needs it.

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
| [`files/`](files) | files, URIs and the web, for the two programs | [FILES.md](docs/FILES.md) |
| [`cli/`](cli) | the command line program | [CLI.md](docs/CLI.md) |
| [`suite/`](suite) | runs the W3C test suites | [SUITE.md](docs/SUITE.md) |
| [`tools/`](tools) | scripts to build, test and compare | [TOOLS.md](docs/TOOLS.md) |

[docs/PLAN.md](docs/PLAN.md) has the design and its reasons. [AGENTS.md](AGENTS.md) is for working on the code: the rules
of the engine, and what we learned about Blood.

## Licence

[Mozilla Public License 2.0](LICENSE), the licence of Saxon-HE, from which behaviour and some algorithms were taken.
Saxonica has nothing to do with this project. The W3C test suites are not included, only the names of the tests with
Saxon's results. The time zones come from the IANA database, which is in the public domain.
