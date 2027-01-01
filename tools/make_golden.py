"""Turn the result files of Saxon's own test drivers into small golden lists.

    python tools/make_golden.py ../saxon-he/work

Each line is: test set, test case, result (pass, fail, n/a, ...), tab-separated.
"""
import re
import sys
from pathlib import Path

ROWS = re.compile(r'<test-set name="([^"]*)"|<test-case\s+name="([^"]*)"\s+result="([^"]*)"')
FILES = {
    "results/results_XSLT3.0_13.1.xml": "xslt30.tsv",
    "results-qt3/results_XPath3.1_13.1.xml": "qt3.tsv",
    "results-xq31/results_XQuery3.1_13.1.xml": "xquery31.tsv",
}

work = Path(sys.argv[1])
out = Path(__file__).parent.parent / "suite" / "golden"
for source, name in FILES.items():
    test_set, lines, passes = "", [], 0
    for m in ROWS.finditer((work / source).read_text(encoding="utf-8")):
        if m[1] is not None:
            test_set = m[1]
            continue
        lines.append(f"{test_set}\t{m[2]}\t{m[3]}")
        passes += m[3] == "pass"
    (out / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{name}: {len(lines)} cases, {passes} passes")
