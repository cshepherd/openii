#!/usr/bin/env python3
"""cpu_conformance.py -- run Klaus Dormann's published 6502/65C02 test
binaries against harness/cpu65c02.py.

The binaries are third-party test assets: fetched into build/cache/klaus
(gitignored), checked against pinned SHA256s, never committed or shipped.
About 40 s.  tools/gate.sh runs this only when the CPU core changed.

  python3 tools/cpu_conformance.py [--offline]
Exit 0 pass, 1 fail, 2 could not run (no network and no cache): never a pass.
"""

from __future__ import annotations

import hashlib
import sys
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from harness.cpu65c02 import CPU  # noqa: E402

CACHE = REPO / "build" / "cache" / "klaus"
BASE_URL = "https://raw.githubusercontent.com/Klaus2m5/6502_65C02_functional_tests/master/bin_files/"

# (file, sha256, success-trap PC, variant, strict)
SUITES = [
    ("6502_functional_test.bin",
     "fa12bfc761e6f9057e4cc01a665a7b800ff01ae91f598af1e39a1201d01953fd", 0x3469, "65c02", True),
    # Exercises the Rockwell/WDC bit ops and the undefined-opcode NOPs, so it
    # runs on the test-only variant with strict off.
    ("65C02_extended_opcodes_test.bin",
     "10a2a07fa240666fa610c46accebe8d42b1000feef3aae619da15a8d152869b2", 0x24F1, "wdc65c02", False),
]


class Flat:
    def __init__(self, data: bytes):
        self.m = bytearray(data)

    def read(self, a):
        return self.m[a]

    def write(self, a, v):
        self.m[a] = v


def fetch(name: str, sha: str, offline: bool) -> bytes | None:
    path = CACHE / name
    if not path.exists() and not offline:
        CACHE.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(BASE_URL + name, timeout=30) as r:
                path.write_bytes(r.read())
        except OSError as e:
            print(f"cpu_conformance: cannot fetch {name}: {e}", file=sys.stderr)
            return None
    if not path.exists():
        return None
    data = path.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        print(f"cpu_conformance: {name} sha256 {got} != pinned {sha}", file=sys.stderr)
        return None
    return data


def run(data: bytes, success: int, variant: str, strict: bool, limit: int = 120_000_000) -> tuple[bool, int, int]:
    cpu = CPU(Flat(data), strict=strict, variant=variant)
    cpu.pc = 0x0400
    n = 0
    while n < limit:
        pc = cpu.pc
        cpu.step()
        n += 1
        if cpu.pc == pc:
            return pc == success, pc, n
    return False, cpu.pc, n


def main() -> int:
    offline = "--offline" in sys.argv
    failed = not_run = False
    for name, sha, success, variant, strict in SUITES:
        data = fetch(name, sha, offline)
        if data is None:
            print(f"cpu_conformance: {name}: NOT RUN")
            not_run = True
            continue
        t = time.time()
        ok, pc, n = run(data, success, variant, strict)
        status = "PASS" if ok else f"FAIL (trapped at ${pc:04X})"
        print(f"cpu_conformance: {name}: {status}  {n} instructions, {time.time() - t:.1f}s")
        failed |= not ok
    return 1 if failed else 2 if not_run else 0


if __name__ == "__main__":
    sys.exit(main())
