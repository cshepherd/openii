"""Parse Merlin32's verbose listing (<dsk>_Output.txt).

Each listing row is pipe-separated:
  Line | # File Line | Line Type | MX | Reloc | Size | Address   Object Code | Source Code
The object-code column is truncated (4 bytes at most), so the listing is used
to locate lines, classify them (Code / Data / Equivalence / ...) and read
labels; the bytes themselves come from the binary.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_ROW = re.compile(
    r"^\s*(?P<line>\d+)\s*\|\s*(?P<fileno>\d+)\s+(?P<file>\S+)\s+(?P<fline>\d+)\s*\|"
    r"\s*(?P<type>[A-Za-z ]+?)\s*\|\s*(?P<mx>\d+)\s*\|(?P<reloc>[^|]*)\|\s*(?P<size>\d+)\s*\|"
    r"\s*(?P<bank>[0-9A-F]{2})/(?P<addr>[0-9A-F]{4})\s*(?::\s*(?P<obj>[0-9A-F ]*?))?\s*\|(?P<src>.*)$"
)


@dataclass
class Row:
    line: int
    file: str
    file_line: int
    type: str
    size: int
    addr: int
    obj: list[int]
    label: str | None
    opcode: str | None
    source: str


def parse(text: str) -> list[Row]:
    rows = []
    for raw in text.splitlines():
        m = _ROW.match(raw)
        if not m:
            continue
        src = m.group("src")
        # The source column is "| LABEL       OPCODE OPERAND": a label starts
        # in the column right after the pipe's following space.
        body = src[1:] if src.startswith(" ") else src
        label = None
        opcode = None
        if body and not body[0].isspace():
            parts = body.split(None, 2)
            label = parts[0]
            opcode = parts[1] if len(parts) > 1 else None
        else:
            parts = body.split(None, 1)
            opcode = parts[0] if parts else None
        obj = [int(b, 16) for b in (m.group("obj") or "").split()]
        rows.append(Row(
            line=int(m.group("line")), file=m.group("file"),
            file_line=int(m.group("fline")), type=m.group("type").strip(),
            size=int(m.group("size")), addr=int(m.group("addr"), 16), obj=obj,
            label=label, opcode=opcode.upper() if opcode else None, source=src.rstrip(),
        ))
    return rows


def symbols(rows: list[Row]) -> dict[str, int]:
    """Global labels that name addresses (not equates, not locals, not Merlin's own)."""
    out: dict[str, int] = {}
    for r in rows:
        if not r.label or r.type in ("Equivalence", "Comment"):
            continue
        if r.label.startswith(("_", "]", "ozunid_")):
            continue
        out[r.label] = r.addr
    return out
