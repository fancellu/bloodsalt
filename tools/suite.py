"""Run W3C test sets through build/suite and compare with what Saxon-HE 13.1 passes.

    python tools/suite.py qt3                 all sets
    python tools/suite.py qt3 fn-abs op-*     some of them (shell-style patterns)
    python tools/suite.py xslt --fails        print every failure
    python tools/suite.py xslt --save         keep the results as the new floor (never goes down without --force)
    python tools/suite.py qt3 -t fn-abs-12    one test

Only tests that Saxon-HE 13.1 passes are run. Each set is a process of its own, so a crash or a hang costs one test.
"""
import argparse
import collections
import concurrent.futures
import fnmatch
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).parent.parent
EXE = HERE / "build" / ("suite.exe" if os.name == "nt" else "suite")
ROOTS = {"qt3": HERE.parent / "qt3tests", "xslt": HERE.parent / "xslt30-test"}
GOLDEN = {"qt3": "qt3.tsv", "xslt": "xslt30.tsv"}
LIMIT = 20  # seconds without a word before a test counts as hung


def run_set(kind, name, tests, limit):
    """Runs a set, starting again after each crash. Gives {test: "" or why it failed}."""
    results, left = {}, list(tests)
    while left:
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8", newline="\n") as f:
            f.write("\n".join(left))
        p = subprocess.Popen([str(EXE), kind, str(ROOTS[kind]).replace("\\", "/"), name, f.name.replace("\\", "/")],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        now, last, hung = None, [time.time()], [False]

        def watch():
            while p.poll() is None:
                if time.time() - last[0] > limit:
                    hung[0] = True
                    p.kill()
                    return
                time.sleep(0.2)

        errors = []
        threading.Thread(target=watch, daemon=True).start()
        drain = threading.Thread(target=lambda: errors.append(p.stderr.read()), daemon=True)
        drain.start()
        seen = set()
        for raw in p.stdout:
            line = raw.decode("utf-8", "replace").rstrip("\r\n")
            last[0] = time.time()
            if line.startswith("> "):
                now = line[2:]
                seen.add(now)
            elif line.startswith("+") and now:
                results[now], now = "", None
            elif line.startswith("- ") and now:
                results[now], now = line[2:], None
        p.wait()
        drain.join(5)
        os.unlink(f.name)
        if now is None:
            for t in left:
                if t not in results:
                    why = (errors[0].decode("utf-8", "replace").strip().splitlines() or ["not in the catalog"])[0] if errors else ""
                    results[t] = f"did not run: {why}"
            break
        text = errors[0].decode("utf-8", "replace") if errors else ""
        first = next((x for x in text.splitlines() if x.strip()), f"exit {p.returncode}")
        results[now] = "HANG" if hung[0] else f"CRASH {first}"
        left = [t for t in left if t not in results]
    return name, results


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("kind", choices=ROOTS)
    a.add_argument("sets", nargs="*")
    a.add_argument("-t", "--test")
    a.add_argument("--fails", action="store_true")
    a.add_argument("--save", action="store_true")
    a.add_argument("--force", action="store_true")
    a.add_argument("--jobs", type=int, default=os.cpu_count())
    a.add_argument("--limit", type=float, default=LIMIT)
    a = a.parse_args()
    wanted = collections.OrderedDict()
    for line in (HERE / "suite" / "golden" / GOLDEN[a.kind]).read_text(encoding="utf-8").splitlines():
        s, t, r = line.split("\t")
        if r != "pass" or a.sets and not any(fnmatch.fnmatch(s, p) for p in a.sets):
            continue
        if a.test and not fnmatch.fnmatch(t, a.test):
            continue
        wanted.setdefault(s, []).append(t)
    started = time.time()
    done = {}
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        jobs = [pool.submit(run_set, a.kind, s, ts, a.limit) for s, ts in sorted(wanted.items(), key=lambda x: -len(x[1]))]
        for j in concurrent.futures.as_completed(jobs):
            s, r = j.result()
            done[s] = r
    passed = {f"{s}\t{t}" for s, r in done.items() for t, why in r.items() if why == ""}
    total = sum(len(r) for r in done.values())
    out = HERE / "suite" / "out"
    out.mkdir(exist_ok=True)
    with open(out / f"{a.kind}-fails.tsv", "w", encoding="utf-8", newline="\n") as f:
        for s in wanted:
            for t, why in done[s].items():
                if why:
                    f.write(f"{s}\t{t}\t{why}\n")
                    if a.fails or a.test:
                        sys.stdout.buffer.write(f"{s} {t}: {why[:400]}\n".encode("utf-8", "replace"))
    sys.stdout.flush()
    worst = sorted(((sum(1 for w in done[s].values() if w), len(done[s]), s) for s in wanted), reverse=True)[:25]
    if not a.test:
        print("most failures:", ", ".join(f"{s} {n}/{m}" for n, m, s in worst if n))
    print(f"{a.kind}: {len(passed)} of {total} pass ({100 * len(passed) / max(total, 1):.2f}%) in {time.time() - started:.1f} s")
    floor = HERE / "suite" / "golden" / f"{a.kind}-floor.txt"
    old = set(floor.read_text(encoding="utf-8").splitlines()) if floor.exists() else set()
    ran = {f"{s}\t{t}" for s, r in done.items() for t in r}
    lost = sorted((old & ran) - passed)
    if lost:
        print(f"LOST {len(lost)} that passed before:", ", ".join(x.replace("\t", "/") for x in lost[:20]))
    if a.save and (not lost or a.force):
        floor.write_text("\n".join(sorted((old - ran) | passed)) + "\n", encoding="utf-8", newline="\n")
        print("saved")
    return 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
