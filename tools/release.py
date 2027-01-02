"""Makes the files of a release, and tries each program in them: `python tools/release.py`. It puts nothing on GitHub, and says at the end how to do that.

    python tools/release.py          everything has to be committed and pushed
    python tools/release.py --try    as things are, to look at the files

There are four archives, for Windows and for Linux, each also for processors without AVX2. All have the three programs, the examples, the licences, and a README.txt. They come into
build/release/VERSION. There is a package for Debian and Ubuntu too, with
the programs without AVX2, as apt cannot choose by processor. It has to run on Windows, as only that can build for both, with Docker for trying those for Linux, and with llvm-objdump.
"""
import argparse
import gzip
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cross

HERE = Path(__file__).resolve().parent.parent
PROGRAMS = {"bloodsalt": "bloodsalt.main", "bloodquery": "bloodsalt.bloodquery.main", "bloodpath": "bloodsalt.bloodpath.main"}
# A name, whether it is for Windows, and for which processor: nothing is what Blood does by itself, which is AVX2.
KINDS = [("windows-x64", True, None), ("windows-x64-no-avx2", True, "generic"), ("linux-x64", False, None), ("linux-x64-no-avx2", False, "generic")]
DLL = "https://aka.ms/vc14/vc_redist.x64.exe"
# What each program has to say when it is asked in the folder with the examples.
QUESTIONS = {
    "bloodsalt": (["-xsl:examples/sheets/books.xsl", "-s:examples/data/books.xml", "title=Tried"], "<h1>Tried</h1>"),
    "bloodquery": (["for $b in /books/book order by $b/year return string($b/year)", "examples/data/books.xml", "-as:text"], "1628 1872 1897 1903 2019"),
    "bloodpath": (["count(/books/book[year > number($after)])", "examples/data/books.xml", "after=900"], "5"),
}


def run(*command, **more):
    r = subprocess.run([str(c) for c in command], cwd=HERE, capture_output=True, text=True, encoding="utf-8", errors="replace", **more)
    if r.returncode != 0:
        sys.exit(f"{' '.join(map(str, command))[:200]}\n{r.stdout}{r.stderr}")
    return r.stdout


def ready(version):
    """Everybody has to be able to get the source of what is in a release."""
    if run("git", "status", "--porcelain", "--untracked-files=no").strip():
        sys.exit("there are changes that are not committed")
    run("git", "fetch", "-q", "--tags")
    if run("git", "rev-parse", "HEAD") != run("git", "rev-parse", "origin/main"):
        sys.exit("this is not what is on GitHub: push first")
    if f"/v{version}/bloodsalt_{version}_amd64.deb" not in (HERE / "README.md").read_text(encoding="utf-8"):
        sys.exit(f"the README still tells people to download another version than {version}")
    if run("git", "tag", "-l", f"v{version}").strip():
        sys.exit(f"there is a v{version} already: raise the version")


def licences():
    """Those of what is inside the programs, by name: ours, Blood's library with what that took from others, and musl."""
    blood = Path(shutil.which("blood")).resolve().parent.parent
    path, sha = cross.PACKAGES["musl"][0]
    with cross.package(path, sha) as tar:
        musl = next(tar.extractfile(m).read() for m in tar if m.isfile() and m.name.endswith("/musl-dev/copyright"))
    return {"LICENSE.txt": (HERE / "LICENSE").read_bytes(), "licences/blood.txt": (blood / "LICENSE").read_bytes(), "licences/blood-third-party.md": (blood / "THIRD-PARTY-NOTICES.md").read_bytes().replace(b"(LICENSE)", b"(blood.txt)").replace(b"(UNICODE-LICENSE.txt)", b"(unicode.txt)"),
            "licences/unicode.txt": (blood / "UNICODE-LICENSE.txt").read_bytes(), "licences/musl.txt": musl}


def examples():
    """What the examples in the docs need, so that they work with a release too."""
    names = run("git", "ls-files", "examples/sheets", "examples/data", "examples/xqueries").split()
    return {n: (HERE / n).read_bytes() for n in names}


def readme(version, commit, windows, generic):
    needs = f"""If Windows says that VCRUNTIME140.dll was not found, install the Visual C++ Redistributable (x64) from Microsoft:
  {DLL}
or:  winget install Microsoft.VCRedist.2015+.x64

The programs are not signed, so Windows may warn you about an unknown publisher.""" if windows else "They need nothing from the system, and run on any x86-64 Linux."
    cpu = "This build is for x86-64 processors without AVX2. It runs on all others too." if generic else "The processor needs AVX2: Intel since Haswell (2013), AMD since Zen (2017). If the programs stop at once, take the archive with no-avx2 in its name."
    here = ".\\" if windows else "./"
    return f"""Bloodsalt {version}: XSLT 3.0, XQuery 3.1 and XPath 3.1. This is alpha software.

  bloodsalt    all three languages
  bloodquery   XQuery and XPath
  bloodpath    XPath

Each shows its options with -?. Put them wherever you like: they are single files.
To try them, go to this folder and type

  {here}bloodpath "count(//book)" examples/data/books.xml
  {here}bloodsalt -xsl:examples/sheets/books.xsl -s:examples/data/books.xml

{cpu}

{needs}

How to use them:  https://github.com/fancellu/bloodsalt/blob/v{version}/docs/CLI.md
Source, under the Mozilla Public License 2.0:  https://github.com/fancellu/bloodsalt/tree/{commit}
Licences of what is inside are in the folder licences.
"""


def build(job):
    (kind, windows, cpu), program, folder = job
    out = folder / kind / (program + (".exe" if windows else ""))
    out.parent.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != "BLOOD_CPU"} | ({"BLOOD_CPU": cpu} if cpu else {}) | ({} if windows else cross.variables("musl"))
    target = [] if windows else ["--target", cross.TRIPLE["musl"]]
    run("blood", "build", PROGRAMS[program], "--lto", "thin", *target, "-o", out, env=env)
    # A program for old processors that has one instruction too many dies when it gets there, and no try here would show it.
    found = len(re.findall(r"\t(?:v[a-z0-9]+|andn|bextr|bzhi|mulx|pdep|pext|rorx|sarx|shlx|shrx|blsr|blsi|blsmsk|lzcnt|movbe)[lq]?\s", run("llvm-objdump", "-d", "--no-show-raw-insn", out)))
    if (found == 0) != (cpu == "generic"):
        sys.exit(f"{kind}/{program} has {found} instructions of newer processors")
    return out


def pack(folder, name, windows, files, when):
    """The archive, with everything in one folder."""
    if windows:
        path = folder / f"{name}.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for to, data in files.items():
                entry = zipfile.ZipInfo(f"{name}/{to}", time.gmtime(when)[:6])
                entry.compress_type, entry.external_attr = zipfile.ZIP_DEFLATED, (0o100755 if to.endswith(".exe") else 0o100644) << 16
                z.writestr(entry, data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n") if to.endswith(".txt") else data)
        return path
    path = folder / f"{name}.tar.gz"
    path.write_bytes(tar({f"{name}/{to}": data for to, data in files.items()}, when))
    return path


def tar(files, when):
    """Like `tar cz`, where everything belongs to root. Folders have to be there for dpkg, and come before what is in them."""
    out = io.BytesIO()
    start = "./" if all(f.startswith("./") for f in files) else ""
    folders = [start + p for p in sorted({p.as_posix() for f in files for p in Path(f).parents} - {"."})]
    with gzip.GzipFile(fileobj=out, mode="wb", compresslevel=9, mtime=0) as g, tarfile.open(fileobj=g, mode="w", format=tarfile.GNU_FORMAT) as t:
        for to in folders:
            info = tarfile.TarInfo(to)
            info.type, info.mode, info.mtime, info.uname, info.gname = tarfile.DIRTYPE, 0o755, when, "root", "root"
            t.addfile(info)
        for to, data in files.items():
            info = tarfile.TarInfo(to)
            info.size, info.mode, info.mtime, info.uname, info.gname = len(data), 0o755 if to.rsplit("/", 1)[-1] in PROGRAMS else 0o644, when, "root", "root"
            t.addfile(info, io.BytesIO(data))
    return out.getvalue()


def debian(folder, version, files, when):
    """The package for Debian and Ubuntu: an archive of `ar` with two of tar in it, what dpkg has to know and what it installs."""
    to = {}
    for name, data in files.items():
        if name in PROGRAMS:
            to[f"./usr/bin/{name}"] = data
        elif name.startswith("examples/"):
            # Not with the documentation, as small systems leave that out.
            to[f"./usr/share/bloodsalt/{name}"] = data
        elif name.startswith("licences/"):
            to[f"./usr/share/doc/bloodsalt/{name}"] = data
    to["./usr/share/doc/bloodsalt/copyright"] = b"Source: https://github.com/fancellu/bloodsalt\nWhat is built in has the licences in the folder licences. Bloodsalt itself has this one:\n\n" + files["LICENSE.txt"]
    control = f"""Package: bloodsalt
Version: {version}
Architecture: amd64
Maintainer: Dino Fancellu <fancellu@users.noreply.github.com>
Installed-Size: {sum(map(len, to.values())) // 1024 + 1}
Section: text
Priority: optional
Homepage: https://github.com/fancellu/bloodsalt
Description: XSLT 3.0, XQuery 3.1 and XPath 3.1 without a JVM
 Three programs: bloodsalt for all three languages, bloodquery for XQuery and
 XPath, and bloodpath for XPath alone. They are modelled on Saxon-HE.
 .
 There are examples in /usr/share/bloodsalt. This is alpha software.
"""
    sums = "".join(f"{hashlib.md5(data).hexdigest()}  {name[2:]}\n" for name, data in to.items())
    path = folder / f"bloodsalt_{version}_amd64.deb"
    with open(path, "wb") as f:
        f.write(b"!<arch>\n")
        for name, data in (("debian-binary", b"2.0\n"), ("control.tar.gz", tar({"./control": control.encode(), "./md5sums": sums.encode()}, when)), ("data.tar.gz", tar(to, when))):
            f.write(f"{name:<16}{when:<12}{0:<6}{0:<6}{'100644':<8}{len(data):<10}`\n".encode() + data + b"\n" * (len(data) % 2))
    return path


def tried_debian(path, version, system):
    """Installs it, asks each program, and takes it off again: nothing may be left."""
    lines = ["set -e", f"apt-get install -y /{path.name} >/tmp/log 2>&1 || {{ cat /tmp/log; exit 1; }}", "dpkg --verify bloodsalt | grep -v /usr/share/doc/ || true", "cd /usr/share/bloodsalt"]
    for program, (options, _) in QUESTIONS.items():
        lines += [f"{program} -version", f"{program} " + " ".join("'" + o + "'" for o in options)]
    lines += ["cd /", "apt-get remove -y bloodsalt >/dev/null 2>&1", "! command -v bloodsalt", "test ! -e /usr/share/bloodsalt", "echo gone"]
    r = subprocess.run(["docker", "run", "--rm", "--network", "none", "-v", f"{path.as_posix()}:/{path.name}:ro", system, "sh", "-c", "\n".join(lines)], capture_output=True, timeout=120)
    said = (r.stdout + r.stderr).decode("utf-8", "replace")
    wanted = [w for _, w in QUESTIONS.values()] + [f"{p.capitalize()} {version} (" for p in PROGRAMS] + ["gone"]
    if r.returncode != 0 or not all(w in said for w in wanted):
        sys.exit(f"{path.name} on {system}, status {r.returncode}:\n{said[:1500]}")


def tried(path, name, windows, version):
    """Unpacks it as a user would, and asks each program something."""
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        if windows:
            with zipfile.ZipFile(path) as z:
                z.extractall(folder)
        for program, (options, want) in QUESTIONS.items():
            for args, text in ((["-version"], f"{program.capitalize()} {version} ("), (options, want)):
                if windows:
                    r = subprocess.run([str(Path(folder) / name / f"{program}.exe"), *args], cwd=Path(folder) / name, capture_output=True, timeout=30)
                else:
                    # Nothing but what Alpine has, and no network.
                    r = subprocess.run(["docker", "run", "--rm", "--network", "none", "-v", f"{path.as_posix()}:/a.tar.gz:ro", "alpine:3.20",
                                        "sh", "-c", 'tar xzf /a.tar.gz -C /tmp && cd "/tmp/$1" && shift && exec "$@"', "sh", name, f"./{program}", *args], capture_output=True, timeout=60)
                said = r.stdout.decode("utf-8", "replace")
                if r.returncode != 0 or text not in said:
                    sys.exit(f"{program} in {path.name} should say {text!r}, and said, with status {r.returncode}:\n{said[:500]}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--try", dest="trying", action="store_true")
    a = a.parse_args()
    if os.name != "nt":
        sys.exit("this has to run on Windows, which can build for both")
    version = re.search(r'version: "([^"]+)"', (HERE / "cli" / "package.blood").read_text(encoding="utf-8"))[1]
    if not a.trying:
        ready(version)
    commit = run("git", "rev-parse", "HEAD").strip()
    when = int(run("git", "log", "-1", "--format=%ct"))
    folder = HERE / "build" / "release" / version
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    given = licences() | examples()
    # What both need is made once, before several ask for it.
    cross.variables("musl")
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(build, [(k, p, folder / "programs") for k in KINDS for p in PROGRAMS]))
    archives = []
    for kind, windows, cpu in KINDS:
        name = f"bloodsalt-{version}-{kind}"
        files = {f.name: f.read_bytes() for f in sorted((folder / "programs" / kind).iterdir())}
        files["README.txt"] = readme(version, commit, windows, cpu == "generic").encode()
        files |= {n: d for n, d in given.items() if not (windows and "musl" in n)}
        archives.append((pack(folder, name, windows, files, when), name, windows))
        if not windows and cpu == "generic":
            package = debian(folder, version, files, when)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda x: tried(*x, version), archives))
        list(pool.map(lambda x: tried_debian(package, version, x), ["debian:11-slim", "ubuntu:20.04", "ubuntu:24.04"]))
    shutil.rmtree(folder / "programs")
    made = [p for p, _, _ in archives] + [package]
    (folder / "SHA256SUMS.txt").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in made), encoding="utf-8", newline="\n")
    (folder / "notes.md").write_text(notes(version), encoding="utf-8", newline="\n")
    for f in sorted(folder.iterdir()):
        print(f"{f.stat().st_size:>10,}  {f.relative_to(HERE).as_posix()}")
    print("\nAll programs in them run." + (" This was only a try, so do not publish it." if a.trying else f""" Read notes.md. Then this makes a draft that only you can see, and GitHub has the button to publish it:

cd {folder.relative_to(HERE).as_posix()}
gh release create v{version} --draft --target {commit} --title "Bloodsalt {version}" --notes-file notes.md SHA256SUMS.txt {' '.join(p.name for p in made)}"""))
    return 0


def notes(version):
    return f"""XSLT 3.0, XQuery 3.1 and XPath 3.1 without a JVM. **This is alpha software:** it passes every W3C test that Saxon-HE 13.1 passes, and there will be cases that no test covers.

| | Most computers | Processors without AVX2, from before about 2013 |
| --- | --- | --- |
| **Windows** 10 and 11 | `bloodsalt-{version}-windows-x64.zip` | `bloodsalt-{version}-windows-x64-no-avx2.zip` |
| **Linux**, any x86-64 one | `bloodsalt-{version}-linux-x64.tar.gz` | `bloodsalt-{version}-linux-x64-no-avx2.tar.gz` |

**Debian and Ubuntu:**

```sh
cd /tmp
curl -LO https://github.com/fancellu/bloodsalt/releases/download/v{version}/bloodsalt_{version}_amd64.deb
sudo apt install ./bloodsalt_{version}_amd64.deb
```

It runs on every x86-64 processor, and `sudo apt remove bloodsalt` takes it off again. It does not update itself.

Not sure? Those with `no-avx2` run everywhere, and are hardly slower. Each archive has three programs: `bloodsalt` for all three languages, `bloodquery` without XSLT, and `bloodpath` for XPath alone. They are single files, so there is nothing to install. To try one, go to where you have unpacked it:

```sh
./bloodpath "count(//book)" examples/data/books.xml
```

**Windows:** if it says that `VCRUNTIME140.dll` was not found, install the [Visual C++ Redistributable (x64)]({DLL}) from Microsoft, or `winget install Microsoft.VCRedist.2015+.x64`. The programs are not signed, so Windows may warn you about an unknown publisher.

[How to use them](https://github.com/fancellu/bloodsalt/blob/v{version}/docs/CLI.md) · [Old stylesheets that count on Saxon](https://github.com/fancellu/bloodsalt/blob/v{version}/docs/SAXON.md)
"""


if __name__ == "__main__":
    sys.exit(main())
