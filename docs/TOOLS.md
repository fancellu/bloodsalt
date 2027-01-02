# tools: scripts for working on it

Building and testing need only a shell and Blood. Python 3 is for the scripts that build for Linux, compare with Saxon, write tables or draw pictures. All
of them can be started from anywhere.

| Script | What it does | Time |
| --- | --- | --- |
| `sh tools/build.sh` | builds the [command line program](CLI.md): `build/bloodsalt` | 5 s |
| `sh tools/build.sh bloodpath`, or `bloodquery` | builds one of the [smaller ones](CLI.md#smaller-programs-bloodquery-and-bloodpath): `build/bloodpath`. `--target` works after that too | 4 s |
| `sh tools/build.sh --target linux-x64` | the same program for Linux, on Windows: [see below](#for-linux-on-windows-crosspy) | 10 s, then 3 s |
| `sh tools/dev.sh` | builds everything, then runs all three [W3C suites](SUITE.md) and the unit tests | 15 s |
| `sh tools/cellar.sh test cellar` | tests the [cellar](CELLAR.md) with the engine as it is here, and not at the commit in its `package.lock`. `run cellar.main` instead starts it | 8 s |
| `python tools/differential.py` | runs the same transformations and XQueries with Bloodsalt and Saxon | 20 s |
| `python tools/differential.py saxon.` | whether `-saxon` keeps [what it promises](SAXON.md#how-we-know). With `--saxon` instead, everything is compared with that on | 3 s |
| `blood run torture.main` | tries to break the program: endless recursion, deep nesting, explosions | 10 s |
| `blood run examples.page.main` | puts the code and output of the examples into [EXAMPLES.md](EXAMPLES.md) and [CELLAR.md](CELLAR.md) | 2 s |
| `blood run examples.java.main` | compares the examples in Java, with Saxon, to those in Blood | 5 s |
| `python tools/ranges.py` | looks for functions and instructions that forget compressed ranges | 4 s |
| `python tools/benchmark.py` | times Bloodsalt and Saxon on the stylesheets in `benchmark/` | 150 s |
| `python tools/suites.py` | times both on all the tests of the W3C suites | 5 min. |
| `python tools/release.py` | makes the files of a [release](#a-release-releasepy), and tries them | 60 s |
| `python tools/show.py NAME` | shows a test of the XSLT suite with its stylesheets | 1 s |
| `python tools/draw_docs.py` | draws the pictures of the README from `docs/*.html`, with Chrome and Pillow | 3 s |
| `python tools/make_golden.py` | takes Saxon's results for the W3C suites from its reports | |
| `python tools/make_unicode.py` | writes `salt/unicode_data.blood` | |
| `python tools/make_zones.py` | writes `salt/zones_data.blood` | |

## The loop: `dev.sh`

It runs what does not depend on each other at the same time. What it is given goes to all suites, so
`sh tools/dev.sh --save` raises the floor. The logs are in `suite/out/`.

## For Linux, on Windows: `cross.py`

```sh
sh tools/build.sh --target linux-x64
sh tools/build.sh --target musl
```

| Target | Runs on | Blood's name for it |
| --- | --- | --- |
| `linux-x64` | Linux with glibc 2.31 or later: Debian 11, Ubuntu 20.04, and what came after them | `linux-x64` |
| `musl` | any Linux, also Alpine and a container with nothing else in it: all it needs is in the program | `x86_64-unknown-linux-musl` |

Both are for 64-bit Intel and AMD processors with AVX2, which is what Blood makes by default. Take `linux-x64` if you don't know, and `musl` when the
first one says `not found` although it is there.

The first was tried on Debian 11 and on Ubuntu 20.04, 24.04 and 26.04, the second on Alpine, Debian 11, Ubuntu 26.04 and in an empty container. The W3C suites and the
torture cases pass with both: on Debian 11 and Ubuntu 20.04 for the first, and on Alpine for the second. To read `http:` and `https:`, either needs `curl` on the system, as everywhere.

Windows does not know that a file can be run, so on Linux it needs `chmod +x bloodsalt` once.

### A program of your own

The script also takes an entry and a name: `python tools/cross.py suite.main -o build/suite-linux`. For a program in another folder, set what it says, and `blood build` does
the rest. In Bash:

```sh
export $(python tools/cross.py --env)
blood build examples.hello.main --target linux-x64 -o build/linux-x64/hello
```

In PowerShell:

```powershell
python tools/cross.py --env | ForEach-Object { $name, $value = $_ -split '=', 2; Set-Item "env:$name" $value }
blood build examples.hello.main --target linux-x64 -o build/linux-x64/hello
```

`examples.hello.main` is one of the [examples](EXAMPLES.md) here. In your own folder it is the entry of your program: its namespace, and `.main`.

Builds for Windows stay as they are while these are set. For musl it is `--env --target musl`, and then `--target x86_64-unknown-linux-musl`.

### What it does

Blood and Clang make code for Linux on any system. Without this script the last step fails, with `ld.lld: error: cannot open Scrt1.o`: every
program for Linux is linked with a few files of its C library, which Windows does not have.

* **The files** come from packages of Debian 11, 7 MB, from an archive that keeps each version for good. The script has their checksums and refuses anything else. They are
  unpacked into `build/cross`, nothing is installed, and deleting that folder undoes it all. An old Debian is on purpose: a program runs with the glibc that it was linked with or a
  newer one, never with an older one.
* **Finding them.** For musl, Blood asks for a folder in `BLOOD_MUSL_SYSROOT`. For glibc it has no such setting, and wants a `clang` of ours in `BLOOD_CC` that adds the folder.
  On Windows that has to be a real program, as Blood starts no scripts there. So [`cross/main.blood`](../tools/cross/main.blood) is one, in Blood: it calls
  the real `clang`, and adds something only when the target is Linux.

Linux on ARM would need the same packages for `arm64`, and nobody has tried. A program that compiles C code of its own also needs the headers, which the script leaves out.

## Trying to break it: `torture/`

A Blood program that runs `build/bloodsalt` on about 380 things that nobody in their right mind would write: functions that
call themselves without end through every instruction and every function that takes a function, 200,000 parentheses,
documents 200,000 elements deep, regular expressions that explode. Each has to come to an end within 20 seconds, with a result or
with an error. A crash or a hang fails, and so does another error than the one that was wanted.

`blood run torture.main -- WORDS` runs only the cases with these words in them. They are in
[`tools/torture/cases.txt`](../tools/torture/cases.txt), one in a line, so a new one is quickly added. What it runs stays in
`build/torture/`. It takes up to 6 GB of memory for a moment.

To see how Saxon-HE fares with the same:

```sh
blood run torture.main -- --saxon ../saxon-he/work/bin/saxon-he-13.1.jar
blood run torture.main -- --saxon ../saxon-he/work/bin/saxon-he-13.1.jar --java -Xss1g nest
```

The jars that Saxon needs have to be in `lib` next to its own, as in the download. `--java` passes an option to the JVM; `-Xss1g` gives
it as much stack as Bloodsalt has. Saxon has error codes of its own, so any error counts as a proper end, and only a stack
trace or more than 20 seconds do not. The cases were collected until Bloodsalt passed them all, so this is no contest. With Java
25 and its own settings, Saxon-HE 13.1 ends about 208 of 261 properly, in 70 seconds. Most of the others are 200,000 things in one another. Some
of those that take too long are loops that rightly never end. Six JVMs at a time may take 4 GB each.

## Comparing with Saxon: `differential.py`

The stylesheets are the samples of SaxonC and Saxon, with the documents next to them, our own [examples](EXAMPLES.md), and DocBook from the W3C suite. The XQueries are in [`tools/xqueries.txt`](../tools/xqueries.txt), one in a line: add those that gave you something to think about. Both
programs get the same command line. Generated IDs, times, version names and the order of namespace declarations may
differ. `-v` shows the differences, and a word limits it to cases with that in the name. The exit status is 1 when a result
differs or only one of the two fails. Failures with different codes are only listed.

## A release: `release.py`

```sh
python tools/release.py --try      # to look at the files, at any time
python tools/release.py            # the real ones: everything has to be committed and pushed
```

It builds the three programs for Windows and for Linux, each with and without AVX2, and packs them with the licences of all that is inside, as Blood's library and musl want to be named. Then it unpacks each archive and asks every program something, those for
Linux in an empty Alpine without a network. The package for Debian and Ubuntu is installed, asked and removed in Debian 11, Ubuntu 20.04 and 24.04. It has the programs without AVX2, as apt cannot choose by processor, and is
written by the script itself, without the tools of Debian. The files come into `build/release/VERSION`, with `SHA256SUMS.txt` and `notes.md`, the text for the release. It needs Windows, Docker and `llvm-objdump`, and puts nothing on GitHub: it prints the command that makes a draft
there, which nobody else sees until you publish it.

**Without AVX2.** Blood makes programs for `x86-64-v3`, which is Intel since Haswell and AMD since Zen. `BLOOD_CPU=generic` makes them for every x86-64 processor, and the script looks that no newer instruction is left. On an emulated Core 2 the normal program for Linux
stops at once and this one works, and its engine passes all W3C suites. In five jobs it was between 4% faster and 9% slower.

**`VCRUNTIME140.dll`** is not in the archive for Windows. The [README](../README.md#getting-it) says where people get it.

## Compressed ranges: `ranges.py`

`1 to 150000` is one item on the stack until something needs it written out ([why](PLAN.md#architecture)). Code that forgets
this gives wrong answers without an error. The script runs about 160 expressions, 40 instructions and 40 XQueries twice, once with the
range as it is and once written out. Add new functions and instructions to its lists.

## Speed: `suites.py`

`python tools/suites.py`, or with `qt3`, `xquery` or `xslt` for one of them, lets both programs do the W3C suites, one test after another on one processor. Saxon runs in its own driver, four times
in one JVM. To compare the engines and nothing else:

* **The same tests**, all that Saxon passes, and the script says how many each of them ran.
* **A watch around the engine**, which starts before a test is compiled and stops when there is a result. Reading the catalog, the environment of a test, and the checks are outside. The watch is put into a
  copy of the source of Saxon's driver in `build/suites`. The column `whole` has the time with everything, which says more about the drivers: ours starts a process for each test set and reads the catalog again.
* **No output.** Saxon's driver says what it loads and every `xsl:message`, also with `-quiet`, and all that goes nowhere.
* **No web.** Saxon waited 22 of 26 seconds of the XPath suite for two pages that are not there, which our driver does not even ask for. So the JVM first says which tests go to the web, and these are left out for both.
* **Where it is not quite even, it is better for Saxon:** its driver compiles the stylesheets of 1,536 tests before the test begins, and ours counts that.

The picture in the README is `docs/suites.html`, with the numbers of one run.

Times of single tests are in `suite/out/KIND-times.tsv` and `build/suites/KIND-saxon-N.tsv`, in nanoseconds: that is the place to look for what is slow.

## Speed: `benchmark.py`

<img src="speed.png" width="100%" alt="Seconds for Bloodsalt, for Saxon-HE as a command, and for Saxon-HE in a warm JVM. xsl:number: 0.09 s, 1.31 s, 0.63 s. path() of nodes: 0.09 s, 0.81 s, 0.18 s. group and add up: 0.12 s, 0.84 s, 0.12 s. accumulator: 0.13 s, 0.86 s, 0.17 s. xsl:iterate and maps: 0.17 s, 1.10 s, 0.23 s. regular expressions: 0.14 s, 0.87 s, 0.19 s. recursive function: 0.15 s, 0.95 s, 0.14 s. keys: 0.13 s, 0.80 s, 0.12 s. xsl:merge: 0.15 s, 0.90 s, 0.15 s. copy and indent: 0.16 s, 0.78 s, 0.16 s. copy with templates: 0.17 s, 0.77 s, 0.19 s. sort: 0.20 s, 0.90 s, 0.17 s. 18 million comparisons: 0.98 s, 2.00 s, 1.39 s. five lines, no data: 0.012 s, 0.51 s, 0.001 s.">

Each time is for the whole job: read the files, compile the stylesheet, transform, and write the result. Both write the same. In a warm JVM Saxon is ahead where a stylesheet only calculates, as the JVM turns
that into machine code (`f:fib(30)` takes about half as long there), and for many tiny jobs, which a new process can never beat. Measured in December 2026 on a Ryzen 9 7950X.

Fourteen stylesheets and four XQueries, each for one thing, on a document that the script makes. It times the whole job for both programs as
commands, and for Saxon in a JVM that has done the same many times (`benchmark/Warm.java`). Names limit it to some of them. It
says so when times vary, which means that the machine is busy. After a change in the evaluator, run it. When these numbers
change, change `docs/speed.html` too, and what the README says about them.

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
| `saxon-he` | `work/bin` with the jar, `work/src` with the sources, `work/results*` with the reports | `differential.py`, `benchmark.py`, `suites.py`, `make_*.py` |
| `saxonc-resources` | the samples of SaxonC | `differential.py` |
