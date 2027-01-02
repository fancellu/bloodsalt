"""Builds a program for Linux on Windows or a Mac.

    python tools/cross.py [--target linux-x64|musl] [ENTRY] [-o OUT]
    python tools/cross.py --env [--target ...]

Without ENTRY that is the command line program: build/linux-x64/bloodsalt or build/musl/bloodsalt. --env only says what to set, so that
`blood build --target` works by itself from then on.

Blood and clang can make code for Linux everywhere. What is missing elsewhere are the few files of Linux that every program is linked
with. This gets them once, from packages of Debian, and puts them into build/cross. Their checksums are below. Nothing is installed.
"""
import argparse
import hashlib
import io
import os
import posixpath
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
CROSS = HERE / "build" / "cross"
# The archive keeps every version of every package for good.
DEBIAN = "https://snapshot.debian.org/archive/debian/20240701T000000Z/pool/main/"
GCC = ("g/gcc-10/libgcc-10-dev_10.2.1-6_amd64.deb", "3b711374092b84e732c4e73cf33e02cff02e34a5f105eb6467de8d9038e4cd9d")
CRT = "usr/lib/gcc/x86_64-linux-gnu/10/"
PACKAGES = {
    # Debian 11, which has glibc 2.31. A program also runs with a newer one, but not with an older one.
    "linux-x64": [
        ("g/glibc/libc6-dev_2.31-13+deb11u10_amd64.deb", "a326ade1e1a2763012d8eb86f93702374ede357881e157edbd69be9a39a4af2e"),
        ("g/glibc/libc6_2.31-13+deb11u10_amd64.deb", "387b0ff08147f8bd9d83dfe9db0e4d39fef5f6d29700297acdd6a5711eb981a7"),
        GCC,
        ("g/gcc-10/libgcc-s1_10.2.1-6_amd64.deb", "e478f2709d8474165bb664de42e16950c391f30eaa55bc9b3573281d83a29daf"),
    ],
    # All of it goes into the program, which then needs nothing of the system that it runs on.
    "musl": [("m/musl/musl-dev_1.2.3-1_amd64.deb", "7c34f29a0c1aa12f6da1d25ed6de6fe6bbd9e048ee76b3dcb88c5e51fb65507f"), GCC],
}
TRIPLE = {"linux-x64": "linux-x64", "musl": "x86_64-unknown-linux-musl"}


def package(path, sha):
    """The files of a Debian package: names and contents. Links are followed later."""
    kept = CROSS / "packages" / path.rsplit("/", 1)[1]
    if not kept.exists():
        print(f"getting {kept.name}", file=sys.stderr)
        with urllib.request.urlopen(DEBIAN + path, timeout=60) as r:
            data = r.read()
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(data)
    data = kept.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        kept.unlink()
        sys.exit(f"{kept.name} is not what it should be, and is deleted: its checksum differs. Try again")
    # An archive of `ar`: each part has 60 bytes in front, with its name and its length.
    at = 8
    while at < len(data):
        name, size = data[at:at + 16].decode().strip().rstrip("/"), int(data[at + 48:at + 58])
        if name.startswith("data.tar"):
            return tarfile.open(fileobj=io.BytesIO(data[at + 60:at + 60 + size]))
        at += 60 + size + size % 2
    sys.exit(f"there are no files in {kept.name}")


def sysroot(target):
    """The folder with the files of Linux for this target. It is made once."""
    folder = CROSS / target
    if (folder / "ready").exists():
        return folder
    shutil.rmtree(folder, ignore_errors=True)
    files, links = {}, {}
    for path, sha in PACKAGES[target]:
        with package(path, sha) as tar:
            for m in tar:
                name = posixpath.normpath(m.name)
                if not (name.startswith(("lib/", "lib64/", "usr/lib/"))) or "/gconv/" in name:
                    continue
                if m.isfile():
                    files[name] = tar.extractfile(m).read()
                elif m.issym():
                    links[name] = posixpath.normpath(posixpath.join("/", posixpath.dirname(name), m.linkname)).lstrip("/")
    # Windows has no links for everybody, so they are copies.
    for name in links:
        to = name
        while to in links:
            to = links[to]
        if to in files:
            files[name] = files[to]
    if target == "musl":
        # Blood looks in one folder for everything.
        for name in ["crtbeginT.o", "crtend.o", "libgcc.a", "libgcc_eh.a"]:
            files["usr/lib/x86_64-linux-musl/" + name] = files[CRT + name]
        files = {n: d for n, d in files.items() if n.startswith("usr/lib/x86_64-linux-musl/")}
    for name, data in files.items():
        to = folder / name
        to.parent.mkdir(parents=True, exist_ok=True)
        to.write_bytes(data)
    (folder / "ready").touch()
    return folder


def variables(target):
    """What has to be set for `blood build --target`."""
    folder = sysroot(target).as_posix()
    if target == "musl":
        return {"BLOOD_MUSL_SYSROOT": folder}
    clang = CROSS / ("clang.exe" if os.name == "nt" else "clang")
    source = HERE / "tools" / "cross" / "main.blood"
    if not clang.exists() or clang.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["blood", "build", "cross.main", "-o", str(clang)], cwd=HERE, check=True, stdout=sys.stderr)
    return {"BLOOD_CC": clang.as_posix(), "LINUX_SYSROOT": folder}


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("entry", nargs="?", default="bloodsalt.main")
    a.add_argument("-o", dest="out")
    a.add_argument("--target", choices=list(PACKAGES), default="linux-x64")
    a.add_argument("--env", action="store_true")
    a = a.parse_args()
    env = variables(a.target)
    if a.env:
        for name, value in env.items():
            # Without the `\r` of Windows, which Bash would take as part of the value.
            sys.stdout.buffer.write(f"{name}={value}\n".encode())
        return 0
    out = Path(a.out) if a.out else HERE / "build" / a.target / a.entry.removesuffix(".main").split(".")[-1]
    out.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.run(["blood", "build", a.entry, "--lto", "thin", "--target", TRIPLE[a.target], "-o", str(out)], cwd=HERE, env={**os.environ, **env}).returncode


if __name__ == "__main__":
    sys.exit(main())
