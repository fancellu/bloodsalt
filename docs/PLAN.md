# Bloodsalt: plan

An XSLT 3.0 and XPath 3.1 processor in Blood 0.0.30, modelled on Saxon-HE 13.1. XQuery 3.1 came later, and has [a page of its own](XQUERY.md).

## What "done" means

Saxon-HE 13.1's own W3C test drivers were run on this machine (December 2026) to make a baseline:

| Suite | Cases it ran | Saxon-HE 13.1 passes |
| --- | --- | --- |
| W3C `xslt30-test`, `-lang:XT30` | 8,366 | 8,222 |
| W3C `qt3tests`, `-lang:XP31` | 22,062 | 22,001 |

Those passes are the denominator. **Score = how many of the tests Saxon-HE 13.1 passes that Bloodsalt passes too.**
What HE itself skips (schema-awareness, streaming, `XSLT20`-only cases) is out of scope. So are the XSLT 4.0 drafts,
which HE has only behind a switch, plus the Java APIs and extension functions in Java. XQuery was too, at first.

`saxonc-resources` has only samples and API tests for the C++/Python/PHP bindings. Its sample stylesheets become smoke
tests; the W3C suites (which its driver runs as well) are the real specification.

## Not a transliteration

Saxon is 442,000 lines of Java built on garbage collection, subclassing (about 150 `Expression` classes) and shared
immutable objects. Blood has none of those: values have one owner, there is no `dyn`, and `Shared<T>` is linear. So we
port *behaviour* (algorithms, error codes, edge cases, checked against the Java source and the running jar), not classes.

## Architecture

Everything is an index into an arena, and everything passed around is `Copy`.

```
bytes -> XML parser -> nodes -+
                              +-> stylesheet compiler -> ops -> evaluator -> builder -> nodes -> serializer -> bytes
        XPath text -> parser -+
```

* **One `World` struct, passed as `mut w`.** It holds the interned strings and names, the text buffer, nodes, ops, big
  numbers, maps, arrays, function items, the operand stack and the variables. A run frees everything at the end: a
  region, as for a CLI process. *Trade-off:* a very long transformation keeps its garbage. Mark-and-truncate of the text
  buffer at safe points is a later optimisation.
* **Text** lives in one growing `str`. An `Item.Str` is `{ type, at, len }`, so `substring`, atomizing a text node and
  copying a string never copy characters.
* **Nodes** are a `Vec<Node>` of flat 40-byte records in document order: element, its attributes, then its subtree.
  Fields: `kind`, `name`, `parent`, `end` (one past the subtree), `prev` (sibling), namespace map, text span. A node's id
  is its identity and its document order. Trees being built live in pooled builders and are appended when finished, so
  nested construction cannot interleave.
* **Namespaces**: each element has the id of an interned, complete prefix-to-URI map, like Saxon's `NamespaceMap`.
  An element's namespace nodes are made on demand as `Item.Ns { parent, prefix, uri }`. One without a parent
  (`xsl:namespace` on its own) is a real node, because two of them are never the same node.
* **Items** are a 24-byte `Copy` enum: node, string-like, integer (`i64`, spilling to a `BigInt` handle), decimal (`i64`
  and scale, spilling likewise), double, float, boolean, QName, date/time, duration, binary, map, array, function.
* **Ops** (the compiled form of XPath *and* XSLT) are a `Copy` enum in one `Vec<Op>`; children are indices. The evaluator
  copies an op out before running it, so nothing is borrowed from `World` and `xsl:evaluate`, `fn:transform` and closures
  can add code at run time.
* **Evaluation** is a tree walk over an operand stack: `eval(mut w, op)` pushes its result; the caller remembers the
  height before. Variables are `{ at, len }` ranges on a second stack. A prototype runs at 5.5 ns per op.
* **Big ranges** stay compressed: `1 to 3000000000` is one `Item.Range` on the stack. What can use it as it is (`count`,
  `subsequence`, predicates, loops, folds) does; anything else expands it, up to a limit.
* **Tail calls** are in the evaluator from the start: a call in tail position leaves a pending call for the loop in
  its caller. Blood does not promise tail calls itself.
* **Laziness**: local variables are evaluated where they are declared (so `xsl:try` cannot catch an outer variable's
  error, as `try-028` wants); global ones on first use, outside any `xsl:try`.
* **Closures** copy what they capture into the heap. References to functions that depend on the context (`position#0`,
  `current-group#0`) capture that context too.
* **Instructions** write to the current output: a sequence (the operand stack) or a tree builder.
* **Maps** that are made in one go are lists in an arena with a hash table. `map:put` and `map:remove` leave a big one as it is and put a note on top, as Saxon does. The notes are a persistent tree with 16 ways at each fork, by the hash of the key. So one change to a map of a million entries takes one entry, and a map that grows one by one copies four or five small forks each time. Both keep the order of insertion. **Arrays** are
  flat ranges.
* **Outside world**: a service, `salt.Outside`, with `fetch(uri)`, `message(text)`, `env(name)` and so on. The library has
  `caps: []`. It also has `store(uri, bytes)` for results, and `now()`, which is asked once for each run.
* **Packages** (`xsl:use-package`): a use *with overrides* compiles its own instance of the used package, with the
  overrides bound in place, all the way down. Uses without overrides share one instance, so a diamond has one set of
  global variables. No run-time indirection is needed.
* **`xsl:try`** writes into a builder of its own, added to the real output only on success.
* **`fn:transform`** runs in the same `World` with the program state swapped out, so nodes keep their identity.

### Why not `pkg/xml`

It is a sound chunked token scanner, but it leaves out what XSLT needs: namespaces, tag matching, line-end and attribute
normalisation, internal and external DTDs (entities, default attributes, ID types) and tree building. Adding those around
it is more work than a parser that writes straight into the node arena.

### Reused

`std.bigint`, `std.text` (canonical normalisation, simple case mapping, shortest floats) and `std.f64`. Not the rest of
Unicode: `std` has no general categories, no compatibility decompositions and no case mappings to several characters, and
the tables in `pkg/regex` are private. So `tools/make_unicode.py` writes `salt/unicode_data.blood`. The *engines* of
`pkg/regex` are not usable either: XPath regexes need back-references, class subtraction, `\i \c`, `\p{IsBlock}`
and exact `FORX0002` errors. We write a backtracking matcher.

## Layout

Each folder has a page: [salt](SALT.md) is the library without capabilities, [files](FILES.md) is what the programs share,
[cli](CLI.md) is `bloodsalt`, [suite](SUITE.md) is the W3C driver with Saxon's results in `suite/golden/`, and
[tools](TOOLS.md) has the scripts.

## Milestones

*All done in December 2026: all of QT3 and all of XSLT. What is left is in the README.*

Each is test-first: turn on test sets, watch them fail, make them pass, never lose one (a ratchet file).

1. **Foundation**: world, interning, XML parser with DTD, IDs, unparsed entities, encodings, tree, XML serializer.
2. **XPath**: lexer, parser, evaluator with ranges and tail calls, atomic types and casts, functions, regex, formats,
   maps, arrays, higher-order functions, JSON. QT3 driver on. *Goal: 90% of QT3 golden.*
3. **XSLT core**: static expressions (`use-when`, static parameters, shadow attributes: they decide what is compiled),
   modules, templates, modes, patterns, variables, functions, sorting, grouping, keys, numbering, output methods. XSLT
   driver on. *Goal: 70%.*
4. **XSLT 3.0**: packages, accumulators, iterate, merge, try, evaluate, `fn:transform`. *Goal: 90%.*
5. **Tail**: failures by size, performance (key indexes, early exit), CLI, docs. *Goal: 95% or better.*

## Risks

| Risk | Answer |
| --- | --- |
| A trap (overflow, bounds) kills the process | checked arithmetic in value code; the runner isolates crashes and counts them as failures |
| Deep recursion: Blood fixes the main stack at 8 MB on Windows (a prototype with tiny frames overflowed between 20,000 and 60,000 levels; ours will be bigger) | everything that nests counts against a limit that comes from the size of the stack, and raises an error; tail calls for functions and templates; the programs run on a thread with 1 GB; trees are copied and written by loops |
| Memory only grows | measured per milestone; mark-and-truncate if needed |
| Collation (UCA) needs large tables | approximate through decomposition, note what is missing |
| We grade our own homework, since the driver uses our XPath | error codes must match exactly unless the test says `*`; `assert-xml` has its own comparator; `tools/differential.py` runs passing tests through the CLI and the Saxon jar and compares the outputs |
| Blood has no compatibility normalization (NFKC, NFKD) or Unicode blocks | tables generated by `tools/make_unicode.py` |
| Licence: Saxon-HE is MPL 2.0 | publish under MPL 2.0 with credit; test suites are not copied |

## Review

### The plan

Gemini Neon reviewed the first version of this plan. Accepted: compressed ranges, tail calls from the start, context
capture in function references, real nodes for parentless namespaces, rollback, exact error codes, the differential
check, the missing Unicode tables, static expressions in milestone 3. Not accepted: a binding table for packages
instead of instances (sharing instances without overrides answers the diamond case; `override-f-012` to `018`,
`package-017` and `use-package-160` decide), an explicit frame stack for *all* calls (only tail calls need it), and a
separate `World` for `fn:transform`.

### The XPath engine

Neon's first code review had 22 findings, each with an example: back-references that compared bytes, ranges and dates that
overflowed, entities without a limit, functions that did not know compressed ranges, and more. Nearly all were fixed at
once, and deep recursion and `fn:path` later. Still open: `assert-xml` in the test driver compares names but not which prefixes are in scope.

### The XSLT engine

The second review had 24 findings, 20 of them reproduced: three crashes (a function item for `regex-group`, `post-process`
of `fn:transform`, `start-at` of `xsl:number`), state that errors or `fn:transform` left behind, a cache that mixed up equal
values, and five kinds of quadratic time. They are fixed, and most are tests at the end of `salt/xslt_tests.blood`.

The third review looked at what came after: the last failing tests, time zones, XInclude, reading from the web, and reports
of several static errors. It had 20 findings, 16 of them reproduced, and all are fixed. The most serious were an `xi:fallback` whose
own attributes damaged the tree, results of `new-each-time="no"` that a tail call through a function item forgot, and
patterns that took the counts of another tree. It also found that the test driver was too kind to `assert-serialization`.
It compares the exact text now, and no test was lost. Checking that against Saxon showed a missing line break before
`<!DOCTYPE`, which no W3C test looks at. The tests are at the end of `salt/xslt_tests.blood`.

The last review was by another model, Gemini Carbon, of everything. It had 24 findings, all reproduced: a namespace context for
`xsl:evaluate` that was no element ended the program, and so did ranges near the end of 64 bits; every source of an
`xsl:merge` after the first evaluated its `for-each-item` in the wrong place; several functions forgot that a range can be compressed;
and searching with a UCA collation took cubic time. All are fixed. Comparing each function and instruction with a range
as it is and written out (`tools/ranges.py`) then found the same mistake in `fn:for-each`, `xsl:for-each` and other
instructions with a body, which no review had seen. We differ from Saxon on purpose in a few places: `count` and `tail` of a range longer than
Saxon allows, a position beyond 2^31 in one, a processing instruction like `<?xml-model?>` at the start of an external
entity, which Java's parser drops, `=` between integers and an `xs:float`, which Saxon answers differently from
`eq`, and a needle with only ignorable characters, which the specification says is found everywhere.

Not done, on purpose:

* **A sandbox for stylesheets.** A stylesheet can read and write what the user can, as with Saxon. The README says so. A
  program that uses the library decides with its own `salt.Outside`.
* **Rules by kind of node.** Rules for elements are found by name, all others are tried in order. With 1,000 rules for
  attributes and 10,000 elements that took 0.1 seconds.
