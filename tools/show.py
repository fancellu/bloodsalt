"""Show W3C tests with their stylesheets, shortened: `python tools/show.py [-n LINES] NAME...`."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent.parent / "xslt30-test" / "tests"


def main(args):
    limit = 45
    if args[0] == "-n":
        limit = int(args[1])
        args = args[2:]
    left = set(args)
    for catalog in ROOT.glob("*/*/_*-test-set.xml"):
        text = catalog.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'<test-case name="([^"]+)".*?</test-case>', text, re.S):
            if m[1] not in left:
                continue
            left.discard(m[1])
            body = re.sub(r"<(created|modified|description|spec|dependencies)\b.*?(/>|</\1>)", "", m[0], flags=re.S)
            env = re.search(r'<environment ref="([^"]+)"', body)
            print("=" * 20, m[1])
            print(re.sub(r"\n\s*\n+", "\n", body)[:1500])
            if env:
                e = re.search(r'<environment name="%s".*?</environment>' % re.escape(env[1]), text, re.S)
                if e:
                    print(e[0][:700])
            for f in re.findall(r'<(?:stylesheet|package) file="([^"]+)"', body):
                p = catalog.parent / f
                if p.exists():
                    lines = [x.rstrip() for x in p.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
                    print("---", f)
                    print("\n".join(x[:170] for x in lines[:limit]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
