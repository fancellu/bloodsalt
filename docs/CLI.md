# cli: the command line program

`cli/` is the program `bloodsalt`. The options are those of Saxon's `Transform`, as far as they are there. It gives the
[engine](SALT.md) its files with the help of [files](FILES.md), and writes the results. It uses `salt.Stylesheet` and `salt.XPath` like any other program: `run` in
[main.blood](../cli/main.blood) is a longer example of both.

```
bloodsalt -xsl:STYLESHEET [-s:SOURCE] [options] [parameters]
```

`sh tools/build.sh` builds it, and `bloodsalt -?` lists the options.

## Options

| Option | Meaning |
| --- | --- |
| `-xsl:FILE` | the stylesheet or package |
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
| `-t` | show how long it takes |
| `-xpath:EXPR` | no stylesheet: evaluate an expression, with the source as context |
| `-version` | show the version |

Files can be paths or URIs. A path is relative to the working directory.

## Parameters

| Parameter | Meaning |
| --- | --- |
| `name=value` | a stylesheet parameter: untyped, so it becomes what the stylesheet declares |
| `?name=EXPR` | the value of an XPath expression |
| `+name=FILE` | a document |
| `!name=value` | a serialization parameter, such as `!indent=yes` |

A name in a namespace is `Q{uri}local`. Static parameters are given in the same way.

```sh
bloodsalt -xsl:books.xsl -s:books.xml -o:books.html title="My books" '?years=2020 to 2026' '!indent=no'
```

## XPath on its own

```
$ bloodsalt -xpath:'for $i in 1 to 3 return $i * $i'
1
4
9
$ bloodsalt -s:books.xml -xpath:'count(//book)'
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

## Results and errors

* The principal result goes to `-o` or standard output. `xsl:result-document` writes files relative to it, and makes the
  folders that are missing.
* Messages and errors go to standard error, with the line of the stylesheet. All static errors are shown, not only the
  first.
* The exit status is 0, or 1 for a transformation that failed, or 2 for bad options.

## Stylesheets are programs

One that you do not trust can read any file that you can, read environment variables, and write files with
`xsl:result-document`. A source document can name external entities, which are read, as with Saxon; `-external:off` turns
that off. Reading from the web is off until `-net:on`.

### Files on other computers

`file:////host/share` is refused without `-net:on`, as Windows tells such a computer who you are. When a stylesheet,
source, output or package that you name is on a share, or you work in a folder on one, they are allowed.

## In the code

| File | What |
| --- | --- |
| `main` | options, parameters, running, and writing results |
| `disk` | the layer for `salt.Outside`: what may be read, and from where |
