"""Runs the same transformations and XQueries with Bloodsalt and with Saxon-HE, and compares what they write.

    python tools/differential.py [-v] [TEXT]

The stylesheets are the samples of SaxonC (../saxonc-resources) and Saxon's own, with every XML document next to them,
our own examples, and DocBook from the W3C suite. The XQueries are in tools/xqueries.txt, one in a line, and Saxon's samples. The command lines are the same, because the options are. TEXT limits it to cases with
that text in the name, and -v shows the differences. Results count as equal when the text is, apart from the numbers in
generated IDs; so do two failures with the same error code. Two failures with different codes are listed, but only a
different result, or one where the other fails, makes this script fail.
"""
import argparse
import difflib
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BESIDE = HERE.parent
JARS = BESIDE / "saxon-he" / "work" / "bin"
SAXON = ["java", "-XX:TieredStopAtLevel=1", "-Xshare:auto", "-cp", os.pathsep.join(str(p) for p in [
    JARS / "saxon-he-13.1.jar", JARS / "lib" / "xmlresolver-6.1.0.jar", JARS / "lib" / "xmlresolver-6.1.0-data.jar"])]
LIKE_SAXON = ["-saxon"]
EVERYWHERE = False
OURS = [str(HERE / "build" / ("bloodsalt.exe" if sys.platform == "win32" else "bloodsalt"))]
DOCBOOK = BESIDE / "xslt30-test" / "tests" / "misc" / "docbook"


def cases():
    """Pairs of a name and the options for it."""
    roots = [BESIDE / "saxonc-resources" / "samples", BESIDE / "saxon-he" / "work"]
    for root in roots:
        for sheet in sorted(root.rglob("*.xsl")):
            near = sorted(sheet.parent.glob("*.xml")) or sorted(sheet.parent.parent.glob("*.xml")) + sorted((sheet.parent.parent / "xml").glob("*.xml"))
            name = f"{sheet.parent.name}/{sheet.name}"
            # catalog.xml has a DTD on the web, which Saxon has a copy of.
            for source in [p for p in near if p.stat().st_size < 2_000_000 and p.name != "catalog.xml"][:4]:
                yield f"{name} on {source.name}", [f"-xsl:{sheet}", f"-s:{source}"]
            yield f"{name} alone", [f"-xsl:{sheet}", "-it"]
    ours = HERE / "examples"
    for name, options in [("books", ["-s:data/books.xml", "title=Old & red", "?genres='horror', 'science'"]), ("sales", ["-it"]), ("orders", ["-it"]),
                          ("site", ["-s:data/books.xml"]), ("swap", ["-s:data/swap.xml"]), ("swap", ["-s:data/swap.xml", "-im:csv"]), ("../docbook/html/docbook", ["-s:data/article.xml", "section.autolabel=1"])]:
        yield f"examples/{name}.xsl {options[-1]}", [f"-xsl:{ours / 'sheets' / name}.xsl"] + [o.replace("-s:", f"-s:{ours}/") for o in options]
    for q in (HERE / "tools" / "xqueries.txt").read_text(encoding="utf-8").splitlines():
        if q and not q.startswith("# "):
            yield f"xquery {q}", ["!method=adaptive", "!item-separator= ", f"-qs:{q}"]
    samples = BESIDE / "saxon-he" / "work" / "res" / "samples"
    for q in ["books.xq", "books-to-html.xq", "tour.xq"]:
        yield f"samples/{q}", [f"-q:{samples / 'query' / q}", f"-s:{samples / 'data' / 'books.xml'}"]
    # Ours gets -saxon for these: see compare.
    yield "saxon.xq", [f"-q:{HERE / 'tools' / 'saxon.xq'}"]
    yield "saxon.xsl", [f"-xsl:{HERE / 'tools' / 'saxon.xsl'}", "-it"]
    if DOCBOOK.exists():
        yield "docbook/fo", [f"-xsl:{DOCBOOK / 'docbook-xsl-1.79.1/fo/docbook.xsl'}", f"-s:{DOCBOOK / 'prague2016mhk.xml'}"]
        yield "docbook/html", [f"-xsl:{DOCBOOK / 'docbook-xsl-1.79.1/html/docbook.xsl'}", f"-s:{DOCBOOK / 'prague2016mhk.xml'}"]


def run(command):
    # Some samples write files, so each run gets a folder that goes away.
    with tempfile.TemporaryDirectory() as folder:
        r = subprocess.run(command, capture_output=True, timeout=60, cwd=folder)
    text = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    code = re.search(r"\b(X[TPQ][A-Z]{2}\d{4}|[FS][A-Z]{3}\d{4}|XTMM\d{4})\b", r.stderr.decode("utf-8", "replace"))
    return r.returncode, text, code[1] if code else ""


def tidy(text):
    """Takes out what may differ: generated IDs, times, the product's version, and the order of namespace declarations."""
    text = re.sub(r"\bd\d+e\d+\b", "dNeN", text)
    text = re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?", "TIME", text)
    for name in ("SAXON HE 13.1", "HE 13.1", "Bloodsalt 0.14.3", "0.14.3"):
        text = text.replace(name, "VERSION")
    text = text.replace("file:///", "file:/")
    # Saxon writes one before each of several results.
    text = re.sub(r"(?<!^)<\?xml version=\"1.0\" encoding=\"UTF-8\"\?>", "", text)
    return re.sub(r"( xmlns(:[\w.-]+)?=\"[^\"]*\")+", lambda m: "".join(sorted(re.findall(r" xmlns[^\"]*\"[^\"]*\"", m[0]))), text)


def compare(case):
    name, options = case
    main_class = "net.sf.saxon.Query" if any(o.startswith("-q") for o in options) else "net.sf.saxon.Transform"
    a_status, a, a_code = run([*SAXON, main_class, *options])
    b_status, b, b_code = run(OURS + (LIKE_SAXON if name.startswith("saxon.") or EVERYWHERE else []) + options)
    if a_status == 0 and b_status == 0:
        if tidy(a) == tidy(b):
            return name, "same", ""
        diff = difflib.unified_diff(tidy(a).splitlines(), tidy(b).splitlines(), "saxon", "bloodsalt", lineterm="", n=1)
        return name, "DIFFERENT", "\n".join(line[:200] for line in list(diff)[:14])
    if a_status != 0 and b_status != 0:
        return name, "same error" if a_code == b_code else "OTHER ERROR", f"saxon {a_code}, bloodsalt {b_code}"
    return name, "ONLY SAXON" if a_status == 0 else "ONLY BLOODSALT", f"saxon {a_status} {a_code}, bloodsalt {b_status} {b_code}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("text", nargs="?", default="")
    parser.add_argument("-v", action="store_true")
    parser.add_argument("--saxon", action="store_true", help="ours does as Saxon does in all of them")
    a = parser.parse_args()
    global EVERYWHERE
    EVERYWHERE = a.saxon
    sys.stdout.reconfigure(encoding="utf-8")
    todo = [c for c in cases() if a.text in c[0]]
    counts = {}
    with ThreadPoolExecutor(16) as pool:
        for name, what, detail in pool.map(compare, todo):
            counts[what] = counts.get(what, 0) + 1
            if not what.startswith("same"):
                print(f"{what}: {name}" + (f"\n{detail}" if a.v or not detail.startswith("---") else ""))
    print(", ".join(f"{n} {what}" for what, n in sorted(counts.items())), f"of {len(todo)}")
    return 0 if all(k.startswith("same") or k == "OTHER ERROR" for k in counts) else 1


if __name__ == "__main__":
    sys.exit(main())
