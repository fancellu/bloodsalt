# XQuery 3.1

XQuery is XPath with more in it: every XPath expression is an XQuery already. What comes on top is building XML with `<a>{...}</a>`, loops that sort and group, functions and
variables of your own, and modules.

```xquery
for $b in //book
where $b/price < 30
group by $year := $b/@year
order by $year descending
return <year n="{$year}" books="{count($b)}">{$b/title}</year>
```

```sh
build/bloodsalt -q:examples/xqueries/invoices.xq -s:examples/data/books.xml -o:build/invoices.html free-from=20
build/bloodsalt -qs:'for $i in 1 to 3 return <n>{$i}</n>' -pretty
```

[CLI.md](CLI.md#xquery) has the options, [SALT.md](SALT.md#an-xquery) says how to use it in a program, and [EXAMPLES.md](EXAMPLES.md#xquery-answers-from-an-xquery) has two that run. This page says what is
there, how it differs from Saxon, and how it works inside.

## What is there

All of XQuery 3.1 that Saxon-HE 13.1 has. Its own test driver, run over the W3C suite `qt3tests` as XQuery, passes 30,116 tests, and we pass all of those. 21,898 of them are XPath as well.

**Not there**, as Saxon-HE does not have it either: schemas (`import schema` and `validate` are `XQST0009`), `fn:load-xquery-module` (`FOQM0006`), XQuery Update, streaming, static typing, and
pragmas, which are skipped. `declare function ... external` can be written, but there is no way yet to say in Blood what such a function does.

**Different from Saxon**, in what we know of:

| | Saxon-HE 13.1 | Bloodsalt |
| --- | --- | --- |
| two functions that call each other 100,000 times, as their last step | no stack left | works: such calls take the place of their caller |
| an error in `try`, after something else has been worked out | `XTDE3530`, a code of XSLT | `catch` gets it |
| `let $x := (1, error()) return $x[1]` | 1 | the error: see [below](#what-nobody-needs) |
| trees that have nothing to do with each other, as in `$b \| $a` | some order | another order. The specification allows any |
| groups, when no `order by` comes after `group by` | in any order | in the order in which they first appear. The specification allows any, so an `order by` before `group by` promises nothing |
| `method=adaptive` with `omit-xml-declaration=yes` | an XML declaration before each node all the same | none |

## Speed

Whole jobs on a document of 60,000 orders (8 MB), in seconds, as for [stylesheets](TOOLS.md#speed-benchmarkpy). `python tools/benchmark.py join report rebuild windows` does it again.

| XQuery | Bloodsalt | Saxon as a command | Saxon in a warm JVM |
| --- | --- | --- | --- |
| [join](../tools/benchmark/join.xq): 1,500 orders with 1,500 orders | 0.08 | 1.06 | 0.33 |
| [report](../tools/benchmark/report.xq): filter, group, sort, count | 0.15 | 0.85 | 0.14 |
| [rebuild](../tools/benchmark/rebuild.xq): every node again, by a function | 0.46 | 0.97 | 0.23 |
| [windows](../tools/benchmark/windows.xq): averages over ten at a time | 0.11 | 0.79 | 0.13 |

**Joins** are why the first is so fast. `for $a in A, $b in B where $a/cust = $b/cust` would compare each with each. When B does not depend on `$a`, it is worked out once and its items are found by their keys. It has to be `for`
with `where` right after it, and a comparison with `=` or `eq` in that, alone or with `and`, of paths and built-in functions, not of functions of your own. In a
predicate, `B[cust = $a/cust]`, it is not done. When keys are of kinds that an index cannot tell apart, or anything fails on the way, each is compared with each after all.

**What is slow:** a function that builds an element around the result of itself copies each level again. Twice as deep takes four times as long: 0.14 s at 2,000 levels, 0.54 s at 4,000. Functions of
XSLT have that too.

## What nobody needs

XQuery lets a processor leave out what it does not need, and people rely on it. So we do, here and in XPath:

| XQuery | Gives |
| --- | --- |
| `let $x := error() return 5`, also in chains | 5: variables that nobody uses are left out, unless they have a type, which has to be checked |
| `let $x := error() return if ($rare) then $x else 5` | 5: a `let` goes into the only branch that uses it |
| `local:f(error())`, when `f` does not use it | 5, unless the parameter has a type, which has to be checked |
| `some $x in (1, error()) satisfies $x eq 1`, `(1, error()) = 1` | true: it stops as soon as it is known |
| `(for $i in 1 to 1000000000 return $i)[1]`, `head`, `exists`, `empty` | at once |

What is used somewhere is worked out as a whole where it stands. Saxon goes further, and works out each item when it is read. We do not: a variable is 8 bytes without room for a promise, and each place that reads one
would have to look.

## How it works

`salt/xpath.blood` is the parser for both. It reads characters and not tokens, which is a piece of luck: in most XQuery parsers `<a>` needs a tokenizer that changes its rules in the middle. Here it is one more function. What only
XQuery has is in files of its own, and `Comp.q` says that this is an XQuery.

| File | What |
| --- | --- |
| `xq_module` | modules, declarations, names that come later, running |
| `xq_expr` | `switch`, `typeswitch`, `try`, pragmas, string constructors, references |
| `xq_ctor` | constructors |
| `xq_flwor` | FLWOR: rows, grouping, windows |
| `xq_tidy` | what nobody needs, and joins |
| `xquery` | `salt.XQuery`, for programs |

**Names that come later.** An XQuery can call a function that is declared further down, or in a module that imports this one. Such a name gets an `Op.Later`, and goes on a list. When all modules have been read, each is resolved,
and its operation is put in that place. So the text is read once. What depends on knowing the function waits as well: converting arguments, the type of the result, and marking tail calls (`finish_fns`).

**Constructors** are the instructions of XSLT, with other rules: the same attribute twice is an error and not the last one, `--` in a comment is not repaired, and `{1}{2}` is `12` where `{1, 2}` is `1 2`. Codes are chosen where the
error is made, with `w.pr.xq`. Translating them in one place at the end would change errors that an XQuery raises itself.

**What is in braces is worked out as a sequence, and then copied into the tree.** While `World.tree` is on, a constructor writes into the tree at once, and a number waits on the operand stack. So `<a>{1, <b/>}</a>` would come out
as `<a><b/>1</a>`. XSLT never meets this, because no XPath expression has an element in it. We tried both ways: letting the constructors in braces write straight into the tree, and holding back everything else, takes 30% to 50% less time
for XQueries that only build elements. But it has to know about each operation that there is, and what it forgets goes wrong without an error. `<a><b/></a>`, without braces, is not copied in either.

**Two sets of namespaces.** `declare namespace` says what a prefix means, and does not put it into elements. `xmlns:p="..."` on a direct constructor does both, for all constructors inside it. `Xq.outer` is the second one.

**FLWOR.** `for`, `let` and `where` are the loops of XPath in one another. `order by` and `group by` need to see everything first. What stands before them is a loop whose inside saves a row: the variables and the keys. Then
the rows are sorted or grouped, and the rest runs for each. With several of them, the next takes all of the one before as its source:

```
for $x in (3, 1, 2, 1)  order by $x  count $c  group by $x  order by $x descending  return ...

    rows by $x descending   <-  rows grouped by $x   <-  rows by $x   <-  for
```

Each has a list of rows of its own (`World.rows`), which goes when it is done.

**Types of variables.** `as` means two things. For parameters and results of functions a value is converted, as in XPath: an integer becomes a double. For variables it is only looked at, so `let $x as xs:double := 1` is an error.
XSLT converts in both.

**Lines.** Every expression has a line in `World.places`, and an error gets that of the innermost one (`World.blame`).

## How it came about

On 1 January 2027, in an afternoon. We measured first: the engine as it was, with no XQuery in it, passed 76% of the tests, as XPath and XSLT had most of it already. An experiment of 1,500 lines, which was thrown away, got to 98.8% and
showed which ideas hold. Gemini Neon attacked the plan, and later the code: 16 findings, each with an XQuery. The worst was a join that lost rows when an `xs:float` met a decimal, with all tests green. Another model, Gemini Carbon,
had the last look and found 10 more, among them a function item that had lost the stylesheet it came from. Where we disagreed, Saxon decided.

The XQueries of the W3C also found mistakes in what was there: a group in a regular expression kept what it had in the turn before, `json-doc` refused what JSON allows, `[ZN]` did not know the names of time zones in a country, and HTML left out
CDATA sections in elements of other namespaces. XPath and XSLT have these repairs too.
