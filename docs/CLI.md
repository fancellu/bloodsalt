# cli: the command line programs

`cli/` is the program `bloodsalt`, and there are two [smaller ones](#smaller-programs-bloodquery-and-bloodpath): `bloodquery` without XSLT, and `bloodpath` for XPath alone. The options are those of Saxon's `Transform` and `Query`, as far as they are there. It gives the
[engine](SALT.md) its files with the help of [files](FILES.md), and writes the results. It uses `salt.Stylesheet`, `salt.XQuery` and `salt.XPath` like any other program: `run` in
[main.blood](../cli/main.blood) is a longer example of all three.

```
bloodsalt -xsl:STYLESHEET [-s:SOURCE] [options] [parameters]
bloodsalt -q:XQUERY [-s:SOURCE] [options] [parameters]
```

`sh tools/build.sh` builds it, and `bloodsalt -?` lists the options.

## Options

| Option | Meaning |
| --- | --- |
| `-xsl:FILE` | the stylesheet or package |
| `-q:FILE` | an XQuery: see [below](#xquery) |
| `-qs:XQUERY` | the same, written on the command line |
| `-s:FILE` | the source document, `-` for standard input |
| `-o:FILE` | where the principal result goes; without it, standard output |
| `-it`, `-it:NAME` | start with `xsl:initial-template` or another named template |
| `-im:NAME` | the initial mode |
| `-lib:FILE` | a package for `xsl:use-package`; may be repeated |
| `-baseout:URI` | the base output URI, when it is not that of `-o` |
| `-external:off` | do not read external entities and DTDs of documents |
| `-net:on` | read `http:` and `https:` URIs, with `curl`, and files on other computers |
| `-xi:on` | expand `xi:include` in documents |
| `-ea:on` | check `xsl:assert`, which is ignored otherwise, as with Saxon |
| `-saxon` | do as Saxon does, also where the specification says something else, and say that this is Saxon: [what that changes](SAXON.md) |
| `-t` | show how long it takes, from reading to writing, but without the start of the program |
| `-xpath:EXPR` | no stylesheet: evaluate an expression, with the source as context |
| `-version` | show the version |

Saxon does not have these. They are short names for what comes after them:

| Option | Short for | |
| --- | --- | --- |
| `-omit` | `'!omit-xml-declaration=yes'` | no XML declaration |
| `-adaptive` | `'!method=adaptive'` | each result on a line of its own, whatever it is |
| `-pretty` | `'!method=adaptive' '!omit-xml-declaration=yes'` | both, to look at results |

They are in [`cli/aliases.blood`](../cli/aliases.blood). To have one of your own, add a line there and build: `-?` lists it too. What you write out yourself counts more.

Files can be paths or URIs. A path is relative to the working directory. The examples on this page are for the top folder of the repository. They work with a [release](../README.md#getting-it) too, which has the folder `examples`: go to where you have unpacked it, and write `./` instead of `build/`, or `.\` in `cmd.exe`, which also wants [other quotes](#quotes).

With the package for Debian and Ubuntu the programs are on the path, so leave `build/` out, and the examples are in `/usr/share/bloodsalt`. Only root can write there. To try what writes a file, take a copy:

```sh
mkdir -p ~/bloodsalt && cp -r /usr/share/bloodsalt/examples ~/bloodsalt && cd ~/bloodsalt
bloodsalt -xsl:examples/sheets/books.xsl -s:examples/data/books.xml -o:build/books.html
```

## Parameters

| Parameter | Meaning |
| --- | --- |
| `name=value` | a stylesheet parameter: untyped, so it becomes what the stylesheet declares |
| `?name=EXPR` | the value of an XPath expression |
| `+name=FILE` | a document |
| `!name=value` | a serialization parameter, such as `!indent=yes` |

A name in a namespace is `Q{uri}local`. Static parameters are given in the same way. In Windows PowerShell 5.1, double quotes inside the single ones have to be [written differently](#quotes).

```sh
build/bloodsalt -xsl:examples/sheets/books.xsl -s:examples/data/books.xml -o:build/books.html title="My books" '?genres="horror", "science"' '!indent=no'
```

## XQuery

```sh
build/bloodsalt -q:examples/xqueries/invoices.xq -s:examples/data/books.xml -o:build/invoices.html free-from=20
build/bloodsalt -s:examples/data/books.xml '-qs:for $b in //book order by $b/year return <b>{$b/title, $b/year}</b>'
```

`-s`, `-o`, `-external`, `-net`, `-xi` and `-t` are as above, and the source is the context item. Parameters are the external variables of the XQuery: `declare variable $free-from as xs:decimal external := 50;`. What the
result looks like is for the XQuery to say, `declare option output:method "html";`, or for you, `!method=html`. Otherwise it is XML, with an XML declaration: `-omit` leaves that out. To look at results, `-pretty` is the best:

```
$ build/bloodsalt '-qs:for $i in 1 to 3 let $x := $i * 2 where $x gt 2 order by -$x return <n>{$x}</n>' -pretty
<n>6</n>
<n>4</n>
```

`import module namespace m = "urn:m" at "m.xqm";` reads the module from where the XQuery is. [XQUERY.md](XQUERY.md) has the rest. [Quotes](#quotes) are as with XPath.

## XPath on its own

```
$ build/bloodsalt -xpath:'for $i in 1 to 3 return $i * $i'
1
4
9
$ build/bloodsalt -s:examples/data/books.xml -xpath:'count(//book)'
5
```

The prefixes `fn`, `xs`, `math`, `map`, `array` and `err` are declared. The result is written with the `adaptive` method:
strings have quotes, and each item has a line of its own.

### Quotes

Shells have their own idea of `$`:

| Shell | Write |
| --- | --- |
| Bash, PowerShell 7 | `-xpath:'for $i in 1 to 3 return concat("a", $i)'` |
| Windows PowerShell 5.1 | `-xpath:'for $i in 1 to 3 return concat(''a'', $i)'`: it drops double quotes inside an argument |
| `cmd.exe` | `-xpath:"for $i in 1 to 3 return concat('a', $i)"`: it knows only double quotes |

In double quotes, Bash and PowerShell put the value of their own variable `$i` there, which is usually nothing. When an
expression looks as if that has happened, the error says so.

Git Bash on Windows also changes an argument that begins with `/`, as it takes it for a path: `'//book'` arrives as `/book` and finds nothing. Put a space before it, `' //book'`, or `export MSYS_NO_PATHCONV=1`. When
nothing is found for such a question, a line on standard error says so.

## Smaller programs: `bloodquery` and `bloodpath`

For when there is no stylesheet. They have no XSLT inside, and take what you ask without an option before it. `sh tools/build.sh bloodquery` and `sh tools/build.sh bloodpath` build them.

### `bloodpath`: only XPath

```
bloodpath EXPR [FILE] [name=value]... [options]
```

```
$ build/bloodpath 'count(//book)' examples/data/books.xml
5
$ build/bloodpath '//book[year > number($after)]/title' examples/data/books.xml after=1950
Salt & Smoke
$ build/bloodpath '//book[year < 1880] ! [string(title), number(year)]' examples/data/books.xml -as:json
["Carmilla",1872]
["On the Motion of the Heart and Blood",1628]
$ curl -s https://github.com/fancellu/bloodsalt/commits/main.atom | build/bloodpath '//a:entry[1]/a:title ! normalize-space()' - -ns:a=http://www.w3.org/2005/Atom
The cellar has the engine of 0.14.0
```

The last one shows the newest commit here, so yours will be another. In Windows PowerShell 5.1 a pipe makes `?` of every letter that is not ASCII, before it gets here: let `curl.exe -o feed.xml` write a file there, as `curl` is another command in that one. PowerShell 7 does not do that.

| | |
| --- | --- |
| `EXPR` | the question. It comes first, and may begin with `-`, as in `-(2 + 3)`, but not with what looks like an option: `-price` is `(-price)` |
| `FILE` | the XML document that it is about, `-` for standard input. JSON is read by a function: `json-doc("examples/data/orders.json")?*` |
| `name=value` | a variable, which is that text: `number($max)` makes a number of it. [Without that](#texts-and-numbers), texts are compared. A file with `=` in its name is `./a=b.xml`. `p:name=value` needs `-ns:p=URI`, and `Q{URI}name=value` does not |
| `-ns:PREFIX=URI` | a prefix. `-ns:=URI` is for elements without one |
| `-as:text` | each item on a line, as what it says. Maps and arrays say nothing, so they are shown as with `adaptive`. You get this without `-as` |
| `-as:adaptive` | each item as what it is: nodes as XML, strings with quotes. This is how `bloodsalt -xpath:` writes |
| `-as:json` | each item as JSON |
| `-external`, `-net`, `-xi`, `-saxon`, `-t`, `-version` | as [above](#options) |

### `bloodquery`: XQuery and XPath

```
bloodquery XQUERY [FILE] [name=value]... [options]
bloodquery -q:FILE.xq [FILE] [name=value]... [options]
```

```
$ build/bloodquery 'for $b in //book order by $b/year return $b/title' examples/data/books.xml
<title>On the Motion of the Heart and Blood</title>
<title>Carmilla</title>
<title>Dracula</title>
<title>The Jewel of Seven Stars</title>
<title>Salt &amp; Smoke</title>
$ build/bloodquery '//book[year > number($after)]/title' examples/data/books.xml after=1950
<title>Salt &amp; Smoke</title>
$ build/bloodquery -q:examples/xqueries/invoices.xq examples/data/books.xml free-from=20 -o:build/invoices.html
```

| | |
| --- | --- |
| `XQUERY` | an XQuery, written here. It comes first |
| `-q:FILE` | or one in a file |
| `FILE` | the XML document that it is about, `-` for standard input |
| `name=value` | an external variable. An XQuery that is written here need not declare it, unless its prolog has more than variables and functions. `declare variable $after as xs:integer external;` also makes a number of it, and otherwise it is a [text](#texts-and-numbers). In a namespace it is `Q{URI}name=value` |
| `-o:FILE` | where the result goes |
| `-as:METHOD` | how it is written: `xml`, `html`, `xhtml`, `text`, `json` or `adaptive`. Without it, `declare option output:method` counts. When the XQuery does not say anything, one in a file is written as `xml`, and one that is written here as `adaptive`, which is good to look at |
| `!name=value` | another [serialization parameter](#parameters) |
| `-external`, `-net`, `-xi`, `-saxon`, `-t`, `-version` | as [above](#options) |

### Texts and numbers

What comes from the command line is text, and so is what is in a document without a schema. Two texts are compared letter by letter, as XPath wants it, and Saxon does the same:

```
$ build/bloodpath 'count(//book[year > $after])' examples/data/books.xml after=900
0
$ build/bloodpath 'count(//book[year > number($after)])' examples/data/books.xml after=900
5
```

`"1897"` comes before `"900"`. With `after=1950` both give the same, which makes this easy to miss.

### What is inside

Both have all of their language but `fn:transform`. With the W3C suites, `bloodquery` passes 30,011 of the 30,116 tests for XQuery, and `bloodpath` 21,899 of the 22,001 for XPath. All others are about that function.
How big they are on Windows, built with the same options:

| | Languages | Program |
| --- | --- | --- |
| `bloodsalt` | XSLT, XQuery, XPath | 3.41 MB |
| `bloodquery` | XQuery, XPath | 2.63 MB |
| `bloodpath` | XPath | 2.35 MB |

What they share is the engine for expressions, reading and writing XML, HTML and JSON, regular expressions, dates and Unicode. `bloodpath` also has about 80 KB with the grammar of XQuery, which shares a parser with XPath, and
never uses it. `blood build bloodsalt.bloodpath.main --opt z --lto thin` gives 1.54 MB, and is a fifth slower.

## Results and errors

* The principal result goes to `-o` or standard output. `xsl:result-document` writes files relative to it, and makes the
  folders that are missing.
* Messages and errors go to standard error, with the line of the stylesheet. All static errors are shown, not only the
  first.
* The exit status is 0, or 1 for a transformation that failed, or 2 for bad options.

## Stylesheets are programs

XQueries are too, though they write only their result. One that you do not trust can read any file that you can, read environment variables, and write files with
`xsl:result-document`. A source document can name external entities, which are read, as with Saxon; `-external:off` turns
that off. Reading from the web is off until `-net:on`.

### Files on other computers

`file:////host/share` is refused without `-net:on`, as Windows tells such a computer who you are. When a stylesheet,
source, output or package that you name is on a share, or you work in a folder on one, they are allowed.

## In the code

| File | What |
| --- | --- |
| `main` | options, parameters, running, and writing results |
| `bloodpath`, `bloodquery` | the smaller programs |
| `aliases` | short names for options: add yours |
| `disk` | the layer for `salt.Outside`: what may be read, and from where |
