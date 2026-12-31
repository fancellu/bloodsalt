# salt: the engine

`salt/` is the XSLT 3.0 and XPath 3.1 processor itself, as a library. It asks for no capabilities (`caps: []`): it cannot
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
| `collection(uri)` | the URIs in a collection; `salt.SourceUri.NOWHERE` is the default one |
| `message(text)` | nothing: it shows a line to the user, from `xsl:message`, `fn:trace` or a warning. `w.messages()` has those of `xsl:message` after the run |
| `env(name)`, `env_names()` | environment variables |
| `now()` | nanoseconds since 1970, for `fn:transform`; without it, 0 |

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

With texts, it is one call:

```
let html = salt.World.new().transform_text(sheet, source)?
```

With places, and into files:

```
let html = salt.World.new().transform(SHEET, BOOKS)?
let written = salt.World.new().transform_to(SHEET, BOOKS, PAGE)?
```

A stylesheet that is used more than once is compiled first, and then each run is quicker:

```
let books = salt.Stylesheet.load(SHEET)?
let html = books.transform(BOOKS)?
let csv = books.transform(BOOKS, mode: salt.Name.of("csv"))?
```

With parameters, the world needs a name:

```
let w = salt.World.new()
w.param("title", "My books")
let html = w.transform(SHEET, BOOKS)?
```

This goes inside `provide { Memory(move files) } { .. }`, or for texts that refer to nothing, `provide { salt.Outside.Nothing } { .. }`. When you want something in
between, these are the parts:

```
w.compile_sheet(uri)?                                         // or compile_text(text)
let doc = w.load_doc(uri)?                                    // or parse_doc(text)
let result = w.run_sheet(context: doc)?                // a value: a document, or a map, or what it is
let html = w.write_result(result)?
```

Compile before you read documents, as the stylesheet can say which whitespace in them counts. [Mistakes](#mistakes-before-it-runs) in texts can be found while
your program is built.

* **A `World` is one run.** It holds everything and frees it together. `transform` and its like take it with them, so that Blood refuses to use it again.
  A second `run_sheet` with the same one is an error. For many runs there is
  `salt.Stylesheet`: `start()` gives a world with the compiled stylesheet in it, also for parameters and functions. `w.stylesheet(SHEET)?` makes one of a world that
  has been told something before, such as static parameters or packages.
* **`salt.Run`** says how to start, and all of it is optional. Its fields can be given by name, to `transform` and `run_sheet`, as in `transform(SHEET, BOOKS, mode: CSV)`: `template`, `mode`, `select`,
  `function` with `args`, `passed` for the initial template, `context`, and `base_out`, the URI that results are relative to. `raw` gives the items without a
  document around them.
* **Parameters** are `w.param(name, text)`, for texts from outside, or `w.param_val(name, value)`. `w.val(x)` makes a value of what Blood has. Static ones have to be set
  before compiling.
* **Files:** `transform_to(sheet, source, out)` stores the result and those of `xsl:result-document` with `Outside.store`, and says where they are. After a
  `run_sheet` of your own, `w.store_results()` does that for the latter.
* **Names** of modes, templates and functions are a `salt.Name`: `Name.of("csv")`, `Name.of("total", uri)` with a namespace, and `Name.parse(text)?` for one from
  outside, which can be `Q{uri}local`. `Name.UNNAMED` is the mode without a name.
* **`w.write_result` gives text.** For a file you want bytes, in the encoding that the stylesheet asked for: `w.write_bytes(result, w.main_props())`.
* **Packages** for `xsl:use-package`: `w.add_package(uri)`, before compiling.

Set these on the `World` before anything is read:

| Field | At first | Meaning |
| --- | --- | --- |
| `external` | `true` | read external entities and DTDs |
| `xinclude` | `false` | expand `xi:include` |
| `assertions` | `true` | check `xsl:assert` |
| `now`, `tz` | 1970, UTC | what `current-dateTime()` says, the first set with `w.set_now(std.sys.Clock.wall().ns)`, and the implicit time zone in minutes. Set `tz` before `set_now` |
| `language` | `en` | what `default-language()` says |

### An XPath expression

```
let w = salt.World.new()
let doc = w.load_doc(uri)?
for price in w.each(w.xpath("//price", doc)?)? { total += w.to_number(price)? }
```

The second argument is what the expression starts from, and can be left out. The prefixes `fn`, `xs`, `math`, `map`, `array` and `err` are declared. Values of your
own go in as arguments: let the expression be a `function($a) { .. }`, and call it with `w.call`. The answer is a `Val`, any number of items, and
[EXAMPLES.md](EXAMPLES.md#the-words) has a table of how each type goes into Blood and back.

For other prefixes, and to run an expression more than once, there are the parts:

```
let c = w.xpath_context()
w.bind(mut c, "my", "urn:mine")
let e = w.compile(mut c, "count(//my:book)")?
let n = w.run_xpath(c, e, doc)?
```

### Errors

Everything fails with `salt.Err`: `code` as in the specifications (`XPTY0004`), `msg` for people, and `line` and `module`
when it comes from a stylesheet. `ns` is only set for a code outside the standard namespace. `e.show()` has all of it in one line. After `compile_sheet` has
failed, `w.reported` has all static errors that were found, the first one first.

### Mistakes, before it runs

| | What it does |
| --- | --- |
| `@derive(salt.Xml)` | on a struct with texts as the defaults of its fields: Blood builds the program only when they are well-formed |
| `@derive(salt.Xslt)` | the same for stylesheets that stand alone, with all templates and expressions |
| `salt.mistakes(text)` | all that is wrong with a stylesheet, a line for each; for tests. With a URI as well, it finds what the text imports |
| `salt.xml_mistake(text)` | why a text is not well-formed, or `.None` |

The first two run this engine inside the Blood compiler. [EXAMPLES.md](EXAMPLES.md#mistakes-found-before-it-runs) shows them.

### Untrusted input

A stylesheet can read what your layer gives it and nothing else, so refuse what it should not see in `fetch`. It can write where `store` lets it. There are
limits against input that grows without end: the size of entities and includes, the depth of recursion, the length of
sequences, and the steps of a regular expression. There is no limit on time or on memory as a whole.

### The stack

Deep recursion in a stylesheet is deep recursion in the engine. It counts how deep it is, and stops with `XPDY0130` before the
stack is full. For that it has to know how big the stack is: `World.new()` takes it to be 8 MB, the usual size, which is enough for
about 200 calls of a function in one another. For more, run it on a thread with a bigger stack and say so:

```blood
let t = std.sys.Thread.spawn(job, std.sys.Thread.Options { stack_bytes: .Some(1024 * 1024 * 1024) }, { move job => run(job) })

let w = salt.World.new()       // in `run`
w.on_stack(1024 * 1024 * 1024)
```

That is address space, not memory: it is only used when it is needed. The command line program does this, and gets to about 25,000
calls. `main` in [cli/main.blood](../cli/main.blood) shows how. With less than that, and in programs that are built without
optimizing, give a smaller number than the stack really has.

## Where things are

| File | What |
| --- | --- |
| **Data** | |
| `world` | `World`: names, nodes, items, stacks; `Outside` and `Err` |
| `build` | building trees, with one builder on top |
| `maps` | values in the heap, maps and arrays |
| `types` | atomic, item and sequence types |
| `num`, `arith`, `dates` | numbers of any size, arithmetic, dates and durations |
| `chars` | characters of XML and encodings |
| `uri`, `name` | the types for places and for names |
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
| **XSLT** | |
| `xsl_load` | modules, `use-when`, static variables |
| `xsl_check` | what may be where in a stylesheet |
| `xsl_decl` | declarations, import precedence, packages |
| `xsl_body` | instructions become operations |
| `xsl_pattern` | match patterns |
| `xsl_run`, `xsl_loops`, `xsl_number`, `xsl_dyn` | running them |
| `stylesheet` | one that is compiled, for many runs |
| `xsl_api` | compiling and running a stylesheet, and `fn:transform` |
| `checked` | texts that the Blood compiler checks |
| `embed` | shortcuts for programs: texts instead of files, values into and out of XPath |
| **Writing** | |
| `serialize` | all output methods, indented as Saxon does it |

Files that end in `_tests` have the unit tests. Most are in `xslt_tests`: whole transformations with files in memory, for
what the W3C suites do not cover.
