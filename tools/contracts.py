#!/usr/bin/env python3
"""contracts.py -- run tests/contracts/*.json against the candidate ROM.

A contract (spec section 8) states what an entry must do.  It carries two
kinds of expectation, judged separately and never merged:

  assert     properties from public documentation, checkable now;
  reference  measured observations of the reference firmware, supplied by
             the research role as a sanitized ticket (masked values only,
             never ROM bytes or traces).  null until measured.

Each contract gets one verdict:
  PASS         every assertion held (and the reference matched, if present)
  FAIL         an assertion or a reference observation did not hold
  UNSUPPORTED  the entry is a stub or ran into unimplemented ROM
  ERROR        the contract itself is malformed
and the summary reports how many contracts have reference measurements at
all.  A property PASS without a reference is NOT a compatibility claim.

  python3 tools/contracts.py [ID ...] [--json]
  python3 tools/contracts.py --questions [FILE]   the lab request: every
      contract awaiting a reference measurement, with its setup and questions
  python3 tools/contracts.py --import TICKET.json [...]   take the lab's
      sanitized observations into contracts (docs/lab-brief.md); refuses a
      ticket that carries anything resembling ROM content
Exit 0 when nothing FAILs or ERRORs; 1 otherwise.  UNSUPPORTED is counted
and printed, not hidden.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness.iie import REFERENCE_RAM  # noqa: E402
from harness.machine import (HOOK_STOP, RETURNED, STOPPED_AT, TIMEOUT,  # noqa: E402
                             TRAP_UNSUPPORTED, WAITING_FOR_KEY, Machine)

CONTRACTS = REPO / "tests" / "contracts"
JOURNAL = REPO / "build" / "results" / "contracts.jsonl"

KNOWN = {"id", "entry", "mode", "status", "source", "description", "setup", "hooks",
         "assert", "measure", "reference", "questions"}
KNOWN_SETUP = {"text_window", "a", "x", "y", "p", "sp", "mem", "keys", "slot_rom", "buttons", "lines",
               "lc_f8_only", "warm_reset", "max_cycles"}
KNOWN_ASSERT = {"returns", "outcome", "hook_calls", "hook_a", "stack_balanced", "preserves",
                "a", "x", "y", "sp", "mem", "low_ram_writes_within", "screen_row", "reaches_pc",
                "softev_valid", "switches", "prints", "same_as_rom"}
# runs_on: still running at setup.max_cycles (default 2,000,000), neither
# returned nor waiting for a key (READ with no cassette signal)
OUTCOMES = {"waits_for_key": WAITING_FOR_KEY, "hook_stop": HOOK_STOP, "runs_on": TIMEOUT,
            "stopped_at": STOPPED_AT, "returned": RETURNED}
STATUSES = {"pending_reference_measurement", "measured", "property_only"}
LOW_RAM_FIRMWARE_OK = range(0x0100, 0x0300)   # stack page and input buffer
LAB_LATCH = 0x8D                              # the Return that ran the lab's code


def hx(v) -> int:
    return v if isinstance(v, int) else int(str(v).lstrip("$"), 16)


def validate(c: dict) -> list[str]:
    errs = [f"unknown key {k!r}" for k in c if k not in KNOWN]
    for k in ("id", "status", "source", "assert"):
        if k not in c:
            errs.append(f"missing {k!r}")
    if c.get("status") not in STATUSES:
        errs.append(f"status must be one of {sorted(STATUSES)}")
    if c.get("status") == "measured" and not c.get("reference"):
        errs.append("status 'measured' with no reference observations")
    errs += [f"unknown setup key {k!r}" for k in c.get("setup", {}) if k not in KNOWN_SETUP]
    errs += [f"unknown assert key {k!r}" for k in c.get("assert", {}) if k not in KNOWN_ASSERT]
    if "outcome" in c.get("assert", {}) and c["assert"]["outcome"] not in OUTCOMES:
        errs.append(f"assert outcome must be one of {sorted(OUTCOMES)}")
    if not c.get("assert"):
        errs.append("no assertions: a contract that checks nothing passes on anything")
    if c.get("assert", {}).get("same_as_rom") and "lc_f8_only" not in c.get("setup", {}):
        errs.append("assert same_as_rom needs setup.lc_f8_only")
    if c.get("mode") == "basic" and not c.get("setup", {}).get("lines"):
        errs.append("mode 'basic' needs setup.lines (what to type at the prompt)")
    return errs


def basic_lines(m: Machine, lines: list[str]):
    """Mode 'basic': BASIC cold start (power-on with no bootable card,
    reset.cold.prompt.001 answer 1), each line typed at the prompt; returns
    (result, what the last line printed up to the next prompt, as screen
    lines)."""
    r = m.boot(max_cycles=3_000_000, stop_when_waiting=True)
    for text in lines:
        m.bus.type_keys(text.encode() + b"\r")
        r = m.run(30_000_000, stop_when_waiting=True)
        if r.outcome != WAITING_FOR_KEY:
            return r, []
    scr = [ln.rstrip() for ln in m.screen()]
    cv = m.peek(0x25)[0]
    flat = "]" + lines[-1]
    n = (len(flat) + 39) // 40
    starts = [i for i in range(cv) if "".join(scr[i:i + n]) == flat]
    return r, (scr[starts[-1] + n:cv] if starts else None)


def prepare(c: dict) -> Machine:
    # the reference runs' power-up RAM, so a value nobody writes compares
    m = Machine(ram_fill=REFERENCE_RAM)
    s = c.get("setup", {})
    if s.get("text_window"):
        m.poke(0x20, [0, 40, 0, 24, 0, 0])
        m.poke(0x32, 0xFF)
        cout1, keyin = m.syms["COUT1"], m.syms["KEYIN"]
        m.poke(0x36, [cout1 & 0xFF, cout1 >> 8, keyin & 0xFF, keyin >> 8])
        for r in range(24):
            m.poke(0x0400 + (r & 7) * 0x80 + (r >> 3) * 0x28, [0xA0] * 40)
        m.call("VTAB")
    for addr, data in s.get("mem", {}).items():
        m.poke(hx(addr), bytes.fromhex(data))
    # The lab calls an entry from its own code at the BASIC prompt, run by a
    # line typed there: the keyboard latch holds that Return, and $C015's
    # low seven bits, which VTABZ's and others' flags follow, are $0D
    # (open.differences.001 answer 3)
    m.bus.kbd_latch = LAB_LATCH
    if "keys" in s and not s.get("warm_reset"):     # warm_reset: typed at the prompt
        m.bus.type_keys(s["keys"])
    for slot, kind in s.get("slot_rom", {}).items():
        if kind != "boot_signature":
            raise ValueError(f"unknown slot_rom kind {kind!r}")
        rom = bytearray([0xEA] * 256)
        rom[1], rom[3], rom[5] = 0x20, 0x00, 0x03
        m.bus.slot_rom[int(slot)] = bytes(rom)
    if "lc_f8_only" in s:
        # Language-card RAM read (bank 2, write-protected): $F800-$FFFF a copy
        # of the ROM's, $D000-$F7FF (both $D000 banks) the fill byte, as when
        # a program loads its own code there (contract reset.f8only.001).
        fill = hx(s["lc_f8_only"])
        bus = m.bus
        top = bytes(bus.read(a) for a in range(0xF800, 0x10000))
        bus.main[0xD000:0xF800] = bytes([fill]) * 0x2800
        bus.lc1_main[:] = bytes([fill]) * 0x1000
        bus.main[0xF800:0x10000] = top
        sw = bus.sw
        sw.lc_read_ram, sw.lc_bank2, sw.lc_write, sw.lc_prewrite = True, True, False, False
    for i, down in enumerate(s.get("buttons", [])):
        m.bus.buttons[i] = bool(down)
    for addr, behaviour in c.get("hooks", {}).items():
        if behaviour not in ("record_rts", "record_stop"):
            raise ValueError(f"unknown hook behaviour {behaviour!r}")
        act = "rts" if behaviour == "record_rts" else "stop"
        m.hook(hx(addr), lambda mm, call, act=act: act)
    return m


def entry_addr(m: Machine, entry: str) -> int:
    """A contract's entry: an ABI name, or four hex digits (with or without
    '$') for an address the ABI does not name.  No ABI name reads as one
    (tests/unit/test_conformance.py), and a label of this build is refused."""
    if entry in m.syms:
        return m.syms[entry]
    if re.fullmatch(r"\$?[0-9A-Fa-f]{4}", entry):
        return int(entry.lstrip("$"), 16)
    raise ValueError(f"entry {entry!r} is neither an ABI name nor a four-digit address")


def execute(m: Machine, c: dict):
    """Run a prepared contract: (result, printed lines or None, entry SP or None)."""
    s, a = c.get("setup", {}), c["assert"]
    m.bus.writes = {}
    if c.get("mode") == "basic":
        r, printed = basic_lines(m, s["lines"])
        return r, printed, None
    if c.get("mode") == "boot":
        stop = {hx(a["reaches_pc"])} if "reaches_pc" in a else None
        if s.get("warm_reset"):
            # power on, the keys typed at the first prompt, then ctrl-Reset:
            # the RESET line again with memory kept
            r = m.boot(max_cycles=3_000_000, stop_when_waiting=True)
            if r.outcome == WAITING_FOR_KEY and "keys" in s:
                m.bus.type_keys(s["keys"])
                r = m.run(30_000_000, stop_when_waiting=True)
            if r.outcome != WAITING_FOR_KEY:
                return r, None, None
        return m.boot(max_cycles=3_000_000, stop_at=stop, stop_when_waiting=True), None, None
    sp0 = hx(s.get("sp", "FF"))
    r = m.call(entry_addr(m, c["entry"]), a=hx(s.get("a", 0)), x=hx(s.get("x", 0)), y=hx(s.get("y", 0)),
               p=hx(s.get("p", "24")), sp=sp0, max_cycles=int(s.get("max_cycles", 2_000_000)),
               stop_when_waiting=True)
    return r, None, sp0


def same_as_rom(c: dict, m: Machine, r) -> list[str]:
    """The run again without setup.lc_f8_only (ROM read): the same outcome,
    screen and named memory, or the differences."""
    plain = json.loads(json.dumps(c))
    del plain["setup"]["lc_f8_only"]
    m2 = prepare(plain)
    r2, _, _ = execute(m2, plain)
    fails = []
    if r.outcome != r2.outcome:
        fails.append(f"same_as_rom: outcome {r.outcome} at {m.describe(r.pc)}, "
                     f"from ROM {r2.outcome}")
    a, b = m.screen(hide_cursor=True), m2.screen(hide_cursor=True)
    rows = [i for i in range(len(b)) if a[i] != b[i]]
    if rows:
        fails.append(f"same_as_rom: screen rows {rows[:6]} differ; row {rows[0]} "
                     f"{a[rows[0]].rstrip()!r}, from ROM {b[rows[0]].rstrip()!r}")
    for addr, data in c["assert"].get("mem", {}).items():
        n = len(bytes.fromhex(data))
        if m.peek(hx(addr), n) != m2.peek(hx(addr), n):
            fails.append(f"same_as_rom: ${addr} differs from the ROM run")
    return fails


def run_one(c: dict) -> dict:
    errs = validate(c)
    if errs:
        return {"id": c.get("id"), "verdict": "ERROR", "why": errs}
    try:
        m = prepare(c)
    except (ValueError, KeyError) as e:
        return {"id": c["id"], "verdict": "ERROR", "why": [str(e)]}
    s = c.get("setup", {})
    a = c["assert"]
    try:
        r, printed, sp0 = execute(m, c)
    except ValueError as e:                      # an entry that is no ABI name or address
        return {"id": c["id"], "verdict": "ERROR", "why": [str(e)]}

    measured = {
        "outcome": r.outcome, "a": f"{r.a:02X}", "x": f"{r.x:02X}", "y": f"{r.y:02X}",
        "p": f"{r.p:02X}", "sp": f"{r.sp:02X}", "cycles": r.cycles,
        "low_ram_writes": sorted(f"{k & 0xFFFF:04X}" for k in m.bus.writes
                                 if (k & 0xFFFF) < 0x0400 and (k & 0xFFFF) not in LOW_RAM_FIRMWARE_OK),
    }
    if printed is not None or c.get("mode") == "basic":
        measured["prints"] = printed
    if r.outcome == TRAP_UNSUPPORTED:
        return {"id": c["id"], "verdict": "UNSUPPORTED", "why": [r.detail], "measured": measured}

    fails = []
    want_outcome = a.get("outcome")
    if a.get("returns") is True and r.outcome != RETURNED:
        fails.append(f"did not return: {r.outcome} at {m.describe(r.pc)} {r.detail}")
    if want_outcome and r.outcome != OUTCOMES[want_outcome]:
        fails.append(f"outcome {r.outcome}, want {want_outcome}")
    for addr, n in a.get("hook_calls", {}).items():
        got = len(r.hook_calls.get(hx(addr), []))
        if got != n:
            fails.append(f"hook ${addr} called {got} times, want {n}")
    for addr, v in a.get("hook_a", {}).items():
        calls = r.hook_calls.get(hx(addr), [])
        if not calls or calls[0].a != hx(v):
            fails.append(f"hook ${addr} saw A={calls[0].a:02X}" if calls else f"hook ${addr} never called")
    if a.get("stack_balanced") and sp0 is not None and r.sp != sp0:
        fails.append(f"SP {r.sp:02X}, want {sp0:02X}")
    for reg in a.get("preserves", []):
        if getattr(r, reg) != hx(s.get(reg, 0)):
            fails.append(f"{reg.upper()} not preserved: {getattr(r, reg):02X}")
    for reg in ("a", "x", "y", "sp"):
        if reg in a and getattr(r, reg) != hx(a[reg]):
            fails.append(f"{reg.upper()}={getattr(r, reg):02X}, want {hx(a[reg]):02X}")
    for addr, data in a.get("mem", {}).items():
        got = m.peek(hx(addr), len(bytes.fromhex(data)))
        if got != bytes.fromhex(data):
            fails.append(f"${addr} = {got.hex().upper()}, want {data.upper()}")
    if "low_ram_writes_within" in a:
        allowed = {hx(x) for x in a["low_ram_writes_within"]}
        extra = [w for w in measured["low_ram_writes"] if hx(w) not in allowed]
        if extra:
            fails.append(f"wrote undeclared low RAM: {', '.join('$' + w for w in extra)}")
    for row, prefix in a.get("screen_row", {}).items():
        line = m.screen()[int(row)]
        if not line.startswith(prefix):
            fails.append(f"screen row {row} is {line.rstrip()!r}, want prefix {prefix!r}")
    if "prints" in a and printed != a["prints"]:
        fails.append(f"printed {printed!r}, want {a['prints']!r}")
    if "reaches_pc" in a and r.pc != hx(a["reaches_pc"]):
        fails.append(f"stopped at {m.describe(r.pc)}, want ${a['reaches_pc']}")
    if a.get("softev_valid"):
        lo, hi, pw = m.peek(0x03F2, 3)
        if pw != hi ^ 0xA5:
            fails.append("power-up byte does not validate SOFTEV")
    if a.get("same_as_rom"):
        fails += same_as_rom(c, m, r)
    for name, want in a.get("switches", {}).items():
        if getattr(m.bus.sw, name) != want:
            fails.append(f"switch {name} is {getattr(m.bus.sw, name)}, want {want}")

    ref = c.get("reference")
    ref_checked = False
    if ref:
        ref_checked = True
        for addr, data in ref.get("observed", {}).get("mem", {}).items():
            got = m.peek(hx(addr), len(bytes.fromhex(data)))
            if got != bytes.fromhex(data):
                fails.append(f"reference: ${addr} = {got.hex().upper()}, reference {data.upper()}")
        for k, v in ref.get("observed", {}).items():
            if k == "mem":
                continue
            mask = hx(ref.get("masks", {}).get(k, "FF")) if k in ("a", "x", "y", "p", "sp") else None
            if k == "p":
                # Bits 4 and 5 of P are not flags (they exist only in a pushed
                # copy); MAME shows bit 4 set, the simulator clear.
                mask &= 0xCF
            got = measured.get(k)
            if mask is not None:
                if hx(got) & mask != hx(v) & mask:
                    fails.append(f"reference: {k}={got}, reference {v} (mask {mask:02X})")
            elif str(got) != str(v):              # cycles: an int here, text in a ticket
                fails.append(f"reference: {k}={got}, reference {v}")
    return {"id": c["id"], "verdict": "FAIL" if fails else "PASS", "why": fails,
            "measured": measured, "reference_checked": ref_checked, "status": c["status"]}


def lab_request(contracts: list[dict]) -> str:
    """Markdown for the research role: what to measure on the reference and
    why.  Built from the contracts alone (no ROM bytes, no candidate results)."""
    pending = [c for c in contracts if c.get("status") == "pending_reference_measurement"]
    out = ["# OpenII lab request: reference measurements wanted", "",
           f"{len(pending)} contracts await a reference measurement. For each, run the "
           "setup on the reference machine and report the observations as a sanitized "
           "ticket (spec section 8: masked register values, printed text, memory bytes "
           "named in the contract; never ROM bytes or traces).", ""]
    for c in pending:
        out += [f"## {c['id']}", "", c.get("description", "").strip(), "",
                f"- Source: {c.get('source', '')}"]
        s = c.get("setup", {})
        if c.get("mode") == "basic":
            out.append("- Setup: BASIC cold start, then type:")
            out += [f"  - `{ln}`" for ln in s.get("lines", [])]
        elif c.get("mode") == "boot":
            out.append("- Setup: power on" + (f", {json.dumps(s)}" if s else ""))
        else:
            out.append(f"- Setup: call `{c.get('entry')}` with {json.dumps(s, sort_keys=True)}")
        qs = c.get("questions", [])
        if qs:
            out += ["- Questions:"] + [f"  {i}. {q}" for i, q in enumerate(qs, 1)]
        else:
            out.append("- Questions: none beyond the observations the assertions name "
                       f"({', '.join(sorted(c.get('assert', {})))}).")
        out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------- lab tickets
TICKET_KEYS = {"id", "reference", "observed", "masks", "answers", "reviewer", "date", "notes"}
OBSERVED_KEYS = {"outcome", "a", "x", "y", "p", "sp", "cycles", "prints", "mem"}
MAX_MEM_BYTES = 64
# Text that looks like code or a dump: a 6502 mnemonic with an operand, a
# listing line (address, then bytes), or a long run of hex byte pairs.
MNEMONICS = ("ADC AND ASL BCC BCS BEQ BIT BMI BNE BPL BRA BRK BVC BVS CLC CLD CLI CLV CMP CPX "
             "CPY DEC DEX DEY EOR INC INX INY JMP JSR LDA LDX LDY LSR NOP ORA PHA PHP PHX PHY "
             "PLA PLP PLX PLY ROL ROR RTI RTS SBC SEC SED SEI STA STX STY STZ TAX TAY TRB TSB "
             "TSX TXA TXS TYA").split()
CODE_RE = re.compile(r"\b(?:%s)\s+[#$(]" % "|".join(MNEMONICS))
LISTING_RE = re.compile(r"(?:^|[\s\"$])[0-9A-Fa-f]{4}\s*[:-]\s*(?:[0-9A-Fa-f]{2}\b\s*){3,}")
HEXRUN_RE = re.compile(r"(?:\b[0-9A-Fa-f]{2}[\s,]+){8,}[0-9A-Fa-f]{2}\b")


def ticket_problems(t: dict, known_ids: set[str]) -> list[str]:
    """Why a lab ticket may not enter this workspace (empty: it may)."""
    errs = [f"unknown key {k!r}" for k in t if k not in TICKET_KEYS]
    if t.get("id") not in known_ids:
        errs.append(f"no contract {t.get('id')!r}")
    if not str(t.get("reviewer", "")).strip():
        errs.append("no reviewer: a person must approve a ticket before it crosses (spec section 2)")
    if not str(t.get("reference", "")).strip():
        errs.append("no reference: name the machine and the ROM (hashes, not bytes)")
    obs = t.get("observed", {})
    if not isinstance(obs, dict):
        return errs + ["observed must be an object"]
    errs += [f"unknown observation {k!r}" for k in obs if k not in OBSERVED_KEYS]
    total = 0
    for addr, data in obs.get("mem", {}).items():
        try:
            a, n = int(addr, 16), len(bytes.fromhex(data))
        except (ValueError, TypeError):
            errs.append(f"mem {addr!r}: address and bytes must be hex")
            continue
        if a + n > 0xC000:
            errs.append(f"mem ${addr}: only RAM below $C000 may be reported, never ROM or I/O")
        total += n
    if total > MAX_MEM_BYTES:
        errs.append(f"mem: {total} bytes; at most {MAX_MEM_BYTES} (selected RAM, not dumps)")
    text = json.dumps({k: t.get(k) for k in ("answers", "notes", "observed")})
    for rx, what in ((CODE_RE, "instruction text"), (LISTING_RE, "a listing line"),
                     (HEXRUN_RE, "a run of hex bytes")):
        hit = rx.search(text.replace("\\n", "\n"))
        if hit:
            errs.append(f"looks like {what}: {hit.group(0)[:40]!r} (behaviour only: no code, dumps or traces)")
    return errs


def import_ticket(t: dict, contracts_dir: Path = CONTRACTS) -> dict:
    """Write a vetted ticket into its contract as the reference."""
    path = contracts_dir / f"{t['id']}.json"
    c = json.loads(path.read_text())
    c["reference"] = {k: t[k] for k in ("reference", "observed", "masks", "answers", "reviewer", "date", "notes")
                      if k in t}
    if t.get("observed"):
        c["status"] = "measured"
    path.write_text(json.dumps(c, indent=1) + "\n")
    return c


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--questions", nargs="?", const="-", metavar="FILE")
    ap.add_argument("--import", dest="tickets", nargs="+", metavar="TICKET")
    a = ap.parse_args()
    if a.tickets:
        known = {p.stem for p in CONTRACTS.glob("*.json")}
        bad = 0
        for tp in a.tickets:
            t = json.loads(Path(tp).read_text())
            errs = ticket_problems(t, known)
            if errs:
                bad += 1
                print(f"contracts: REFUSED {tp}: " + "; ".join(errs))
            else:
                c = import_ticket(t)
                print(f"contracts: imported {tp} into {c['id']} (status {c['status']})")
        return 1 if bad else 0
    contracts = []
    for p in sorted(CONTRACTS.glob("*.json")):
        c = json.loads(p.read_text())
        if c.get("id") != p.stem:
            print(f"contracts: {p.name}: id {c.get('id')!r} must match the file name")
            return 1
        if not a.ids or c["id"] in a.ids:
            contracts.append(c)
    if a.questions:
        text = lab_request(contracts)
        if a.questions == "-":
            print(text)
        else:
            Path(a.questions).write_text(text)
            print(f"contracts: lab request for "
                  f"{sum(c.get('status') == 'pending_reference_measurement' for c in contracts)} "
                  f"contracts written to {a.questions}")
        return 0
    results = [run_one(c) for c in contracts]
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    with open(JOURNAL, "a") as f:
        for r in results:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    if a.json:
        print(json.dumps(results, indent=1))
    else:
        for r in results:
            print(f"contracts: {r['id']:<36} {r['verdict']:<12}" + (f"  {'; '.join(r['why'])}" if r["why"] else ""))
    n = len(results)
    count = {v: sum(r["verdict"] == v for r in results) for v in ("PASS", "FAIL", "UNSUPPORTED", "ERROR")}
    ref = sum(bool(r.get("reference_checked")) for r in results)
    print(f"contracts: {n} total: {count['PASS']} pass, {count['FAIL']} fail, "
          f"{count['UNSUPPORTED']} unsupported, {count['ERROR']} error; "
          f"reference-measured {ref}/{n} (a pass without a reference is not a compatibility claim)")
    return 1 if count["FAIL"] or count["ERROR"] else 0


if __name__ == "__main__":
    sys.exit(main())
