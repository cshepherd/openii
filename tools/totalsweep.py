#!/usr/bin/env python3
"""totalsweep.py -- which totals of a ROM range does a title accept?

  python3 tools/totalsweep.py --only SHA_PREFIX --spare FE25,FE26,FE27 \\
                              --peek 54,5D sum [--seconds 18] [--jobs 8]
  python3 tools/totalsweep.py ... xor --sum HH

Some titles add up a range of the ROM and go on differently when a total
is not one they expect (basic.corpus.026: neon, $F800-$FFFF, the sum modulo
256 and the exclusive-or).  The totals are a property of the whole range,
not bytes of it, and the title knows which it accepts, so this asks the
title, as tools/bytesweep.py does for one byte.  It boots the title on
variants of the CANDIDATE image that differ only in three spare (unused)
bytes, set so that the range's totals take chosen values, and reports, as
zero or non-zero, RAM bytes the title writes (the signs a contract gives).

  sum: 256 variants, one for each sum (the exclusive-or as it falls).
  xor: with --sum, one variant for each exclusive-or the sum allows (128:
       the low bit of a sum and of an exclusive-or of the same bytes agree).

Nothing of the reference is involved: every variant is OpenII's own image
with its spare bytes changed, and harness/mame.py checks, as for any run,
that what MAME loaded is the image it was given.  Only titles of the
development partition can be swept (bytesweep.pick).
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
from tools import build, bytesweep, corpus  # noqa: E402

ROM_BASE = bytesweep.ROM_BASE
LO, HI = 0xF800, 0x10000          # neon's range (basic.corpus.026)


def totals(rom: bytes, lo: int = LO, hi: int = HI, skip: tuple = ()) -> tuple[int, int]:
    """The sum modulo 256 and the exclusive-or of lo..hi-1 (build.range_totals)."""
    return build.range_totals(rom, ROM_BASE, lo, hi, skip)


def solve(rom: bytes, spare: list[int], want_sum: int, want_xor: int,
          lo: int = LO, hi: int = HI) -> bytes | None:
    """The image with its three spare bytes set to give those totals, as the
    build sets them (build.balance); None when no setting does."""
    return build.balance(rom, ROM_BASE, spare, want_sum, want_xor, lo, hi)


def signs(peeks: dict[str, bytes], addrs: list[int]) -> str:
    """Each peeked byte as zero or non-zero: all the contract gives."""
    return ", ".join(f"${a:02X} " + ("zero" if peeks[f"p{a:04X}"][0] == 0 else "non-zero") for a in addrs)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase", choices=("sum", "xor"))
    ap.add_argument("--only", required=True, help="the title's SHA-256 prefix (corpus.py list)")
    ap.add_argument("--spare", required=True, help="three unused ROM bytes in the range, hex, comma-separated")
    ap.add_argument("--peek", required=True, help="RAM bytes the title writes, hex, comma-separated")
    ap.add_argument("--sum", help="xor phase: the sum the title accepts, hex")
    ap.add_argument("--seconds", type=int, default=18)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args(argv)
    spare = [int(s, 16) for s in a.spare.split(",")]
    peek = [int(p, 16) for p in a.peek.split(",")]
    if a.phase == "xor" and a.sum is None:
        print("totalsweep: the xor phase needs --sum", file=sys.stderr)
        return 2

    if not corpus.MANIFEST.exists():
        print("totalsweep: NOT_RUN -- no manifest; run: python3 tools/corpus.py scan DIR", file=sys.stderr)
        return 2
    ok, mame_path = mame.availability()
    if not ok:
        print(f"totalsweep: NOT_RUN -- MAME tier unavailable: {mame_path}", file=sys.stderr)
        return 2
    rom = corpus.ROM.read_bytes()
    try:
        img = bytesweep.pick(corpus.load_manifest(corpus.MANIFEST), a.only)
        if any(rom[s - ROM_BASE] != 0 for s in spare):
            raise ValueError("a spare byte is not unused ($00) in dist/")
        s0, x0 = totals(rom)
        if a.phase == "sum":
            plan = {t: solve(rom, spare, t, x0 ^ ((t ^ x0) & 1)) for t in range(256)}
        else:
            want = int(a.sum, 16)
            plan = {x: solve(rom, spare, want, x) for x in range(256) if (x ^ want) & 1 == 0}
    except ValueError as e:
        print(f"totalsweep: {e}", file=sys.stderr)
        return 2
    if any(v is None for v in plan.values()):
        print("totalsweep: some totals cannot be reached with these spare bytes", file=sys.stderr)
        return 2
    target = json.loads(corpus.TARGET.read_text())
    roms = mame.find_roms()
    scn = {"mame_args": corpus.MAME_ARGS, "max_frames": a.seconds * 60 + 120,
           "steps": [{"op": "wait_frames", "n": a.seconds * 60}]
           + [{"op": "peek", "label": f"p{p:04X}", "addr": f"{p:04X}"} for p in peek]}
    print(f"totalsweep: {img['title']}, {a.phase} of ${LO:04X}-${HI - 1:04X} (the candidate's own: sum "
          f"${s0:02X}, xor ${x0:02X}), {len(plan)} variants, {a.seconds} s a run", flush=True)

    with tempfile.TemporaryDirectory(prefix="openii-sweep-") as tmp:
        src = Path(img["path"])
        if img.get("packed"):
            inner = img["member"] if img["packed"] == "zip" else src.stem
            src = Path(tmp) / ("image" + Path(inner).suffix.lower())
            src.write_bytes(corpus.image_bytes(img))

        def one(key: int) -> tuple[int, str]:
            r = mame.run(scn, plan[key], target, mame_path, roms, media={"flop1": src}, wall_timeout_s=900)
            if r.status == "HARNESS_ERROR":
                return key, "HARNESS_ERROR " + r.detail[:80]
            return key, signs(r.peeks, peek)

        with ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            results = dict(ex.map(one, sorted(plan)))
    for line in bytesweep.summarise(results):
        print("totalsweep: " + line)
    return 1 if any(h.startswith("HARNESS_ERROR") for h in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
