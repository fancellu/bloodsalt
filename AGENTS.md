# Working on Bloodsalt

An XSLT 3.0, XQuery 3.1 and XPath 3.1 processor in Blood 0.0.30. [README.md](README.md) says what it does, [docs/PLAN.md](docs/PLAN.md)
how it is built and why. This file is about working on it, and what we learned the hard way.

## The loop

```sh
sh tools/dev.sh                      # build, the W3C suites, unit tests, cellar, command line program: about 15 s
sh tools/dev.sh --save               # the same, and raise the floor
sh tools/build.sh bloodpath          # one of the smaller programs: this one for XPath, or bloodquery
sh tools/build.sh --target linux-x64 # the command line program for Linux, also on Windows: build/linux-x64/bloodsalt
build/suite xslt --fails             # what fails, with the reason (also in suite/out/xslt-fails.tsv)
build/suite qt3 'fn-*' -t '*round*'  # some sets, some tests; build/suite alone lists the options
build/suite xquery 'prod-*'          # the same suite as XQuery
build/suite xslt --saxon             # with the engine doing as Saxon does where that is not the specification
python tools/show.py match-266       # a W3C test with its stylesheet
python tools/differential.py -v      # the command line program against Saxon: about 20 s
blood test -k xquery                 # the unit tests with that in their name: --list shows them
blood run torture.main               # tries to break the program: about 15 s
blood run examples.page.main         # after a change in examples/: puts code and output into docs/EXAMPLES.md and CELLAR.md
blood run examples.java.main         # the examples in Java, compared with those in Blood: about 5 s
build/bloodsalt -xpath:'1 + 1'       # try something; in double quotes the shell takes $names away
```

1. Start from a failing test. For something the W3C suites do not have, write one in `salt/xslt_tests.blood`.
2. Find out what Saxon does: read the Java in `../saxon-he/work/src`, or run the jar. Do not guess from the
   specification alone. Where they differ, Saxon wins, because Saxon is the measure.
3. Fix it, run `tools/dev.sh`, and look at the lines that start with `LOST`: those tests passed before. Never save a
   lower floor to get rid of them.
4. At the end: `blood check`, `blood lint` (which has to say `0 lint findings`, without a `blood-lint.json`), `blood test`, `python tools/differential.py`, `python tools/ranges.py`, `blood run torture.main`.

What is next to this folder: `saxon-he` (sources, jar and its results in `work/`), `xslt30-test`, `qt3tests`,
`saxonc-resources`, `blood-src`. `suite/golden/*.tsv` has Saxon's result for each test, made by `tools/make_golden.py`.

The example `cellar` is a web server: `sh tools/cellar.sh run cellar.main`, then in `examples/cellar` `blood run cellar.poke.main -- 60`. Do that after changes in how the engine keeps or frees memory, as no test here runs for
longer than a few seconds, and look at `/pulse`. A line that climbs is not a leak yet: on Windows the allocator needs minutes to settle. On Linux, `blood profile ENTRY --heap-live` counts what is still alive at the
end, and that has to be 0. The first guess about who is to blame was wrong twice.

## Where things are

| Folder | What |
| --- | --- |
| `docs/` | a page for each folder below, and `PLAN.md` with the design. Change the page with the code |
| `salt/` | the engine. `world` and `build` are the data, `xpath` the compiler, `eval` the evaluator, `fn_*` the functions, `xsl_*` everything about stylesheets, `xq_*` about XQueries |
| `examples/` | programs for people to copy, with their stylesheets and data. Helpers are in `examples/tools`: `page` writes them into `docs/EXAMPLES.md` and `docs/CELLAR.md`, and its test fails when these are old. `examples/cellar` has a [workspace of its own](#workspaces), as it needs `http` and `sql` |
| `files/` | files, URIs and the web, for the two programs below |
| `cli/` | the command line programs: `bloodsalt`, and two without XSLT inside: `bloodquery` and `bloodpath`, each in a file of that name |
| `suite/` | the driver for the W3C suites |
| `tools/` | scripts around them. `make_unicode.py` and `make_zones.py` write `salt/unicode_data.blood` and `salt/zones_data.blood` |

Within XSLT: `xsl_load` reads modules, `xsl_decl` settles declarations and packages, `xsl_body` compiles instructions,
`xsl_run`, `xsl_loops`, `xsl_number` and `xsl_dyn` run them, `xsl_api` starts everything. [docs/SALT.md](docs/SALT.md) lists
every file, and [docs/XQUERY.md](docs/XQUERY.md#how-it-works) says how XQueries work.

## Rules of the engine

* **Everything is an index into `World`**, and `World` is passed as `mut w`. Copy what you need out of a `Vec` first
  (`let x = w.nodes[n]`), then change `w`.
* **Operand stack.** An evaluation pushes its result on `w.st`. The caller remembers `let b = w.st.len()` before and
  truncates after. A value that has to survive goes to the variable stack (`to_vars`, gone when the block ends) or the
  heap (`keep`). When in doubt, `keep`.
* **`w.tree`** says where instructions write: to the builder on top, or as items on the stack. Whoever changes it puts
  it back. `w.xc.temp` says that this is a temporary output state, where `xsl:result-document` is an error.
* **Types say what is meant.** What users see takes a `SourceUri` for something to read, a `DestinationUri` for something to write, a `Name` for a mode,
  a template or a function, or a `str` for a text. Never a `str` for a place, or a `u32` for anything. Inside, a URI is a symbol or a `str` that `resolve_uri` made, and `fetch_at` turns it into a `SourceUri` for `Outside`. New public functions
  follow this.
* **Errors.** `w.save()` and `w.restore(m)` put the stacks back; only code that catches an error needs them. Code between
  the two may leave everything in disorder. An error gets its line from the innermost instruction (`World.placed`).
* **Static errors** are collected in `w.reported`: `World.content` goes on after a bad instruction, and `compile_package`
  after a bad declaration or body. Code that fails may leave the compiler anywhere, and `Xc.return_to` puts it back. A new
  field in `Comp` that changes while compiling belongs in `Place`. Report an error that comes from a used package with
  `report_last`, as the package may have reported it already.
* **Depth.** Everything that can nest without end calls `w.deeper()?` and takes 1 from `w.depth` when it is done, or is a loop with a
  list of what is open (`copy_inside`, `serialize_node`). `World.eval` counts for all operations. One step may take at most
  `STEP_BYTES` of the stack, together with all functions up to the next step: a big function that is inlined into
  `eval_do_more` makes every rare instruction pay for it, so those have `@inline(never)`. Chains of operators are trees that
  lean to the left: a loop that builds one calls `w.link`. Add new instructions and functions to `tools/torture/cases.txt`. To see how
  much room is left, build with `perform(a.0, a.1, a.2 * 3 / 2)` in `cli/main.blood`, which gives it two thirds of the stack that it
  believes to have. No case may crash even then.
* **Ranges.** `Item.Range` stands for more than 100,000 integers, alone on the stack. Call `w.expand(b)` before you count
  or index items, or handle it. The same goes for a result that is kept as a member or key, or stands next to others, as in a
  loop: `w.eval_part(e)`. A loop over a range asks `steps_from` or `few_steps` first. This was forgotten in a dozen places, so run
  `tools/ranges.py` after adding a function or instruction, and add it to the list there.
* **Namespaces** of an element are complete: an index to all prefixes in scope. A copy brings its own and adds what the
  new parent passes on. An element in no namespace ends the default one for all below it (`passed_on`). `Builder.pass` is what an open element passes on: with `inherit-namespaces="no"` that is not
  nothing, but what it took over itself.
* **Traps kill the process.** Arithmetic on values from outside needs `checked_*`, and a slice of a string must start and
  end between characters.
* **Values are 32 bytes and slow to move.** An `Option<Item>` or a `Result` with one goes through memory several times, which
  took 60 ns for one addition. What runs millions of times keeps small integers in registers (`small_int`), uses a variable
  where it lies (`ready_arg`), and only falls back on `Item`. Look at `blood build --emit ir`, and measure: two of our three
  guesses about what was slow were wrong.
* **Ask for no more than is needed.** A step with a position, or in a question like `exists` or `not`, goes from node to node and stops (`World.nth_node`). It used to collect the whole axis first, so `following-sibling::b[$i]` for each `b` was quadratic.
  `Filter.plain` says that a predicate does not ask for a position. A reverse axis is in a `Sorted`, which only yes or no questions may look into (`any_of`).
* **Joining one by one is quadratic too.** `map:merge` with `combine` copied all earlier values for each new one, and took 40 GB for 500,000. Collect, and join once.
* **A hash is only as good as what it is made from.** Numbers were hashed by their double, so all integers within 16,384 of each other at 10^20 had one hash, and a map of 4,000 of them took 100 times as long. `exact_hash` is for
  `op:same-key` and wherever no double can come, and `key_hash` for `eq`, which rounds. `key()` and joins still have the second one.
* **Count the bytes that a change copies.** `map:put` copied a path of 25 entries with 80 bytes each. That was fast enough to go unnoticed, and took 1.3 GB for 600,000 changes to one map. Now it is 0.2 GB, and three times as fast.
  Look at the memory too when you look for what is slow.
* **No quadratic surprises.** `base_uri`, `root_of` and `path_of` walk up the tree. Calling one for each node made the
  identity transform quadratic in depth once.

* **XPath and XQuery share a parser, and XSLT and XQuery their instructions.** `c.q.on` says that an XQuery is being read, and `w.pr.xq` that one runs. Rules and codes differ in about 20 places, and each asks for itself. A nested
  `fn:transform` has a `Prog` of its own, so it has the rules of XSLT. Run all three suites after a change in `xpath`, `eval` or `xsl_run`.
* **A function item can outlive the stylesheet that made it**, when `fn:transform` gives one back. So each knows its `prog`, and calling it makes that one run again (`World.switch_prog`). Make them with `w.add_fun`, and put what belongs to one
  stylesheet into `Prog` or `Idle`, never elsewhere in `World`.
* **While `w.tree` is on, a constructor writes at once and a value waits.** So what is in braces in an XQuery is an `I.Enclosed`, which is worked out with `tree` off. No new operation may evaluate a part with `tree` still on.
* **What only XSLT has is behind `Outside.languages()`** where XPath or XQuery could reach it: instructions, `fn:transform`, packages. Services are wired when Blood compiles, so a layer that says `.XQuery` or `.XPath` keeps it out of
  `bloodquery` and `bloodpath`, and `tools/dev.sh` says when it is back. An instruction that XQuery makes belongs in `eval_do` or `eval_do_more`, and one that only XSLT has in `eval_sheet`. To see that nothing is missing, let `suite/disk.blood` say
  `.XQuery` once: only tests with `fn:transform` may fail. A table of functions cannot do all this: stored functions have no `needs`, and no type may hold a function that takes the same type.
* **Law or Saxon? Ask `w.saxon`.** Where the specification leaves room, do as Saxon does, always. Where Saxon breaks it, follow the specification, and Saxon when `w.saxon` is on. Then it goes into the table in [docs/SAXON.md](docs/SAXON.md), into
  `salt/saxon_tests.blood` with both answers, and into `tools/saxon.xq` or `saxon.xsl`, which compare with Saxon itself. Do not copy what Saxon does only half, and nothing that depends on Java: that is listed there too. `build/suite KIND --saxon` may lose no test.
* **Leaving out work must not leave out an error that has to be there.** `xq_tidy` only does what is safe without knowing more, and `World.mentions` says yes to everything that it does not know. Teach it a new operation, or it gets slower, never wrong.
  A join that cannot tell, or fails, goes back to comparing all with the `where` as it was written. A float next to a decimal gave no rows once, and no W3C test saw it: `tools/xqueries.txt` has such cases.

## Checking ourselves

* The score counts only tests that Saxon-HE passes. Codes must match exactly.
* The driver evaluates assertions with our own XPath. So `assert-xml` has a comparison of its own (`suite/check.blood`),
  and `tools/differential.py` compares the program's output with Saxon's.
* As Saxon's driver does, `assert-xml` ignores text that is only whitespace, and `as` on a parameter in the catalog
  does not fail a test. `assert-serialization` is strict: apart from whitespace at either end, the text has to be the same.
* **Measure on a quiet machine, and look at what is running first.** `java` in the path of Windows can be a small launcher.
  A timeout ends that, and the JVM behind it runs on: two of them made our build times look 60% longer. For times and memory
  start `bin/java.exe` of the JDK, without the options that `differential.py` has, which slow Saxon down.
* **A time for a test can be a time for the web.** Two tests that wait for pages which are not there were 22 of the 26 s of Saxon in the XPath suite. Look at the slowest single tests before you believe a sum:
  `tools/suites.py` lists them.
* **A check that always passes looks like one that works.** After changing the driver, break the check on purpose once and
  count the tests that fail.
* **Read the dependencies of a test.** Pairs of tests want opposite results, one for XML Schema 1.0 and one for 1.1, or one
  with assertions and one without. The driver sets `xsd10`, `xml11`, `assertions`, `language` and `xinclude` from the
  catalog.
* Any of the static errors that are reported will do, as with Saxon's driver. Look at the first one all the same.
* `unparsed-text-2002` and `2003` read pages from w3.org. Without a network they show up as `LOST`.

* **What an example needs often belongs in the library.** When two examples do the same three lines, `salt/embed.blood` lacks a function. An
  example that is longer than a page is a sign too. Names from inside the engine (`Xc`, `Comp`) have no place in one. There are three ways in, `Stylesheet`, `XQuery` and `XPath`, one for each language, and `World` is
  inside: do not add another way to do the same. Our own command line program goes in that way too. When it needs something that is not there, every program does, so it goes into the library.
  That move alone put right how `!method=json` works.
* **`pub` is for programs**, and belongs into `docs/SALT.md`. Everything else in `salt/` has nothing in front of it. It cannot be `priv`: a `priv` method is only for its own file, and `suite/` looks inside.
  A test in `cli/main.blood` sees to it that no method of `World` is `pub`.
* **A test says what it is about.** In `salt` and `cli` its name begins with `xslt:`, `xpath:`, `xquery:`, `xml:`, `output:`, `regex:`, `numbers:`, `characters:`, `library:` or `cli:`, so that people see at a glance that
  their language is tested. [docs/SUITE.md](docs/SUITE.md#unit-tests) has the list.
* **An example needs tests with numbers worked out elsewhere.** `docs/EXAMPLES.md` shows whatever comes out, also when it is wrong.
* **Try big things that others wrote, through the library and not only the command line.** DocBook did not load with the default stack, because operators in all patterns were counted
  together. All tests passed, as the programs run on 1 GB.
* **`XPath` lives on after an error, a run does not.** What works for a program that ends (leaving the stack, `depth` or the heap as they are when something fails) breaks the next question.
  Everything that `XPath` calls has to put back what it found, and answers that are not kept take no room: see the tests of `XPath`.
* **Examples find what tests do not.** The first ones showed that indented JSON, doubles in JSON, and `($found, error())[1]` were not as
  with Saxon, while all 30,000 W3C tests passed. Write what people would write, and compare.
* **`(a, b)[1]`, `head`, `exists` and `empty`** stop as soon as they know (`World.eval_nth`). `for`, `!`, `=` and `some` still work out all of
  their list first, which Saxon does not: that only matters when a later item is an error.

## Workspaces

There are two: this folder, and `examples/cellar`. [docs/CELLAR.md](docs/CELLAR.md#a-workspace-of-its-own) explains it to others.

* **A workspace is what is built together, not what is stored together.** Blood reads all packages that any member needs, also to build a program that needs none of them. With `http`, `tls` and `sql` for one
  example in the workspace, building `bloodsalt` from nothing took 25 s and not 8, and a debug build with nothing changed 0.8 s and not 0.4. 0.0.28 and 0.0.29 are the same in that.
* **So a member that brings packages from outside gets a workspace of its own**, unless the engine needs them too. The engine has none, and its workspace has no `package.lock` and no `grants`: keep it so.
* **Nothing leads out of a workspace but Git.** A member outside the folder is refused (`not inside the checkout`), and so is a `.Path` to one. The cellar gets `salt` with `.Git` from GitHub, as everybody else
  does, which tests that way too.
* **That is the engine at the commit in `examples/cellar/package.lock`**, and pushing does not move it: only `blood pkg update salt` there does. For the engine as it is here, `sh tools/cellar.sh` makes a workspace of copies in `build/cellar`, and `tools/dev.sh`
  runs the tests there. How to move it is in [Versions](#versions). When the cellar needs something new from the engine, then until that is done `blood test` there fails and `tools/cellar.sh` does not.
* **`blood test`, `blood check` and `blood lint` see one workspace.** Here they pass over the cellar without a word: its 8 tests are not among the 189. `tools/dev.sh` runs both. After a change in the cellar, run all
  three in `examples/cellar` too.
* **A new version of Blood** goes into both `workspace.blood`, and then `blood pkg update` in `examples/cellar`, because Blood's own packages have the version of the compiler. On Windows `blood update` only prints
  how to install it, and a Blood that is newer refuses a workspace with an old pin.
* **A build that got slower says nothing.** All tests passed, and only an upgrade of Blood made us look and see that ours took three times as long. After adding a package or a member, time a build with an empty `BLOOD_CACHE_DIR`,
  as the README shows, before and after.

## What we learned about Blood 0.0.28

* **Views escape.** `.clone()` of a borrowed `str` or of a slice can still be a view, and then storing it is refused
  (`view_escapes`). `own(s)` in `chars.blood` makes a copy for certain. The same goes for `s[a..b].split(..)`.
* **`$`** starts an interpolation in every string. A dollar is `$$`, and before an interpolation `$$${name}`.
* **`is` binds only on the straight path**: `x is .Some(v) && f(v)` works, `x is .None || f(v)` does not bind.
* **`test` is a keyword**: write `r#test`.
* **Parameters do not change.** When one has to, take it under the name of what comes in and copy it: `fn roman(number: i64)`, then `let n = number`. `let n = n` works too, but `blood lint` counts it.
* **Constant arrays need their exact length.** Functions that take `[str]` accept them.
* **Characters** from `.chars()` need `let u: u32 = c` before arithmetic.
* **Closures that capture cannot be stored**, so an evaluator made of closures is out. A `Copy` enum of operations in one
  `Vec` is what works, at about 5 ns for each.
* **Tail calls are not promised.** We have our own: a pending call that the caller's loop makes.
* **The main stack is 8 MB** on Windows and mostly elsewhere. `std.sys.Thread.spawn` takes `stack_bytes`, so both programs work
  on a thread with 1 GB. What runs there cannot ask for the environment. Unit tests run with the small stack, so
  recursion in them must stay shallow.
* **`std.sys.argv_command` throws standard output away.** `std.sys.command` with `std.sys.arg` captures it.
* **A program cannot be a dependency**, so what two programs share is a library of its own.
* **`blood run` and `blood build` skip a `@derive` that the program does not use.** Our compile-time checks are such ones, so only `blood check` makes them. When we wrote them, with 0.0.28, all three did.
* **The compiler can run our code.** A `@deriver` gets the struct with the defaults of its fields, and `std.meta.Refused` stops the build with
  words of our own: `salt/checked.blood` runs the parser and the whole stylesheet compiler there. It counts steps (`@budget`), and the answer is
  remembered until the struct changes. Constants can call functions too, but a failure there only says `assertion_failed`.
* **`blood run` links again every time**, about 0.4 s for us with everything cached. Only single files that use nothing but `std` are kept. For
  timing, build the program and run that.
* **Several programs in one package** work when each file has a namespace of its own: `blood run examples.hello.main`.
* **`std.sys.cwd` needs FFI**, so `cli/package.blood` has an `ffi` entry although nothing else there needs one.
* **`pkg/xml`** is a tokenizer. It has no namespaces, no DTDs and no tree, which is most of the work, so it is not used.
* `blood build --lto thin` takes 5 to 15 seconds and gives a program that is fast enough to run 8,000 tests in 7 seconds.
  There is no reason to test with a debug build.
* `blood test` runs only the tests that a change can reach. After a change in `world.blood` that is all of them.
* **`std.perf.rss_bytes()` cannot be called from a layer on Linux**, and on Windows it can. Blood then says that the layer is not provided in `main`, which is not the reason. A plain function can call it.
  So try on Linux what uses a new part of `std`: Docker, `ubuntu:24.04`, `clang`, `lld` and the archive of Blood's release are enough.
* **A build for Linux needs no Linux**: `sh tools/build.sh --target linux-x64`, and [TOOLS.md](docs/TOOLS.md#for-linux-on-windows-crosspy) says how. To test one, `python tools/cross.py suite.main` and a container
  with nothing installed. `BLOOD_CC` has to be an `.exe` on Windows, a script is refused, and Blood takes `CCC_OVERRIDE_OPTIONS` out of the environment of clang. The `suite` starts itself again as `build/suite`, so that is where it has to be.

## Versions

`salt`, `files` and `cli` have one version, in each `package.blood` and in `salt.VERSION`. A test compares them. Raise it with
every commit that changes what the programs do: the last number for fixes and speed, the middle one for something new or for
different behaviour. `tools/differential.py` has it too.

The cellar has the engine of the commit in its `package.lock`, so it needs a commit of its own after each one that changes `salt/`:

1. Commit the engine, and push it.
2. `blood pkg update salt` in `examples/cellar`, then `blood check` and `blood test` there.
3. Commit `examples/cellar/package.lock`, and push that.

The two cannot be one commit, as a commit cannot hold its own number. `tools/dev.sh` says when the cellar is behind.

A release on GitHub is made with `python tools/release.py`, when everything is pushed: see [TOOLS.md](docs/TOOLS.md#a-release-releasepy). Publishing it is for the owner.

## The look

`docs/banner.png`, `docs/suites.png`, `docs/speed.png` and `docs/build-time.png` are pictures of the web pages next to them. Edit the `.html`, never the `.png`,
then run `python tools/draw_docs.py` and look at them. The rules for colours, type, stamps and bars are those of
[Bloodwarden](https://github.com/fancellu/bloodwarden/blob/main/AGENTS.md#the-look). Ours is one part more: **code as a
picture**, in letters cut from red hatching (`.code`, and `.code.fine` for small ones). It has to be code that runs. Every picture has alt text with all its
numbers, and when the numbers change, both do.

## Style

Follow `blood guide style`. Comments say what the reader cannot see: why, a rule of the specification, a trap. Error
messages are for the author of the stylesheet, in plain words, with what was found and what was wanted.
Commit messages have no attribution lines.
