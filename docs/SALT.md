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
layer Memory(move files: Vec<(str, str)>): salt.Outside {
    fn fetch(uri: str) -> Vec<u8> fails { salt.Err } {
        for f in files { if f.0 == uri { return std.bytes.of_str(f.1) } }
        fail salt.err("FODC0002", "there is no $uri")
    }
    fn collection(uri: str) -> Vec<str> fails { salt.Err } { fail salt.err("FODC0002", "there are no collections") }
    fn message(text: str) -> () { let _ = text }
    fn env(name: str) -> Option<str> { let _ = name; .None }
    fn env_names() -> Vec<str> { [] }
}
```

`salt.Outside.Nothing` is a layer that refuses everything. For files there is a layer to copy in
[folder.blood](../examples/folder.blood), which reads one folder. For `file:` URIs of the whole disk, [files](FILES.md) has the functions.

| Method of `Outside` | What it gives |
| --- | --- |
| `fetch(uri)` | the bytes behind an absolute URI: stylesheets, documents, text, external entities |
| `collection(uri)` | the URIs in a collection; the empty string is the default one |
| `message(text)` | nothing: it shows a line to the user, from `xsl:message`, `fn:trace` or a warning |
| `env(name)`, `env_names()` | environment variables |
| `now()` | nanoseconds since 1970, for `fn:transform`; without it, 0 |

### A transformation

```
/// Applies the stylesheet to the document. Both are absolute URIs, whatever they mean to the layer.
fn transform(sheet: str, source: str, title: str) -> str needs { salt.Outside } fails { salt.Err } {
    let w = salt.World.new()
    let x = salt.Xc { c: salt.Comp {} }
    let top = w.open_sheet(sheet)?
    w.compile_sheet(mut x, sheet, top)?
    let run = salt.Run { context: .Some(.Node(w.load_doc(source)?)) }
    // A parameter: untyped, so that it becomes whatever the stylesheet declares.
    let name = w.name_of("", "title")
    let text = w.str_t(.Untyped, title)
    run.params.push((name, w.keep_one(text)))
    let result = w.run_sheet(run)?
    let how = w.main_props()
    w.write(result, how)?
}
```

It is called inside `provide { Memory(move files) } { .. }`. With texts instead of URIs, use `w.parse_sheet(text, uri)` and
`w.parse_doc(text, uri)`, and `provide { salt.Outside.Nothing }` is enough. [Mistakes](#mistakes-before-it-runs) in such texts can be found while your program is built. Compile before you read documents, as the stylesheet can say which whitespace in them counts.

* **A `World` is one run.** It holds everything and frees it together. A second `run_sheet` with the same one is an error. To use a
  stylesheet many times, compile it once and run `w.clone()`, which takes a few microseconds.
* **`salt.Run`** says how to start. All of it is optional: `template`, `mode`, `select`, `function` with `args`, `params`
  for the stylesheet, `passed` for the initial template, `context`, and `base_out`, the URI that results are relative to.
  `raw` gives the items without a document around them.
* **Results of `xsl:result-document`** are in `w.pr.results` after the run, each with `uri`, `props` and `val` for
  `w.write`. The library writes nothing: that is up to the program.
* **`w.write` gives text.** `salt.encode(text, how.encoding)` turns it into the bytes that the stylesheet asked for.
* **Packages** for `xsl:use-package` go into `x.library`, and static parameters into `x.statics`, both before compiling.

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
let v = w.xpath("//price ! xs:decimal(.)", .Some(.Node(doc)))?
for item in w.items(v)? { total += w.to_dbl(item) }
```

The second argument is the context item, or `.None`. The prefixes `fn`, `xs`, `math`, `map`, `array` and `err` are declared. For others, and to
run an expression more than once, there are the parts: `xpath_context`, `bind`, `compile` and `run_xpath`. Values of your own go in as arguments: let the
expression be a `function($a) { .. }`, and call it with `w.call`. The answer is a `Val`, any number of items. [EXAMPLES.md](EXAMPLES.md#three-words) has a table of how each type goes into Blood and back.

### Errors

Everything fails with `salt.Err`: `code` as in the specifications (`XPTY0004`), `msg` for people, and `line` and `module`
when it comes from a stylesheet. `ns` is only set for a code outside the standard namespace. After `compile_sheet` has
failed, `w.reported` has all static errors that were found, the first one first.

### Mistakes, before it runs

| | What it does |
| --- | --- |
| `@derive(salt.Xml)` | on a struct with texts as the defaults of its fields: Blood builds the program only when they are well-formed |
| `@derive(salt.Xslt)` | the same for stylesheets that stand alone, with all templates and expressions |
| `salt.mistakes(text, uri)` | all that is wrong with a stylesheet, a line for each; for tests, also with imports |
| `salt.xml_mistake(text)` | why a text is not well-formed, or `.None` |

The first two run this engine inside the Blood compiler. [EXAMPLES.md](EXAMPLES.md#mistakes-found-before-it-runs) shows them.

### Untrusted input

A stylesheet can read what your layer gives it and nothing else, so refuse what it should not see in `fetch`. There are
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
| `chars` | characters of XML, encodings, URIs |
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
| `xsl_api` | compiling and running a stylesheet, and `fn:transform` |
| `checked` | texts that the Blood compiler checks |
| `embed` | shortcuts for programs: texts instead of files, values into and out of XPath |
| **Writing** | |
| `serialize` | all output methods, indented as Saxon does it |

Files that end in `_tests` have the unit tests. Most are in `xslt_tests`: whole transformations with files in memory, for
what the W3C suites do not cover.
