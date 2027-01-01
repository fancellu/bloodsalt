"""Looks for places that forget compressed ranges: more than 100,000 integers stay one item on the operand stack.

    python tools/ranges.py

Each expression and each instruction below gets `1 to 150000` once as it is and once written out by a predicate that
keeps everything. What comes out must be the same. Bloodsalt is only compared with itself, so this needs no Saxon.
"""
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
OURS = str(HERE / "build" / ("bloodsalt.exe" if sys.platform == "win32" else "bloodsalt"))

# R is the range.
EXPRESSIONS = [
    "R + 1",
    "-(R)",
    "R = 5",
    "R eq 5",
    "R != 5",
    "5 < R",
    "R is R",
    "R | R",
    "not(R)",
    "boolean(R)",
    "if (R) then 1 else 2",
    "R and true()",
    "string(R)",
    "xs:string(R)",
    "xs:integer(R)",
    "R castable as xs:integer",
    "R cast as xs:string",
    "R instance of xs:integer",
    "R instance of xs:integer+",
    "count(R treat as xs:integer+)",
    "abs(R)",
    "count(data(R))",
    "string-join(R, '') => string-length()",
    "concat(R, 'a')",
    "codepoints-to-string(R) => string-length()",
    "sum(R)",
    "avg(R)",
    "max(R)",
    "min(R)",
    "count(distinct-values(R))",
    "index-of(R, 7)",
    "exists(R)",
    "count((1, R)[2])",
    "count((1, R)[3])",
    "count(head(((), R)))",
    "exists(((), R))",
    "((), R, 1)[last()]",
    "empty(R)",
    "head(R)",
    "count(tail(R))",
    "subsequence(R, 5, 2)",
    "count(remove(R, 3))",
    "count(insert-before(R, 3, R))",
    "insert-before((1,2), 2, R)[5]",
    "deep-equal(R, R)",
    "deep-equal((R, 1), (R, 1))",
    "deep-equal([R], [R])",
    "zero-or-one(R)",
    "one-or-more(R)[3]",
    "exactly-one(R)",
    "count(unordered(R))",
    "count(reverse(R))",
    "count(sort(R))",
    "count(sort((3, 2), (), function($x) { R }))",
    "count(for-each(R, function($x) { () }))",
    "count(filter(R, function($x) { $x = 4 }))",
    "fold-left(R, 0, function($a, $b) { $b })",
    "fold-right(R, 0, function($a, $b) { $a })",
    "count(fold-left((1, 2), R, function($a, $b) { $a }))",
    "count(for-each-pair(R, R, function($a, $b) { $a }))",
    "count(for-each(1 to 2, function($x) { R }))",
    "count(apply(function($x) { $x }, [R]))",
    "array:size([R])",
    "array:size(array { R })",
    "count([R](1))",
    "count(array:flatten([R, [R]]))",
    "count(array:get([R], 1))",
    "count(array:put([1], 1, R)(1))",
    "count(array:append([1], R)(2))",
    "count(array:insert-before([1], 1, R)(1))",
    "array:size(array:remove(array { R }, R))",
    "count(array:join(([R], [R]))(2))",
    "count(array:for-each([1, 2], function($x) { R }) ! ?(1))",
    "deep-equal(array:for-each([1], function($x) { R }), [R])",
    "deep-equal(array:for-each-pair([1], [1], function($x, $y) { R }), [R])",
    "count(array:fold-left([1, 2], (), function($a, $b) { ($a, R) }))",
    "count(array:fold-right([1, 2], R, function($a, $b) { $b }))",
    "array:size(array:sort([1, 2], (), function($x) { R }))",
    "array:size(array:filter([R], function($x) { count($x) > 5 }))",
    "count(array:head([R]))",
    "count([R]?*)",
    "count(array:reverse([R])(1))",
    "array:subarray([1, 2], R)",
    "map { R : 1 }",
    "count(map { 1: R }(1))",
    "deep-equal(map { 1: R }, map { 1: R })",
    "count(map:entry(1, R)(1))",
    "count(map:put(map { }, 1, R)(1))",
    "map:size(map:remove(map { 1: 2, 200000: 1 }, R))",
    "count(map:merge((map { 1: R }, map { 1: R }), map { 'duplicates': 'combine' })(1))",
    "count(map:for-each(map { 1: 2 }, function($k, $v) { R }))",
    "map:contains(map { 1: 2 }, R)",
    "map { 1: 2 }(R)",
    "map { 1: 2 }?(R)",
    "count(array { R }?(R))",
    "[1, 2](R)",
    "deep-equal(map:for-each(map { 1: 2 }, function($k, $v) { R }), R)",
    "serialize(R) => string-length()",
    "serialize(R, map { 'method': 'json' })",
    "serialize([R], map { 'method': 'json' })",
    "serialize([R], map { 'method': 'adaptive' }) => string-length()",
    "serialize(map { 'a': R }, map { 'method': 'json' })",
    "serialize(R, map { 'item-separator': ',' }) => string-length()",
    "trace(R)[4]",
    "error((), 'x', R)",
    "count(random-number-generator(1)?permute(R))",
    "sum(random-number-generator(1)?permute(R))",
    "format-number(R, '0')",
    "format-integer(R, '1')",
    "round(R)",
    "round-half-to-even(R, R)",
    "substring('abc', R)",
    "substring('abcdef', 2, R)",
    "tokenize('a', R)",
    "matches('a', 'a', R)",
    "year-from-date(R)",
    "QName(R, 'a')",
    "dateTime(R, R)",
    "path(R)",
    "name(R)",
    "root(R)",
    "doc(R)",
    "doc-available(R)",
    "id(R)",
    "lang('en', R)",
    "parse-json(R)",
    "xml-to-json(R)",
    "function-arity(R)",
    "function-name(R)",
    "function-lookup(R, 1)",
    "function-lookup(xs:QName('fn:abs'), R)",
    "environment-variable(R)",
    "resolve-uri(R)",
    "normalize-unicode('a', R)",
    "R ! . = 6",
    "count(R ! (., .))",
    "count(R[. mod 2 = 0])",
    "R[3]",
    "R[last()]",
    "count(for $x in 1 to 3 return R)",
    "(some $x in R satisfies $x = 9)",
    "(every $x in R satisfies $x > 0)",
    "count((R, R))",
    "count((R)[position() < 4])",
    "count(let $x := R return $x)",
    "let $x := R return $x[5]",
    "count((function($x) { $x })(R))",
    "(function($x as xs:integer) { $x })(R)",
    "count((function($x as xs:integer*) as xs:integer* { $x })(R))",
    "count((function($x as xs:double*) { $x })(R))",
    "count((function($x as xs:string) { $x })(R))",
    "count(outermost(R))",
    "count(R intersect R)",
    "R => count()",
    "count(abs(?)(R))",
    "(count(?))(R)",
    "count(string-join(?, R)('a'))",
    "R to 5",
    "5 to R",
    "(1 to 5) = R",
    "'a' || R",
    "count(collation-key('a', R))",
    "compare('a', 'b', R)",
    "contains-token(R, '7')",
    "implicit-timezone() * R",
    "xs:dayTimeDuration('PT1S') * R",
    "count(math:pow(R, 2))",
]

# The bodies of a function.
BODIES = {
    "two sequences": """<xsl:sequence select="R"/><xsl:sequence select="R"/>""",
    "sequence and text": """<xsl:sequence select="R"/><xsl:sequence select="1"/>""",
    "choose": """<xsl:choose><xsl:when test="true()"><xsl:sequence select="R"/></xsl:when></xsl:choose><xsl:sequence select="1"/>""",
    "for-each": """<xsl:for-each select="1, 2"><xsl:sequence select="R"/></xsl:for-each>""",
    "for-each over": """<xsl:for-each select="R"><xsl:sequence select=". + 1"/></xsl:for-each>""",
    "sorted": """<xsl:for-each select="R"><xsl:sort select="-."/><xsl:sequence select="."/></xsl:for-each>""",
    "sort key": """<xsl:for-each select="1, 2"><xsl:sort select="R"/><xsl:sequence select="."/></xsl:for-each>""",
    "perform-sort": """<xsl:perform-sort select="R"><xsl:sort select="-."/></xsl:perform-sort>""",
    "group-by": """<xsl:for-each-group select="R" group-by=". mod 3"><xsl:sequence select="count(current-group())"/></xsl:for-each-group>""",
    "group key": """<xsl:for-each-group select="1, 2" group-by="R"><xsl:sequence select="current-grouping-key()"/></xsl:for-each-group>""",
    "group adjacent": """<xsl:for-each-group select="1, 2" group-adjacent="R"><xsl:sequence select="1"/></xsl:for-each-group>""",
    "group composite": """<xsl:for-each-group select="1, 2" group-adjacent="R" composite="yes"><xsl:sequence select="count(current-group())"/></xsl:for-each-group>""",
    "iterate": """<xsl:iterate select="R"><xsl:param name="p" select="0"/><xsl:on-completion select="$p"/><xsl:next-iteration><xsl:with-param name="p" select="$p + ."/></xsl:next-iteration></xsl:iterate>""",
    "iterate param": """<xsl:iterate select="1, 2"><xsl:param name="p" select="R"/><xsl:on-completion select="count($p)"/><xsl:next-iteration><xsl:with-param name="p" select="$p, R"/></xsl:next-iteration></xsl:iterate>""",
    "iterate break": """<xsl:iterate select="1, 2"><xsl:break select="R"/></xsl:iterate><xsl:sequence select="1"/>""",
    "variable": """<xsl:variable name="v" select="R"/><xsl:sequence select="$v, $v"/>""",
    "variable body": """<xsl:variable name="v" as="xs:integer*"><xsl:sequence select="R"/><xsl:sequence select="R"/></xsl:variable><xsl:sequence select="$v"/>""",
    "try": """<xsl:try><xsl:sequence select="R"/><xsl:catch/></xsl:try><xsl:sequence select="1"/>""",
    "try select": """<xsl:try select="R"><xsl:catch/></xsl:try><xsl:sequence select="1"/>""",
    "catch": """<xsl:try select="error()"><xsl:catch select="R"/></xsl:try><xsl:sequence select="1"/>""",
    "evaluate": """<xsl:evaluate xpath="'1 to 150000'"/><xsl:sequence select="1"/>""",
    "evaluate param": """<xsl:evaluate xpath="'count($p)'"><xsl:with-param name="p" select="R"/></xsl:evaluate>""",
    "map": """<xsl:variable name="m" as="map(*)"><xsl:map><xsl:map-entry key="1" select="R"/></xsl:map></xsl:variable><xsl:sequence select="count($m(1)), $m(1)"/>""",
    "merge": """<xsl:merge><xsl:merge-source select="R"><xsl:merge-key select="."/></xsl:merge-source><xsl:merge-source select="R"><xsl:merge-key select="."/></xsl:merge-source><xsl:merge-action><xsl:sequence select="count(current-merge-group())"/></xsl:merge-action></xsl:merge>""",
    "where-populated": """<xsl:where-populated><xsl:sequence select="R"/></xsl:where-populated><xsl:sequence select="1"/>""",
    "on-empty": """<xsl:sequence select="()"/><xsl:on-empty select="R"/>""",
    "call-template": """<xsl:call-template name="t"><xsl:with-param name="p" select="R"/></xsl:call-template><xsl:sequence select="1"/>""",
    "cached": """<xsl:sequence select="f:c(R), f:c(R), f:c(1 to 150001)"/>""",
    "apply atomic": """<xsl:apply-templates select="R" mode="a"/><xsl:sequence select="1"/>""",
    "value-of": """<xsl:sequence select="1"/><xsl:value-of select="R"/>""",
    "document": """<xsl:variable name="d"><a><xsl:sequence select="R"/><xsl:sequence select="1"/></a></xsl:variable><xsl:sequence select="string-length($d)"/>""",
    "attribute": """<xsl:variable name="d"><a b="{R}"><xsl:attribute name="c" select="R" separator=","/></a></xsl:variable><xsl:sequence select="string-length($d/a/@b), string-length($d/a/@c)"/>""",
    "number": """<xsl:variable name="d"><xsl:number value="R"/></xsl:variable><xsl:sequence select="string-length($d)"/>""",
    "copy-of": """<xsl:copy-of select="R"/><xsl:sequence select="1"/>""",
    "group body": """<xsl:for-each-group select="1, 2" group-by="."><xsl:sequence select="R"/></xsl:for-each-group>""",
    "merge body": """<xsl:merge><xsl:merge-source select="1, 2"><xsl:merge-key select="."/></xsl:merge-source><xsl:merge-action><xsl:sequence select="R"/></xsl:merge-action></xsl:merge>""",
    "analyze body": """<xsl:analyze-string select="'aba'" regex="b"><xsl:matching-substring><xsl:sequence select="R"/></xsl:matching-substring><xsl:non-matching-substring><xsl:sequence select="R"/></xsl:non-matching-substring></xsl:analyze-string>""",
    "apply body": """<xsl:apply-templates select="1, 2" mode="r"/>""",
    "iterate body": """<xsl:iterate select="1, 2"><xsl:on-completion select="R"/><xsl:sequence select="R"/></xsl:iterate>""",
    "next-match": """<xsl:apply-templates select="1, 2" mode="n"/>""",
    "current-group fn": """<xsl:for-each-group select="R" group-starting-with=".[. mod 50000 = 1]"><xsl:sequence select="count(current-group()), position()"/></xsl:for-each-group>""",
}

# What only an XQuery has.
XQUERIES = [
    "count((R, 1))",
    "string-length(string(<a>{R}</a>))",
    "string-length(<a b='{R}'/>/@b)",
    "string-length(text {R})",
    "string-length(element a {R, 1})",
    "string-length(comment {R})",
    "string-length(``[`{R}`]``)",
    "count(for $a in 1 to 2 return R)",
    "count(for $a at $p in R return $p)",
    "sum(for $a in R return $a)",
    "count(for $a allowing empty in R return $a)",
    "let $a := R return count(($a, $a))",
    "sum(for $a in R order by -$a return $a)",
    "for $a in (1, 2) let $b := R order by $a return count($b)",
    "for $a in (1, 2, 3) let $b := R group by $k := $a mod 2 return count($b)",
    "for $a in (1, 2) let $b := R group by $a return sum($b)",
    "count(for $a in (1, 2) order by $a return R)",
    "count(for $a in (1, 2) group by $a return R)",
    "for $a in (1, 2) order by R return $a",
    "for $a in (1, 2) group by $b := R return $a",
    "sum(for $a in R count $c return $c)",
    "count(for tumbling window $w in R start at $s when true() end at $e when $e - $s = 9 return $w)",
    "for tumbling window $w in R start at $s when $s = 1 return count($w)",
    "count(for tumbling window $w in (1, 2) start when true() return R)",
    "switch (R) case 1 return 1 default return 2",
    "switch (1) case R return 1 default return 2",
    "typeswitch (R) case xs:integer+ return 1 default return 2",
    "typeswitch (R) case $a as xs:integer+ return count($a) default return 2",
    "count(try { R } catch * { 1 })",
    "count(try { error() } catch * { R })",
    "let $a as xs:integer+ := R return count($a)",
    "let $a as xs:integer := R return count($a)",
    "let $a as xs:string+ := R return count($a)",
    "for $a as xs:integer in R where $a = 7 return $a",
    "count(for $a in (1, 2) for $b in R where $b = $a return $b)",
    "count(for $a in 1 to 20 for $b in (1 to 20) ! string(.) where $b = (R) ! string(.) return $b)",
    "declare function local:f($a) { count($a), $a[3] }; local:f(R)",
    "declare function local:f($a as xs:integer+) as xs:integer+ { $a }; count(local:f(R))",
    "declare variable $a := R; count($a)",
    "(1, R) = 5",
    "some $a in (R, 1) satisfies $a = 149999",
    "count((for $a in R return $a + 1)[5])",
]

HEAD = """<xsl:stylesheet version="3.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform" xmlns:xs="http://www.w3.org/2001/XMLSchema"
 xmlns:map="http://www.w3.org/2005/xpath-functions/map" xmlns:f="urn:f" exclude-result-prefixes="#all"><xsl:output method="text"/>
<xsl:template match="." mode="r n"><xsl:sequence select="1 to 150000"/></xsl:template>
<xsl:template match=".[. ge 1]" mode="n" priority="5"><xsl:next-match/><xsl:next-match/></xsl:template>
<xsl:function name="f:c" cache="yes"><xsl:param name="x"/><xsl:sequence select="count($x)"/></xsl:function>
<xsl:template name="t"><xsl:param name="p"/><xsl:sequence select="count($p), $p"/></xsl:template>
<xsl:template match="." mode="a"><xsl:sequence select="., ."/></xsl:template>
"""


def run(*options):
    try:
        r = subprocess.run([OURS, *options], capture_output=True, timeout=20)
    except subprocess.TimeoutExpired:
        return "TIMEOUT"
    if r.returncode:
        code = re.search(rb"Error ([A-Z]{4}\d{4})", r.stderr)
        return code[1].decode() if code else r.stderr[:200].decode("utf-8", "replace")
    return r.stdout[:300].decode("utf-8", "replace")


def expression(text):
    texts = [re.sub(r"\bR\b", "(1 to 150000)", text), f"let $r := (1 to 150000)[. > 0] return ({re.sub(r'\bR\b', '$r', text)})"]
    return [text] + [run(f"-xpath:{t}") for t in texts]


def instruction(name, folder):
    answers = [name]
    for i, r in enumerate(["(1 to 150000)", "(1 to 150000)[. &gt; 0]"]):
        sheet = Path(folder) / f"{name.replace(' ', '-')}-{i}.xsl"
        body = re.sub(r"\bR\b", r, BODIES[name])
        sheet.write_text(f"""{HEAD}<xsl:function name="f:x">{body}</xsl:function><xsl:template name="xsl:initial-template">
<xsl:variable name="x" select="f:x()"/><xsl:value-of select="count($x), $x[1], $x[2], $x[last()]"/></xsl:template></xsl:stylesheet>""", encoding="utf-8")
        answers.append(run(f"-xsl:{sheet}", "-it"))
    return answers


def xquery(text):
    texts = [re.sub(r"\bR\b", r, text) for r in ("(1 to 150000)", "(1 to 150000)[. > 0]")]
    return [text] + [run(f"-qs:{t}", "!omit-xml-declaration=yes") for t in texts]


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(12) as pool:
        jobs = [pool.submit(expression, e) for e in EXPRESSIONS] + [pool.submit(instruction, b, folder) for b in BODIES] + [pool.submit(xquery, q) for q in XQUERIES]
        for job in jobs:
            name, a, b = job.result()
            if a != b or "TIMEOUT" in a or a.startswith(("XPST", "XTSE", "XQST")) and (name in BODIES or name in XQUERIES):
                bad += 1
                print(f"{name}\n    as a range   {a[:140]!r}\n    written out  {b[:140]!r}")
    print(f"{bad} of {len(jobs)} differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
