"""Times Bloodsalt and Saxon-HE on the stylesheets and XQueries in tools/benchmark: `python tools/benchmark.py [NAME]...`.

All but `tiny` run on a document of 60,000 orders (8 MB) that is made here. A time is for the whole job, from reading the
files to writing the result: with Bloodsalt, with Saxon as a command, and with Saxon in a JVM that has done the same many
times. Outputs must be equal. One thing runs at a time, so this takes about two and a half minutes. Let the machine be
quiet: other programs that work hard, even on other cores, share its cache.
"""
import argparse
import os
import random
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import differential

SHEETS = Path(__file__).resolve().parent / "benchmark"
WARM_SECONDS = 5


def orders(path):
    """Writes the document: always the same one."""
    r = random.Random(1)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("<orders>\n")
        for i in range(60_000):
            f.write(f'  <order id="o{i}" region="r{r.randrange(400)}"><cust>c{r.randrange(8000)}</cust><qty>{r.randrange(100)}</qty>'
                    f"<price>{r.randrange(10_000) / 100}</price><note>Some text number {i} here</note></order>\n")
        f.write("</orders>\n")


def java():
    """The JVM itself. The `java` in the path may be a launcher, which would be measured in its place."""
    said = subprocess.run(["java", "-XshowSettings:properties", "-version"], capture_output=True, text=True).stderr
    home = re.search(r"java\.home = (.*)", said)[1].strip()
    return str(Path(home) / "bin" / ("java.exe" if os.name == "nt" else "java")), re.search(r"java\.version = (.*)", said)[1].strip()


def peak_memory(p):
    """The most memory that a finished process had, in MB."""
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ("peak", "now", "a", "b", "c", "d", "e", "f")]

    c = Counters()
    c.cb = ctypes.sizeof(c)
    ctypes.windll.psapi.GetProcessMemoryInfo(int(p._handle), ctypes.byref(c), c.cb)
    return c.peak / 1e6


def run(command):
    """Seconds and megabytes."""
    start = time.perf_counter()
    p = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if os.name == "nt":
        said = p.stderr.read()
        p.wait()
        seconds = time.perf_counter() - start
        memory = peak_memory(p)
    else:
        said = p.stderr.read()
        _, status, usage = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
        seconds = time.perf_counter() - start
        memory = usage.ru_maxrss / (1e6 if sys.platform == "darwin" else 1e3)
    if p.returncode:
        raise SystemExit(f"{' '.join(command)}\n{said.decode('utf-8', 'replace')}")
    return seconds, memory


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*")
    names = parser.parse_args().names or [p.stem for p in sorted(SHEETS.glob("*.xsl")) + sorted(SHEETS.glob("*.xq"))]
    jvm, version = java()
    saxon = [jvm, "-cp", differential.SAXON[differential.SAXON.index("-cp") + 1]]
    print(f"Java {version}, seconds and peak memory\n")
    print(f"{'':12} {'Bloodsalt':>10} {'command':>9} {'warm JVM':>9}   {'MB':>5} {'MB':>5}")
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        orders(folder / "orders.xml")
        (folder / "tiny.xml").write_text("<blood/>")
        for name in names:
            sheet = SHEETS / f"{name}.xsl"
            xquery = not sheet.exists()
            if xquery:
                sheet = SHEETS / f"{name}.xq"
            source = folder / ("tiny.xml" if name == "tiny" else "orders.xml")
            files = [f"-q:{sheet}" if xquery else f"-xsl:{sheet}", f"-s:{source}"]
            ours, theirs = folder / "ours", folder / "theirs"
            a, b = [], []
            # In turns, so that a busy moment does not hit only one of them.
            for i in range(5):
                a.append(run(differential.OURS + files + [f"-o:{ours}"]))
                if i % 2 == 0:
                    b.append(run(saxon + ["net.sf.saxon.Query" if xquery else "net.sf.saxon.Transform"] + files + [f"-o:{theirs}"]))
            warm = float(subprocess.run(saxon + [str(SHEETS / "Warm.java"), str(WARM_SECONDS), str(sheet), str(source)],
                                        capture_output=True, text=True, check=True).stdout)
            texts = [differential.tidy(p.read_text(encoding="utf-8")) for p in (ours, theirs)]
            notes = [] if texts[0] == texts[1] else ["DIFFERENT OUTPUT"]
            if any(max(t)[0] > 1.3 * min(t)[0] and max(t)[0] - min(t)[0] > 0.05 for t in (a, b)):
                notes.append("times vary: is the machine busy?")
            x, y = (statistics.median(t[0] for t in s) for s in (a, b))
            print(f"{name:12} {x:10.3f} {y:9.2f} {warm:9.4f}   {max(t[1] for t in a):5.0f} {max(t[1] for t in b):5.0f}   {'; '.join(notes)}", flush=True)


if __name__ == "__main__":
    main()
