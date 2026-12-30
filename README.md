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

Error codes must match exactly. A stylesheet with several static errors passes when one of those that Bloodsalt reports is
the expected one, as with Saxon's driver; four tests need that. Where a test gives serialized output, the text must be the same, apart from whitespace at either end. Two tests read pages from w3.org. `tools/differential.py` also runs both programs on the sample stylesheets of SaxonC and
Saxon, and on a DocBook article turned into XSL-FO and HTML. In all 102 cases where Saxon gives a result, Bloodsalt gives
the same one, apart from generated IDs, times, version names and the order of namespace declarations. Where both fail, 14
of 107 errors have another code.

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

The tests that fail are listed in `suite/out/xslt-fails.tsv` and `qt3-fails.tsv` after a run of the suites.

## Building

You need Blood 0.0.28 with what it needs itself (Clang 16 or later), and Python 3 for some of the tools.

```sh
sh tools/build.sh          # build/bloodsalt, or build/bloodsalt.exe
```

On Windows the script also gives the program a bigger stack, because deep recursion in a stylesheet is deep recursion
here. On other systems use `ulimit -s` if a stylesheet needs it.

## Using it

The options are Saxon's. `bloodsalt -?` lists them all.

| Option | Meaning |
| --- | --- |
| `-xsl:FILE` | the stylesheet or package |
| `-s:FILE` | the source document, `-` for standard input |
| `-o:FILE` | where the result goes; without it, standard output |
| `-it`, `-it:NAME` | start with `xsl:initial-template` or another named template |
| `-im:NAME` | the initial mode |
| `-lib:FILE` | a package for `xsl:use-package` |
| `-xpath:EXPR` | no stylesheet: evaluate an expression, with the source as context |
| `name=value` | a parameter: untyped, so it becomes what the stylesheet declares |
| `?name=EXPR`, `+name=FILE` | a parameter as an XPath expression, or a document |
| `!indent=yes` | a serialization parameter |
| `-external:off` | do not read external entities and DTDs of documents |
| `-net:on` | read `http:` and `https:` URIs, with `curl`, and files on other computers |
| `-xi:on` | expand `xi:include` in documents |
| `-ea:on` | check `xsl:assert`, which is ignored otherwise, as with Saxon |

```
$ bloodsalt -xpath:'for $i in 1 to 3 return $i * $i'
1
4
9
```

Mind the single quotes. In double quotes, Bash and PowerShell put the value of their own variable `$i` there, which is
usually nothing. `cmd.exe` is the other way round: it knows only double quotes, and leaves `$i` alone. Windows PowerShell
5.1 also drops double quotes inside an argument, so write strings in the expression as `''x''`.

Messages and errors go to standard error, with the line of the stylesheet. All static errors are shown, not only the
first. The exit status is 0, 1 for a
transformation that failed, or 2 for bad options.

**Stylesheets are programs.** One that you do not trust can read any file that you can, and write files with
`xsl:result-document`. A source document can name external entities, which are read, as Saxon does; `-external:off` turns
that off. As a library, the
engine reads only through the service `salt.Outside`, so give it a layer that refuses what it should.
Files on other computers (`file:////host/share`) are refused without `-net:on`, as Windows tells such a computer who you
are. When the stylesheet, source or output that you name is on one, they are allowed.

### As a library

`salt` has no capabilities of its own.

```
provide { MyFiles } {                                  // a layer for salt.Outside
    let w = salt.World.new()
    let x = salt.Xc { c: salt.Comp {} }
    let top = w.open_sheet("file:///books.xsl")?
    w.compile_sheet(mut x, "file:///books.xsl", top)?
    let run = salt.Run { context: .Some(.Node(w.load_doc("file:///books.xml")?)) }
    let v = w.run_sheet(run)?
    let how = w.main_props()
    let html = w.write(v, how)?
}
```

A `World` holds everything of one run and frees it together, so use a new one for each transformation.

## Working on it

See [AGENTS.md](AGENTS.md) for how it is tested and what we learned about Blood, and
[docs/PLAN.md](docs/PLAN.md) for the design. In short:

```sh
sh tools/dev.sh                 # builds, then both W3C suites and the unit tests: about 15 seconds
python tools/differential.py    # the same transformations with Bloodsalt and Saxon
python tools/ranges.py          # functions and instructions with long ranges of integers
```

These need their test material next to this folder: `xslt30-test`, `qt3tests`, `saxon-he` and `saxonc-resources`.

## Licence

[Mozilla Public License 2.0](LICENSE), the licence of Saxon-HE, from which behaviour and some algorithms were taken.
Saxonica has nothing to do with this project. The W3C test suites are not included, only the names of the tests with
Saxon's results. The time zones come from the IANA database, which is in the public domain.
