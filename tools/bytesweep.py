#!/usr/bin/env python3
"""bytesweep.py -- which values of one ROM byte does a title accept?

  python3 tools/bytesweep.py --only SHA_PREFIX --addr E005 --watch D683,E5AD
                             [--seconds 8] [--jobs 8]

Some titles read a byte of the ROM as data and go on only for certain values
(basic.corpus.023: best_of_muse and the byte at $E005).  The lab can say how
many values a title accepts, and does not say which: that would be a byte of
the reference ROM.  The title itself knows, so this asks the title.  It boots
the title on 256 variants of the CANDIDATE image, each differing from dist/
in that one byte, and reports which of the watched ROM addresses the title
then enters from RAM.

Nothing of the reference is involved.  Every variant is OpenII's own image
with one byte changed, and harness/mame.py checks, as for any run, that what
MAME loaded is the image it was given.  A variant exists for the length of
its run only: firmware code that the changed byte belongs to may not work.

Only titles of the development partition can be swept (tools/corpus.py): a
held-out title is not looked into.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness import mame  # noqa: E402
from tools import corpus  # noqa: E402

ROM_BASE = 0xC000


def variant(rom: bytes, addr: int, value: int) -> bytes:
    """The image with the byte at addr replaced, and nothing else changed."""
    if not ROM_BASE <= addr < ROM_BASE + len(rom):
        raise ValueError(f"${addr:04X} is not in the image (${ROM_BASE:04X}-${ROM_BASE + len(rom) - 1:04X})")
    if not 0 <= value <= 0xFF:
        raise ValueError(f"{value} is not a byte")
    out = bytearray(rom)
    out[addr - ROM_BASE] = value
    return bytes(out)


def pick(man: dict, prefix: str) -> dict:
    """The one runnable development title the prefix names."""
    found = corpus.select(man, [prefix], held_out=False)
    if len(found) != 1:
        raise ValueError(f"{prefix}: {len(found)} runnable development titles (a held-out title is not swept)")
    return found[0]


def outcome(entries: list[dict], watch: list[int]) -> str:
    """Which watched addresses code in RAM called or jumped to, in the order
    of `watch`, each with its first caller; "none of them" otherwise."""
    seen = []
    for w in watch:
        hits = sorted((e for e in entries if e["target"] == w and e["kind"] in ("call", "jump")),
                      key=lambda e: e.get("frame", 0))
        if hits:
            seen.append(f"${w:04X} from ${hits[0]['caller']:04X}")
    return ", ".join(seen) or "none of them"


def summarise(results: dict[int, str]) -> list[str]:
    """One line an outcome, rarest first; the values are listed when few."""
    groups: dict[str, list[int]] = {}
    for v, how in sorted(results.items()):
        groups.setdefault(how, []).append(v)
    lines = []
    for how, vs in sorted(groups.items(), key=lambda g: (len(g[1]), g[0])):
        which = ": " + " ".join(f"${v:02X}" for v in vs) if len(vs) <= 8 else ""
        lines.append(f"{len(vs):3d} value(s) -> {how}{which}")
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", required=True, help="the title's SHA-256 prefix (corpus.py list)")
    ap.add_argument("--addr", required=True, help="the ROM byte to vary, hex")
    ap.add_argument("--watch", required=True, help="ROM addresses to look for, hex, comma-separated")
    ap.add_argument("--seconds", type=int, default=8)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args(argv)
    addr, watch = int(a.addr, 16), [int(w, 16) for w in a.watch.split(",")]

    if not corpus.MANIFEST.exists():
        print("bytesweep: NOT_RUN -- no manifest; run: python3 tools/corpus.py scan DIR", file=sys.stderr)
        return 2
    ok, mame_path = mame.availability()
    if not ok:
        print(f"bytesweep: NOT_RUN -- MAME tier unavailable: {mame_path}", file=sys.stderr)
        return 2
    try:
        img = pick(corpus.load_manifest(corpus.MANIFEST), a.only)
        rom = corpus.ROM.read_bytes()
        variant(rom, addr, 0)
    except ValueError as e:
        print(f"bytesweep: {e}", file=sys.stderr)
        return 2
    target = json.loads(corpus.TARGET.read_text())
    roms = mame.find_roms()
    scn = {"mame_args": corpus.MAME_ARGS, "max_frames": a.seconds * 60 + 120,
           "steps": [{"op": "record_entries"}, {"op": "wait_frames", "n": a.seconds * 60},
                     {"op": "snapshot", "label": "end"}]}
    print(f"bytesweep: {img['title']}, the byte at ${addr:04X} (the candidate's own: "
          f"${rom[addr - ROM_BASE]:02X}), {a.seconds} s a run, watching "
          + ", ".join(f"${w:04X}" for w in watch), flush=True)

    with tempfile.TemporaryDirectory(prefix="openii-sweep-") as tmp:
        src = Path(img["path"])
        if img.get("packed"):
            inner = img["member"] if img["packed"] == "zip" else src.stem
            src = Path(tmp) / ("image" + Path(inner).suffix.lower())
            src.write_bytes(corpus.image_bytes(img))

        def one(value: int) -> tuple[int, str]:
            r = mame.run(scn, variant(rom, addr, value), target, mame_path, roms,
                         media={"flop1": src}, wall_timeout_s=900)
            if r.status == "HARNESS_ERROR":
                return value, "HARNESS_ERROR " + r.detail[:80]
            return value, outcome(r.entries, watch) + " | " + corpus.mode_name(r.modes.get("end"))

        with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            results = dict(ex.map(one, range(256)))
    for line in summarise(results):
        print("bytesweep: " + line)
    return 1 if any(h.startswith("HARNESS_ERROR") for h in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
