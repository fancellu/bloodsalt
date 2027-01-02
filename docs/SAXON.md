# As Saxon does it

Saxon is the measure here: where the specifications leave room, we do as Saxon-HE 13.1 does. In a few places Saxon does something else than the specification says, and there we follow the specification. Stylesheets
that have run with Saxon for years may count on what Saxon does. For those there is a switch:

```sh
build/bloodsalt -saxon -xsl:examples/sheets/books.xsl -s:examples/data/books.xml -o:build/books.html
build/bloodsalt -saxon -s:examples/data/books.xml '-qs:map:keys(map:put(map { 1: "a", 2: "b" }, 1e0, "c"))' -pretty
```

`bloodquery` and `bloodpath` have it too, and in a program it is `salt.Stylesheet.load(SHEET, saxon: true)`, and the same for an XQuery or an XPath. Set `tz` there as well if it matters, as only the command line programs ask the computer for its time zone.

## What it changes

| | By the specification | With `-saxon` |
| --- | --- | --- |
| `system-property('xsl:vendor')`, `xsl:vendor-url`, `xsl:product-name`, `xsl:product-version` | Bloodsalt and its version | `Saxonica`, `https://www.saxonica.com/`, `SAXON`, `HE 13.1`. Many old stylesheets look here, and stop or take another way when it is not Saxon |
| the implicit time zone: times without one, `current-dateTime()` | UTC. The specification allows any | that of the computer |
| `xsl:for-each-group` with one `group-by` key | numbers as with `eq`: `0.1` and `0.1e0` are in one group | numbers exactly as they are, so those are two groups. `xs:hexBinary` and `xs:base64Binary` with the same bytes are in one. This is a rule of version 4.0 |
| `group by` in XQuery | `xs:hexBinary` and `xs:base64Binary` are never the same | with the same bytes they are |
| `map:put` with a key that is there as another type, as `1e0` for `1` | the new key | the old key, in a map of two or more |
| `map:put` of a key that was removed | at the end | back in its old place |
| `map:merge` with equal keys of different types | the key whose value stays | the last key |
| an integer on the left and an `xs:float` on the right: `16777217 = xs:float(16777216)` | the integer is rounded to a float: true | both become doubles: false. The other way round it is true |
| `xs:untypedAtomic('a') = xs:double('NaN')` | an error, as `a` is no number | false |
| `max(('a', xs:double('NaN')))`, and `min` | an error, as these cannot be compared | `NaN` |

What is not in this table is the same with and without it. All W3C tests that Saxon passes pass both ways.

## Not even then

* **Where Saxon is not of one mind.** After `map:merge` it takes `xs:hexBinary('41')` and `xs:base64Binary('QQ==')` for the same key, and in a map that was written out it does not. In a map of one entry, times that are a day apart are the same. `key()` with a double finds
  only one of two integers that round to it.
* **Searching with the Unicode collation for something that it ignores**, such as a soft hyphen. What Saxon finds then depends on the collator of Java.
* **Error codes.** In some errors ours is another one, mostly where two things are wrong at once: [14 of 155](../README.md#how-well-does-it-work) in our comparison.
* **What needs Saxon itself:** `saxon:` functions and attributes, its configuration, and extensions in Java. A stylesheet that finds `SAXON` in `xsl:vendor` and then uses those stops there.
* **Where Saxon gives up**, as with no stack left or very long ranges, and we do not.
* **What nobody needs is not worked out**, but not always the same things: see [XQUERY.md](XQUERY.md#what-is-there).

## How we know

`python tools/differential.py saxon.` takes every pair of 40 values that are easily taken for each other, and compares them in every way that there is, with `-saxon` and with Saxon: 38,000 comparisons. About 300 differ without `-saxon`. `build/suite xslt --saxon` runs
the W3C suites with it, and `python tools/differential.py --saxon` everything else that we compare.

Did you find something that is not here? Please [open an issue](https://github.com/fancellu/bloodsalt/issues).
