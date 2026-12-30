# tools: scripts for working on it

Building and testing need only a shell and Blood. Python 3 is for the scripts that compare with Saxon, write tables or draw pictures. All
of them can be started from anywhere.

| Script | What it does | Time |
| --- | --- | --- |
| `sh tools/build.sh` | builds the [command line program](CLI.md): `build/bloodsalt` | 5 s |
| `sh tools/dev.sh` | builds everything, then runs both [W3C suites](SUITE.md) and the unit tests | 15 s |
| `python tools/differential.py` | runs the same transformations with Bloodsalt and Saxon | 15 s |
| `python tools/ranges.py` | looks for functions and instructions that forget compressed ranges | 4 s |
| `python tools/show.py NAME` | shows a test of the XSLT suite with its stylesheets | 1 s |
| `python tools/draw_docs.py` | draws the pictures of the README from `docs/*.html`, with Chrome and Pillow | 3 s |
| `python tools/make_golden.py` | takes Saxon's results for the W3C suites from its reports | |
| `python tools/make_unicode.py` | writes `salt/unicode_data.blood` | |
| `python tools/make_zones.py` | writes `salt/zones_data.blood` | |

## The loop: `dev.sh`

It runs what does not depend on each other at the same time. What it is given goes to both suites, so
`sh tools/dev.sh --save` raises the floor. The logs are in `suite/out/`.

## A bigger stack: `stack/`

A small Blood program that `build.sh` and `dev.sh` use on Windows: `blood run stack.main -- PROGRAM MEGABYTES`. Deep
recursion in a stylesheet is deep recursion in the engine, and Blood links programs with a stack of 8 MB. This changes the
size in the header of the finished program to 1 GB. That is address space, not memory. On other systems it does nothing:
use `ulimit -s` there.

## Comparing with Saxon: `differential.py`

The stylesheets are the samples of SaxonC and Saxon, with the documents next to them, and DocBook from the W3C suite. Both
programs get the same command line. Generated IDs, times, version names and the order of namespace declarations may
differ. `-v` shows the differences, and a word limits it to cases with that in the name. The exit status is 1 when a result
differs or only one of the two fails. Failures with different codes are only listed.

## Compressed ranges: `ranges.py`

`1 to 150000` is one item on the stack until something needs it written out ([why](PLAN.md#architecture)). Code that forgets
this gives wrong answers without an error. The script runs about 160 expressions and 40 instructions twice, once with the
range as it is and once written out. Add new functions and instructions to its lists.

## Tables

| Script | Needs | Takes from it |
| --- | --- | --- |
| `make_unicode.py SAXON_JAR` | the Saxon jar | names of Unicode blocks; the rest comes from Python's own Unicode data |
| `make_zones.py` | `pip install tzdata` | the IANA time zones |
| `make_golden.py FOLDER` | the reports of Saxon's test drivers | the result of each test |

What they write is checked in, so they are only for a new version of Unicode, the time zones or Saxon.

## What has to be next to this folder

| Folder | What | For |
| --- | --- | --- |
| `xslt30-test`, `qt3tests` | the W3C suites | `dev.sh`, `show.py`, `differential.py` |
| `saxon-he` | `work/bin` with the jar, `work/src` with the sources, `work/results*` with the reports | `differential.py`, `make_*.py` |
| `saxonc-resources` | the samples of SaxonC | `differential.py` |
