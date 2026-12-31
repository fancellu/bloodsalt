# examples: copy one of these

`examples/` is [SALT.md](SALT.md) in programs that run. Each file is one program, complete and short, for one thing that you may want to do.
Run it, change something, run it again.

```sh
blood run examples.hello.main      # anywhere in the repository
```

`blood run` is for while you change things. It looks for changes and links the program again each time, which takes about 0.4 s even when nothing
changed. The program itself needs a few milliseconds. To have only that, build it once, and run what comes out:

```powershell
# Windows, PowerShell
blood build examples.hello.main -o build\hello.exe
build\hello.exe
(Measure-Command { build\hello.exe }).TotalMilliseconds     # about 7
```

```sh
# Linux and macOS
blood build examples.hello.main -o build/hello
build/hello
time build/hello > /dev/null
```

To build all of them, each as a program of its own and one that has them all:

```sh
blood run examples.build.main               # half a minute the first time, then 15 s
build/examples/hello
build/examples/examples                     # what there is
build/examples/examples hello prices        # or `all`
```

`blood test examples` tests them.

| I want to... | Look at |
| --- | --- |
| give it two texts and get a text | [hello](#hello-a-text-in-a-text-out) |
| use XPath without a stylesheet, and get numbers and strings | [xpath](#xpath-values-instead-of-text) |
| read files, pass parameters, make HTML | [books](#books-files-and-parameters) |
| read CSV, make JSON, use the result in my program | [sales](#sales-csv-to-json-and-into-blood) |
| give it my own structs, make TSV | [orders](#orders-structs-into-a-stylesheet) |
| make several files at once | [site](#site-several-files) |
| call functions of a stylesheet, or run it many times | [prices](#prices-calling-functions-compiled-once) |
| show people what is wrong | [errors](#errors-what-went-wrong) |
| find mistakes in stylesheets before anybody runs them | [mistakes](#mistakes-found-before-it-runs) |
| do something real with FpML | [swap](#swap-fpml-514) |
| run very deep recursion | [deep](#deep-room-for-recursion) |

What you see here is what is in the files, and what they print. A test compares them.

**If you come from Saxon**: most of them are also there [in Java](../examples/java), with Saxon's s9api, folded in below. They use the same
stylesheets and print the same.

| Saxon | Bloodsalt |
| --- | --- |
| `Processor`, `XsltCompiler`, `Xslt30Transformer` | `World`, for all of it |
| `compile` | `compile_sheet` for a URI, `compile_text` for a text |
| `XsltExecutable`, used many times | `Stylesheet`, and `start()` where Saxon has `load30()` |
| `XdmItem`, `XdmValue` | `Val`, for both |
| `applyTemplates`, `callTemplate` | `transform`, `transform_text`, `transform_to`, or `run_sheet` for the value |
| `callFunction` | `call_function` |
| `QName`, `setInitialMode` | `Name`, `mode:` |
| `setStylesheetParameters` | `param`, `param_val` |
| `Serializer` | `write_result`; `main_props` and `write` for bytes |
| `ResourceResolver`, `UnparsedTextURIResolver` | `Outside.fetch` |
| `setResultDocumentHandler` | `Outside.store` |
| `setErrorList`, `setMessageHandler` | `salt.mistakes` or `w.reported`, `w.messages()` or `Outside.message` |

## The words

* **`World`** holds everything of one run: documents, stylesheet, results. What you get from it means nothing in another one. The functions that do a whole
  transformation take it with them, so the compiler sees to it that none is used twice.
* **`Stylesheet`** is one that is compiled, for as many runs as you like: `salt.Stylesheet.load(SHEET)?`. Each run has a world of its own.
* **`SourceUri`** is where something is to be read, and **`DestinationUri`** where a result is to be written: `salt.SourceUri.of("app:/books.xsl")`, best as a
  constant, as the compiler then checks it. A text with XML in it is a `str`. None of the three can be taken for another, so a mistake does not compile.
  `salt.read_text(uri)?` gives the text at a source.
* **`Name`** is what a mode, a template or a function is called: `salt.Name.of("csv")`, or with a namespace `salt.Name.of("total", "urn:example:prices")`.
* **`Val`** is a value of XPath: any number of items, also none. Whatever goes in as a parameter or comes out as a result is one.

| In XPath | Blood makes it with | Blood reads it with |
| --- | --- | --- |
| a text, a number, a truth value | `w.val("text")`, `w.val(n)` for an `i64` or `f64`, `w.val(true)` | `w.to_text(v)?`, `w.to_number(v)?`, `w.to_integer(v)` |
| a decimal or a date | `w.untyped("9.95")`, where the stylesheet declares one | `w.to_text(v)?`, which is exact |
| a document | `w.load_doc(uri)?`, `w.parse_doc(text)?` | `w.to_text(v)?` for the text in it |
| a map | `w.map_of([("key", v)])` | `w.xpath("?key", v)?` |
| an array | `w.array_of([v, v])` | `w.each(w.xpath("?*", v)?)?` |
| a sequence | `w.seq_of([v, v])`, `salt.Val {}` for an empty one | `w.each(v)?` |
| whatever it is | | `w.show(v)?`, for people |

## hello: a text in, a text out

The least that you need. `Outside.Nothing` says that the stylesheet can read nothing at all.

<!-- code examples/hello.blood: fn run -->
```blood
fn run() -> str fails { salt.Err } {
    provide { salt.Outside.Nothing } { salt.World.new().transform_text(Texts {}.sheet, Texts {}.books)? }
}
```

`transform_text` is a shortcut in the library, and this is all of it. The other examples use these parts when they need something in between:

<!-- code salt/embed.blood: pub fn World.transform_text -->
```blood
/// The same with texts.
pub fn World.transform_text(move w: World, sheet: str, source: str = "", run: Run = Run {}) -> str needs { Outside } fails { Err } {
    let w = w
    w.compile_text(sheet)?
    let run = run.clone()
    if !source.is_empty() { run.context = w.parse_doc(source)? }
    let v = w.run_sheet(run)?
    w.write_result(v)?
}
```

The two texts are in a struct, for a reason: `@derive(salt.Xml)` has the Blood compiler read them with our own parser.

<!-- code examples/hello.blood: struct Texts -->
```blood
/// The compiler reads these texts. Leave out a `>`, and this program does not build.
@derive(salt.Xml)
struct Texts {
    books: str = """
    <books>
      <book><title>Dracula</title><year>1897</year></book>
      <book><title>Carmilla</title><year>1872</year></book>
    </books>
    """
    sheet: str = """
    <xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" expand-text="yes">
      <xsl:output method="html" indent="yes"/>
      <xsl:template match="/books">
        <ul>
          <xsl:for-each select="book">
            <xsl:sort select="year"/>
            <li>{title} ({year})</li>
          </xsl:for-each>
        </ul>
      </xsl:template>
    </xsl:stylesheet>
    """
}
```

Make the first `<books>` a `<books`, and there is no program, but this:

```
[expand] rejected derive_attr: books: <books> has no > at line 1, column 1 (Xml_for_Texts) (in examples/hello.blood:4:1)
```

It happens only when the text has changed, and costs nothing after that. There is no way to put values into such a text. Give them to the stylesheet as
[parameters](#books-files-and-parameters): then `&` and `<` in them do no harm.

It prints:

<!-- output hello -->
```
<ul>
   <li>Carmilla (1872)</li>
   <li>Dracula (1897)</li>
</ul>
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Hello.java: static String transform -->
```java
// Applies a stylesheet to a document.
static String transform(String sheet, String source) throws SaxonApiException {
    Processor saxon = new Processor(false);
    XsltExecutable compiled = saxon.newXsltCompiler().compile(new StreamSource(new StringReader(sheet)));
    XdmNode doc = saxon.newDocumentBuilder().build(new StreamSource(new StringReader(source)));
    Xslt30Transformer t = compiled.load30();
    StringWriter out = new StringWriter();
    t.applyTemplates(doc, t.newSerializer(out));
    return out.toString();
}
```

</details>

For a program of your own in this workspace, make a folder with a `package.blood` like this one and add it to `members` in
`workspace.blood`:

<!-- code examples/package.blood -->
```blood
Package {
    name: "examples"
    src: "."
    entry: "examples.main"
    deps: [Dep { name: "salt" }]
}
```

## xpath: values instead of text

`w.xpath(expression, on)` gives a `Val`. `on` is what the expression starts from, and can be left out. Here a list of structs is made of a document:

<!-- code examples/xpath.blood: fn read_books -->
```blood
/// The books as structs: one expression finds them, the others start from each.
fn read_books(mut w: salt.World, doc: salt.Val) -> Vec<Book> needs { salt.Outside } fails { salt.Err } {
    let list: Vec<Book> = []
    for book in w.each(w.xpath("//book", doc)?)? {
        let title = w.xpath("title", book)?
        let year = w.xpath("xs:integer(year)", book)?
        let price = w.xpath("price", book)?
        // What is not there is an empty text, no integer, and as a number NaN.
        list.push(Book { title: w.to_text(title)?, year: w.to_integer(year) ?? 0, price: w.to_number(price)? })
    }
    list
}
```

Values of your own go in as arguments:

<!-- code examples/xpath.blood: fn cheaper -->
```blood
/// The titles of the books that cost less. The price goes in as the argument of a function. Never put values into the text of an
/// expression: they could change it.
fn cheaper(mut w: salt.World, doc: salt.Val, max: f64) -> salt.Val needs { salt.Outside } fails { salt.Err } {
    let f = w.xpath("function($$doc, $$max) { $$doc//book[price < $$max]/string(title) }")?
    w.call(f, [doc, w.val(max)])?
}
```

<!-- output xpath -->
```
sum: 55
1897  Dracula
1872  Carmilla
1628  On the Motion of the Heart and Blood
2019  Salt & Smoke
1903  The Jewel of Seven Stars
all together: 81.1
cheap: "Carmilla"
"The Jewel of Seven Stars"
genres: ["horror","science","cooking"]
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Xpath.java: static List<Book> readBooks -->
```java
// The books as records: one expression finds them, the others start from each.
static List<Book> readBooks(XPathCompiler xpath, XdmNode doc) throws SaxonApiException {
    List<Book> list = new ArrayList<>();
    for (XdmItem item : xpath.evaluate("//book", doc)) {
        String title = xpath.evaluateSingle("title", item).getStringValue();
        long year = ((XdmAtomicValue) xpath.evaluateSingle("xs:integer(year)", item)).getLongValue();
        double price = ((XdmAtomicValue) xpath.evaluateSingle("number(price)", item)).getDoubleValue();
        list.add(new Book(title, year, price));
    }
    return list;
}
```

</details>

## books: files and parameters

A stylesheet asks for URIs, and your program decides what they mean. This layer gives it one folder and nothing else. **It is the
part to copy with care**: whatever `fetch` returns, any stylesheet can read, and wherever `store` writes, any stylesheet can write.

<!-- code examples/folder.blood: pub layer Folder -->
```blood
/// Lets stylesheets read what is in one folder, and nothing else. They know it as `app:/`: `Folder("examples")` makes
/// `app:/data/books.xml` of `examples/data/books.xml`. What they write goes to another folder, so they cannot change what they read.
///
/// This is the place that decides what a stylesheet can see. It can ask for any URI, so say yes to what you know, and no to the rest.
pub layer Folder(dir: str): salt.Outside needs { std.sys.Fs, std.sys.Stdio } {
    fn fetch(uri: salt.SourceUri) -> Vec<u8> fails { salt.Err } {
        let path = inside(uri) ?? { fail salt.err("FODC0002", "$uri is not for stylesheets") }
        std.sys.Fs.read("${at(dir)}/$path") catch { std.sys.IoError { .. } => { fail salt.err("FODC0002", "cannot read $uri") } }
    }
    fn store(uri: salt.DestinationUri, bytes: Vec<u8>) -> () fails { salt.Err } {
        let path = inside(uri) ?? { fail salt.err("XTDE1460", "will not write to $uri") }
        let file = "${at(OUT)}/$path"
        let done = try {
            std.sys.Fs.make_dir_all(std.path.parent(file) ?? ".")?
            std.sys.Fs.write(file, bytes)?
        }
        if done is .Err(_) { fail salt.err("SENR0001", "cannot write $file") }
    }
    fn collection(uri: salt.SourceUri) -> Vec<salt.SourceUri> fails { salt.Err } { fail salt.err("FODC0002", "there is no collection $uri") }
    /// What `xsl:message` says.
    fn message(text: str) -> () { std.sys.Stdio.eprintln(text) }
    /// Environment variables often hold passwords.
    fn env(name: str) -> Option<str> { let _ = name; .None }
    fn env_names() -> Vec<str> { [] }
}
```

<!-- code examples/folder.blood: pub fn inside -->
```blood
/// The path of an `app:/` URI, or nothing when it could lead out of the folder. It only looks at the name: a link in the
/// folder leads where it leads, so do not let strangers make those.
pub fn inside<T: salt.Location>(uri: T) -> Option<str> {
    let text = uri.text()
    if !text.starts_with("app:/") { return .None }
    let path: str = text[5..].clone()
    for c in path.chars() { if c < ' ' || c == ':' || c == '\\' || c == '%' { return .None } }
    for part in path.split("/") {
        // This takes `..` too. Windows ignores dots and spaces at the end.
        if part.is_empty() || part.ends_with(".") || part.ends_with(" ") || is_device(part) { return .None }
    }
    .Some(path)
}
```

`SHEET` and `BOOKS` are constants, `salt.SourceUri.of("app:/sheets/books.xsl")` and `salt.SourceUri.of("app:/data/books.xml")`. The first is a file now, and what it imports is found too. `w.param` takes a text
from outside, as from a form, which becomes what the stylesheet declares. `w.param_val` takes any value:

<!-- code examples/books.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        let w = salt.World.new()
        w.param("title", "Old & red")
        // Several texts as one value.
        w.param_val("genres", w.seq_of([w.val("horror"), w.val("science")]))
        w.transform(SHEET, BOOKS)?
    }
}
```

They arrive in [books.xsl](../examples/sheets/books.xsl) as `$title` and `$genres`:

<!-- code examples/sheets/books.xsl: <xsl:template match="/books"> -->
```xml
<xsl:template match="/books">
  <html lang="en">
    <head><title>{$title}</title></head>
    <body>
      <h1>{$title}</h1>
      <xsl:for-each-group select="book[@genre = $genres]" group-by="@genre">
        <xsl:sort select="current-grouping-key()"/>
        <h2>{current-grouping-key()} ({count(current-group())})</h2>
        <ul>
          <xsl:apply-templates select="current-group()">
            <xsl:sort select="xs:integer(year)"/>
          </xsl:apply-templates>
        </ul>
      </xsl:for-each-group>
    </body>
  </html>
</xsl:template>
```

<!-- output books -->
```
<!DOCTYPE HTML>
<html lang="en">
   <head>
      <meta charset="UTF-8">
      <title>Old &amp; red</title>
   </head>
   <body>
      <h1>Old &amp; red</h1>
      <h2>horror (3)</h2>
      <ul>
         <li><i>Carmilla</i> by Sheridan Le Fanu, 1872</li>
         <li><i>Dracula</i> by Bram Stoker, 1897</li>
         <li><i>The Jewel of Seven Stars</i> by Bram Stoker, 1903</li>
      </ul>
      <h2>science (1)</h2>
      <ul>
         <li><i>On the Motion of the Heart and Blood</i> by William Harvey, 1628</li>
      </ul>
   </body>
</html>
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Books.java: public static void main -->
```java
public static void main(String[] args) throws SaxonApiException {
    Processor saxon = new Processor(false);
    // Saxon reads whatever a stylesheet asks for, unless you give it a ResourceResolver of your own.
    XsltExecutable compiled = saxon.newXsltCompiler().compile(new File("examples/sheets/books.xsl"));
    XdmNode doc = saxon.newDocumentBuilder().build(new File("examples/data/books.xml"));
    Xslt30Transformer t = compiled.load30();
    t.setGlobalContextItem(doc);
    t.setStylesheetParameters(Map.of(
        new QName("title"), new XdmAtomicValue("Old & red", ItemType.UNTYPED_ATOMIC),
        new QName("genres"), XdmValue.makeSequence(List.of("horror", "science"))));
    t.applyTemplates(doc, t.newSerializer(System.out));
}
```

</details>

## sales: CSV to JSON, and into Blood

There is no source document. The stylesheet starts with `xsl:initial-template` and reads [sales.csv](../examples/data/sales.csv) with
`unparsed-text-lines`, through the same `fetch`. Cutting a line at its commas is wrong as soon as there is a name like
`"Harker, Jonathan"`, so [sales.xsl](../examples/sheets/sales.xsl) does this:

<!-- code examples/sheets/sales.xsl: <xsl:function name="f:fields" -->
```xml
<xsl:function name="f:fields" as="xs:string*">
  <xsl:param name="line" as="xs:string"/>
  <xsl:analyze-string select="',' || $line" regex=',(?:"((?:[^"]|"")*)"|([^,]*))'>
    <xsl:matching-substring>
      <xsl:sequence select="replace(regex-group(1), '&quot;&quot;', '&quot;') || regex-group(2)"/>
    </xsl:matching-substring>
    <xsl:non-matching-substring>
      <xsl:sequence select="error(xs:QName('f:line'), 'This is not CSV: ' || $line)"/>
    </xsl:non-matching-substring>
  </xsl:analyze-string>
</xsl:function>
```

With `<xsl:output method="json"/>` the result is a map. It can be written, and it can also be read, with XPath:

<!-- code examples/sales.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        let w = salt.World.new()
        w.compile_sheet(SHEET)?
        // Without a document, it starts with xsl:initial-template.
        let result = w.run_sheet()?
        let out = "${w.write_result(result)?}\n\n"

        // It is still a map, and XPath knows its way around in it.
        for book in w.each(w.xpath("?books?*", result)?)? {
            let title = w.xpath("?title", book)?
            // Money is a decimal. As a text it is exact, as an f64 it is not.
            let revenue = w.xpath("?revenue", book)?
            out.push("${w.to_text(revenue)?} from ${w.to_text(title)?}\n")
        }
        out
    }
}
```

<!-- output sales -->
```
{
  "from": "2026-11-02",
  "copies": 17,
  "books": [
    {
      "title": "Dracula",
      "copies": 13,
      "revenue": 129.35,
      "customers": [ "Harker, Jonathan", "Whitby Books, Ltd" ]
    },
    {
      "title": "On the Motion of the Heart and Blood",
      "copies": 2,
      "revenue": 48,
      "customers": [ "The \"Red\" Library" ]
    },
    {
      "title": "Salt & Smoke",
      "copies": 1,
      "revenue": 31.4,
      "customers": [ "Mina Murray" ]
    },
    {
      "title": "Carmilla",
      "copies": 1,
      "revenue": 7.5,
      "customers": [ "Mina Murray" ]
    }
  ]
}

129.35 from Dracula
48 from On the Motion of the Heart and Blood
31.4 from Salt & Smoke
7.5 from Carmilla
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Sales.java: public static void main -->
```java
public static void main(String[] args) throws SaxonApiException {
    Processor saxon = new Processor(false);
    Xslt30Transformer t = saxon.newXsltCompiler().compile(new File("examples/sheets/sales.xsl")).load30();
    // No name means xsl:initial-template.
    XdmValue result = t.callTemplate(null);
    t.newSerializer(System.out).serializeXdmValue(result);
    System.out.println("\n");

    XdmMap map = (XdmMap) result.itemAt(0);
    for (XdmValue member : ((XdmArray) map.get("books")).asList()) {
        XdmMap book = (XdmMap) member;
        System.out.println(book.get("revenue") + " from " + book.get("title"));
    }
}
```

</details>

## orders: structs into a stylesheet

Maps and arrays can also be made in Blood. For the stylesheet they look as if they came from `json-doc`, and that is what
[orders.xsl](../examples/sheets/orders.xsl) reads when nobody gives it the parameter.

<!-- code examples/orders.blood: fn order_map -->
```blood
/// An order as the map that `json-doc` would make of it.
fn order_map(mut w: salt.World, o: Order) -> salt.Val {
    let lines = [w.map_of([("book", w.val(l.book)), ("copies", w.val(l.copies))]) for l in o.lines]
    w.map_of([("id", w.val(o.id)), ("customer", w.val(o.customer)), ("express", w.val(o.express)), ("lines", w.array_of(lines))])
}
```

<!-- code examples/orders.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    let orders = [
        Order { id: 7, customer: "Lucy Westenra", express: false, lines: [Line { book: "b2", copies: 1 }] },
        Order { id: 8, customer: "Quincey Morris", express: true, lines: [Line { book: "b1", copies: 3 }, Line { book: "b5", copies: 1 }] },
    ]
    provide { examples.Folder("examples") } {
        let w = salt.World.new()
        let maps = [order_map(mut w, o) for o in orders]
        w.param_val("orders", w.array_of(maps))
        w.transform(SHEET)?
    }
}
```

The template that turns them into lines with tabs:

<!-- code examples/sheets/orders.xsl: <xsl:template name="xsl:initial-template"> -->
```xml
<xsl:template name="xsl:initial-template">
  <xsl:text>order&#9;customer&#9;copies&#9;title&#10;</xsl:text>
  <!-- `?*` takes the members out of an array. -->
  <xsl:for-each select="$orders?*">
    <xsl:sort select="?express" order="descending"/>
    <xsl:sort select="?id"/>
    <xsl:variable name="order" select="."/>
    <xsl:for-each select="?lines?*">
      <xsl:text>{$order?id}&#9;{$order?customer}&#9;{?copies}&#9;{key('book', ?book, $books)/title}&#10;</xsl:text>
    </xsl:for-each>
  </xsl:for-each>
</xsl:template>
```

<!-- output orders -->
```
order	customer	copies	title
8	Quincey Morris	3	Dracula
8	Quincey Morris	1	The Jewel of Seven Stars
7	Lucy Westenra	1	Carmilla
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Orders.java: static XdmMap orderItem -->
```java
// An order as the map that json-doc would make of it.
static XdmMap orderItem(Order o) {
    XdmArray lines = new XdmArray();
    for (Line l : o.lines()) lines = lines.addMember(XdmMap.makeMap(Map.of("book", l.book(), "copies", l.copies())));
    return XdmMap.makeMap(Map.of("id", o.id(), "customer", o.customer(), "express", o.express()))
        .put(new XdmAtomicValue("lines"), lines);
}
```

<!-- code examples/java/Orders.java: public static void main -->
```java
public static void main(String[] args) throws SaxonApiException {
    List<Order> orders = List.of(
        new Order(7, "Lucy Westenra", false, List.of(new Line("b2", 1))),
        new Order(8, "Quincey Morris", true, List.of(new Line("b1", 3), new Line("b5", 1))));
    XdmArray all = new XdmArray();
    for (Order o : orders) all = all.addMember(orderItem(o));

    Processor saxon = new Processor(false);
    Xslt30Transformer t = saxon.newXsltCompiler().compile(new File("examples/sheets/orders.xsl")).load30();
    t.setStylesheetParameters(Map.of(new QName("orders"), all));
    t.callTemplate(null, t.newSerializer(System.out));
}
```

</details>

## site: several files

`transform_to` takes two sources and a destination, and does the whole job: read, transform, and write the result and everything from `xsl:result-document`. It says
where it all is:

<!-- code examples/site.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        let files = salt.World.new().transform_to(SHEET, BOOKS, INDEX)?
        "In ${examples.OUT}:\n${std.text.join([f.text() for f in files], "\n")}\n"
    }
}
```

The library cannot write files itself. It asks `Outside.store`, as it asks `fetch` for reading. `Folder` (see [books](#books-files-and-parameters)) puts them all below
`build/examples/out`, and says no to anything else:

<!-- code examples/site.blood: test "a stylesheet cannot write elsewhere -->
```blood
test "a stylesheet cannot write elsewhere" {
    provide { std.sys.Host, examples.Folder("examples") } {
        for uri in ["app:/../elsewhere.html", "file:///C:/elsewhere.html"] {
            assert (try salt.World.new().transform_to(SHEET, BOOKS, salt.DestinationUri.of(uri))) is .Err(salt.Err { code: "XTDE1460", .. })
        }
    }
}
```

<!-- output site -->
```
In build/examples/out:
app:/site/index.html
app:/site/authors/ada-brine.html
app:/site/authors/tom-cure.html
app:/site/authors/sheridan-le-fanu.html
app:/site/authors/william-harvey.html
app:/site/authors/bram-stoker.html
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Site.java: public static void main -->
```java
public static void main(String[] args) throws SaxonApiException {
    File out = new File("build/examples/out/site-java").getAbsoluteFile();
    Processor saxon = new Processor(false);
    XsltExecutable compiled = saxon.newXsltCompiler().compile(new File("examples/sheets/site.xsl"));
    XdmNode doc = saxon.newDocumentBuilder().build(new File("examples/data/books.xml"));
    Xslt30Transformer t = compiled.load30();
    t.setGlobalContextItem(doc);
    // `href` in the stylesheet starts from here.
    File index = new File(out, "index.html");
    t.setBaseOutputURI(index.toURI().toString());

    List<File> files = new ArrayList<>(List.of(index));
    // Without this, Saxon writes them itself, wherever `href` says.
    t.setResultDocumentHandler(uri -> {
        File file = new File(uri);
        if (!file.toPath().normalize().startsWith(out.toPath())) throw new IllegalArgumentException("will not write to " + uri);
        file.getParentFile().mkdirs();
        files.add(file);
        // Not `t.newSerializer(file)`: that also moves the place where the next `href` starts.
        return saxon.newSerializer(file);
    });
    out.mkdirs();
    t.applyTemplates(doc, t.newSerializer(index));
    System.out.println("In build/examples/out:");
    for (File f : files) System.out.println("app:/site-java/" + out.toPath().relativize(f.toPath()).toString().replace('\\', '/'));
}
```

</details>

## prices: calling functions, compiled once

[prices.xsl](../examples/sheets/prices.xsl) has only functions, such as this one:

<!-- code examples/sheets/prices.xsl: <xsl:function name="p:total" -->
```xml
<!-- `visibility="public"`, or nobody outside can call it. -->
<xsl:function name="p:total" as="xs:decimal" visibility="public">
  <xsl:param name="price" as="xs:decimal"/>
  <xsl:param name="copies" as="xs:integer"/>
  <xsl:param name="country" as="xs:string"/>
  <xsl:sequence select="round($price * $copies * (1 - p:discount($copies)) * (1 + p:vat($country)), 2)"/>
</xsl:function>
```

`salt.Stylesheet.load(SHEET)?` compiles it once. `start` gives a world for one run, with the compiled stylesheet in it, which takes far less time than compiling. It can also
go to another thread:

<!-- code examples/prices.blood: fn total -->
```blood
/// Calls `p:total`. Each call is a run of its own.
fn total(rules: salt.Stylesheet, price: str, copies: i64, country: str) -> str needs { salt.Outside } fails { salt.Err } {
    let w = rules.start()
    // Untyped, so that the text becomes the decimal that the function wants. With an f64, 0.1 would not be 0.1 any more.
    let v = w.call_function(TOTAL, [w.untyped(price), w.val(copies), w.val(country)])?
    w.to_text(v)?
}
```

When a run is a whole transformation, `transform` and `transform_to` of the stylesheet do it without `start`, as in [swap](#swap-fpml-514).

<!-- output prices -->
```
1 x 9.95 to NL: 10.85
10 x 9.95 to NL: 97.61
2 x 31.40 to DE: 67.2
1 x 24.00 to XX: We do not sell to XX (country)
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Prices.java: static String total -->
```java
// Calls `p:total`. What is compiled can be used many times, also by several threads. `load30` is for one run.
static String total(XsltExecutable rules, String price, long copies, String country) throws SaxonApiException {
    XdmValue[] args = { new XdmAtomicValue(new BigDecimal(price)), new XdmAtomicValue(copies), new XdmAtomicValue(country) };
    Xslt30Transformer t = rules.load30();
    // Saxon also tells standard error, unless there is somebody else to tell.
    t.setErrorReporter(e -> {});
    return t.callFunction(new QName("urn:example:prices", "total"), args).toString();
}
```

</details>

## errors: what went wrong

`e.show()` is the whole error in one line: its code, what is wrong, and where. What `xsl:message` said is there too, also after an error:

<!-- code examples/errors.blood: fn attempt -->
```blood
/// The result of a stylesheet, or what is wrong with it.
fn attempt(body: str) -> str needs { salt.Outside } {
    let w = salt.World.new()
    let result = try {
        // The URI is made up. Errors name it, so with files it is that of the file.
        w.compile_text("$START$body$END", salt.SourceUri.of("app:/my.xsl"))?
        w.write_result(w.run_sheet(context: w.parse_doc("<books/>")?)?)?
    }
    // The messages are there after an error too.
    let lines = w.messages()
    lines.push(match result { .Ok(s) => s.clone(), .Err(e) => e.show() })
    std.text.join(lines, "\n")
}
```

Two stylesheets: one divides by zero after a message, and one refuses its input. Mistakes in a stylesheet itself are [another matter](#mistakes-found-before-it-runs).

<!-- output errors -->
```
I am going to divide
FOAR0001: decimal division by zero at line 4 of app:/my.xsl

Q{urn:mine}empty: There are no books in it at line 3 of app:/my.xsl
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Errors.java: static String attempt -->
```java
// The result of a stylesheet, or what is wrong with it.
static String attempt(String body) {
    Processor saxon = new Processor(false);
    StringBuilder out = new StringBuilder();
    try {
        Xslt30Transformer t = saxon.newXsltCompiler().compile(new StreamSource(new StringReader(START + body + END), "app:/my.xsl")).load30();
        t.setMessageHandler(m -> out.append(m.getStringValue()).append("\n"));
        // Saxon also tells standard error, unless there is somebody else to tell.
        t.setErrorReporter(e -> {});
        StringWriter text = new StringWriter();
        t.applyTemplates(saxon.newDocumentBuilder().build(new StreamSource(new StringReader("<books/>"))), t.newSerializer(text));
        out.append(text);
    } catch (SaxonApiException e) {
        out.append(show(e.getErrorCode(), e.getMessage(), e.getLineNumber()));
    }
    return out.toString();
}
```

</details>

## mistakes: found before it runs

A stylesheet in your program can be checked by the Blood compiler, all of it: instructions, expressions, names.

<!-- code examples/mistakes.blood: struct Good -->
```blood
/// The Blood compiler compiles this stylesheet as well. Write `$$titel` for `$$title`, and this program does not build. (In a Blood text, `$$`
/// is one dollar.)
@derive(salt.Xslt)
struct Good {
    list: str = """
    <xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" expand-text="yes">
      <xsl:param name="title" select="'Books'"/>
      <xsl:template match="/books">
        <h1>{$$title}</h1>
        <xsl:apply-templates select="book[year > 1800]"/>
      </xsl:template>
    </xsl:stylesheet>
    """
}
```

With `$$titel` in it, `blood check`, `blood run` and `blood build` all say:

```
[expand] rejected derive_attr: list: XPST0008: the variable $titel is not declared at line 4 (Xslt_for_Good) (in examples/mistakes.blood:4:1)
```

The compiler needs about 5 s for that, once for each change of the struct. In a test it is quicker, and works for files with imports too. `salt.mistakes` gives
a line for each, and nothing when all is well:

<!-- code examples/mistakes.blood: test "nothing is wrong with the stylesheets -->
```blood
// This is how to do it for stylesheets in files, which can import others.
test "nothing is wrong with the stylesheets of the examples" {
    provide { std.sys.Host, examples.Folder("examples") } {
        for f in std.sys.Fs.list(examples.at("examples/sheets"))? {
            let sheet = salt.SourceUri.of("app:/sheets/${f.name}")
            assert salt.mistakes(salt.read_text(sheet)?, sheet) == ""
        }
    }
}
```

This is what it finds in a stylesheet with five mistakes, `BROKEN`, and in one that is not even XML, `TORN`:

<!-- code examples/mistakes.blood: const BROKEN -->
```blood
/// This one has five mistakes, which is why it is no more than a text.
const BROKEN: str = """
<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" expand-text="yes">
  <xsl:template match="/books">
    <h1>{$$titel}</h1>
    <xsl:value-of select="count(book"/>
    <xsl:value-of select="upper-case(title, 'en')"/>
    <xsl:for-each select="book"><xsl:sorted select="year"/></xsl:for-each>
    <xsl:call-template name="footer"/>
  </xsl:template>
</xsl:stylesheet>
"""
```

<!-- code examples/mistakes.blood: fn run -->
```blood
fn run() -> str {
    provide { salt.Outside.Nothing } {
        // Without mistakes it is an empty text. A stylesheet that imports others needs its URI as well: see the last test.
        "Good:\n${salt.mistakes(Good {}.list)}\nBroken:\n${salt.mistakes(BROKEN)}\nTorn:\n${salt.mistakes(TORN)}"
    }
}
```

<!-- output mistakes -->
```
Good:

Broken:
XPST0008: the variable $titel is not declared at line 3
XPST0003: ) is missing in "count(book" at line 4
XPST0017: there is no function Q{http://www.w3.org/2005/xpath-functions}upper-case with 2 arguments at line 5
XTSE0010: xsl:sorted is not allowed here at line 6
XTSE0650: there is no template named footer at line 7

Torn:
FODC0002: </xsl:template> does not close <p> at line 2, column 35
```

## swap: FpML 5.14

[swap.xml](../examples/data/swap.xml) is an interest rate swap in FpML, the XML that banks send each other for such trades. It says *when* and *how*
payments are worked out, not what they are. [swap.xsl](../examples/sheets/swap.xsl) works them out: it steps through the periods, moves dates that fall on
a weekend or a holiday of the euro payment system, and counts days the way the trade says. The parties and the trade are invented, and the
document is valid by the schema of FpML.

<!-- code examples/sheets/swap.xsl: <xsl:function name="f:periods" -->
```xml
<!-- The periods of a leg, each a map. A floating leg has no amounts yet, as nobody knows the rate. -->
<xsl:function name="f:periods" as="map(*)*">
  <xsl:param name="leg" as="element(swapStream)"/>
  <xsl:variable name="dates" select="$leg/calculationPeriodDates"/>
  <xsl:variable name="every" select="$dates/calculationPeriodFrequency"/>
  <xsl:variable name="step" select="xs:yearMonthDuration('P' || $every/periodMultiplier || $every/period)"/>
  <xsl:variable name="notional" select="xs:decimal($leg//notionalStepSchedule/initialValue)"/>
  <xsl:variable name="fixed" select="$leg//fixedRateSchedule/initialValue ! xs:decimal(.)"/>
  <xsl:variable name="lag" select="$leg/resetDates/fixingDates/periodMultiplier ! xs:integer(.)"/>
  <xsl:variable name="start" select="xs:date($dates/effectiveDate/unadjustedDate)"/>
  <xsl:variable name="end" select="xs:date($dates/terminationDate/unadjustedDate)"/>
  <!-- Where one period ends and the next one starts. Each counts from the start, so that a short month does not pull all
       later ones forward. The first and the last date have rules of their own for holidays. -->
  <xsl:variable name="bounds" as="xs:date*" select="
      f:adjusted($start, $dates/effectiveDate/dateAdjustments),
      ((1 to 1200) ! ($start + . * $step))[. lt $end] ! f:adjusted(., $dates/calculationPeriodDatesAdjustments),
      f:adjusted($end, $dates/terminationDate/dateAdjustments)"/>
  <xsl:for-each select="1 to count($bounds) - 1">
    <xsl:variable name="from" select="$bounds[current()]"/>
    <xsl:variable name="to" select="$bounds[current() + 1]"/>
    <xsl:sequence select="map {
        'from': $from,
        'to': $to,
        'days': days-from-duration($to - $from),
        'fixing': $lag ! f:days-before($from, -.),
        'amount': $fixed ! round($notional * . * f:year-fraction($from, $to, $leg//dayCountFraction), 2)
    }"/>
  </xsl:for-each>
</xsl:function>
```

It has two ways out: a page for people, and a mode for spreadsheets. The mode is chosen in Blood, with `const CSV: salt.Name = salt.Name.of("csv")`:

<!-- code examples/swap.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        // Compiled once, for two runs.
        let swap = salt.Stylesheet.load(SHEET)?
        let files = swap.transform_to(TRADE, PAGE)?
        let csv = swap.transform(TRADE, mode: CSV)?
        "$csv\nIn ${examples.OUT}: ${files[0]}\n"
    }
}
```

<!-- output swap -->
```
payer,from,to,days,fixing,currency,amount
Transylvania Capital,2026-05-26,2027-05-26,365,,EUR,285000
Transylvania Capital,2027-05-26,2028-05-26,366,,EUR,285000
Transylvania Capital,2028-05-26,2029-05-28,367,,EUR,286583.33
Whitby Harbour Bank,2026-05-26,2026-11-26,184,2026-05-22,EUR,
Whitby Harbour Bank,2026-11-26,2027-05-26,181,2026-11-24,EUR,
Whitby Harbour Bank,2027-05-26,2027-11-26,184,2027-05-24,EUR,
Whitby Harbour Bank,2027-11-26,2028-05-26,182,2027-11-24,EUR,
Whitby Harbour Bank,2028-05-26,2028-11-27,185,2028-05-24,EUR,
Whitby Harbour Bank,2028-11-27,2029-05-28,182,2028-11-23,EUR,

In build/examples/out: app:/swap.html
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Swap.java: static void transform -->
```java
// Runs the stylesheet on the trade, starting in a mode: null is the default one.
static void transform(XsltExecutable swap, XdmNode trade, String mode, Serializer out) throws SaxonApiException {
    Xslt30Transformer t = swap.load30();
    t.setGlobalContextItem(trade);
    if (mode != null) t.setInitialMode(new QName(mode));
    t.applyTemplates(trade, out);
}
```

</details>

26 May 2029 is a Saturday, so the last payment is on Monday the 28th, for two more days. The floating side has no amounts, as nobody knows
those rates yet. This is an example and not a pricing system: check it against your own before money depends on it.

## deep: room for recursion

The engine counts how deep a stylesheet is in itself, and stops before the stack is full. For more, give it a bigger stack:

<!-- code examples/deep.blood: fn sum -->
```blood
/// Runs it with what the engine may use of the stack.
fn sum(n: i64, stack: u64) -> str {
    provide { salt.Outside.Nothing } {
        let w = salt.World.new()
        w.on_stack(stack)
        w.param_val("n", w.val(n))
        match try w.transform_text(Texts {}.sum) { .Ok(s) => s, .Err(e) => e.show() }
    }
}
```

<!-- code examples/deep.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Threads } {
    let out = "5,000 calls on the usual stack: ${sum(5000, 3 * MB)}\n"
    // Say less than there is: without --release, everything takes more of it. It is address space, and costs nothing until it is used.
    let options = std.sys.Thread.Options { stack_bytes: .Some(1024 * MB) }
    match std.sys.Thread.spawn(5000, options, { move n => sum(n, 256 * MB) }) {
        .Ok(t) => out.push("and in a thread with 1 GB: ${std.sys.Thread.join(move t)}\n"),
        .Err(_) => out.push("there is no room for a thread with 1 GB\n"),
    }
    out
}
```

<!-- output deep -->
```
5,000 calls on the usual stack: XPDY0130: too deeply nested: something calls itself without end, or is in itself too often at line 4
and in a thread with 1 GB: 12502500
```

## The Java ones

Java runs them from their source. The jar is that of Saxon-HE 13.1, and its `lib` has to be there too (on Linux and macOS, `:` instead of `;`):

```sh
java -cp "../saxon-he/work/bin/*;../saxon-he/work/bin/lib/*" examples/java/Hello.java
blood run examples.java.main -- ../saxon-he/work/bin     # all of them, compared with those in Blood
```

Only the words of errors differ. Their codes and lines are the same.

## The same without either

The stylesheets do not know who runs them. With the [command line program](CLI.md):

```sh
bloodsalt -xsl:examples/sheets/books.xsl -s:examples/data/books.xml title="Old & red" "?genres='horror', 'science'"
bloodsalt -xsl:examples/sheets/sales.xsl -it
bloodsalt -xsl:examples/sheets/orders.xsl -it
bloodsalt -xsl:examples/sheets/site.xsl -s:examples/data/books.xml -o:build/examples/out/site/index.html
bloodsalt -xsl:examples/sheets/swap.xsl -s:examples/data/swap.xml -im:csv
```

Saxon-HE writes the same for each of them. `python tools/differential.py examples` compares.

## Changing them

`blood run examples.page.main` puts code and output into this page again, where comments in its source say so. A new example is a file with
`run` and `main`, its name in [main.blood](../examples/main.blood), twice, and a part here.
