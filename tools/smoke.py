#!/usr/bin/env python3
"""smoke.py -- run tests/smoke/*.json scenarios on both tiers and compare.

Every scenario runs on the SIM tier (harness/machine.py) and, when MAME and
the user's apple2e ROM set are present, on the MAME tier.  Expectations are
checked on each tier, and the two tiers' screens must agree: a disagreement
is TIER_DISAGREE, which is a harness finding (the simulator is wrong about the
hardware) and is reported apart from a firmware FAIL.

  python3 tools/smoke.py [NAME ...] [--sim-only] [--list] [--keep DIR]

Exit: 0 all ran and passed on every available tier; 1 a failure; 2 the MAME
tier could not run (missing MAME or ROMs) -- NOT a pass, see tools/gate.sh.

Manifest:
  {"name", "description",                  what product failure this catches
   "mame_args": ["-sl1", "", ...],         the machine, explicitly
   "max_frames": 1200,
   "steps": [{"op": "wait_text", "text": "*", "timeout_frames": 300},
             {"op": "type", "text": "300.307\\n"},
             {"op": "wait_frames", "n": 30}, {"op": "snapshot", "label": "end"}],
   "expect": [{"snapshot": "end", "screen_contains": [...], "screen_lacks": [...],
               "row_startswith": {"1": "*"}}],
   "echo_ok": [...]}                       needles that may also be typed; say why

  {FILL} in any string becomes, as four hex digits, an address in an unused
  stretch of this build's image (harness.machine.fill_trap_addr): it moves
  between builds, and traps as an unimplemented entry does.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import tempfile
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness import bootdisk, mame  # noqa: E402
from harness.iie import decode_char  # noqa: E402
from harness.machine import TRAP_UNDEFINED, Machine, fill_trap_addr  # noqa: E402

SMOKE_DIR = REPO / "tests" / "smoke"
JOURNAL = REPO / "build" / "results" / "smoke.jsonl"
ROM = REPO / "dist" / "openii-iie-enhanced.rom"
TARGET = REPO / "targets" / "iie-enhanced.json"

KNOWN_KEYS = {"name", "description", "mame_args", "max_frames", "steps", "expect", "echo_ok", "media",
              "cols80", "_doc"}
KNOWN_EXPECT_KEYS = {"snapshot", "screen_contains", "screen_lacks", "row_startswith"}
KNOWN_OPS = {"wait_text", "type", "wait_frames", "snapshot"}
# Ops removed because they cannot be made to mean the same thing in both tiers.
RETIRED_OPS = {
    "set_pc": "MAME's frame notifier fires mid-instruction, so a PC written there lands inside "
              "whatever instruction is in flight (M1: F800 was reported as $CFFF). "
              "Enter code the way a user does: type 'addrG' at the Monitor.",
}


# --------------------------------------------------------------- manifests
PLACEHOLDERS = {"{FILL}"}


def substitute(scn, rom: bytes, unused: list[tuple[int, int]]):
    """The scenario with {FILL} replaced (see the manifest notes)."""
    fill = f"{fill_trap_addr(rom, unused):04X}"
    if isinstance(scn, dict):
        return {k: substitute(v, rom, unused) for k, v in scn.items()}
    if isinstance(scn, list):
        return [substitute(v, rom, unused) for v in scn]
    return scn.replace("{FILL}", fill) if isinstance(scn, str) else scn


def lint(scn: dict) -> list[str]:
    """Refuse manifests that could pass without testing anything."""
    errs = []
    for ph in sorted(set(re.findall(r"\{[A-Z_]+\}", json.dumps(scn))) - PLACEHOLDERS):
        errs.append(f"unknown placeholder {ph} (it would be typed as it stands)")
    for k in scn:
        if k not in KNOWN_KEYS:
            errs.append(f"unknown key {k!r} (misspelt keys are silently ignored elsewhere; not here)")
    if not scn.get("description"):
        errs.append("no description: say what product failure this catches")
    if "mame_args" not in scn:
        errs.append("no mame_args: name the machine's slots explicitly")
    for slot, spec in scn.get("media", {}).items():
        if slot not in mame.MEDIA_SLOTS:
            errs.append(f"unknown media slot {slot!r}")
        kind, _, name = str(spec).partition(":")
        if kind != "generated" or name not in bootdisk.GENERATORS:
            errs.append(f"media {spec!r}: a committed scenario may only use generated media, "
                        f"never a local or third-party image")
    if scn.get("media") and controller_slot(scn) is None:
        errs.append("media given but no disk controller in mame_args (e.g. -sl6 diskiing)")
    for i, st in enumerate(scn.get("steps", [])):
        if st.get("op") == "type" and any(ord(ch) < 0x20 and ch not in "\r\n" for ch in st.get("text", "")):
            errs.append(f"step {i}: control characters in typed text: MAME's natural keyboard "
                        "drops them, so the tiers would see different input")
    if scn.get("cols80"):
        args = scn.get("mame_args", [])
        if not any(a == "-aux" and b == "ext80" for a, b in zip(args, args[1:])):
            errs.append("cols80 needs -aux ext80 in mame_args (the probe reads its RAM)")
    labels = set()
    typed = ""
    for s in scn.get("steps", []):
        if s.get("op") in RETIRED_OPS:
            errs.append(f"step op {s['op']!r} is retired: {RETIRED_OPS[s['op']]}")
        elif s.get("op") not in KNOWN_OPS:
            errs.append(f"unknown step op {s.get('op')!r}")
        if s.get("op") == "snapshot":
            labels.add(s["label"])
        if s.get("op") == "type":
            typed += s["text"]
    if not scn.get("expect"):
        errs.append("no expectations")
    for e in scn.get("expect", []):
        for k in e:
            if k not in KNOWN_EXPECT_KEYS:
                errs.append(f"unknown expect key {k!r}")
        if e.get("snapshot") not in labels:
            errs.append(f"expectation on snapshot {e.get('snapshot')!r}, which no step takes")
        needles = list(e.get("screen_contains", [])) + list(e.get("row_startswith", {}).values())
        if not needles:
            errs.append("an expectation with nothing that must appear can pass on a blank screen")
        for n in needles:
            if n and n in typed and n not in scn.get("echo_ok", []):
                errs.append(f"needle {n!r} is in the typed input: the echo alone would satisfy it "
                            f"(list it in echo_ok, with the reason, if that echo IS the behaviour)")
    return errs


def load(names: list[str]) -> list[dict]:
    out = []
    for p in sorted(SMOKE_DIR.glob("*.json")):
        scn = json.loads(p.read_text())
        if scn.get("name") != p.stem:
            raise SystemExit(f"smoke: {p.name}: name {scn.get('name')!r} must match the file name")
        if not names or scn["name"] in names:
            out.append(scn)
    missing = set(names) - {s["name"] for s in out}
    if missing:
        raise SystemExit(f"smoke: no such scenario: {', '.join(sorted(missing))}")
    return out


# ------------------------------------------------------------------- tiers
def controller_slot(scn: dict) -> int | None:
    args = scn.get("mame_args", [])
    for i, a in enumerate(args[:-1]):
        if re.fullmatch(r"-sl[1-7]", a) and args[i + 1] == "diskiing":
            return int(a[3])
    return None


def media_images(scn: dict) -> dict[str, bytes]:
    return {slot: bootdisk.generate(spec) for slot, spec in scn.get("media", {}).items()}


def run_sim(scn: dict, rom: bytes) -> tuple[str, dict[str, list[bytes]], str]:
    m = Machine(rom=rom)
    m.bus.trace_io = False
    disks = media_images(scn)
    if "flop1" in disks:
        m.install_boot_card(controller_slot(scn), disks["flop1"][:256])
    m.bus.reset()
    m.cpu.reset()
    frame = 0
    max_frames = scn.get("max_frames", 1200)
    snaps: dict[str, list[bytes]] = {}

    def advance(frames: int) -> str | None:
        nonlocal frame
        r = m.run(frames * mame.FRAME_CYCLES, trap_rom_brk=False)
        frame += frames
        if r.outcome == TRAP_UNDEFINED:
            return f"undefined opcode: {r.detail}"
        return None

    cols80 = bool(scn.get("cols80"))

    def raw_rows() -> list[bytes]:
        return [bytes(row) for row in m.bus.text_cells(cols80=cols80)]

    def searchable() -> str:
        # Both views, as the MAME probe searches them (it does not read the
        # 80COL switch: an I/O access from a probe is not free).
        wide = text_of([bytes(r) for r in m.bus.text_cells(cols80=True)])
        return "\n".join(m.screen() + wide)

    for s in scn["steps"]:
        op = s["op"]
        if op == "wait_frames":
            err = advance(s["n"])
            if err:
                return "ERROR", snaps, err
        elif op == "wait_text":
            deadline = frame + s.get("timeout_frames", 600)
            while s["text"] not in searchable():
                if frame >= deadline or frame >= max_frames:
                    snaps["timeout"] = raw_rows()
                    return "TIMEOUT", snaps, f"wait_text {s['text']!r}"
                err = advance(1)
                if err:
                    return "ERROR", snaps, err
        elif op == "type":
            m.bus.type_keys(s["text"])
        elif op == "snapshot":
            snaps[s["label"]] = raw_rows()
    return "DONE", snaps, ""


def text_of(rows: list[bytes]) -> list[str]:
    return ["".join(decode_char(c) for c in row) for row in rows]


def check(scn: dict, snaps: dict[str, list[bytes]]) -> list[str]:
    fails = []
    for e in scn["expect"]:
        rows = snaps.get(e["snapshot"])
        if rows is None:
            fails.append(f"snapshot {e['snapshot']!r} never taken")
            continue
        lines = text_of(rows)
        screen = "\n".join(lines)
        for n in e.get("screen_contains", []):
            if n not in screen:
                fails.append(f"screen lacks {n!r}")
        for n in e.get("screen_lacks", []):
            if n in screen:
                fails.append(f"screen has {n!r}")
        for row, prefix in e.get("row_startswith", {}).items():
            if not lines[int(row)].startswith(prefix):
                fails.append(f"row {row} is {lines[int(row)].rstrip()!r}, want prefix {prefix!r}")
    return fails


def show(rows: list[bytes]) -> str:
    return "\n".join(f"    |{ln}|" for ln in text_of(rows) if ln.strip()) or "    (blank)"


# -------------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--sim-only", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--keep", type=Path, help="keep MAME work dirs under this path")
    a = ap.parse_args()

    scns = load(a.names)
    if a.list:
        for s in scns:
            print(f"{s['name']:<20} {s['description']}")
        return 0
    bad = {s["name"]: lint(s) for s in scns}
    if any(bad.values()):
        for n, errs in bad.items():
            for e in errs:
                print(f"smoke: {n}: LINT {e}")
        return 1

    rom = ROM.read_bytes()
    unused = [(int(a, 16), n) for a, n in json.loads(ROM.with_name("openii.sym.json").read_text())["unused"]]
    scns = [substitute(s, rom, unused) for s in scns]
    target = json.loads(TARGET.read_text())
    have_mame, why = (False, "--sim-only") if a.sim_only else mame.availability()
    mame_bin = why if have_mame else None
    mame_ver = mame.mame_version(mame_bin) if mame_bin else None
    roms = mame.find_roms()
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)

    failed = disagree = harness_err = 0
    for scn in scns:
        key = hashlib.sha256(rom + json.dumps(scn, sort_keys=True).encode()
                             + str(mame_ver).encode()).hexdigest()[:16]
        t0 = time.time()
        st, sim_snaps, detail = run_sim(scn, rom)
        sim_fails = check(scn, sim_snaps) if st == "DONE" else [f"{st}: {detail}"]
        results = {"sim": ("PASS" if not sim_fails else "FAIL", sim_fails, time.time() - t0)}
        mame_snaps = None
        if mame_bin:
            with tempfile.TemporaryDirectory(prefix="openii-media-") as md:
                media = {}
                for slot, data in media_images(scn).items():
                    media[slot] = Path(md) / f"{slot}.dsk"
                    media[slot].write_bytes(data)
                mr = mame.run(scn, rom, target, mame_bin, roms, media=media,
                              keep=(a.keep / scn["name"]) if a.keep else None)
            if mr.status == "HARNESS_ERROR":
                results["mame"] = ("HARNESS_ERROR", [mr.detail], mr.wall_s)
                harness_err += 1
            elif scn.get("cols80") and mr.noaux:
                results["mame"] = ("HARNESS_ERROR", ["cols80 scenario, but the probe found no "
                                                     "auxiliary RAM (is -aux ext80 set?)"], mr.wall_s)
                harness_err += 1
            else:
                mame_snaps = {**mr.snapshots, **mr.snapshots80} if scn.get("cols80") else mr.snapshots
                mf = check(scn, mame_snaps) if mr.status == "DONE" else [f"{mr.status}: {mr.detail}"]
                results["mame"] = ("PASS" if not mf else "FAIL", mf, mr.wall_s)
        else:
            results["mame"] = ("NOT_RUN", [why], 0.0)

        tiers = "AGREE"
        if mame_snaps is not None and st == "DONE":
            for label, rows in sim_snaps.items():
                if label in mame_snaps and text_of(rows) != text_of(mame_snaps[label]):
                    tiers = "TIER_DISAGREE"
                    disagree += 1
                    print(f"smoke: {scn['name']}: TIER_DISAGREE at snapshot {label!r}\n  sim:\n"
                          f"{show(rows)}\n  mame:\n{show(mame_snaps[label])}")
                    break
        elif mame_snaps is None:
            tiers = "UNCHECKED"

        for tier, (outcome, why_, wall) in results.items():
            if outcome in ("FAIL",):
                failed += 1
            line = f"smoke: {scn['name']:<20} {tier:<5} {outcome:<13} {wall:5.1f}s"
            print(line + (f"  {'; '.join(why_)}" if outcome != "PASS" else ""))
            if outcome == "FAIL":
                snaps = sim_snaps if tier == "sim" else mame_snaps or {}
                for label, rows in snaps.items():
                    print(f"  [{tier} snapshot {label}]\n{show(rows)}")
            with open(JOURNAL, "a") as f:
                f.write(json.dumps({"scenario": scn["name"], "tier": tier, "inputs": key,
                                    "outcome": outcome, "tiers": tiers, "wall_s": round(wall, 2),
                                    "mame": mame_ver}) + "\n")

    n = len(scns)
    print(f"smoke: {n} scenarios; failures {failed}, tier disagreements {disagree}, "
          f"harness errors {harness_err}; MAME tier {'ran' if mame_bin else 'NOT RUN (' + why + ')'}")
    if failed or disagree or harness_err:
        return 1
    return 0 if mame_bin else 2


if __name__ == "__main__":
    sys.exit(main())
