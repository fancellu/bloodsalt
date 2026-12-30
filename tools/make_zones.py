"""Writes the time zones of the IANA database as Blood source, for the place in format-dateTime.

    pip install tzdata && python tools/make_zones.py

The database is in the public domain. One line for each zone: its name, its kinds of time (abbreviation and minutes from
UTC), the moments when it changed from one to another (seconds since the change before, in base 36, and the kind), and
the rule for the years after that, as POSIX writes it. A second name for a zone is `name>zone`.
"""
import importlib.metadata
import struct
import zoneinfo
from importlib import resources
from pathlib import Path

DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def base36(n):
    sign, n, out = "-" if n < 0 else "", abs(n), ""
    while True:
        n, d = divmod(n, 36)
        out = DIGITS[d] + out
        if n == 0:
            return sign + out


def read(name):
    package, _, leaf = f"tzdata.zoneinfo/{name}".replace("/", ".").rpartition(".")
    data = resources.files(package).joinpath(leaf).read_bytes()
    assert data[:4] == b"TZif"

    def header(at):
        return struct.unpack(">6l", data[at + 20:at + 44])

    # The second block has times of 64 bits.
    utc, std, leap, times, types, chars = header(0)
    at = 44 + times * 5 + types * 6 + chars + leap * 8 + std + utc
    utc, std, leap, times, types, chars = header(at)
    at += 44
    moments = struct.unpack(f">{times}q", data[at:at + times * 8])
    kinds = data[at + times * 8:at + times * 9]
    at += times * 9
    infos = [struct.unpack(">lbB", data[at + i * 6:at + i * 6 + 6]) for i in range(types)]
    at += types * 6
    names = data[at:at + chars]
    at += chars + leap * 12 + std + utc
    footer = data[at:].strip().decode()
    # XML Schema has whole minutes only; seconds are from before standard time.
    text = [f"{names[a:names.index(0, a)].decode()}{round(o / 60):+d}" for o, _, a in infos]
    last, changes = 0, []
    for t, k in zip(moments, kinds):
        changes.append(f"{base36(t - last)}{chr(65 + k)}")
        last = t
    return f"{','.join(text)}|{''.join(changes)}|{footer}"


zones, lines = {}, []
for name in sorted(zoneinfo.available_timezones()):
    if name in ("localtime", "Factory") or name.startswith(("posix/", "right/")):
        continue
    body = read(name)
    if body in zones:
        lines.append(f"{name}>{zones[body]}")
    else:
        zones[body] = name
        lines.append(f"{name}|{body}")
version = importlib.metadata.version("tzdata")
out = Path(__file__).parent.parent / "salt" / "zones_data.blood"
with out.open("w", encoding="utf-8", newline="\n") as f:
    f.write("namespace salt\n\n// Made by tools/make_zones.py. Do not edit.\n\n")
    f.write(f"/// The time zones of the IANA database, in tzdata {version}.\nconst ZONES: [str; {len(lines)}] = [\n")
    for line in lines:
        f.write(f'    "{line}",\n')
    f.write("]\n")
print(f"{len(zones)} zones and {len(lines) - len(zones)} other names, {out.stat().st_size // 1024} KB")
