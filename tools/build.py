#!/usr/bin/env python3
"""build.py -- generate, assemble, check and pack the OpenII ROM image.

  python3 tools/build.py [--target targets/iie-enhanced.json] [--out dist]

Steps, each of which fails the build rather than warning:
  1. generate build/asm/openii.s: ONE monotonic assembly from $C000 to $FFFF.
     Every fixed entry and code region is reached with `DS <addr>-*,<fill>`,
     which Merlin32 rejects when negative, so an overrun is an assembly error.
     Packed modules are cut into units and measured first; a jump entry whose
     target is in a unit gets the unit itself, placed so that the target falls
     on the entry, when it fits there (pin_units); the rest are packed into
     the gaps left (pack()).
  2. run Merlin32 (exit status is checked; it does return 1 on error).
  3. read the listing and check: every ABI entry sits at its declared address,
     and a jump entry is a JMP to its target or the target itself;
     every instruction is a 65C02 opcode of the right length (Merlin32's XC
     does NOT reject 65816 opcodes); no code in the I/O hole; the vectors name
     ROM code; the image's bytes agree with the listing's.
  4. pack: exactly 16384 bytes, split into CD and EF halves, refuse a
     candidate whose CRC32 equals a reference ROM's (no hash spoofing).
  5. write dist/: the image, the halves, a symbol map, an ABI equate file,
     SHA256SUMS and build-manifest.json.  No timestamps anywhere.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import os
import platform
import shutil
import subprocess
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness import listing as listing_mod  # noqa: E402
from harness.cpu65c02 import instruction_sizes  # noqa: E402
from harness import opcodes  # noqa: E402

MERLIN = os.environ.get("MERLIN32", "merlin32")


class BuildError(Exception):
    pass


def h(v: str | int) -> int:
    return v if isinstance(v, int) else int(v, 16)


def load_json(p: Path) -> dict:
    with open(p) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 1. generate
@dataclass
class Unit:
    """A piece of a packed module: placed wherever it fits (see pack())."""
    name: str               # PACK_<module>_<n>: the label generated before it
    module: str
    path: Path              # the unit's text, written under asm_dir/units/
    size: int = 0
    pack: int = 0           # index into packs(target)
    data_only: bool = False # no code: nothing branches out of it, so a
                            # source-order pack may put it anywhere
    first: str = ""         # the global label it begins with
    pinned: str = ""        # the jump entry it is placed for (pin_units)
    base: int = 0           # where pin_units put it
    labels: dict = None     # global label -> offset in the unit (measured)
    covers: list = None     # the jump entries it stands in for (pin_units)
    samepage: list = None   # (from, to) global labels that must share a page
                            # (`*@samepage FROM TO`: a loop whose branch back
                            # would cost a cycle a turn across a page)
    at: int = None          # `*@at $ADDR`: the unit starts at this address
                            # (pin_at): code a fixed byte branches to that is
                            # not an entry of its own


def packs(target: dict) -> list[dict]:
    """The target's packs, in placement order.  Each: spans (filled in the
    order given), modules, order ('size': largest first, first fit; 'source':
    in source order, each unit after the last, moving to the next gap only
    when a unit does not fit, so that code which branches to its neighbour
    stays beside it)."""
    p = target.get("pack") or []
    return p if isinstance(p, list) else [p]


def split_units(target: dict, asm_dir: Path) -> list[Unit]:
    """Cut each packed module at its `*@unit` lines.  A unit must begin with a
    global label (a :local would resolve in the previous unit's scope) and
    must not run off its end: check_units() enforces the second after
    assembly."""
    if not packs(target):
        return []
    udir = asm_dir / "units"
    if udir.exists():
        shutil.rmtree(udir)
    udir.mkdir(parents=True)
    units = []
    for pk, mod in ((i, m) for i, pk in enumerate(packs(target)) for m in pk["modules"]):
        chunks, cur = [], []
        for line in (REPO / mod).read_text().splitlines():
            if line.startswith("*@unit"):
                if any(x.strip() and not x.lstrip().startswith(("*", ";")) for x in cur):
                    chunks.append(cur)
                cur = []
                continue
            cur.append(line)
        if any(x.strip() and not x.lstrip().startswith(("*", ";")) for x in cur):
            chunks.append(cur)
        stem = Path(mod).stem.upper()
        for i, chunk in enumerate(chunks):
            first = next(x for x in chunk if x.strip() and not x.lstrip().startswith(("*", ";")))
            if not re.match(r"^[A-Za-z_]", first):
                raise BuildError(f"{mod}: unit {i} must start with a global label, starts {first.strip()!r}")
            last = [x for x in chunk if x.strip() and not x.lstrip().startswith(("*", ";"))][-1]
            if re.match(r"^[A-Za-z_:]\w*\s*(;.*)?$", last):
                raise BuildError(f"{mod}: unit {i} ends with the bare label {last.strip()!r}: it would name "
                                 f"whatever the packer places next (merge it with the unit that follows)")
            u = Unit(f"PACK_{stem}_{i}", mod, udir / f"{stem.lower()}_{i}.s", pack=pk)
            u.samepage = [tuple(x.split()[1:3]) for x in chunk if x.startswith("*@samepage")]
            for pair in u.samepage:
                if len(pair) != 2:
                    raise BuildError(f"{mod}: unit {i}: `*@samepage FROM TO` names two labels")
            ats = [x.split()[1:] for x in chunk if x.startswith("*@at")]
            if ats:
                if len(ats) > 1 or len(ats[0]) < 1 or not re.match(r"^\$[0-9A-Fa-f]{4}$", ats[0][0]):
                    raise BuildError(f"{mod}: unit {i}: one `*@at $ADDR` (four hex digits)")
                u.at = h(ats[0][0][1:])
            if not re.match(r"^\S+\s+(EQU|=)\b", first, re.I):
                u.first = first.split()[0]
            u.path.write_text(f"* unit {i} of {mod} (generated by tools/build.py)\n" + "\n".join(chunk) + "\n")
            units.append(u)
    return units


def free_gaps(spans: list[tuple[int, int]], occupied: set[int]) -> list[tuple[int, int]]:
    gaps = []
    for lo, hi in spans:
        a = lo
        while a <= hi:
            if a in occupied:
                a += 1
                continue
            b = a
            while b + 1 <= hi and b + 1 not in occupied:
                b += 1
            gaps.append((a, b))
            a = b + 1
    return gaps


def pack_in_order(units: list[Unit], gaps: list[tuple[int, int]]) -> dict[int, list[Unit]]:
    """Source order: each unit directly after the previous one; when it does
    not fit in what is left of the gap, the next gap that holds it.  Units
    that are only data are not code's neighbours: they are set aside and go,
    largest first, into the holes the code leaves."""
    room = [[lo, hi] for lo, hi in gaps]
    placed: dict[int, list[Unit]] = {}
    gi, key = 0, None
    for u in (u for u in units if not u.data_only):
        while gi < len(room) and room[gi][1] - room[gi][0] + 1 < u.size:
            gi, key = gi + 1, None
        if gi == len(room):
            raise BuildError(f"packed unit {u.name} ({u.module}, {u.size} bytes) fits no gap after "
                             f"the units before it (source-order pack)")
        if key is None:
            key = room[gi][0]
        placed.setdefault(key, []).append(u)
        room[gi][0] += u.size
    holes = [(lo, hi) for lo, hi in room if lo <= hi]
    for addr, us in pack([u for u in units if u.data_only], holes).items():
        placed.setdefault(addr, []).extend(us)
    return placed


def pin_units(target: dict, entries: list[dict], units: list[Unit], occupied: set[int]) -> dict[str, Unit]:
    """Jump entries whose target is a label in a packed unit: the unit itself
    goes where the target falls on the entry's address, in place of the JMP,
    when it fits there (within its pack's spans, over free bytes only).  Any
    other jump entry whose target then also falls on its own address needs
    no JMP either (it is "covered").  That saves three bytes an entry and
    takes the unit out of the packing.  Entries are tried in address order.
    `occupied` (which holds the JMPs' bytes) is updated.  A unit's labels
    are `labels` (offsets), or else just `first` at 0.  Returns entry name ->
    unit, the covered entries included; check_image() then checks that each
    target did land on its entry.  An entry less than three bytes before the
    next has no JMP in pass 1 (generate_master), so it frees no bytes."""
    at = sorted(h(x["addr"]) for x in entries)
    has_jmp = {a for i, a in enumerate(at) if (at[i + 1] if i + 1 < len(at) else 0x10000) - a >= 3}
    spans = {i: [(h(sp["start"]), h(sp["end"])) for sp in pk["spans"]] for i, pk in enumerate(packs(target))}
    where: dict[str, tuple[Unit, int]] = {}
    for u in units:
        if u.data_only:
            continue
        for lbl, off in (u.labels or ({u.first: 0} if u.first else {})).items():
            where.setdefault(lbl, (u, off))
    jumps = sorted((e for e in entries if e["impl"] == "jump"), key=lambda e: h(e["addr"]))
    tgt = lambda e: e.get("target", e["name"] + "_I")  # noqa: E731
    pinned: dict[str, Unit] = {}
    for e in jumps:
        if e["name"] in pinned or tgt(e) not in where:
            continue
        u, off = where[tgt(e)]
        if u.pinned:
            continue
        base = h(e["addr"]) - off
        if not any(lo <= base and base + u.size - 1 <= hi for lo, hi in spans.get(u.pack, [])):
            continue
        room = set(range(base, base + u.size))
        covered = [x for x in jumps if x["name"] not in pinned and where.get(tgt(x), (None, 0))[0] is u
                   and base + where[tgt(x)][1] == h(x["addr"])]
        jmps = {a for x in covered if h(x["addr"]) in has_jmp for a in range(h(x["addr"]), h(x["addr"]) + 3)}
        if (room - jmps) & occupied:
            continue
        occupied.difference_update(jmps)
        occupied.update(room)
        u.pinned, u.base, u.covers = e["name"], base, [x["name"] for x in covered]
        for x in covered:
            pinned[x["name"]] = u
    return pinned


def pin_at(target: dict, units: list[Unit], occupied: set[int]) -> dict[int, list[Unit]]:
    """Units with `*@at $ADDR`: each placed at its address, which must lie in
    its pack's spans, over free bytes only; otherwise the build fails (unlike
    pin_units, there is no JMP to fall back on).  `occupied` is updated.
    Returns address -> [unit], as place_packs does."""
    spans = {i: [(h(sp["start"]), h(sp["end"])) for sp in pk["spans"]] for i, pk in enumerate(packs(target))}
    placed: dict[int, list[Unit]] = {}
    for u in (u for u in units if u.at is not None):
        room = set(range(u.at, u.at + u.size))
        if not any(lo <= u.at and u.at + u.size - 1 <= hi for lo, hi in spans.get(u.pack, [])):
            raise BuildError(f"{u.module}: unit {u.name} at ${u.at:04X} ({u.size} bytes) is outside its pack's spans")
        if room & occupied:
            raise BuildError(f"{u.module}: unit {u.name} at ${u.at:04X} ({u.size} bytes) overlaps "
                             f"${min(room & occupied):04X}, which is taken")
        occupied.update(room)
        u.pinned = "*@at"
        placed[u.at] = [u]
    return placed


def pin_symbols(syms: dict, units: list[Unit], entries: list[dict]) -> dict:
    """The listing's symbols, with the pinned entries' names: generate_master
    makes those EQUs, which the listing's symbols leave out."""
    at = {e["name"]: h(e["addr"]) for e in entries}
    for u in units:
        for n in u.covers or []:
            syms[n] = at[n]
    return syms


def place_packs(target: dict, units: list[Unit], occupied: set[int]) -> dict[int, list[Unit]]:
    """Each pack in turn, in the gaps its spans have left after the packs before it."""
    occupied = set(occupied)
    placed: dict[int, list[Unit]] = {}
    regions = [(h(r["start"]), h(r["end"]), r["name"]) for r in target["regions"]]
    for i, pk in enumerate(packs(target)):
        spans = [(h(sp["start"]), h(sp["end"])) for sp in pk["spans"]]
        for lo, hi in spans:
            for rlo, rhi, rname in regions:
                if lo <= rhi and rlo <= hi:
                    # a region's unused tail is fill, not free space
                    raise BuildError(f"pack {i} span ${lo:04X}-${hi:04X} overlaps region {rname}")
        mine = [u for u in units if u.pack == i]
        gaps = free_gaps(spans, occupied)
        order = pk.get("order", "size")
        if order == "size":
            got = pack(mine, gaps)
        elif order == "source":
            got = pack_in_order(mine, gaps)
        else:
            raise BuildError(f"pack {i}: unknown order {order!r}")
        got = keep_pages(got)
        for addr, us in got.items():
            if addr in placed:
                raise BuildError(f"two packs placed units at ${addr:04X}")
            placed[addr] = us
            occupied.update(range(addr, addr + sum(u.size for u in us)))
    return placed


def page_faults(addr: int, us: list[Unit]) -> list[str]:
    """The `*@samepage` pairs that a gap's units, laid end to end from addr,
    put on two pages."""
    out = []
    for u in us:
        for a, b in u.samepage or []:
            for lbl in (a, b):
                if lbl not in (u.labels or {}):
                    raise BuildError(f"{u.module}: *@samepage names {lbl}, not a global label of its unit")
            if (addr + u.labels[a]) >> 8 != (addr + u.labels[b]) >> 8:
                out.append(f"{a}-{b} at ${addr + u.labels[a]:04X}-${addr + u.labels[b]:04X} ({u.module})")
        addr += u.size
    return out


def keep_pages(placed: dict[int, list[Unit]]) -> dict[int, list[Unit]]:
    """Each gap whose units put a `*@samepage` pair on two pages gets them
    in another order: each unit that has such a pair is tried at each place
    in the gap, first to last, the first order that keeps every pair on one
    page wins.  The packers place by size alone; this keeps their choice of
    gap.  Refused when no order in the gap does it."""
    out = {}
    for addr, us in placed.items():
        if page_faults(addr, us):
            for u in [u for u in us if u.samepage]:
                rest = [x for x in us if x is not u]
                tries = [rest[:k] + [u] + rest[k:] for k in range(len(us))]
                us = next((o for o in tries if not page_faults(addr, o)), us)
                if not page_faults(addr, us):
                    break
            if page_faults(addr, us):
                raise BuildError("no order of the units at $%04X keeps on one page: %s"
                                 % (addr, "; ".join(page_faults(addr, us))))
        out[addr] = us
    return out


PACK_SEARCH_STEPS = 2_000_000


def pack(units: list[Unit], gaps: list[tuple[int, int]]) -> dict[int, list[Unit]]:
    """Best fit, largest unit first: each unit goes to the gap it leaves the
    least room in (the lowest such gap on a tie).  When that strands a unit
    (the room is there, but in pieces), pack_fill fills the gaps smallest
    first; if that strands one too, pack_tiers searches over the largest
    units and fills the rest; then pack_bins fills the gaps smallest first
    again, going back over its choices; and last a backtracking search over
    all the units in the same order (best fit tried first, one gap per
    distinct room left) finds a fit if there is one within
    PACK_SEARCH_STEPS.  Deterministic each way."""
    order = sorted(units, key=lambda u: (-u.size, u.name))
    room = [[lo, hi, lo] for lo, hi in gaps]          # next free, end, gap start
    placed: dict[int, list[Unit]] = {}
    for u in order:
        fits = [g for g in room if g[1] - g[0] + 1 >= u.size]
        if not fits:
            got = pack_fill(order, gaps)
            if got is None:
                got = pack_tiers(order, gaps)
            if got is None:
                got = pack_bins(order, gaps)
            if got is None:
                got = pack_search(order, gaps)
            if got is not None:
                return got
            free = sum(g[1] - g[0] + 1 for g in room)
            raise BuildError(f"packed unit {u.name} ({u.module}, {u.size} bytes) fits no gap; "
                             f"largest gap left {max((g[1] - g[0] + 1 for g in room), default=0)}, {free} free in all")
        g = min(fits, key=lambda g: (g[1] - g[0] + 1, g[2]))
        placed.setdefault(g[2], []).append(u)
        g[0] += u.size
    return placed


def pack_fill(order: list[Unit], gaps: list[tuple[int, int]]) -> dict[int, list[Unit]] | None:
    """pack()'s first fallback: the gaps smallest first, each filled as full
    as the units still unplaced allow (a subset sum; among equal sums, the
    first found taking units in `order`).  Fixed entries leave many small
    gaps, and best fit, largest first, leaves the small units that could
    have filled them stranded (2026-12-12: pack 0 with $FB33-$FB36, where
    the search found nothing in 20M steps).  None when a unit is left over.
    A unit of no bytes goes with the first units placed: it adds to no sum."""
    left = [u for u in order if u.size]
    empty = [u for u in order if not u.size]
    placed: dict[int, list[Unit]] = {}
    for lo, hi in sorted(gaps, key=lambda g: (g[1] - g[0], g[0])):
        cap = hi - lo + 1
        sums: dict[int, tuple[int, ...]] = {0: ()}
        for i, u in enumerate(left):
            for got in sorted(sums, reverse=True):
                t = got + u.size
                if t <= cap and t not in sums:
                    sums[t] = sums[got] + (i,)
        best = sums[max(sums)]
        if best:
            placed[lo] = [left[i] for i in best]
            left = [u for i, u in enumerate(left) if i not in best]
    if left:
        return None
    if empty:
        first = min(placed) if placed else min(lo for lo, _ in gaps)
        placed[first] = empty + placed.get(first, [])
    return placed


PACK_TIER_FILLS = 2_000
PACK_TIER_STEPS = 200_000


def pack_tiers(order: list[Unit], gaps: list[tuple[int, int]]) -> dict[int, list[Unit]] | None:
    """pack()'s second fallback: the largest units by depth-first search
    (best fit tried first, one gap per distinct room left), and for each
    complete choice the smaller units by pack_fill in what the large ones
    left.  The large tier is the 4 largest, then 8, 16 and so on while some
    are left for pack_fill.  All tiers together stop after PACK_TIER_FILLS
    complete choices or PACK_TIER_STEPS placements (about two seconds), so
    a build that cannot pack is still told so soon.
    pack_fill alone lets the small gaps take the units a large gap needed
    beside its large unit, and pack_search alone spends its steps on the
    small units (2026-12-13: pack 1 with 65 gaps, 86 units and 57 bytes to
    spare, which neither packs and this does at its 19th choice:
    tests/unit/test_build.py has the sizes)."""
    units = [u for u in order if u.size]
    empty = [u for u in order if not u.size]
    fills = steps = 0
    k = 4
    while k < len(units):
        big, small = units[:k], units[k:]
        k *= 2
        after = [0] * (len(big) + 1)                 # bytes of large units still to place
        for i in range(len(big) - 1, -1, -1):
            after[i] = after[i + 1] + big[i].size
        small_total = sum(u.size for u in small)
        smallest = small[-1].size
        left = [hi - lo + 1 for lo, hi in gaps]
        choice: list[int] = []
        found: dict[int, list[Unit]] | None = None

        def place(i: int) -> bool:
            nonlocal fills, steps, found
            if i == len(big):
                fills += 1
                rest = [(hi - left[g] + 1, hi) for g, (lo, hi) in enumerate(gaps) if left[g]]
                got = pack_fill(small, rest)
                if got is None:
                    return False
                found = {}
                for u, g in zip(big, choice):
                    found.setdefault(gaps[g][0], []).append(u)
                for g, (lo, hi) in enumerate(gaps):
                    found.setdefault(lo, []).extend(got.get(hi - left[g] + 1, []))
                found = {lo: us for lo, us in found.items() if us}
                return True
            size, tried = big[i].size, set()
            for g in sorted(range(len(left)), key=lambda g: (left[g], gaps[g][0])):
                if left[g] < size or left[g] in tried:
                    continue
                if fills >= PACK_TIER_FILLS or steps >= PACK_TIER_STEPS:
                    return False
                steps += 1
                tried.add(left[g])
                left[g] -= size
                choice.append(g)
                # room too small for any small unit is lost: enough must remain
                usable = sum(x for x in left if x >= smallest)
                if usable - after[i + 1] >= small_total and place(i + 1):
                    return True
                choice.pop()
                left[g] += size
            return False

        if place(0):
            assert found is not None
            if empty:
                first = min(found)
                found[first] = empty + found[first]
            return found
        if fills >= PACK_TIER_FILLS or steps >= PACK_TIER_STEPS:
            break
    return None


PACK_BIN_STEPS = 500_000


def pack_bins(order: list[Unit], gaps: list[tuple[int, int]]) -> dict[int, list[Unit]] | None:
    """pack()'s third fallback: the gaps smallest first, each given a set of
    the units still unplaced, the fullest sets first, that leaves unused no
    more of it than the bytes still to spare; when the later gaps cannot
    take the rest, the next set is tried.  Sets of the same sizes count
    once, and a gap reached again with the same sizes left is not searched
    again.  None when there is no fit, or after PACK_BIN_STEPS choices.
    pack_fill makes the same first choices and never goes back on one;
    pack_tiers and pack_search choose a gap for each unit and spend their
    budgets when many small gaps must each come out nearly full
    (2026-12-18: pack 0 with 36 gaps, 41 units and 32 bytes to spare, 19
    of them in gaps no unit fits, which none of the three packs:
    tests/unit/test_build.py has the sizes)."""
    units = [u for u in order if u.size]
    empty = [u for u in order if not u.size]
    bins = sorted(gaps, key=lambda g: (g[1] - g[0], g[0]))
    caps = [hi - lo + 1 for lo, hi in bins]
    sizes = tuple(u.size for u in units)                 # (largest first)
    dead: set[tuple[int, tuple[int, ...]]] = set()
    steps = 0

    def fill(b: int, left: tuple[int, ...], spare: int) -> list[tuple[int, ...]] | None:
        """The sizes for each gap from b on, or None."""
        if not left:
            return []
        if b == len(caps) or (b, left) in dead:
            return None
        after = [0] * (len(left) + 1)                    # the sizes from i on, summed
        for i in range(len(left) - 1, -1, -1):
            after[i] = after[i + 1] + left[i]

        def choose(i: int, room: int, chosen: list[int]) -> list[tuple[int, ...]] | None:
            nonlocal steps
            steps += 1
            if steps > PACK_BIN_STEPS:
                return None
            prev = 0
            for j in range(i, len(left)):
                if room - after[j] > spare:              # all of the rest would leave too much
                    break
                s = left[j]
                if s == prev or s > room:
                    continue
                prev = s
                chosen.append(j)
                got = choose(j + 1, room - s, chosen)
                if got is not None:
                    return got
                chosen.pop()
            if room <= spare:
                rest = fill(b + 1, tuple(s for k, s in enumerate(left) if k not in chosen), spare - room)
                if rest is not None:
                    return [tuple(left[k] for k in chosen)] + rest
            return None

        got = choose(0, caps[b], [])
        if got is None and steps <= PACK_BIN_STEPS:
            dead.add((b, left))
        return got

    spare = sum(caps) - sum(sizes)
    if spare < 0:
        return None
    limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(limit, 2 * (len(units) + len(caps)) + 100))
    try:
        got = fill(0, sizes, spare)
    finally:
        sys.setrecursionlimit(limit)
    if got is None:
        return None
    placed: dict[int, list[Unit]] = {}
    for (lo, _), took in zip(bins, got):
        for size in took:
            u = next(u for u in units if u.size == size)
            units.remove(u)
            placed.setdefault(lo, []).append(u)
    if empty:
        first = min(placed) if placed else min(lo for lo, _ in gaps)
        placed[first] = empty + placed.get(first, [])
    return placed


def pack_search(order: list[Unit], gaps: list[tuple[int, int]]) -> dict[int, list[Unit]] | None:
    """pack()'s fallback: depth-first, units in `order`; None if no fit is
    found within PACK_SEARCH_STEPS."""
    left = [hi - lo + 1 for lo, hi in gaps]
    choice: list[int] = []
    steps = 0

    def place(i: int) -> bool:
        nonlocal steps
        steps += 1
        if steps > PACK_SEARCH_STEPS:
            return False
        if i == len(order):
            return True
        size, tried = order[i].size, set()
        for k in sorted(range(len(left)), key=lambda k: (left[k], gaps[k][0])):
            if left[k] < size or left[k] in tried:
                continue
            tried.add(left[k])
            left[k] -= size
            choice.append(k)
            if place(i + 1):
                return True
            choice.pop()
            left[k] += size
        return False

    limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(limit, len(order) + 100))
    try:
        if not place(0):
            return None
    finally:
        sys.setrecursionlimit(limit)
    placed: dict[int, list[Unit]] = {}
    for u, k in zip(order, choice):
        placed.setdefault(gaps[k][0], []).append(u)
    return placed


def generate_master(target: dict, entries: list[dict], asm_dir: Path,
                    placed: dict[int, list[Unit]] | None = None, measure: list[Unit] | None = None,
                    pinned: dict[str, Unit] | None = None) -> str:
    img = target["image"]
    base = h(img["base"])
    end = base + img["size"]
    fill = h(img["fill"])
    # Merlin32 resolves ../ from the REAL directory, so both ends are resolved
    # (macOS temp dirs live behind a /var -> /private/var symlink).
    real = Path(asm_dir).resolve()
    rel = lambda p: os.path.relpath((REPO / p).resolve(), real)  # noqa: E731

    items = []  # (addr, sort_key, lines)
    for region in target["regions"]:
        start, rend = h(region["start"]), h(region["end"])
        for e in entries:
            if start <= h(e["addr"]) <= rend:
                raise BuildError(f"entry {e['name']} ${e['addr']} lies inside region {region['name']}")
        lines = [f"REGION_{region['name']}"]
        lines += [f"            PUT   {rel(m)}" for m in region["modules"]]
        lines.append(f"            DS    ${rend + 1:04X}-*,${fill:02X}   ; region {region['name']} ends")
        items.append((start, 0, lines))

    pins = []
    addrs = sorted(h(x["addr"]) for x in entries)
    room = {a: (addrs[i + 1] if i + 1 < len(addrs) else 0x10000) - a for i, a in enumerate(addrs)}
    for e in entries:
        addr = h(e["addr"])
        name = e["name"]
        impl = e["impl"]
        if impl == "jump" and name in (pinned or {}):
            # The target's unit itself is here (pin_units): the entry's name
            # is its address, and check_image() checks the target is too.
            pins.append(f"{name:<11} EQU   ${addr:04X}")
            u = pinned[name]
            if u.pinned == name:
                items.append((u.base, 1, [u.name, f"            PUT   units/{u.path.name}"]))
            continue
        elif impl == "jump" and measure and room[addr] < 3:
            # Pass 1: no room for a JMP before the next entry, so only
            # pin_units can serve it; if it does not, pass 2's JMP overruns.
            lines = [name]
        elif impl == "jump":
            lines = [f"{name:<11} JMP   {e.get('target', name + '_I')}"]
        elif impl == "inline":
            lines = [name, f"            PUT   {rel('src/entries/' + name + '.s')}"]
            nxt = e.get("falls_into")
            if nxt:
                after = next((x for x in entries if x["name"] == nxt), None)
                if after is None:
                    raise BuildError(f"entry {name} falls into unknown entry {nxt}")
                # Runs on into the next entry: it must end exactly there, or
                # the gap (fill = BRK) would sit between them.
                lines.append(f"            ERR   *-${after['addr']}   ; {name} must fall into {nxt}")
        elif impl == "stub":
            lines = [f"{name:<11} BRK", "            DB    $00"]
        elif impl == "totals":
            # One of the bytes that give a range its totals: $00 here, set by
            # apply_totals() once the image is checked.
            if not (e.get("approved") or {}).get("by"):
                raise BuildError(f"totals entry {name} has no recorded approval")
            lines = [f"{name:<11} HEX   00"]
        elif impl == "data":
            data = e.get("bytes")
            if data is not None and not (e.get("approved") or {}).get("by"):
                # Spec 6.F: identification bytes need a recorded review decision.
                raise BuildError(f"data entry {name} has bytes but no recorded approval")
            if data is None:
                # Not approved yet.  The fill byte is NOT a safe stand-in: $00
                # at $FBC0 claims a IIc (and crashes MAME's apple2ee).
                data = e.get("placeholder")
                if data is None:
                    raise BuildError(f"data entry {name} has neither approved bytes nor a placeholder")
            lines = [f"{name:<11} HEX   {data}"]
        else:
            raise BuildError(f"entry {name}: unknown impl {impl!r}")
        items.append((addr, 1, lines))

    for addr, us in (placed or {}).items():
        lines = []
        for u in us:
            lines += [u.name, f"            PUT   units/{u.path.name}"]
        items.append((addr, 0, lines))

    vec = target["vectors"]
    items.append((0xFFFA, 2, [f"            DA    {vec['NMI']},{vec['RESET']},{vec['IRQ']}"]))

    items.sort(key=lambda t: (t[0], t[1]))
    out = [
        "* GENERATED by tools/build.py from targets/ and abi/ -- do not edit.",
        "            XC",
        f"            ORG   ${base:04X}",
        "            DSK   openii.bin",
    ]
    out += [f"            PUT   {rel(p)}" for p in target["includes"]]
    out += pins
    prev = None
    for addr, _, lines in items:
        if prev is not None and addr == prev:
            raise BuildError(f"two items at ${addr:04X}")
        out.append(f"            DS    ${addr:04X}-*,${fill:02X}")
        out += lines
        prev = addr
    if items[-1][0] + 6 != end:
        raise BuildError("vectors must end the image")
    if measure:
        # Pass 1 only: the units assembled out of the way, to learn their sizes.
        out.append("            ORG   $1000")
        for u in measure:
            out += [u.name, f"            PUT   units/{u.path.name}"]
        out.append("PACK_MEASURE_END")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# 2. assemble
def assemble(asm_dir: Path) -> tuple[bytes, str]:
    for stale in ("openii.bin", "openii.bin_Output.txt", "error_output.txt"):
        (asm_dir / stale).unlink(missing_ok=True)
    proc = subprocess.run([MERLIN, "-V", ".", "openii.s"], cwd=asm_dir,
                          capture_output=True, text=True)
    err = asm_dir / "error_output.txt"
    if proc.returncode != 0 or err.exists():
        errors = [ln.strip() for ln in proc.stdout.splitlines() if "[Error]" in ln]
        raise BuildError("merlin32 failed:\n  " + "\n  ".join(errors or [proc.stdout[-2000:]]))
    return (asm_dir / "openii.bin").read_bytes(), (asm_dir / "openii.bin_Output.txt").read_text(errors="replace")


# ---------------------------------------------------------------------------
# 3. check
_BYTES = re.compile(r";.*\bbytes\s+(\d+)\b")


def declared_low_ram(defs: Path | list[Path]) -> set[int]:
    """Addresses below $0400 that the include files (src/defs.s, src/basic/zp.s)
    name, and the byte after each (pointers are two bytes).  An EQU whose
    comment says "bytes N" declares N bytes (a buffer, the FAC)."""
    out = set()
    for f in (defs if isinstance(defs, list) else [defs]):
        for ln in f.read_text().splitlines():
            parts = ln.split()
            if len(parts) >= 3 and parts[1] == "EQU" and parts[2].startswith("$"):
                v = int(parts[2][1:], 16)
                if v < 0x0400:
                    m = _BYTES.search(ln)
                    n = int(m.group(1)) if m else 2
                    out |= set(range(v, v + n))
    return out


_ENDS_UNIT = {0x60, 0x40, 0x4C, 0x6C, 0x7C, 0x80}     # RTS RTI JMP JMP() JMP(,X) BRA


def check_units(rows, syms: dict, units: list[Unit]) -> list[str]:
    """A unit is placed beside a fixed entry or fill: running off its end
    would execute whatever is there.  Its last row must be an unconditional
    transfer, or data."""
    errs = []
    for u in units:
        start = syms.get(u.name)
        if start is None:
            errs.append(f"unit {u.name} was not placed")
            continue
        if u.at is not None and start != u.at:
            errs.append(f"{u.module}: unit {u.name} is at ${start:04X}, not its `*@at` ${u.at:04X}")
        body = [r for r in rows if start <= r.addr < start + u.size and r.size and r.opcode != "DS"]
        if not body:
            continue
        last = max(body, key=lambda r: r.addr)
        if last.type == "Code" and last.obj and last.obj[0] not in _ENDS_UNIT:
            errs.append(f"{u.module}: unit {u.name} ends with {last.source.strip()!r}, which can run on "
                        "into whatever the packer put next: end it with RTS/JMP/BRA")
    return errs


_LOCAL_ON_GLOBAL = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s+[A-Za-z]{3}\s+([^;\s\"']*:[A-Za-z_])")
_LABEL = re.compile(r"^([:A-Za-z_][A-Za-z0-9_]*)(?:\s|$)")


def lint_sources(src: Path) -> list[str]:
    """Source shapes Merlin32 assembles wrongly without complaint.

    A global label and an instruction naming a :local on the same line: the
    local resolves in the PREVIOUS global's scope (`CMD_COLON BCC :mode`
    branched to the :mode of the routine above).  Put the label on its own line.

    A :local defined twice in one global's scope: every reference takes the
    first (BRK80's copy loop branched back to the handler's start).  A
    global label of any kind (EQU too) starts a new scope here, so this can
    miss a duplicate but never refuses a sound file.
    """
    errs = []
    for f in sorted(src.rglob("*.s")):
        seen: dict[str, int] = {}
        for n, line in enumerate(f.read_text().splitlines(), 1):
            m = _LOCAL_ON_GLOBAL.match(line)
            if m:
                errs.append(f"{f.relative_to(src.parent)}:{n}: {m.group(1)} and a :local operand on one line "
                            "(Merlin32 resolves it in the previous label's scope): put the label on its own line")
            lab = _LABEL.match(line)
            if not lab:
                continue
            name = lab.group(1)
            if not name.startswith(":"):
                seen = {}
            elif name in seen:
                errs.append(f"{f.relative_to(src.parent)}:{n}: {name} defined twice in one scope (first at line "
                            f"{seen[name]}; Merlin32 sends every reference to the first): rename one")
            else:
                seen[name] = n
    return errs


PACK_DIRECTIVES = {"*@unit", "*@at", "*@samepage"}     # read only in a pack's modules (split_units)
DIRECTIVES = PACK_DIRECTIVES | {"*@nocross"}


def check_directives(src: Path, target: dict) -> list[str]:
    """A `*@` line the build would pass over without a word: a word it does
    not know (a typo), or a pack's directive in a module no pack takes,
    where nothing reads it (a `*@samepage` there keeps nothing on a page)."""
    pack_mods = {m for pk in packs(target) for m in pk["modules"]}
    errs = []
    for f in sorted(src.rglob("*.s")):
        rel = f.relative_to(src.parent).as_posix()
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if not line.startswith("*@"):
                continue
            word = line.split()[0]
            if word not in DIRECTIVES:
                errs.append(f"{rel}:{n}: {word} is not a build directive ({', '.join(sorted(DIRECTIVES))})")
            elif word in PACK_DIRECTIVES and rel not in pack_mods:
                errs.append(f"{rel}:{n}: {word} is read only in a pack's modules, and no pack takes {rel}"
                            + (": use `*@nocross FROM TO`" if word == "*@samepage" else ""))
    return errs


_BRANCHES = {0x10, 0x30, 0x50, 0x70, 0x90, 0xB0, 0xD0, 0xF0, 0x80}   # 65C02 relative branches, BRA too


def nocross_ranges(src: Path) -> list[tuple[str, str, str]]:
    """`*@nocross FROM TO` lines: (where, FROM, TO).  A loop counted in
    cycles (the cassette, HFILLC) where a taken branch onto another page
    would cost a cycle more.  Any source file; for a pack unit the packer
    is told with `*@samepage` instead, which this does not replace."""
    out = []
    for f in sorted(src.rglob("*.s")):
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if line.startswith("*@nocross"):
                out.append((f"{f.relative_to(src.parent)}:{n}", *(line.split()[1:3] + ["", ""])[:2]))
    return out


def check_nocross(rows, syms: dict, ranges: list[tuple[str, str, str]]) -> list[str]:
    """Each branch from FROM up to (not at) TO, global labels, must land on
    the page of the instruction after it."""
    errs = []
    for where, a, b in ranges:
        lo, hi = syms.get(a), syms.get(b)
        if lo is None or hi is None or lo >= hi:
            errs.append(f"{where}: `*@nocross {a} {b}` needs two global labels, the first lower")
            continue
        for r in rows:
            if r.type != "Code" or not r.obj or not lo <= r.addr < hi or r.obj[0] not in _BRANCHES:
                continue
            nxt = r.addr + 2
            to = (nxt + (r.obj[1] - 256 if r.obj[1] > 127 else r.obj[1])) & 0xFFFF
            if to >> 8 != nxt >> 8:
                errs.append(f"{r.file.lstrip('./')}:{r.file_line}: ${r.addr:04X} branches to ${to:04X}, "
                            f"across a page inside `*@nocross {a} {b}` ({where}): a cycle more when taken")
    return errs


def check_image(image: bytes, rows, syms: dict, target: dict, entries: list[dict],
                low_ram: set[int] | None = None) -> list[str]:
    errs = []
    img = target["image"]
    base = h(img["base"])
    fill = h(img["fill"])
    if len(image) != img["size"]:
        errs.append(f"image is {len(image)} bytes, want {img['size']}")
        return errs

    for e in entries:
        got = syms.get(e["name"])
        if got is None:
            errs.append(f"ABI entry {e['name']} missing from the listing")
        elif got != h(e["addr"]):
            errs.append(f"ABI entry {e['name']} at ${got:04X}, declared ${e['addr']}")

    # A jump entry is a JMP to its target, or (pin_units) the target itself.
    for e in entries:
        if e["impl"] != "jump" or syms.get(e["name"]) != h(e["addr"]):
            continue
        off, want = h(e["addr"]) - base, syms.get(e.get("target", e["name"] + "_I"))
        if want != h(e["addr"]) and list(image[off:off + 3]) != [0x4C, (want or 0) & 0xFF, (want or 0) >> 8]:
            errs.append(f"jump entry {e['name']} ${e['addr']} is neither JMP {e.get('target', e['name'] + '_I')} "
                        f"nor that routine")

    sizes = instruction_sizes()
    hole_lo, hole_hi = h(target["io_hole"]["start"]), h(target["io_hole"]["end"])
    for r in rows:
        if r.size == 0:
            continue
        off = r.addr - base
        chunk = image[off:off + r.size]
        if r.obj and list(chunk[:len(r.obj)]) != r.obj:
            errs.append(f"{r.file}:{r.file_line}: image bytes {chunk[:len(r.obj)].hex()} disagree with listing")
        if r.type == "Code":
            op = image[off]
            want = sizes.get(op)
            if want is None:
                errs.append(f"{r.file}:{r.file_line}: ${r.addr:04X} opcode ${op:02X} is not a 65C02 instruction: {r.source.strip()}")
            elif r.size != want and not (op == 0x00 and r.size == 1):
                errs.append(f"{r.file}:{r.file_line}: ${r.addr:04X} {r.size}-byte instruction, a 65C02 ${op:02X} is {want}")
            if hole_lo <= r.addr <= hole_hi:
                errs.append(f"{r.file}:{r.file_line}: code at ${r.addr:04X} is in the I/O hole")
            # Zero page and page 3 are shared with every program: firmware may
            # touch only what src/defs.s names (spec 5: no private scratch in
            # public workspace without a contract).  The stack page and the
            # input buffer page are firmware's by definition.
            if low_ram is not None and op in opcodes.OPCODES and r.size == opcodes.length(op):
                ea = opcodes.operand_address(op, image[off + 1:off + r.size])
                if ea is not None and ea < 0x0400 and not 0x0100 <= ea < 0x0300 and ea not in low_ram:
                    errs.append(f"{r.file}:{r.file_line}: ${r.addr:04X} uses ${ea:04X}, which src/defs.s does not declare")
        if r.opcode == "DS" and any(b != fill for b in chunk):
            errs.append(f"{r.file}:{r.file_line}: DS padding is not the fill byte ${fill:02X}")

    code_starts = {r.addr for r in rows if r.type == "Code" and r.size}
    for i, name in enumerate(("NMI", "RESET", "IRQ")):
        off = 0xFFFA + 2 * i - base
        v = image[off] | (image[off + 1] << 8)
        if v not in code_starts:
            errs.append(f"{name} vector ${v:04X} is not the start of an instruction")
        if syms.get(target["vectors"][name]) != v:
            errs.append(f"{name} vector ${v:04X} is not {target['vectors'][name]}")

    ref = target["reference"]
    for half, part in ((image[:0x2000], "cd"), (image[0x2000:], "ef")):
        crc = f"{zlib.crc32(half) & 0xFFFFFFFF:08x}"
        if crc == ref[part]["crc32"]:
            errs.append(f"{part.upper()} half has the reference ROM's CRC32 {crc}: refusing to emit it")
    return errs


def range_totals(image: bytes, base: int, lo: int, hi: int, skip=()) -> tuple[int, int]:
    """The sum modulo 256 and the exclusive-or of the image's bytes lo..hi-1,
    leaving out the addresses in skip."""
    s = x = 0
    for a in range(lo, hi):
        if a not in skip:
            b = image[a - base]
            s, x = (s + b) & 0xFF, x ^ b
    return s, x


def balance(image: bytes, base: int, spare: list[int], want_sum: int, want_xor: int,
            lo: int, hi: int) -> bytes | None:
    """The image with its three spare bytes set so that lo..hi-1 totals
    want_sum and want_xor; None when no setting of them does (a sum and an
    exclusive-or of the same bytes always agree in their low bit)."""
    if len(spare) != 3 or len(set(spare)) != 3 or not all(lo <= a < hi for a in spare):
        raise ValueError("three different spare addresses inside the range")
    s0, x0 = range_totals(image, base, lo, hi, tuple(spare))
    ds, dx = (want_sum - s0) & 0xFF, want_xor ^ x0
    for a in range(256):
        for b in range(256):
            c = (ds - a - b) & 0xFF
            if a ^ b ^ c == dx:
                out = bytearray(image)
                for addr, v in zip(spare, (a, b, c)):
                    out[addr - base] = v
                return bytes(out)
    return None


def apply_totals(image: bytes, base: int, entries: list[dict]) -> bytes:
    """The last step: a range whose totals a title tests (neon: $F800-$FFFF,
    basic.corpus.026) gets them from the bytes of its three totals entries,
    unused bytes set once everything else is in place.  Refuses entries that
    disagree, a count other than three, a byte that is not still $00, and a
    result without the totals asked for."""
    ts = [e for e in entries if e["impl"] == "totals"]
    if not ts:
        return image
    specs = {json.dumps(e.get("totals"), sort_keys=True) for e in ts}
    if len(specs) != 1:
        raise BuildError("totals entries disagree on the range or the totals: " + ", ".join(e["name"] for e in ts))
    t = ts[0]["totals"]
    lo, hi = (h(v) for v in t["range"].split("-"))
    want_sum, want_xor = h(t["sum"]), h(t["xor"])
    spare = [h(e["addr"]) for e in ts]
    if len(spare) != 3:
        raise BuildError(f"{len(spare)} totals entries: three are needed")
    if any(image[a - base] != 0 for a in spare):
        raise BuildError("a totals entry's byte is not $00 before it is set")
    try:
        out = balance(image, base, spare, want_sum, want_xor, lo, hi + 1)
    except ValueError as err:
        raise BuildError(f"totals entries: {err}") from None
    if out is None or range_totals(out, base, lo, hi + 1) != (want_sum, want_xor):
        raise BuildError(f"${lo:04X}-${hi:04X} cannot total ${want_sum:02X}/${want_xor:02X} with "
                         + ", ".join(f"${a:04X}" for a in spare))
    if [i for i in range(len(image)) if image[i] != out[i] and i + base not in spare]:
        raise BuildError("setting the totals changed a byte that is not a totals entry")
    return out


def check_standalone(image: bytes, rows, target: dict, entries: list[dict]) -> list[str]:
    """Code that must work with another program in $D000-$F7FF (the Monitor
    and display in $F800-$FFFF, the internal ROM) may not name an address
    there: no absolute operand, no address table word.  Fixed ABI entries
    are public addresses, whatever sits there (ctrl-B's $E000), so they are
    allowed (contract reset.f8only.001)."""
    sa = target.get("standalone")
    if not sa:
        return []
    base = h(target["image"]["base"])
    code = [tuple(h(x) for x in span.split("-")) for span in sa["code"]]
    lo, hi = (h(x) for x in sa["forbid"].split("-"))
    exempt = set(sa.get("exempt_modules", []))
    public = {h(e["addr"]) for e in entries}
    errs = []
    for r in rows:
        if not r.size or not any(a <= r.addr <= b for a, b in code):
            continue
        if any(r.file.endswith(m) for m in exempt):
            continue
        off = r.addr - base
        named = []
        if r.type == "Code":
            op = image[off]
            if op in opcodes.OPCODES and r.size == opcodes.length(op) and r.size == 3:
                ea = opcodes.operand_address(op, image[off + 1:off + 3])
                if ea is not None:
                    named.append(ea)
        elif r.opcode and r.opcode.upper() == "DA":
            named += [image[off + i] | image[off + i + 1] << 8 for i in range(0, r.size - 1, 2)]
        for ea in named:
            if lo <= ea <= hi and ea not in public:
                errs.append(f"{r.file}:{r.file_line}: ${r.addr:04X} names ${ea:04X}, in "
                            f"${lo:04X}-${hi:04X}, which this code must not depend on: {r.source.strip()}")
    return errs


# ---------------------------------------------------------------------------
# 5. outputs
def tool_identity() -> dict:
    path = shutil.which(MERLIN)
    out = subprocess.run([MERLIN], capture_output=True, text=True).stdout
    version = next((ln.strip() for ln in out.splitlines() if ln.lower().startswith("merlin32")), "unknown")
    sha = hashlib.sha256(Path(path).read_bytes()).hexdigest() if path else None
    return {"merlin32": {"version": version, "sha256": sha},
            "python": platform.python_version()}


def source_digest(paths: list[Path]) -> str:
    d = hashlib.sha256()
    for p in sorted(paths):
        d.update(str(p.relative_to(REPO)).encode() + b"\0")
        d.update(p.read_bytes() + b"\0")
    return d.hexdigest()


def git_identity() -> dict:
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True,
                                text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "src", "abi", "targets", "tools"],
                                    cwd=REPO, capture_output=True, text=True).stdout.strip())
        return {"commit": commit, "dirty": dirty}
    except subprocess.CalledProcessError:
        return {"commit": None, "dirty": True}


def build(target_path: Path, out_dir: Path, asm_dir: Path) -> dict:
    target = load_json(target_path)
    entries = load_json(REPO / "abi/entries.json")["entries"]
    asm_dir.mkdir(parents=True, exist_ok=True)
    units, image, text = layout_and_assemble(target, entries, asm_dir)
    rows = listing_mod.parse(text)
    if not rows:
        raise BuildError("listing parsed to nothing: the listing format changed?")
    syms = pin_symbols(listing_mod.symbols(rows), units, entries)
    errs = lint_sources(REPO / "src")
    errs += check_image(image, rows, syms, target, entries,
                        declared_low_ram([REPO / p for p in target["includes"]]))
    errs += check_units(rows, syms, units)
    errs += check_nocross(rows, syms, nocross_ranges(REPO / "src"))
    errs += check_directives(REPO / "src", target)
    errs += check_standalone(image, rows, target, entries)
    if errs:
        raise BuildError("image checks failed:\n  " + "\n  ".join(errs))
    image = apply_totals(image, h(target["image"]["base"]), entries)
    return finish(target, target_path, entries, image, rows, syms, out_dir)


def layout_and_assemble(target: dict, entries: list[dict], asm_dir: Path):
    """Generate and assemble; with packed modules, twice (measure, then place)."""
    asm_dir.mkdir(parents=True, exist_ok=True)
    units = split_units(target, asm_dir)
    placed = pinned = None
    if units:
        (asm_dir / "openii.s").write_text(generate_master(target, entries, asm_dir, measure=units))
        _, text1 = assemble(asm_dir)
        rows1 = listing_mod.parse(text1)
        syms1 = listing_mod.symbols(rows1)
        names = [u.name for u in units] + ["PACK_MEASURE_END"]
        for u, nxt in zip(units, names[1:]):
            u.size = syms1[nxt] - syms1[u.name]
            body = [r for r in rows1 if syms1[u.name] <= r.addr < syms1[nxt] and r.size]
            u.data_only = bool(body) and all(r.type != "Code" for r in body)
            u.labels = {r.label: r.addr - syms1[u.name] for r in rows1
                        if r.label and re.match(r"^[A-Za-z_]", r.label)
                        and r.type not in ("Equivalence", "Comment") and syms1[u.name] <= r.addr < syms1[nxt]}
        occupied = {r.addr + k for r in rows1 if r.size and r.opcode != "DS" and r.addr >= 0xC000
                    for k in range(r.size)}
        fixed = pin_at(target, units, occupied)
        pinned = pin_units(target, entries, units, occupied)
        placed = place_packs(target, [u for u in units if not u.pinned], occupied)
        placed.update(fixed)
    (asm_dir / "openii.s").write_text(generate_master(target, entries, asm_dir, placed=placed, pinned=pinned))
    image, text = assemble(asm_dir)
    return units, image, text


NOTICE_NEEDS = ("Copyright (c) Microsoft Corporation.", "Copyright (c) 2026 OpenII contributors")


def notice_text(path: Path = REPO / "NOTICE") -> str:
    """The notice that must travel with every copy of the image (MIT, both works)."""
    if not path.exists():
        raise BuildError(f"{path.name} is missing: the image carries Microsoft's MIT notice")
    text = path.read_text()
    for need in NOTICE_NEEDS:
        if need not in text:
            raise BuildError(f"{path.name} lacks {need!r}")
    return text


def unused_runs(rows, base: int, size: int) -> list[tuple[int, int]]:
    """(address, length) of each run of image bytes that no listing row
    emits: the fill.  The image is too full to find fill by looking for
    zeros (a run of five can be four of fill after an operand of $00)."""
    used: set[int] = set()
    for r in rows:
        if r.size and r.opcode != "DS" and r.addr >= base:
            used.update(range(r.addr, r.addr + r.size))
    out: list[tuple[int, int]] = []
    for a in range(base, base + size):
        if a in used:
            continue
        if out and out[-1][0] + out[-1][1] == a:
            out[-1] = (out[-1][0], out[-1][1] + 1)
        else:
            out.append((a, 1))
    return out


def finish(target, target_path, entries, image, rows, syms, out_dir) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    notice = notice_text()
    img = target["image"]
    files = {img["file"]: image}
    for part in img["split"]:
        off = h(part["start"]) - h(img["base"])
        files[part["file"]] = image[off:off + part["size"]]
    for name, data in files.items():
        (out_dir / name).write_bytes(data)
    (out_dir / "NOTICE").write_text(notice)

    stubs = sorted(e["name"] for e in entries if e["impl"] == "stub")
    sym_rows = sorted((a, n) for n, a in syms.items())
    (out_dir / "openii.sym").write_text("".join(f"{a:04X} {n}\n" for a, n in sym_rows))
    (out_dir / "openii.sym.json").write_text(json.dumps(
        {"symbols": {n: f"{a:04X}" for a, n in sym_rows}, "stubs": stubs,
         "unused": [[f"{a:04X}", n] for a, n in unused_runs(rows, h(img["base"]), img["size"])]},
        indent=1, sort_keys=True) + "\n")
    (out_dir / "openii-abi.s").write_text(
        "* GENERATED: OpenII fixed entry points.\n" +
        "".join(f"{e['name']:<11} EQU   ${e['addr']}\n" for e in entries if e["kind"] != "data"))

    srcs = [p for p in (REPO / "src").rglob("*.s")] + [REPO / "abi/entries.json", target_path, REPO / "NOTICE",
                                                         Path(__file__).resolve()]
    used = sum(r.size for r in rows if r.type == "Code") + sum(
        r.size for r in rows if r.type == "Data" and r.opcode != "DS")
    manifest = {
        "target": target["name"],
        "files": {n: hashlib.sha256(d).hexdigest() for n, d in sorted(files.items())},
        "crc32": {n: f"{zlib.crc32(d) & 0xFFFFFFFF:08x}" for n, d in sorted(files.items())},
        "bytes_used": used,
        "bytes_fill": img["size"] - used,
        "entries": {"total": len(entries),
                    "implemented": sum(e["impl"] in ("jump", "inline") for e in entries),
                    "stub": len(stubs),
                    "data_pending": sum(e["impl"] == "data" and e.get("bytes") is None for e in entries)},
        "sources_sha256": source_digest(srcs),
        "tools": tool_identity(),
        "git": git_identity(),
    }
    (out_dir / "build-manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    sums = dict(files, NOTICE=notice.encode())
    (out_dir / "SHA256SUMS").write_text(
        "".join(f"{hashlib.sha256(d).hexdigest()}  {n}\n" for n, d in sorted(sums.items())))
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", default=str(REPO / "targets/iie-enhanced.json"))
    ap.add_argument("--out", default=str(REPO / "dist"))
    ap.add_argument("--asm-dir", default=str(REPO / "build/asm"))
    ap.add_argument("-q", "--quiet", action="store_true")
    a = ap.parse_args()
    try:
        m = build(Path(a.target).resolve(), Path(a.out), Path(a.asm_dir))
    except BuildError as e:
        print(f"build: FAIL: {e}", file=sys.stderr)
        return 1
    if not a.quiet:
        e = m["entries"]
        print(f"build: OK {m['target']}  sha256 {m['files'][json.loads(Path(a.target).read_text())['image']['file']][:16]}..  "
              f"{m['bytes_used']} bytes used, {e['implemented']}/{e['total']} entries implemented, "
              f"{e['stub']} stubs, {e['data_pending']} data pending")
    return 0


if __name__ == "__main__":
    sys.exit(main())
