# suite: the W3C tests

`suite/` runs the two test suites of the W3C, one of them as XPath and as XQuery, against the [engine](SALT.md) and compares with what Saxon-HE 13.1 passes.
`sh tools/dev.sh` builds it and runs all three, together with the unit tests.

```sh
build/suite xslt                     # all test sets of the XSLT suite
build/suite qt3 fn-abs 'op-*'        # some sets of the XPath suite
build/suite xquery 'prod-*'          # the same for XQuery
build/suite xslt -t 'match-26*'      # some tests, with the reason when they fail
build/suite xslt --fails             # everything that fails
build/suite qt3 --save               # keep the results as the new floor
build/suite xpath '1 + 1'            # evaluate an expression as the XPath suite does
build/suite xq '<a>{1}</a>'       # the same for an XQuery
```

`build/suite` alone lists the options. Start it in the root of the repository. The suites have to be next to it:
[`qt3tests`](https://github.com/w3c/qt3tests) and [`xslt30-test`](https://github.com/w3c/xslt30-test).

## Unit tests

They are for what the W3C does not look at: the library, limits, lines in errors, and mistakes that were made once. `blood test` runs them, and only names those that fail. Everything in `salt` is one line in its summary,
so to see what is tested, ask:

```sh
blood test --list                    # the names of all, without running them
blood test -k xquery --list          # those with a word in their name
blood test -k xquery                 # run only those
blood test -k xquery --slowest 50    # run them, and see each with its time
```

In `salt` and `cli`, each name begins with what the test is about:

| | |
| --- | --- |
| `xslt:`, `xquery:`, `xpath:` | the three languages. What XSLT and XQuery share with XPath is under `xpath:` |
| `xml:` | reading XML: the parser, DTDs, XInclude |
| `output:` | writing results |
| `regex:`, `numbers:`, `characters:` | what is under all of them |
| `library:` | what programs use: `Stylesheet`, `XQuery`, `XPath`, parameters, errors |
| `cli:` | the command line |

Elsewhere the package says it: `examples.`, `files.`, `suite.`, `torture.`. That works with `-k` too.

`cached` in the summary means that nothing has changed that these tests depend on, so the last result still holds. With `BLOOD_NO_VERDICT_CACHE=1` in the environment all of them run again.

**They are those of the workspace that you are in.** The [cellar](CELLAR.md#a-workspace-of-its-own) has one of its own, so its tests are not in that list: `cd examples/cellar` and ask there, or run `sh tools/dev.sh`, which
runs both, and the suites of the W3C.

## What is counted

`suite/golden/qt3.tsv`, `xquery31.tsv` and `xslt30.tsv` have the result of Saxon-HE 13.1 for each test, from its own test drivers. Only
tests that Saxon passes are run.

`suite/golden/*-floor.txt` has the tests that we have passed. One of them that fails is shown as `LOST`, and the exit
status is 1. `--save` adds what is new, and refuses when something is lost, unless `--force` is there too. After each run,
`suite/out/*-fails.tsv` has all failures with their reasons.

## How strict it is

* Error codes must match exactly. A stylesheet with several static errors passes when one of those that we report is the
  expected one, as with Saxon's driver. Four tests need that.
* `assert-serialization` compares the exact text, apart from whitespace at either end.
* `assert-xml` parses both sides and compares the trees with a comparison of its own (`check`), so that a mistake in
  `deep-equal` cannot hide itself. As in Saxon's driver, text that is only whitespace does not count in the XSLT suite. It
  compares names, but not which prefixes are in scope. We tried: with that, 9 XQueries of 30,116 differ, all in a prefix that we make up.
* What an assertion says is XPath, also about an XQuery, and knows nothing of what the XQuery declares.
* Other assertions are evaluated with our own XPath. That is one reason to compare with Saxon directly too: see
  [`differential.py`](TOOLS.md).
* Tests say which features they depend on, such as XML Schema 1.1 or assertions, and the driver sets them for each test.
* `unparsed-text-2002` and `2003` read pages from w3.org. Without a network they are `LOST`.

## How it runs

Each test set is a process of its own, as many at once as there are processors. The driver starts itself as
`suite set KIND FOLDER SET`, with the names of the tests on standard input, and the process answers with `> name` before
each test and, after it, `= nanoseconds` that the engine took and `+` or `- reason`. When it crashes, or says nothing for 20 seconds, that test has failed, and another
process goes on with the rest.

| File | What |
| --- | --- |
| `main` | the command line |
| `run` | many sets at once, the floor, and the report |
| `qt3` | reads the catalog of the XPath suite, sets up and runs a test, and checks assertions |
| `xslt` | the same for the XSLT suite |
| `check` | compares XML |
| `disk` | the layer for `salt.Outside`: the files and URIs that a test names |
