"""Gives a Windows program a bigger main stack: `python tools/stack.py EXE MEGABYTES`.

Deep recursion in a stylesheet is deep recursion in the engine, and Blood links with 8 MB. The size is one field in the
PE header (SizeOfStackReserve). It is address space, not memory: pages are used when they are touched. Other systems set
it from outside, with `ulimit -s`, so this does nothing there.
"""
import struct
import sys


def main(path, megabytes):
    with open(path, "r+b") as f:
        if f.read(2) != b"MZ":
            return
        f.seek(0x3C)
        pe = struct.unpack("<I", f.read(4))[0]
        f.seek(pe)
        if f.read(4) != b"PE\0\0":
            raise SystemExit(f"{path} is not a Windows program")
        optional = pe + 24
        f.seek(optional)
        if struct.unpack("<H", f.read(2))[0] != 0x20B:
            raise SystemExit(f"{path} is not a 64-bit program")
        f.seek(optional + 72)
        f.write(struct.pack("<Q", megabytes * 1024 * 1024))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]))
