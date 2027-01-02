# salt: the engine

`salt/` is the XSLT 3.0, XQuery 3.1 and XPath 3.1 processor itself, as a library. It asks for no capabilities (`caps: []`): it cannot
open a file or a connection. All that comes from outside comes through one service, `salt.Outside`, that the program
provides. The [command line program](CLI.md) and the [test driver](SUITE.md) are two such programs.

**[EXAMPLES.md](EXAMPLES.md) shows all of this in programs that run**, with what they print. Start there if you like to copy.

This page is about using the library and finding your way in the code. [PLAN.md](PLAN.md) says why it is built like this,
and [AGENTS.md](../AGENTS.md) has the rules to know before changing it.

## Using it

In the same workspace, a package needs `deps: [Dep { name: "salt" }]`. Then say where things are read from:

```
/// Stylesheets and documents from memory, and nothing else.
layer Memory(move files: Vec<(salt.SourceUri, str)>): salt.Outside {
    fn fetch(uri: salt.SourceUri) -> Vec<u8> fails { salt.Err } {
        for f in files { if f.0 == uri { return std.bytes.of_str(f.1) } }
        fail salt.err("FODC0002", "there is no $uri")
    }
    fn collection(uri: salt.SourceUri) -> Vec<salt.SourceUri> fails { salt.Err } { fail salt.err("FODC0002", "there are no collections") }
    fn message(text: str) -> () { let _ = text }
    fn env(name: str) -> Option<str> { let _ = name; .None }
    fn env_names() -> Vec<str> { [] }
}
```

`salt.Outside.Nothing` is a layer that refuses everything. For files there is a layer to copy in
[folder.blood](../examples/folder.blood), which reads one folder. For `file:` URIs of the whole disk, [files](FILES.md) has the functions.

| Method of `Outside` | What it gives |
| --- | --- |
| `fetch(uri)` | the bytes at a URI: stylesheets, documents, text, external entities |
| `store(uri, bytes)` | nothing: it writes a result, or fails when that is no place to write to. Without it, nothing is written |
| `collection(uri)` | the URIs in a collection; `salt.SourceUri.NONE` is the default one |
| `message(text)` | nothing: it shows a line to the user, from `xsl:message`, `fn:trace` or a warning. `attempt` has those of `xsl:message` after the run |
| `env(name)`, `env_names()` | environment variables |
| `now()` | the time, in nanoseconds since 1970: `std.sys.Clock.wall().ns`. Without it, `current-dateTime()` says 1970 |
| `languages()` | what the program is for: `.XQuery` or `.XPath` leaves XSLT out of it, see [below](#without-xslt). Without it, all is there |

### Without XSLT

A program that never touches `salt.Stylesheet` still has all of XSLT inside, because `fn:transform` is a function of XPath and XQuery. One line in the layer changes that:

```blood
    fn languages() -> salt.Languages { .XQuery }
```

Say `.XQuery` when you use `salt.XQuery`, with or without `salt.XPath`, and `.XPath` when that is all you use. Then `fn:transform` fails with `FOXT0001`, and everything else is as it was. Blood wires services when it compiles,
so what is behind them does not get into the program. It has to be the plain word for that. [`bloodquery` and `bloodpath`](CLI.md#smaller-programs-bloodquery-and-bloodpath) do it, and are 2.6 and 2.3 MB where `bloodsalt` is 3.4.

### Like Saxon

`salt.Stylesheet.load(SHEET, saxon: true)` is for stylesheets and XQueries that were made for Saxon and count on what it does where the specification says something else. [SAXON.md](SAXON.md) has the list.

### Texts and places

A text is a `str`. A place is a type that says what it is for, and none can be taken for another:

| Type | What for |
| --- | --- |
| `salt.SourceUri` | something to read, which should be there: a stylesheet, a document |
| `salt.DestinationUri` | where a result goes. It need not be there, and what is there is replaced |

```
const SHEET: salt.SourceUri = salt.SourceUri.of("mem:/books.xsl")            // written in the program
const PAGE: salt.DestinationUri = salt.DestinationUri.of("mem:/books.html")
let source = salt.SourceUri.parse(args[0])?                                  // from outside: an error when it is no URI
let next = SHEET.join("other.xsl")                                           // mem:/other.xsl
let text = salt.read_text(SHEET)?                                            // what is there, through your layer
```

A URI is absolute. What it means is up to the layer, so a scheme of your own, such as `mem:`, is fine. A path such as `C:/books.xsl` is no URI, and as a constant the compiler
refuses it. `files.source(path)` and `files.destination(path)` in [files](FILES.md) make one of a path.

### A transformation

It begins with a `salt.Stylesheet`, which is compiled once and can be used as often as you like, also in several threads:

```
let books = salt.Stylesheet.load(SHEET)?                      // or parse(text)
let html = books.transform(BOOKS)?                            // or transform_text(text)
let csv = books.transform(BOOKS, mode: salt.Name.of("csv"))?
let written = books.transform_to(BOOKS, PAGE)?                // with everything from xsl:result-document
let plain = books.transform(BOOKS, output: [("indent", "no")])?
```

After the document come these, by name, in all four ways to run it (`transform`, `transform_to`, `results`, `attempt`):

| Name | Meaning |
| --- | --- |
| `template` | the template to start with |
| `mode` | the mode to start in |
| `text` | the document as a text, when it is at no URI; `transform_text(text)` is short for that |
| `output` | settings that come before those of `xsl:output`: `[("method", "json"), ("indent", "yes")]` |
| `base_out` | where the result is going to be, for `xsl:result-document`; `transform_to` knows that already |

This goes inside `provide { Memory(move files) } { .. }`, or for texts that refer to nothing, `provide { salt.Outside.Nothing } { .. }`.

Parameters are Blood values. `param` gives a copy of the stylesheet that has it, and `books` stays as it is. A copy takes far less time than compiling:

```
let mine = books.param("title", "My books").param("orders", orders)
let html = mine.transform(BOOKS)?
```

A text becomes what the stylesheet declares: a string, a number, a date. Anything else goes by the rules of JSON: a `Vec` is an array, `.None` an empty sequence, and a struct with
`@derive(salt.Value)` a map with its fields.

For the way back, let the stylesheet write JSON, and `std.json.decode<Report>(json)?` makes structs with `@derive(std.Json)` of it. Going in, `salt.Value` is better than JSON: integers stay
integers, where JSON has only doubles.

Public functions of a stylesheet can be called. The arguments are a tuple, `(x,)` for a single one, by the same rules as parameters. A bare number needs its type, as in `3i64`:

```
let sum = prices.call_function(salt.Name.of("total", "urn:example:prices"), ("9.95", 3i64, "NL"))?.to_text()?
```

`transform_to` stores nothing when one of its results cannot be written as it should. `books.attempt(BOOKS)` never fails: it gives a `result`, which is the text or the error, and the `messages` of `xsl:message` until then.

[Mistakes](#mistakes-before-it-runs) in texts can be found while your program is built.

* **Names** of modes, templates and functions are a `salt.Name`: `Name.of("csv")`, `Name.of("total", uri)` with a namespace, and `Name.parse(text)?` for one from
  outside, which can be `Q{uri}local`. `Name.UNNAMED` is the mode without a name.
* **Without a document** it starts with `xsl:initial-template`: `books.transform()?`. When more follows, `salt.SourceUri.NONE` says so: `books.transform(salt.SourceUri.NONE, template: salt.Name.of("start"))?`.
* **Files:** `transform_to` writes with `Outside.store`, in the encoding that the stylesheet asks for, and says where everything is.
* **Something else than files:** `results` stores nothing. It gives the bytes of the `main` result, and `others` with the place and the bytes of each `xsl:result-document`.

### An XQuery

A `salt.XQuery` is XQuery, compiled once and used as often as you like, as a `Stylesheet` is:

```
let cheap = salt.XQuery.load(salt.SourceUri.of("mem:/cheap.xq"))?      // or parse(text)
let html = cheap.param("max", 30i64).run(BOOKS)?
let n = salt.XQuery.parse("count(//book)")?.answer(BOOKS)?.to_integer()?
```

| Method | What it gives |
| --- | --- |
| `param(name, value)` | a copy with an external variable set: `declare variable $max external;`. It is converted to what is declared, as an argument is: a text to a number or a date, an integer to a double, a `Vec` to a sequence. A name that the XQuery does not have is an error when it runs |
| `item(value)` | a copy with something else than a document as its context item: a number, or a struct, which is a map for the XQuery |
| `run(source)`, `run_text(text)` | the result as text, written as the XQuery says with `declare option output:...`. Without that, it is XML |
| `bytes(source)` | the same as bytes, in the encoding that it asks for: for files |
| `answer(source)` | (or with `text: .Some(text)`) the value itself, for `to_text`, `to_number`, `to_integer`, `to_json` or `show` |

The source is the context item, and can be left out. `output: [("indent", "yes")]` comes before what the XQuery says, as for a transformation. `defaults` has settings of the same kind that count only where neither of the two says anything.

`import module ... at "m.xqm"` goes through `fetch`, and starts from where the XQuery is. A module that the XQuery names without a place is looked for in `modules`, with its namespace:
`salt.XQuery.load(MAIN, modules: [("urn:m", MODULE)])`. [XQUERY.md](XQUERY.md) says what is there and what is not.

### XPath without a stylesheet

A `salt.XPath` is a document and questions about it. Each says which type the answer is to have:

```
let books = salt.XPath.load(BOOKS)?                           // or parse(text), or none() without a document
let total = books.number("sum(//price)")?
for book in books.each("//book")? { titles.push(books.text("title", book)?) }
```

| Question | Answer |
| --- | --- |
| `text` | the first thing found, as text; empty when there is none |
| `number` | the same as an `f64`; NaN when it is none |
| `integer` | the same as an `Option<i64>`; `.None` when it is none |
| `holds` | is it true, or is there something? |
| `each` | everything that is found, one by one, to ask further questions about |
| `json` | JSON, for `std.json.decode` |
| `show` | any value as text, for people |

A second argument is what to start from, as `book` above; without it, that is the document. What `each` finds belongs to this `XPath`, and another one refuses it. Relative URIs in
questions start from the document, and `current-dateTime()` is the time of the question.

Values of your own are variables, by the same rules as parameters: `books.variable("max", 9.0f64)`, and then `//book[price < $max]`. The prefixes `fn`, `xs`, `math`, `map`, `array` and
`err` are there, and `books.prefix("my", uri)` adds one. An expression is compiled once, however often it is asked. Answers take no room once you have them, but what an expression makes on the way (maps, trees, long
texts) stays until the `XPath` goes. For a loop without end, take a new one now and then.

### How things are loaded

`load` and `parse` of all three, and `XPath.none`, take these by name, as in `salt.Stylesheet.load(SHEET, packages: [PACKAGE], xinclude: true)`:

| Name | At first | Meaning |
| --- | --- | --- |
| `stack` | 4 MB | how much of the stack may be used, in bytes: see [below](#the-stack) |
| `external` | `true` | read external entities and DTDs |
| `xinclude` | `false` | expand `xi:include` |
| `tz` | 0 | the implicit time zone, in minutes |
| `language` | `en` | what `default-language()` says |
| `packages` | none | only for stylesheets: where the packages for `xsl:use-package` are |
| `modules` | none | only for XQueries: library modules, with their namespaces. One namespace can have several |
| `params` | none | for stylesheets and XQueries: parameters that are there before it is compiled, see below |
| `base` | the document | where relative URIs in expressions start from, and in an XQuery that is at no URI |
| `assertions` | `true` | only for stylesheets: check `xsl:assert` |

Most parameters are best set with `param`, as above. `params` is for static ones, and for what is not a value of Blood:

```
let how = salt.Setup { params: [("debug", .Text("true")), ("years", .XPath("2020 to 2026")), ("stock", .Document(STOCK))] }
```

### Errors

Everything fails with `salt.Err`: `code` as in the specifications (`XPTY0004`), `msg` for people, and `line` and `module`
when it comes from a stylesheet. `ns` is only set for a code outside the standard namespace. `e.show()` has all of it in one line. When a
stylesheet does not compile, the error is the first mistake. `salt.Stylesheet.check(SHEET)` gives all of them, and `salt.mistakes(text)` as well, as a text with a line for each.

### Mistakes, before it runs

| | What it does |
| --- | --- |
| `@derive(salt.Xml)` | on a struct with texts as the defaults of its fields: `blood check` refuses the program when they are not well-formed |
| `@derive(salt.Xslt)` | the same for stylesheets that stand alone, with all templates and expressions |
| `@derive(salt.XQueries)` | the same for XQueries that stand alone |
| `salt.xquery_mistake(text)` | the first thing that is wrong with an XQuery, or nothing; for tests |
| `salt.mistakes(text)` | all that is wrong with a stylesheet, a line for each; for tests. With a URI as well, it finds what the text imports |
| `salt.xml_mistake(text)` | why a text is not well-formed, or `.None` |

The first three run this engine inside the Blood compiler. With Blood 0.0.30 only `blood check` does that: `blood run` and `blood build` look at no more than the program uses. [EXAMPLES.md](EXAMPLES.md#mistakes-found-before-it-runs) shows them.

### Untrusted input

A stylesheet can read what your layer gives it and nothing else, so refuse what it should not see in `fetch`. It can write where `store` lets it. There are
limits against input that grows without end: the size of entities and includes, the depth of recursion, the length of
sequences, and the steps of a regular expression. There is no limit on time or on memory as a whole.

### The stack

Deep recursion in a stylesheet is deep recursion in the engine. It counts how deep it is, and stops with `XPDY0130` before the
stack is full. For that it has to know how big the stack is. The usual size is 8 MB, and it uses 4 MB of that, because a program that is not optimized, as `blood run` and `blood test` make it, takes
about twice as much as it counts. That is enough for about 100 calls of a function in one another. For more, run it on a thread with a bigger stack and say so when you load:

```blood
let t = std.sys.Thread.spawn(job, std.sys.Thread.Options { stack_bytes: .Some(1024 * 1024 * 1024) }, { move job => run(job) })

let books = salt.Stylesheet.load(SHEET, stack: 1024 * 1024 * 1024)?       // in `run`. `XPath.load` takes it too
```

That is address space, not memory: it is only used when it is needed. The command line program does this, and gets to about 25,000
calls. Without optimizing, say half of what there is, or less.

## Where things are

What is `pub` is for programs: all of it is on this page. The rest, with `World` in the middle, is the inside of the engine, and may be different tomorrow. The [command line program](CLI.md) does
without it. The [test driver](SUITE.md) does not, as it looks at nodes and types that no program sees.

| File | What |
| --- | --- |
| **Data** | |
| `world` | `World`: names, nodes, items, stacks; `Outside` and `Err` |
| `build` | building trees, with one builder on top |
| `maps` | values in the heap, maps and arrays |
| `types` | atomic, item and sequence types |
| `num`, `arith`, `dates` | numbers of any size, arithmetic, dates and durations |
| `chars` | characters of XML and encodings |
| `uri`, `name`, `value` | the types for places and for names, and Blood values as parameters |
| `ops`, `xsl_prog` | compiled code, and what a compiled stylesheet consists of |
| **Reading** | |
| `parse_xml`, `parse_dtd` | the XML parser, which writes straight into the tree |
| `xinclude` | XInclude |
| `json` | JSON to maps or XML, and back |
| **XPath** | |
| `xpath` | the parser, which writes instructions |
| `eval` | the evaluator, calls and comparisons |
| `atoms` | string values, atomization, casts |
| `builtins` | the signatures of all functions |
| `fn_core` | dispatch and the short functions |
| `fn_sequence`, `fn_string`, `fn_node`, `fn_date`, `fn_maps`, `fn_higher`, `fn_outside` | the others by subject |
| `regex` | regular expressions, by backtracking with a memory |
| `collate` | collations |
| `format` | `format-number`, `format-integer`, `format-date` |
| `unicode`, `zones` | properties of characters, and time zones by name |
| `unicode_data`, `zones_data` | their tables, written by [scripts](TOOLS.md) |
| **XQuery** | |
| `xq_module`, `xq_expr`, `xq_ctor`, `xq_flwor`, `xq_tidy` | see [XQUERY.md](XQUERY.md#how-it-works) |
| `xquery` | `XQuery`, which programs use |
| **XSLT** | |
| `xsl_load` | modules, `use-when`, static variables |
| `xsl_check` | what may be where in a stylesheet |
| `xsl_decl` | declarations, import precedence, packages |
| `xsl_body` | instructions become operations |
| `xsl_pattern` | match patterns |
| `xsl_run`, `xsl_loops`, `xsl_number`, `xsl_dyn` | running them |
| `stylesheet`, `xpath_api`, `setup` | `Stylesheet` and `XPath`, which programs use, and how they are loaded |
| `xsl_api` | compiling and running a stylesheet, and `fn:transform` |
| `checked` | texts that the Blood compiler checks |
| `embed` | what those two are made of: texts instead of files, values in and out |
| **Writing** | |
| `serialize` | all output methods, indented as Saxon does it |

Files that end in `_tests` have the unit tests. Most are in `xslt_tests` and `xquery_tests`: whole transformations with files in memory, for
what the W3C suites do not cover. [How to see and run them](SUITE.md#unit-tests).
