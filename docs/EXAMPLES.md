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
blood build examples.hello.main -o build\examples\hello.exe
build\examples\hello.exe
(Measure-Command { build\examples\hello.exe }).TotalMilliseconds     # about 7
```

```sh
# Linux and macOS
blood build examples.hello.main -o build/examples/hello
build/examples/hello
time build/examples/hello > /dev/null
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
| use XQuery, and get structs | [query](#query-answers-from-a-query) |
| make one page out of XML and JSON, with a module | [invoices](#invoices-a-query-over-xml-and-json) |
| read files, pass parameters, make HTML | [books](#books-files-and-parameters) |
| read CSV, make JSON, use the result in my program | [sales](#sales-csv-to-json-and-into-blood) |
| give it my own structs, make TSV | [orders](#orders-structs-into-a-stylesheet) |
| make several files at once | [site](#site-several-files) |
| call functions of a stylesheet, or run it many times | [prices](#prices-calling-functions-compiled-once) |
| show people what is wrong | [errors](#errors-what-went-wrong) |
| find mistakes in stylesheets before anybody runs them | [mistakes](#mistakes-found-before-it-runs) |
| decide what a stylesheet may read and write | [folder](#folder-what-a-stylesheet-may-touch) |
| do something real with FpML | [swap](#swap-fpml-514) |
| use a big stylesheet that others wrote | [docbook](#docbook-14-mb-of-stylesheet) |
| run very deep recursion | [deep](#deep-room-for-recursion) |
| make the pages of a web server, with a database behind it | [cellar](#cellar-a-web-server-with-a-database) |

What you see here is what is in the files, and what they print. A test compares them.

**If you come from Saxon**: most of them are also there [in Java](../examples/java), with Saxon's s9api, folded in below. They use the same
stylesheets and print the same.

| Saxon | Bloodsalt |
| --- | --- |
| `Processor`, `XsltCompiler` | nothing: `Stylesheet.load` does it |
| `XsltExecutable` | `Stylesheet` |
| `load30()`, `Xslt30Transformer` | nothing: each `transform` is a run of its own |
| `XPathCompiler`, `XPathSelector` | `XPath` |
| `XQueryCompiler`, `XQueryExecutable`, `XQueryEvaluator` | `Query` |
| `setExternalVariable` | `param` |
| `declareVariable`, `setVariable` | `variable` |
| `applyTemplates`, `callTemplate` | `transform`, `transform_text`, `transform_to` |
| `callFunction` | `call_function` |
| `QName`, `setInitialMode` | `Name`, `mode:` |
| `setStylesheetParameters` | `param` |
| `Serializer`, `setOutputProperty` | `transform`, or `transform_to` for files; `output:` |
| `ResourceResolver`, `UnparsedTextURIResolver` | `Outside.fetch` |
| `setResultDocumentHandler` | `Outside.store`, or `results` |
| `setErrorList`, `setMessageHandler` | `Stylesheet.check` or `salt.mistakes`; `attempt` or `Outside.message` |

## The words

* **`Stylesheet`** is where to begin: `salt.Stylesheet.load(SHEET)?` reads and compiles one, `parse(text)?` does it with a text. Use it as often as you like: `transform` gives the
  result, `transform_to` writes it, `call_function` calls a function in it. `param` gives a copy with a parameter set, and leaves the first as it is.
* **`Query`** is the same for XQuery: `salt.Query.load(QUERY)?`, then `run` for a text, or `answer` for a value.
* **`XPath`** is a document and questions about it, without a stylesheet: `salt.XPath.load(BOOKS)?`, and then `text`, `number`, `integer`, `holds`, `each`, `json` or `show`, by the type
  of the answer.
* **`SourceUri`** is where something is to be read, and **`DestinationUri`** where a result is to be written: `salt.SourceUri.of("app:/books.xsl")`, best as a
  constant, as the compiler then checks it. A text with XML in it is a `str`. None of the three can be taken for another, so a mistake does not compile.
  `salt.read_text(uri)?` gives the text at a source. Where
  there is no document, that is `salt.SourceUri.NONE`.
* **`app:/`** is nothing special. It is the scheme of `examples.Folder`, the layer that gives these examples their files: [folder](#folder-what-a-stylesheet-may-touch). Yours can have
  another one.
* **`Name`** is what a mode, a template or a function is called: `salt.Name.of("csv")`, or with a namespace `salt.Name.of("total", "urn:example:prices")`.

Parameters, arguments and variables are plain Blood values, by the rules of JSON:

| Blood | In the stylesheet |
| --- | --- |
| a `str` | what is declared for a parameter: a string, a number, a date. Elsewhere a string |
| `i64`, `u32` and so on, `f64`, `bool` | an integer, a double, a boolean |
| a `Vec` | an array: `as="array(*)"`. For texts and numbers `as="xs:string*"` and so on will do as well |
| a struct with `@derive(salt.Value)`, a `Map<str, T>` | a map |
| `.Some(x)`, `.None` | the same as `x`, and nothing |

[SALT.md](SALT.md#a-transformation) has the whole list of what they can do.

## hello: a text in, a text out

The least that you need. `Outside.Nothing` says that the stylesheet can read nothing at all.

<!-- code examples/hello.blood: fn run -->
```blood
fn run() -> str fails { salt.Err } {
    provide { salt.Outside.Nothing } { salt.Stylesheet.parse(Texts {}.sheet)?.transform_text(Texts {}.books)? }
}
```

The two texts are in a struct, for a reason: `@derive(salt.Xml)` has the Blood compiler read them with our own parser.

<!-- code examples/hello.blood: struct Texts -->
```blood
/// The compiler reads these texts. Leave out a `>`, and `blood check` refuses this program.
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

Make the first `<books>` a `<books`, and `blood check` says:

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

An `XPath` has a document, and answers questions with the type that you ask for. `each` finds things, and further questions can start from them:

<!-- code examples/xpath.blood: fn read_books -->
```blood
/// The books as structs: one question finds them, the others start from each. It is `mut` because an `XPath` remembers what it has compiled.
fn read_books(mut books: salt.XPath) -> Vec<Book> needs { salt.Outside } fails { salt.Err } {
    let list: Vec<Book> = []
    for b in books.each("//book")? {
        // What is not there is an empty text, no integer, and as a number NaN.
        list.push(Book { title: books.text("title", b)?, year: books.integer("year", b)? ?? 0, price: books.number("price", b)? })
    }
    list
}
```

A value of your own is a variable:

<!-- code examples/xpath.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        let books = salt.XPath.load(BOOKS)?
        let out = "sum: ${books.text("sum(1 to 10)")?}\n"
        for b in read_books(mut books)? { out.push("${b.year}  ${b.title}\n") }
        out.push("all together: ${books.number("sum(//price)")?}\n")

        // A value of your own is a variable. Never put it into the text, where it could change the question. (In a Blood text, `$$` is one dollar.)
        books.variable("max", 9.0f64)
        // `show` writes whatever it is.
        out.push("cheap: ${books.show("//book[price < $$max]/string(title)")?}\n")
        out.push("genres: ${books.show("array { distinct-values(//@genre) }")?}\n")
        out
    }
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

## query: answers from a query

What would be a loop with a map in Blood is a few lines of [XQuery](XQUERY.md). This one gives JSON, which becomes structs:

<!-- code examples/query.blood: struct Queries -->
```blood
/// The compiler reads this one too. Leave out a `return`, and `blood check` refuses this program.
@derive(salt.Xquery)
struct Queries {
    shelves: str = """
    declare option output:method "json";
    declare variable $$max as xs:decimal external := 1000;
    array {
        for $$b in //book
        where $$b/price <= $$max
        group by $$genre := string($$b/@genre)
        order by count($$b) descending, $$genre
        return map { "genre": $$genre, "books": count($$b), "total": sum($$b/price ! xs:decimal(.)) }
    }
    """
}
```

<!-- code examples/query.blood: fn shelves -->
```blood
fn shelves(max: f64) -> Vec<Shelf> needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        // As a text it becomes what the query declares: a decimal.
        let json = salt.Query.parse(Queries {}.shelves)?.param("max", "$max").run(BOOKS)?
        std.json.decode<Vec<Shelf>>(json) catch { _ => { fail salt.err("", "the query gives something else than shelves: $json") } }
    }
}
```

`max` is an external variable. It goes in with `param`, never into the text of the query, where it could change it.

<!-- output query -->
```
horror: 3 for 25.7
science: 1 for 24.0
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Query.java: public static void main -->
```java
public static void main(String[] args) throws SaxonApiException {
    Processor saxon = new Processor(false);
    XQueryEvaluator q = saxon.newXQueryCompiler().compile(SHELVES).load();
    q.setContextItem(saxon.newDocumentBuilder().build(new File("examples/data/books.xml")));
    q.setExternalVariable(new QName("max"), new XdmAtomicValue(new BigDecimal("25")));
    for (XdmItem item : q) {
        XdmMap shelf = (XdmMap) item;
        System.out.println(shelf.get("genre") + ": " + shelf.get("books") + " for " + ((XdmAtomicValue) shelf.get("total").itemAt(0)).getDoubleValue());
    }
}
```

</details>

## invoices: a query over XML and JSON

Orders are JSON, books are XML, and the result is a page of HTML. The query is a file, and has a module for amounts of money:

<!-- code examples/queries/invoices.xq -->
```xquery
xquery version "3.1";

(: Invoices for orders that are JSON and books that are XML. :)
import module namespace money = "urn:example:money" at "money.xqm";

declare option output:method "html";
declare option output:indent "yes";

(: Orders below this pay for the post. :)
declare variable $free-from as xs:decimal external := 50;

let $shop := json-doc("../data/orders.json")
return
<html>
  <body>
    <h1>{$shop?shop}</h1>
    {
        for $order in $shop?orders?*
        let $lines :=
            for $line in $order?lines?*, $book in /books/book
            where $book/@id = $line?book
            return <tr><td>{$line?copies} x {string($book/title)}</td><td>{money:show($book/price * $line?copies)}</td></tr>
        where exists($lines)
        let $sum := sum(for $line in $order?lines?* return $line?copies * /books/book[@id = $line?book]/price)
        let $post := if ($sum >= $free-from) then 0 else 4.95
        order by $sum descending
        count $n
        return
        <div class="invoice">
          <h2>{$n}. {$order?customer}{if ($order?express) then " (express)" else ()}</h2>
          <table>{$lines}<tr><th>With post</th><th>{money:show($sum + $post)}</th></tr></table>
        </div>
    }
  </body>
</html>
```

<!-- code examples/queries/money.xqm -->
```xquery
module namespace money = "urn:example:money";

(: 1234.5 becomes € 1,234.50. :)
declare function money:show($amount as xs:double) as xs:string {
    "€ " || format-number($amount, "#,##0.00")
};
```

`for $line in ..., $book in ... where $book/@id = $line?book` is a join. However many books there are, each line finds its own at once.

<!-- code examples/invoices.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } { salt.Query.load(INVOICES)?.param("free-from", "80").run(BOOKS)? }
}
```

<!-- output invoices -->
```
<!DOCTYPE HTML>
<html>
   <body>
      <h1>Salt &amp; Blood</h1>
      <div class="invoice">
         <h2>1. Whitby Books, Ltd</h2>
         <table>
            <tr>
               <td>12 x Carmilla</td>
               <td>€ 90.00</td>
            </tr>
            <tr>
               <th>With post</th>
               <th>€ 90.00</th>
            </tr>
         </table>
      </div>
      <div class="invoice">
         <h2>2. Mina Murray (express)</h2>
         <table>
            <tr>
               <td>1 x Dracula</td>
               <td>€ 9.95</td>
            </tr>
            <tr>
               <td>2 x Salt &amp; Smoke</td>
               <td>€ 62.80</td>
            </tr>
            <tr>
               <th>With post</th>
               <th>€ 77.70</th>
            </tr>
         </table>
      </div>
   </body>
</html>
```

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Invoices.java: public static void main -->
```java
public static void main(String[] args) throws SaxonApiException, IOException {
    Processor saxon = new Processor(false);
    XQueryEvaluator q = saxon.newXQueryCompiler().compile(new File("examples/queries/invoices.xq")).load();
    q.setContextItem(saxon.newDocumentBuilder().build(new File("examples/data/books.xml")));
    q.setExternalVariable(new QName("free-from"), new XdmAtomicValue(new BigDecimal("80")));
    Serializer out = saxon.newSerializer(System.out);
    q.run(out);
}
```

</details>

## books: files and parameters

`SHEET` and `BOOKS` are constants, such as `salt.SourceUri.of("app:/sheets/books.xsl")`. A parameter that is a text becomes what the stylesheet declares, be it a string, a number
or a date:

<!-- code examples/books.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        let genres: Vec<str> = ["horror", "science"]
        salt.Stylesheet.load(SHEET)?
            .param("title", "Old & red")
            .param("genres", genres)
            .transform(BOOKS)?
    }
}
```

They arrive in [books.xsl](../examples/sheets/books.xsl) as `$title` and `$genres`:

<!-- code examples/sheets/books.xsl: <xsl:param name="title" -->
```xml
<xsl:param name="title" as="xs:string" select="'Books'"/>
```

<!-- code examples/sheets/books.xsl: <xsl:param name="genres" -->
```xml
<!-- Only these genres. All of them, when nobody says which. -->
<xsl:param name="genres" as="xs:string*" select="distinct-values(//@genre)"/>
```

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

## folder: what a stylesheet may touch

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

With `<xsl:output method="json"/>` the result is JSON, and Blood's own `std.json` makes structs of that. What the struct does not have is left out:

<!-- code examples/sales.blood: struct Report -->
```blood
/// What the stylesheet makes, as far as we want it: `customers` is left out.
@derive(std.Json)
struct Report { copies: i64, books: Vec<Book> }
```

<!-- code examples/sales.blood: struct Book -->
```blood
@derive(std.Json)
struct Book { title: str, copies: i64, revenue: f64 }
```

<!-- code examples/sales.blood: fn read_report -->
```blood
fn read_report(json: str) -> Report fails { salt.Err } {
    // The first text is an error code of XSLT, and this has none.
    std.json.decode<Report>(json) catch { _ => { fail salt.err("", "this is no report") } }
}
```

<!-- code examples/sales.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        let json = salt.Stylesheet.load(SHEET)?.transform()?
        let out = "$json\n\n"
        for b in read_report(json)?.books { out.push("${b.copies} x ${b.title}\n") }
        out
    }
}
```

The other way, structs as parameters, is [orders](#orders-structs-into-a-stylesheet).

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

13 x Dracula
2 x On the Motion of the Heart and Blood
1 x Salt & Smoke
1 x Carmilla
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
        System.out.println(book.get("copies") + " x " + book.get("title"));
    }
}
```

</details>

## orders: structs into a stylesheet

With `@derive(salt.Value)`, a struct can be a parameter. It becomes what `json-doc` would make of the same thing in JSON: a map with the fields, and an array for a `Vec`. So
[orders.xsl](../examples/sheets/orders.xsl) does not notice the difference, and reads a JSON file when nobody gives it the parameter.

<!-- code examples/orders.blood: struct Line -->
```blood
@derive(salt.Value)
struct Line { book: str, copies: i64 }
```

<!-- code examples/orders.blood: struct Order -->
```blood
@derive(salt.Value)
struct Order { id: i64, customer: str, express: bool, lines: Vec<Line> }
```

<!-- code examples/orders.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    let orders: Vec<Order> = [
        Order { id: 7, customer: "Lucy Westenra", express: false, lines: [Line { book: "b2", copies: 1 }] },
        Order { id: 8, customer: "Quincey Morris", express: true, lines: [Line { book: "b1", copies: 3 }, Line { book: "b5", copies: 1 }] },
    ]
    provide { examples.Folder("examples") } { salt.Stylesheet.load(SHEET)?.param("orders", orders).transform()? }
}
```

The stylesheet declares it, and a template turns it into lines with tabs:

<!-- code examples/sheets/orders.xsl: <xsl:param name="orders" -->
```xml
<!-- An object is a map, an array is an array, null is nothing. -->
<xsl:param name="orders" as="array(map(*))" select="json-doc('../data/orders.json')?orders"/>
```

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

`transform_to` takes a source and a destination. It writes the result, and next to it everything from `xsl:result-document`, and says where it all is. For a stylesheet that needs no document, the source is `salt.SourceUri.NONE`:

<!-- code examples/site.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        let files = salt.Stylesheet.load(SHEET)?.transform_to(BOOKS, INDEX)?
        "In ${examples.OUT}:\n${std.text.join([f.text() for f in files], "\n")}\n"
    }
}
```

The library cannot write files itself. It asks `Outside.store`, as it asks `fetch` for reading. `Folder` (see [folder](#folder-what-a-stylesheet-may-touch)) puts them all below
`build/examples/out`, and says no to anything else:

<!-- code examples/site.blood: test "a stylesheet cannot write elsewhere -->
```blood
test "a stylesheet cannot write elsewhere" {
    provide { std.sys.Host, examples.Folder("examples") } {
        let site = salt.Stylesheet.load(SHEET)?
        for uri in ["app:/../elsewhere.html", "file:///C:/elsewhere.html"] {
            assert (try site.transform_to(BOOKS, salt.DestinationUri.of(uri))) is .Err(salt.Err { code: "XTDE1460", .. })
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

`call_function` calls one, with a tuple of arguments. The stylesheet is compiled once, however often it is used, and can go to another thread:

<!-- code examples/prices.blood: fn total -->
```blood
/// `p:total(price, copies, country)`. The price is a text, which becomes the decimal that the function wants. With an f64, 0.1 would not be 0.1 any more.
fn total(rules: salt.Stylesheet, sale: (str, i64, str)) -> str needs { salt.Outside } fails { salt.Err } { rules.call_function(TOTAL, sale)?.to_text()? }
```

`to_text`, `to_number` and `to_integer` give the answer as something of Blood, and `to_json` writes a map or an array as JSON, for `std.json.decode`.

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

`e.show()` is the whole error in one line: its code, what is wrong, and where. `attempt` is a `transform` that also gives what `xsl:message`
said, whether it went well or not:

<!-- code examples/errors.blood: fn attempt -->
```blood
/// What a stylesheet says, and then its result, or what went wrong.
fn attempt(sheet: str) -> str needs { salt.Outside } fails { salt.Err } {
    let a = salt.Stylesheet.parse(sheet, HERE)?.attempt()
    let lines = a.messages.clone()
    lines.push(match a.result { .Ok(s) => s.clone(), .Err(e) => e.show() })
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
static String attempt(String sheet) {
    Processor saxon = new Processor(false);
    StringBuilder out = new StringBuilder();
    try {
        Xslt30Transformer t = saxon.newXsltCompiler().compile(new StreamSource(new StringReader(sheet), "app:/my.xsl")).load30();
        t.setMessageHandler(m -> out.append(m.getStringValue()).append("\n"));
        // Saxon also tells standard error, unless there is somebody else to tell.
        t.setErrorReporter(e -> {});
        StringWriter text = new StringWriter();
        t.callTemplate(null, t.newSerializer(text));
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
/// The Blood compiler compiles this stylesheet as well. Write `$$titel` for `$$title`, and `blood check` refuses this
/// program. (In a Blood text, `$$` is one dollar.)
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

With `$$titel` in it, `blood check` says:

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

## docbook: 1.4 MB of stylesheet

The [DocBook](https://docbook.org) stylesheets have turned documentation into web pages for twenty years. 59 of their files are in [examples/docbook](../examples/docbook/ABOUT.md), as
they are, and make a page of [article.xml](../examples/data/article.xml). For your program it is a stylesheet like any other:

<!-- code examples/docbook.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Fs, std.sys.Stdio } fails { salt.Err } {
    provide { examples.Folder("examples") } {
        salt.Stylesheet.load(SHEET)?
            // Numbers for the sections, and an `id` that is the same each time.
            .param("section.autolabel", 1i64)
            .param("generate.consistent.ids", 1i64)
            .transform(ARTICLE)?
    }
}
```

<details><summary>The page</summary>

<!-- output docbook -->
```
<!DOCTYPE HTML><html><head><meta http-equiv="Content-Type" content="text/html; charset=ISO-8859-1"><title>Preserving with salt</title><meta name="generator" content="DocBook XSL Stylesheets V1.79.1"></head><body bgcolor="white" text="black" link="#0000FF" vlink="#840084" alink="#0000FF"><div lang="en" class="article"><div class="titlepage"><div><div><h2 class="title"><a name="id-1"></a>Preserving with salt</h2></div><div><div class="author"><h3 class="author"><span class="firstname">Ada</span> <span class="surname">Brine</span></h3></div></div><div><p class="pubdate">2026</p></div></div><hr></div><div class="toc"><p><b>Table of Contents</b></p><dl class="toc"><dt><span class="section"><a href="#why">1. Why it works</a></span></dt><dt><span class="section"><a href="#how">2. How much</a></span></dt><dd><dl><dt><span class="section"><a href="#id-1.3.3">2.1. By program</a></span></dt></dl></dd></dl></div>
  
  <div class="section"><div class="titlepage"><div><div><h2 class="title" style="clear: both"><a name="why"></a>1.&nbsp;Why it works</h2></div></div></div>
    
    <p>Salt draws the water out, and what spoils food needs water.<a href="#ftn.id-1.2.2.1" class="footnote" name="id-1.2.2.1"><sup class="footnote">[1]</sup></a>
      More on that is at <a class="ulink" href="https://en.wikipedia.org/wiki/Curing_(food_preservation)" target="_top">Wikipedia</a>.</p>
    <div class="note" style="margin-left: 0.5in; margin-right: 0.5in;"><h3 class="title">Note</h3><p>This is an example, and no recipe.</p></div>
  </div>
  <div class="section"><div class="titlepage"><div><div><h2 class="title" style="clear: both"><a name="how"></a>2.&nbsp;How much</h2></div></div></div>
    
    <div class="table"><a name="id-1.3.2"></a><p class="title"><b>Table&nbsp;1.&nbsp;Salt by weight</b></p><div class="table-contents">
      
      <table class="table" summary="Salt by weight" border="1"><colgroup><col><col></colgroup><thead><tr><th>Food</th><th>Salt</th></tr></thead><tbody><tr><td>Cabbage</td><td>2%</td></tr><tr><td>Ham</td><td>3% &amp; time</td></tr></tbody></table>
    </div></div><br class="table-break">
    <div class="section"><div class="titlepage"><div><div><h3 class="title"><a name="id-1.3.3"></a>2.1.&nbsp;By program</h3></div></div></div>
      
      <pre class="programlisting">salt = 0.02 * weight    # &lt; 3%</pre>
      <div class="orderedlist"><ol class="orderedlist" type="1"><li class="listitem"><p>Weigh.</p></li><li class="listitem"><p>Multiply, as in <a class="xref" href="#why" title="1.&nbsp;Why it works">Section&nbsp;1, &#x201c;Why it works&#x201d;</a>.</p></li></ol></div>
    </div>
  </div>
<div class="footnotes"><br><hr style="width:100; text-align:left;margin-left: 0"><div id="ftn.id-1.2.2.1" class="footnote"><p><a href="#id-1.2.2.1" class="para"><sup class="para">[1] </sup></a>Not all of it does. See <a class="xref" href="#how" title="2.&nbsp;How much">Section&nbsp;2, &#x201c;How much&#x201d;</a>.</p></div></div></div></body></html>
```

</details>

<details><summary>The same in Java, with Saxon</summary>

<!-- code examples/java/Docbook.java: public static void main -->
```java
public static void main(String[] args) throws SaxonApiException {
    Processor saxon = new Processor(false);
    XdmNode article = saxon.newDocumentBuilder().build(new File("examples/data/article.xml"));
    Xslt30Transformer t = saxon.newXsltCompiler().compile(new File("examples/docbook/html/docbook.xsl")).load30();
    t.setGlobalContextItem(article);
    t.setStylesheetParameters(Map.of(
        new QName("section.autolabel"), new XdmAtomicValue(1),
        new QName("generate.consistent.ids"), new XdmAtomicValue(1)));
    t.applyTemplates(article, t.newSerializer(System.out));
}
```

</details>

## deep: room for recursion

The engine counts how deep a stylesheet is in itself, and stops before the stack is full. For more, give it a bigger stack, and say so when you load the stylesheet:

<!-- code examples/deep.blood: fn sum -->
```blood
/// Runs it with what the engine may use of the stack.
fn sum(n: i64, stack: u64) -> str {
    provide { salt.Outside.Nothing } {
        let result = try { salt.Stylesheet.parse(Texts {}.sum, salt.SourceUri.NONE, stack: stack)?.param("n", n).transform()? }
        match result { .Ok(s) => s, .Err(e) => e.show() }
    }
}
```

<!-- code examples/deep.blood: fn run -->
```blood
fn run() -> str needs { std.sys.Threads } {
    let out = "5,000 calls on the usual stack: ${sum(5000, 4 * MB)}\n"
    // It says 256 MB of the 1 GB that there is, because a program that is not optimized takes more than the engine counts. With --release it can say all of it.
    // It is address space, and costs nothing until it is used.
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

## cellar: a web server with a database

All examples so far end after a few milliseconds. This one goes on until you stop it: a web server that keeps an inventory of salts. SQLite has the data, and a stylesheet makes the pages and
draws the jars. It has a page of its own, [CELLAR.md](CELLAR.md).

```sh
cd examples/cellar                    # it has a workspace of its own
blood run cellar.main                 # http://localhost:8080/
```
