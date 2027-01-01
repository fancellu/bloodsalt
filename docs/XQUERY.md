# XQuery 3.1: what it would take

**Nothing here is built yet.** This is the plan, and what we measured before writing it, on 1 January 2027 with version 0.11.0.

XQuery is XPath with more in it: every XPath expression that we can run is already XQuery. What comes on top is building XML with `<a>{...}</a>`, loops that sort and
group, functions and variables of your own, and modules. XSLT has nearly all of that too, so the engine can do most of the work already. What is missing is mainly a way to write it down.

```xquery
for $b in //book
where $b/price < 30
group by $year := $b/@year
order by $year descending
return <year n="{$year}" books="{count($b)}">{$b/title}</year>
```

## How far we are

Saxon-HE 13.1 was run over the W3C suite `qt3tests` as an XQuery processor (`-lang:XQ31`), as we did for XPath. It passes 30,116 tests.

| | Passes | Of Saxon's 30,116 |
| --- | --- | --- |
| Tests that are XPath as well, which we pass today | 21,898 | 73% |
| ... and those only for XQuery that today's engine passes without a change | 22,955 | 76% |
| ... and with an experiment of 1,500 lines, which is thrown away again | 29,753 | 98.8% |

The experiment was there to try the risky ideas below, and they hold. It left out modules (132 of the 363 failures), most of the settings for output (about 60), and many checks for mistakes. No
test crashed it. It is not good code, but it says that no wall is waiting for us.

We did not trust that number at once:

* With a mistake put in on purpose, 857 tests failed. So the tests do look.
* `assert-xml` does not compare namespaces, which could hide mistakes here. With a comparison that does, 9 more failed, all because of another prefix (`foo_1` and not `XXX`), and none for a missing namespace.
* Of 32 queries of our own, 31 gave what Saxon gives, apart from its XML declarations. In the last one, 100,000 calls of two functions that call each other, Saxon runs out of stack. Later
  ones, made to hurt, found the gaps that are listed below.
* `tour.xq`, the knight's tour that comes with Saxon, gives the same board.

### What the other tests need

Of the 8,218 tests that are only for XQuery, 7,161 fail today. They contain the following. Many contain several, so the last column says for how many a thing is all that is missing.

| What | Tests | Only that |
| --- | --- | --- |
| direct constructors, `<a>{...}</a>` | 3,414 | 1,563 |
| `declare function` | 2,004 | 1,050 |
| `declare namespace` and the default ones | 1,432 | 51 |
| computed constructors, `element a {...}` | 911 | 375 |
| `declare variable` | 750 | 357 |
| other declarations: `boundary-space`, `base-uri`, `order`, decimal formats | 464 | 151 |
| `declare option`, mostly for output | 362 | 3 |
| `for` and `let` with `as`, `at` or `allowing empty` | 301 | 106 |
| `order by` | 298 | 72 |
| `&amp;` and `&#65;` in strings | 186 | 48 |
| `where` | 180 | 59 |
| `try` and `catch` | 169 | 128 |
| modules | 130 | 55 |
| windows | 118 | 11 |
| `typeswitch` | 81 | 29 |
| `group by` | 61 | 19 |
| pragmas, string constructors, `ordered`, `switch`, `count` | 158 | 46 |

## What is there, and what is not

| | |
| --- | --- |
| **Is there** | XPath, all functions, types, maps and arrays, function items and closures, tail calls, regular expressions, trees and namespaces, output in all methods, the W3C driver |
| **Is there for XSLT, and fits with small changes** | constructors, `try`/`catch`, sorting, grouping by hash, global variables that are worked out when needed, decimal formats, output settings, `fn:transform` |
| **Is new** | the text of a query and its declarations, direct constructors, calls of functions that come later in the text, FLWOR, windows, modules |
| **Stays out, as Saxon-HE has none of it either** | schemas (`import schema`, `validate`: `XQST0009`), `fn:load-xquery-module` (`FOQM0006`, as today), XQuery Update, streaming, static typing |

## Design

### One parser

`salt/xpath.blood` stays the parser for both, with a flag for XQuery in `Comp`. It reads characters and not tokens, and that is a piece of luck: in most XQuery parsers, `<a>` needs a tokenizer that changes its
rules in the middle. Here it is one more function. Saxon does the same: its `XQueryParser` extends its `XPathParser`. A second parser would be 1,600 lines twice, and they would drift apart.

What is only XQuery goes into files of its own: `xq_prolog`, `xq_ctor`, `xq_flwor`, `xq_expr`. In `xpath.blood` there are only hooks. The experiment needed 34 lines there.

Small things that differ, and are easy to forget:

* `element`, `for`, `declare` and all others are still names: `$d/element/for/return` is a path. Look past the name for the `{` or `$` first.
* References such as `&amp;` count in strings and in `Q{...}`, but not in string constructors.
* `(: :)` is a comment in an expression and text inside an element.
* No XML parser has read the query before us, as one has with a stylesheet. So `xml:id="  x  "` has to lose its spaces and become an ID here, and the spaces in attributes have to be normalized.
* Ends of lines become `\n` before anything is read. The namespace axis is an error.
* `<a>  <b/>  </a>` loses its spaces, but not when `&#x20;` or an empty CDATA section is among them.

### Calls of what comes later

A query can call a function, or name a variable, that is declared further down or in a module that imports this one. So a name that is not known yet gets a place in `ops`, and goes on a list. When everything has been read, each
one on the list is resolved with what it needs, and its operation is put in that place. The text is read once.

What depends on knowing the function has to wait as well: converting arguments, `f(1, ?)`, `f#1`, the type of the result, and above all marking tail calls. That is so for functions without a name too. Otherwise two functions
that call each other would use up the stack.

The place in `ops` needs an operation of its own, which says "not known yet". The experiment put `Op.Nil` there, and other code took that for an empty sequence and left it out. Three tests failed because of that, and we blamed
something else at first.

### Constructors

They become the XSLT instructions that exist: `I.Elem`, `I.Attr`, `I.Doc`, `I.Try` and so on. But not everything is the same:

| | XSLT | XQuery |
| --- | --- | --- |
| the same attribute twice | the last one wins | `XQDY0025`, or `XQST0040` when it can be seen in the text |
| `--` in a comment, `?>` in a processing instruction | gets a space | `XQDY0072`, `XQDY0026` |
| numbers next to each other | `1 2` | `{1, 2}` is `1 2`, and `{1}{2}` is `12` |
| `text {()}` | | no node at all, but `text {""}` is one |
| the name of `element {...}` | a string | a string or a QName, which brings its own namespace |
| an empty document node | nothing | nothing, but no attribute can come after it |

**What is between `{` and `}` is worked out as a sequence, and then copied into the tree.** While `World.tree` is on, a constructor writes into the tree at once, and a number waits on the operand stack. So
`<a>{1, <b/>}</a>` would come out as `<a><b/>1</a>`. XSLT never meets this, because no XPath expression has an element in it. There is a clever answer, which lets constructors inside `{}` write straight
into the tree and holds back everything else. We built both:

| | W3C tests | 200,000 elements | 450,000, in three levels |
| --- | --- | --- | --- |
| clever | 29,753 | 163 ms | 182 ms |
| copying | 29,753 | 220 ms | 345 ms |

Copying is the one to begin with. It takes one line, and the clever one has to know about each operation that there is: whatever it forgets writes into the tree at the wrong moment, without an error. It can come later,
when a real query is too slow. Elements that stand directly in one another, as in `<a><b/></a>`, are not copied in either.

**There are two sets of namespaces.** `declare namespace` says what a prefix means, but does not put it into elements. `xmlns:p="..."` on a direct constructor does both, for all constructors inside it, also for
`element b {}`. So `Comp` needs a second map. `declare copy-namespaces` is only for what comes out of `{}`, and not for `<a><b/></a>`.

**Codes are chosen where the error is made**, at about 15 places, with a flag in `World`. The experiment translated `XTDE0410` to `XQTY0024` in one place at the end, and that is wrong: a query can raise an error
with such a name itself.

### Types of variables

`as` means two things. For parameters and results of functions, a value is converted, as in XPath: an integer becomes a double. For variables it is only looked at: `let $x as xs:double := 1` is an error (`XPTY0004`), and so is
`let $x as xs:string := <a>hi</a>`. That goes for `let`, `for`, `some`, `every`, `group by`, `declare variable` and the context item. XSLT converts in both, so this needs a new operation. The experiment converted everywhere, and at most
21 W3C tests noticed.

### FLWOR

`for`, `let` and `where` become the `For`, `Let` and `If` that we have, in one another. Those loops are as fast as they are now.

`order by` and `group by` need to see everything first. What stands before them is a loop whose inside saves a **row**: the variables and the keys. Then the rows are sorted or grouped, and the rest runs once for each. When there
are several, the next one takes the whole of the one before as its source:

```
for $x in (3, 1, 2, 1)  order by $x  count $c  group by $x  order by $x descending  return ...

    rows by $x descending   <-  rows grouped by $x   <-  rows by $x   <-  for
```

* Each has a list of rows of its own, so they can be in one another, in functions, and in `try`, which throws away the lists of what failed.
* Rows do not go to the heap, which is only freed at the end, but next to their list. `World.save` remembers how many lists there are.
* `count $c` has its counter outside all loops: after `for $a in 1 to 2 for $b in 1 to 3` it goes to 6.
* `order by` is not quite `xsl:sort`. With `empty greatest`, NaN comes after all numbers and before nothing at all; with `empty least` it is the other way round.
* `group by` is not quite `xsl:for-each-group`. An empty key is a group, two values are an error, and untyped values stay untyped.
* Windows are an operation of their own, for both kinds. Their start and end have up to four variables each.

### Modules

Each module is a `Pkg`, which has its own functions, variables and decimal formats already. `import module` copies the public names of another one, and only its own, not what that one imports. Modules may
import each other in a circle. That works because names are resolved at the very end.

One namespace can have several files. So `Setup` gets a list of modules, as it has one for packages, and `at "file.xq"` is read through `salt.Outside`. Unlike packages of XSLT, a library module sees the context item of the query.

### Lazy

XQuery lets a processor leave out what it does not need, and Saxon does. We work things out where they stand. Each of these is an error for us, and not for Saxon:

| Query | Saxon | What we do about it |
| --- | --- | --- |
| `let $x := error() return 5` | 5 | leave out variables that nobody uses, also in chains |
| `let $x := error() return if ($rare) then $x else 5` | 5 | while compiling, move a `let` into the only branch that uses it |
| `local:f(error())`, when `f` does not use it | 5 | do not work out an argument whose parameter is not used and has no type. With a type it has to be checked, and Saxon does |
| `some $x in (1, error()) satisfies $x eq 1`, `(1, error()) = 1` | true | stop as soon as it is known |
| `(for $i in 1 to 3 return if ($i eq 2) then error() else $i)[1]` | 1 | the same: `World.eval_nth` learns loops |
| an argument that is used only in a branch that is not taken | 5 | nothing: this stays different |

No W3C test depends on it, and the specification allows both. But people write such queries. It also saves work, and the last two helpers are good for XPath and XSLT too.

Values that are worked out when they are first read would cover all of it. We do not want them: a variable is 8 bytes without room for a promise, and each place that reads one would have to look.
A `let` must not move into a loop, where it would run many times, into a predicate, where `.` is something else, or into a `try`, which must not catch its error. Nor into a function inside: `let $x := <a/>` makes one
element, and each call of `function() { $x }` has to give that one.

## For people

```sh
bloodsalt -q:books.xq -s:books.xml -o:books.html max=30
bloodsalt -qs:'for $i in 1 to 3 return <n>{$i}</n>'
```

These are the options of Saxon's `Query` command. In a program it is a third type next to `Stylesheet` and `XPath`, with the same `Setup`, the same parameters and the same answers:

```
let cheap = salt.Query.load(salt.SourceUri.of("mem:/books.xq"))?
let html = cheap.param("max", 30i64).run(BOOKS)?
```

* A query can be checked while the program is built, as stylesheets are (`salt/checked.blood`).
* `declare function my:stock($id as xs:string) as xs:integer external;` is the natural place for **functions written in Blood**, which are on the wish list. It is not in this plan, but the grammar has the door.
* `-xpath:` stays. It must go on refusing what is not XPath.

## The way there

Each step ends with tests that were failing and no test that is lost, as always.

| Step | What | Tests that it is about |
| --- | --- | --- |
| **1. The driver** | a second list of Saxon's results, and all 30,116 go through the XQuery compiler, also those that are XPath. Assertions stay XPath, with a context of their own. Modules, external variables, output settings, namespaces in `assert-xml` | |
| **2. The query** | declarations, functions, variables, calls of what comes later, one `Pkg` for each module from the start, `declare option output:...` | `prod-FunctionDecl`, `prod-VarDecl`, `prod-OptionDecl.serialization` |
| **3. Building XML** | direct and computed constructors, two sets of namespaces, `try`, `switch`, `typeswitch`, string constructors | `prod-DirectConstructor`, `prod-DirElemContent.*`, `prod-CopyNamespacesDecl`, `prod-TryCatchExpr` |
| **4. FLWOR** | rows, `order by`, `group by`, `count`, `allowing empty`, windows | `prod-OrderByClause`, `prod-GroupByClause`, `prod-WindowClause` |
| **5. Modules** | importing, circles, several files | `prod-ModuleImport` |
| **6. For people** | `-q:`, `salt.Query`, examples with tests, docs. New cases in `torture`, `ranges.py` and `differential.py` | Saxon's own samples |
| **7. Lazy and fast** | the table above, then speed | `benchmark.py` with queries |

Steps 2 to 4 are about 2,000 lines, judging by the experiment, and the rest as much again with its tests. The program grows by about 5%. People who only use XSLT should not notice: `tools/benchmark.py` has to show the same times after each step.

## Risks

| Risk | Answer |
| --- | --- |
| XSLT and XPath get slower or break, as they share files | both suites and the unit tests run with every change, as now. New operations stay out of the fast paths (`@inline(never)`) |
| **Joins.** `where $x/@k = $y/@k` over 3,000 times 3,000 took 1.3 s, and all of Saxon 0.9 s. With a map by hand it is 0.05 s | step 7: find such a `where`, and look up the keys in a hash table. Until then, show how to do it by hand |
| A function that builds an element around the result of itself copies each level again: 0.14 s at a depth of 2,000, 0.54 s at 4,000, so twice as deep takes four times as long. Functions of XSLT do the same today | none that is cheap, as nodes lie in document order. Only the clever constructors, through calls as well, would help. Real documents are not that deep |
| Memory: what a query builds on the way is freed at the end | as with XSLT. Rows are freed early |
| The tests are kind: the W3C has many for errors, few for big queries | queries of our own against Saxon, more of them than for XSLT. Much of what this page says about differences was found that way, and not by a W3C test |

## Who said what

The plan was attacked by Gemini Neon, while an experiment outside this repository tried the same ideas.

* **Neon was right** about the second map of namespaces, `copy-namespaces`, codes in one place, chains of unused variables, what `group by` does to types, `as` on variables, arguments with a type, the empty document node,
  several files for one module, and that the driver comes first. It also found why the clever constructors had seemed to fail tests: a mistake of ours somewhere else.
* **The experiment was right** where Neon expected trouble: several `order by` in one FLWOR work with lists in one another, the missing comparison of namespaces had hidden nothing serious, and
  `declare variable $x := $x;` is `XPST0008`.
* **Both agree** on the rest: one parser, copying first, no values that are worked out later, and the order of the steps.
