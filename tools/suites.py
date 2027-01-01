"""Times Bloodsalt and Saxon-HE on the W3C suites: `python tools/suites.py [qt3] [xquery] [xslt]`.

Both run the same tests, all that Saxon passes, one after another on one processor, with next to no output. There are two times: the whole
run, from the start of the driver to its end, and the engine alone, which is what compiles and runs a test. That leaves out reading the
catalog, setting up, and checking results, where the two drivers differ. Tests that want something from the web are left out, as Saxon waits
up to 11 s for an answer there and our driver does not go. Saxon runs each suite several times in one JVM. The first time is what a JVM
gives that has just started, and the last one that of a server that has been running for a while.

It needs what make_golden.py needs: the drivers of Saxon in ../saxon-he/work/res/drivers. Let the machine be quiet.
"""
import os
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import benchmark

HERE = Path(__file__).resolve().parent.parent
WORK = HERE.parent / "saxon-he" / "work"
OUT = HERE / "build" / "suites"
PASSES = 4
# So many of the slowest tests, of each program, are left out of the third column. They are big, and a few of them outweigh thousands of others.
SLOW = 10
KINDS = {"qt3": ("XPath 3.1", "qt3tests", "qt3.tsv"), "xquery": ("XQuery 3.1", "qt3tests", "xquery31.tsv"), "xslt": ("XSLT 3.0", "xslt30-test", "xslt30.tsv")}
WATCH = "Suites.Watch."


def put(text, before, what, count=1):
    """The source with a line in front of each place that looks like `before`."""
    found = len(re.findall(before, text))
    if found != count:
        sys.exit(f"the driver of Saxon is another one than expected: {before!r} is there {found} times")
    return re.sub(before, lambda m: what + m[0], text)


def drivers():
    """Compiles Saxon's drivers with our watch in them, and says what the class path is."""
    source, to = WORK / "res" / "drivers" / "java" / "net" / "sf" / "saxon" / "testdriver", OUT / "src"
    shutil.rmtree(OUT / "classes", ignore_errors=True)
    shutil.rmtree(to, ignore_errors=True)
    shutil.copytree(source, to)
    start, stop = WATCH + "start(); ", WATCH + "stop(); "
    p = to / "QT3TestDriverHE.java"
    t = p.read_text(encoding="utf-8")
    t = put(t, r"XPathSelector selector = testXpc\.compile", start)
    t = put(t, r"XQueryExecutable q;", start)
    # With a text and a value wanted, it runs twice. Once is enough.
    t = put(t, r"if \(needResultValue\) \{", "if (needSerializedResult) " + stop)
    t = put(t, r"if \(outcome\.isException\(\)\) \{\s*break;", stop)
    p.write_text(t, encoding="utf-8")
    p = to / "Xslt30TestSuiteDriverHE.java"
    t = p.read_text(encoding="utf-8")
    t = put(t, r"if \(stylesheet\.isPresent\(\)\) \{", start)
    t = put(t, r"if \(runWithJS && !outcome\.isException\(\)\) \{\s*/\*", stop)
    t = put(t, r"boolean failure;", start)
    t = put(t, r"for \(Environment\.ResetAction action", stop)
    p.write_text(t, encoding="utf-8")
    p = to / "TestDriver.java"
    p.write_text(put(p.read_text(encoding="utf-8"), r"Instrumentation\.report\(\);\s*Set<Thread>", "if (true) return; "), encoding="utf-8")
    shutil.copy(HERE / "tools" / "benchmark" / "Suites.java", to)
    jars = [WORK / "bin" / "saxon-he-13.1.jar"] + sorted((WORK / "bin" / "lib").glob("*.jar"))
    path = os.pathsep.join(map(str, [OUT / "classes", *jars]))
    subprocess.run(["javac", "-nowarn", "-Xlint:-deprecation", "-XDignore.symbol.file", "-d", str(OUT / "classes"), "-cp", path, *map(str, to.glob("*.java"))], check=True)
    return path


def run_saxon(java, path, kind, names, passes):
    """What the JVM prints, as lines."""
    (OUT / f"{kind}.txt").write_text("\n".join(names), encoding="utf-8")
    results = OUT / f"{kind}-results"
    results.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([java, "-cp", path, "net.sf.saxon.testdriver.Suites", kind, OUT / f"{kind}.txt", results, OUT / f"{kind}-saxon-", str(passes), HERE.parent / KINDS[kind][1]],
                       cwd=OUT, capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stdout + r.stderr)
    return r.stdout.splitlines()


def times(path):
    return {line.rsplit("\t", 1)[0]: int(line.rsplit("\t", 1)[1]) for line in path.read_text(encoding="utf-8").splitlines()}


def main():
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    kinds = sys.argv[1:] or list(KINDS)
    if any(k not in KINDS for k in kinds):
        sys.exit(__doc__)
    java, version = benchmark.java()
    path = drivers()
    print(f"Java {version}, {PASSES} times in one JVM")
    for kind in kinds:
        title, _, golden = KINDS[kind]
        names = [c[0] + "\t" + c[1] for c in (line.split("\t") for line in (HERE / "suite" / "golden" / golden).read_text(encoding="utf-8").splitlines())
                 if c[2] == "pass"]
        web = set(run_saxon(java, path, kind, names, 0))
        names = [n for n in names if n not in web]
        suite = HERE / "build" / ("suite.exe" if os.name == "nt" else "suite")
        runs = []
        for _ in range(2):
            said = subprocess.run([suite, kind, "--jobs", "1"], cwd=HERE, capture_output=True, text=True).stdout
            ours = {n: t for n, t in times(HERE / "suite" / "out" / f"{kind}-times.tsv").items() if n not in web}
            runs.append((float(re.search(r"in ([\d.]+) s", said)[1]), sum(ours.values()), ours))
        whole, _, ours = min(runs, key=lambda r: r[1])
        rows = [line.split("\t") for line in run_saxon(java, path, kind, names, PASSES)]
        print(f"\n{title}: {len(names)} tests, without {len(web)} that want the web. Ours ran {len(ours)}, Saxon {rows[0][4]} and passed {rows[0][3]}")
        first, last = times(OUT / f"{kind}-saxon-1.tsv"), times(OUT / f"{kind}-saxon-{PASSES}.tsv")
        slow = {n for d in (ours, last) for n in sorted(d, key=d.get)[-SLOW:]}
        print(f"{'':28}{'whole':>9}{'engine':>10}{f'without {len(slow)}':>12}{'middle':>10}")

        def row(who, all_of_it, d):
            rest = sum(v for n, v in d.items() if n not in slow) / 1e9
            print(f"{who:28}{all_of_it:8.1f}s{sum(d.values()) / 1e9:9.2f}s{rest:11.2f}s{statistics.median(d.values()) / 1e3:7.0f} µs")

        row("Bloodsalt", whole, ours)
        row("Saxon, the first time", int(rows[0][1]) / 1e9, first)
        row(f"Saxon, after {PASSES - 1} times", int(rows[-2][1]) / 1e9, last)
        print(f"Saxon used {int(rows[-1][1]) / 1e9:.0f} s of processor time for all {PASSES}, with what compiles and cleans up beside it")
        print(f"Ours is faster in {100 * sum(ours[n] < first[n] for n in ours) / len(ours):.0f}% of the tests, and {100 * sum(ours[n] < last[n] for n in ours) / len(ours):.0f}% when Saxon is warm")
        for who, mine, other in [("Bloodsalt", ours, last), ("Saxon", last, ours)]:
            print(f"  slowest with {who}: " + ", ".join(f"{n.split(chr(9))[1]} {mine[n] / 1e6:.0f} ms (the other {other[n] / 1e6:.0f})" for n in sorted(mine, key=mine.get, reverse=True)[:5]))


if __name__ == "__main__":
    main()
