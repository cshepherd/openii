#!/usr/bin/env python3
"""answers.py -- hold the build to what the per-entry contracts' answers say.

tools/contracts.py compares a build with a ticket's `observed` block:
registers, flags and a few bytes.  The answers say more, in prose nothing
else reads.  Those of the per-entry contracts follow one template:

  zero page: $24 (CH) $0A>$00, $28 (BASL) $00>$00 (4 writes); page 2/3: ...;
  text page 1: ...; the stack page below the return address as working
  space: $01E9-$01EE
  ... After: RDTEXT 1, RDMIXED 0, ...
  174 cycles.

This reads the template, runs the contract's own setup on the build as the
lab entered it (S $F0 unless the setup says; the lab's values before the
call in the bytes it lists) and reports where the build differs:

  value    a byte the reference wrote ends with another value here
  extra    a byte of zero page, pages 2-3 or a screen hole changes here that
           the answer does not list
  text     cells of text page 1 the reference wrote hold something else
           here, a row at a time; "extra text": cells that change here and
           are not in the answer
  stack    the bytes used below the return address
  S        S while a key is waited for ("S $E4 when waiting")
  RDxxxx   a switch afterwards

An answer whose items are prose is not compared, and is counted.  RNDL and
RNDH are left out (they are stirred while a key is waited for).  Cycles are
printed with --cycles and never judged: they are ranked, not matched one by
one.

  python3 tools/answers.py             the differences
  python3 tools/answers.py --cycles    the cycles, reference and here
  python3 tools/answers.py --check     exit 1 unless they are exactly the
                                       recorded ones (tests/answers-known.json)
  python3 tools/answers.py --update    record them (after docs/sources.md,
                                       "Measured and not matched", has them)

The recorded list is what docs/sources.md lists in words.  A difference that
appears means a change moved the build away from a measurement; one that
goes means a point was matched and the list can lose it.

Three kinds are left as known inconsistencies by the owner's ruling of
2026-12-18 (stack use, S while a key is waited for, INTCXROM during that
wait: docs/sources.md).  For those the list records which contracts differ
and not by how much, so a routine whose stack use moves by a byte does not
fail the check; one that starts or stops differing still does.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness.machine import WAITING_FOR_KEY  # noqa: E402
from tools import contracts  # noqa: E402

KNOWN = REPO / "tests" / "answers-known.json"
LEFT = ("stack", "S", "RDCXROM")                # left by a ruling: recorded without figures
LEFT_TEXT = "differs; left by a ruling (docs/sources.md); the figures are this tool's output"
LAB_SP = "F0"                                   # "Entered with P = $24 and S = $F0"
RND = (0x4E, 0x4F)
HOLES = tuple(base + slot for base in (0x0478, 0x04F8, 0x0578, 0x05F8, 0x0678, 0x06F8, 0x0778, 0x07F8)
              for slot in range(8))
ITEM = re.compile(r"\$([0-9A-F]{2,4})(?: \([^)]*\))? \$([0-9A-F]{2})>\$([0-9A-F]{2})(?: \(\d+ writes\))?$")
TEXT_ROWS = re.compile(r"rows (\d+)-(\d+) all 40 columns: \$([0-9A-F]{2})(?: \(.*\))?$")
TEXT_ROW = re.compile(r"row (\d+) columns? (\d+)(?:-(\d+))?: (.*)$")
TEXT_VALUE = re.compile(r"(?:'(.*)' \(normal video\)|(\$[0-9A-F]{2}(?:/\$[0-9A-F]{2})*))(?: \(was [^)]*\))?$")
CELL = {0x0400 + (row & 7) * 0x80 + (row >> 3) * 0x28 + col: (row, col) for row in range(24) for col in range(40)}
AT = {v: k for k, v in CELL.items()}
SPACE = re.compile(r"the stack page below the return address as working space: \$(01[0-9A-F]{2})-\$(01[0-9A-F]{2})\.?$")
SWITCHES = {"RDTEXT": "text", "RDMIXED": "mixed", "RDPAGE2": "page2", "RDHIRES": "hires", "RD80COL": "store80",
            "RD80VID": "col80", "RDALTCHAR": "altchar", "RDRAMRD": "ramrd", "RDRAMWRT": "ramwrt",
            "RDCXROM": "intcxrom", "RDC3ROM": "slotc3rom", "RDALTZP": "altzp", "RDLCRAM": "lc_read_ram",
            "RDLCBNK2": "lc_bank2"}


@dataclass
class Stated:
    """What a contract's answers state, as far as the template gives it."""
    writes: dict[int, tuple[int, int]] | None = None    # addr -> (before, after); None: prose, not compared
    cells: dict[int, int] | None = None                 # text page 1: addr -> the code there; None: prose
    stack: int | None = None                            # bytes used below the return address
    s_waiting: int | None = None
    switches: dict[str, int] = field(default_factory=dict)
    cycles: int | None = None


def parse_writes(answer: str) -> dict[int, tuple[int, int]] | None:
    """The 'zero page:' and 'page 2/3:' sections of a template answer, or
    None when any item of them is not in the template's form."""
    if not answer.startswith("zero page:"):
        return None
    out = {}
    for section in answer.split(";"):
        head, _, body = section.strip().partition(":")
        if head not in ("zero page", "page 2/3"):
            continue
        body = body.strip().rstrip(".")
        if body == "none":
            continue
        for item in body.split(", "):
            m = ITEM.match(item.strip())
            if not m:
                return None
            out[int(m.group(1), 16)] = (int(m.group(2), 16), int(m.group(3), 16))
    return out


def split_outside(text: str) -> list[str]:
    """The parts between semicolons that are not inside quotes or brackets."""
    out, cur, depth, quoted = [], "", 0, False
    for ch in text:
        if ch == "'":
            quoted = not quoted
        elif not quoted and ch in "()":
            depth += 1 if ch == "(" else -1
        if ch == ";" and depth == 0 and not quoted:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()]


def parse_cells(answer: str) -> dict[int, int] | None:
    """The 'text page 1:' section of a template answer: the screen code each
    cell it names ends with, or None when any part is not in the template's
    form."""
    start = answer.find("text page 1:")
    if start < 0:
        return None
    body = answer[start + len("text page 1:"):]
    end = body.find("; the stack page below the return address")
    body = (body if end < 0 else body[:end]).strip().rstrip(".")
    out = {}
    if body == "none":
        return out
    for part in split_outside(body):
        m = TEXT_ROWS.match(part)
        if m:
            for row in range(int(m.group(1)), int(m.group(2)) + 1):
                out.update({AT[row, col]: int(m.group(3), 16) for col in range(40)})
            continue
        m = TEXT_ROW.match(part)
        v = m and TEXT_VALUE.match(m.group(4))
        if not v:
            return None
        row, first = int(m.group(1)), int(m.group(2))
        last = int(m.group(3)) if m.group(3) else first
        if v.group(1) is not None:
            codes = [ord(ch) | 0x80 for ch in v.group(1)]
        else:
            codes = [int(x[1:], 16) for x in v.group(2).split("/")]
        if len(codes) == 1:
            codes *= last - first + 1
        if len(codes) != last - first + 1 or row > 23 or last > 39:
            return None
        out.update({AT[row, first + i]: code for i, code in enumerate(codes)})
    return out


def stated(c: dict) -> Stated | None:
    """None for a contract that is not a per-entry call with such answers."""
    answers = (c.get("reference") or {}).get("answers") or {}
    if "entry" not in c or c.get("mode") in ("basic", "boot"):
        return None
    s = Stated()
    found = False
    for a in answers.values():
        a = a.strip()
        if a.startswith("zero page:"):
            found = True
            s.writes = parse_writes(a)
            s.cells = parse_cells(a)
            m = SPACE.search(a)
            if m:
                s.stack = int(m.group(2), 16) - int(m.group(1), 16) + 1
        m = re.search(r"\bS \$([0-9A-F]{2}) when waiting", a)
        if m:
            s.s_waiting = int(m.group(1), 16)
        if "After: RDTEXT" in a:
            s.switches = {k: int(v) for k, v in re.findall(r"\b(RD[A-Z0-9]+) ([01])\b", a.split("After:")[-1])}
        m = re.fullmatch(r"(\d+) cycles\.?", a)
        if m:
            s.cycles = int(m.group(1))
    return s if found else None


@dataclass
class Seen:
    """One run of a contract's setup on the build."""
    before: bytes
    after: bytes
    written: set[int]              # main memory below $0800
    stack: int                     # bytes used below the return address
    waiting: bool
    s: int
    switches: dict[str, int]
    cycles: int


def run(c: dict, st: Stated) -> Seen:
    c = copy.deepcopy(c)
    setup = c.setdefault("setup", {})
    setup.setdefault("sp", LAB_SP)
    m = contracts.prepare(c)
    given = set()
    for addr, data in setup.get("mem", {}).items():
        given.update(range(contracts.hx(addr), contracts.hx(addr) + len(bytes.fromhex(data))))
    for addr, (old, _) in (st.writes or {}).items():
        # the lab's value before the call: its machine had run its own
        # start-up, which left zero page as this harness's fill does not
        if addr not in given and addr not in RND and not 0x0100 <= addr < 0x0200:
            m.poke(addr, old)
    before = bytes(m.peek(0, 0x0800))
    r, _, sp0 = contracts.execute(m, c)
    ret = 0x0100 + sp0 - 1                       # the return address is at ret and ret + 1
    written = {k & 0xFFFF for k in m.bus.writes if k >> 16 == 0 and (k & 0xFFFF) < 0x0800}
    low = min((a for a in written if 0x0100 <= a < ret), default=ret)
    return Seen(before, bytes(m.peek(0, 0x0800)), written, ret - low, r.outcome == WAITING_FOR_KEY, m.cpu.sp,
                {name: int(bool(getattr(m.bus.sw, attr))) for name, attr in SWITCHES.items()}, r.cycles)


def span(cols: list[int]) -> str:
    whole = cols == list(range(cols[0], cols[-1] + 1))
    return (f"{cols[0]}-{cols[-1]}" if len(cols) > 1 else str(cols[0])) if whole else ",".join(map(str, cols))


def shown(codes) -> str:
    """Screen codes as the answers show them: normal-video text in quotes,
    anything else as hex."""
    codes = list(codes)
    if all(0xA0 <= c <= 0xDF for c in codes):
        return "'" + "".join(chr(c & 0x7F) for c in codes) + "'"
    return "/".join(f"${c:02X}" for c in codes)


def compare(st: Stated, seen: Seen) -> dict[str, str]:
    """The differences of one contract: what differs -> reference and here."""
    out = {}
    if st.writes is not None:
        for addr, (_, new) in sorted(st.writes.items()):
            if addr in RND or 0x0100 <= addr < 0x0200:
                continue
            if seen.after[addr] != new:
                out[f"value ${addr:04X}"] = f"reference ${new:02X}, here ${seen.after[addr]:02X}"
        for addr in sorted(seen.written):
            ours = addr < 0x0100 or 0x0200 <= addr < 0x0400 or addr in HOLES
            if ours and addr not in st.writes and addr not in RND and seen.before[addr] != seen.after[addr]:
                out[f"extra ${addr:04X}"] = f"not written by the reference, here ${seen.before[addr]:02X}>${seen.after[addr]:02X}"
    if st.cells is not None:
        wrong, extra = {}, {}
        for addr, (row, col) in CELL.items():
            if addr in st.cells:
                if seen.after[addr] != st.cells[addr]:
                    wrong.setdefault(row, [])
            elif seen.before[addr] != seen.after[addr]:
                extra.setdefault(row, []).append(col)
        for row in wrong:
            cols = sorted(c for (r, c) in (CELL[a] for a in st.cells) if r == row)
            out[f"text row {row}"] = (f"columns {span(cols)}: reference {shown(st.cells[AT[row, c]] for c in cols)}, "
                                      f"here {shown(seen.after[AT[row, c]] for c in cols)}")
        for row, cols in extra.items():
            out[f"extra text row {row}"] = (f"columns {span(cols)}: not written by the reference, "
                                            f"here {shown(seen.after[AT[row, c]] for c in cols)}")
    if st.stack is not None and st.stack != seen.stack:
        out["stack"] = f"reference {st.stack} bytes, here {seen.stack}"
    if st.s_waiting is not None and seen.waiting and st.s_waiting != seen.s:
        out["S"] = f"reference ${st.s_waiting:02X} when waiting, here ${seen.s:02X}"
    for name, want in st.switches.items():
        if name in seen.switches and seen.switches[name] != want:
            out[name] = f"reference {want}, here {seen.switches[name]}"
    return out


def survey(paths=None) -> tuple[dict[str, dict[str, str]], dict[str, tuple[int, int]], list[str]]:
    """(differences by contract, cycles by contract (reference, here), the
    contracts whose answers list writes in prose and were not compared there)."""
    diffs, cycles, prose = {}, {}, []
    for p in sorted(paths or contracts.CONTRACTS.glob("*.json")):
        c = json.loads(Path(p).read_text())
        st = stated(c)
        if st is None:
            continue
        seen = run(c, st)
        if st.writes is None or st.cells is None:
            prose.append(c["id"])
        d = compare(st, seen)
        if d:
            diffs[c["id"]] = d
        if st.cycles is not None:
            cycles[c["id"]] = (st.cycles, seen.cycles)
    return diffs, cycles, prose


def recorded(diffs: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """The differences as the list records them: the kinds left by a ruling
    without their figures."""
    return {i: {k: (LEFT_TEXT if k in LEFT else v) for k, v in kinds.items()} for i, kinds in diffs.items()}


def against(known: dict, now: dict) -> list[str]:
    """What the recorded list and this build's differences disagree on."""
    flat = lambda d: {(i, k): v for i, kinds in d.items() for k, v in kinds.items()}   # noqa: E731
    was, cur = flat(known), flat(now)
    out = []
    for key in sorted(set(cur) - set(was)):
        out.append(f"new: {key[0]} {key[1]}: {cur[key]}")
    for key in sorted(set(was) - set(cur)):
        out.append(f"gone (matched now?): {key[0]} {key[1]}: was {was[key]}")
    for key in sorted(set(was) & set(cur)):
        if was[key] != cur[key]:
            out.append(f"changed: {key[0]} {key[1]}: was {was[key]}; now {cur[key]}")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cycles", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--update", action="store_true")
    args = ap.parse_args()
    diffs, cycles, prose = survey()
    if args.cycles:
        for i, (ref, here) in cycles.items():
            print(f"answers: {i:<34} reference {ref:>9}  here {here:>9}  {'=' if ref == here else ''}")
        return 0
    if args.update:
        KNOWN.write_text(json.dumps(recorded(diffs), indent=1, sort_keys=True) + "\n")
        print(f"answers: recorded {sum(map(len, diffs.values()))} differences in {len(diffs)} contracts")
        return 0
    for i, kinds in diffs.items():
        for k, v in kinds.items():
            print(f"answers: {i:<34} {k:<12} {v}")
    n = sum(map(len, diffs.values()))
    print(f"answers: {n} differences in {len(diffs)} contracts; "
          f"{len(prose)} with writes or cells in prose, not compared there ({', '.join(prose) or 'none'})")
    if args.check:
        bad = against(json.loads(KNOWN.read_text()) if KNOWN.exists() else {}, recorded(diffs))
        for line in bad:
            print("answers:", line)
        print("answers: VERDICT", "FAIL: not the recorded list (docs/sources.md, then --update)" if bad else "PASS")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
