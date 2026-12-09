"""The OpenII test disk: an original 140K DOS-ordered image whose boot sector
(tests/media/bootsector.s) reports its slot and enters the Monitor.

Generated at test time from source, so no disk image is committed and no
third-party media is involved.  Used by smoke scenarios ("media": {"flop1":
"generated:openii-bootdisk"}) on both tiers: MAME boots it through the real
Disk II card ROM, the simulator through a stand-in card (machine.py
install_boot_card) that follows the same documented boot convention.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "tests" / "media" / "bootsector.s"
DISK_BYTES = 143360


def boot_sector() -> bytes:
    from tools import build                      # Merlin32 driver and its checks
    entries = json.loads((REPO / "abi" / "entries.json").read_text())["entries"]
    equs = "".join(f"{e['name']:<11} EQU   ${e['addr']}\n" for e in entries if e["kind"] != "data")
    with tempfile.TemporaryDirectory(prefix="openii-bootdisk-") as d:
        asm = Path(d).resolve()
        (asm / "openii.s").write_text("            DSK   openii.bin\n" + equs + SOURCE.read_text())
        code, _ = build.assemble(asm)
    if not 0 < len(code) <= 256:
        raise ValueError(f"boot sector is {len(code)} bytes; it must fit one 256-byte sector")
    return code.ljust(256, b"\x00")


def image() -> bytes:
    return boot_sector() + bytes(DISK_BYTES - 256)


GENERATORS = {"openii-bootdisk": image}


def generate(spec: str) -> bytes:
    """'generated:<name>' -> image bytes."""
    kind, _, name = spec.partition(":")
    if kind != "generated" or name not in GENERATORS:
        raise ValueError(f"media {spec!r}: committed scenarios may only use generated media "
                         f"({', '.join('generated:' + n for n in GENERATORS)})")
    return GENERATORS[name]()
