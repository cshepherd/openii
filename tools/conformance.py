#!/usr/bin/env python3
"""Conformance: judge a 16 KiB image of $C000-$FFFF as an implementation of the ABI.

  python3 tools/conformance.py                 this build's image (dist/)
  python3 tools/conformance.py --image FILE    another image, e.g. a new work's
  python3 tools/conformance.py -k TEXT         only checks whose id contains TEXT (may repeat)
  python3 tools/conformance.py --list          the tests left out as OpenII's own, and why
  python3 tools/conformance.py --json FILE     every check's outcome, detail and time

The checks are the contracts in tests/contracts/ that the lab has measured
on the reference (one still pending asserts only what OpenII does now, and
is left out) and the tests in tests/firmware/, except those marked
@openii_only (harness/conformance.py).  They reach the image through ABI
names (abi/entries.json), documented addresses and bytes the image itself
publishes.  This build's symbol file is not read, so OpenII's image is
judged exactly as another work's would be.

CLEAN ROOM (CLAUDE.md): only an image written under the clean-room rules.
Never a reference ROM: running one here is observing it.  Before it reads a
byte the tool refuses a file in the MAME ROM set's directory, an archive,
and any file that is not exactly 16,384 bytes.  It cannot tell a reference
image kept anywhere else: that rule is the operator's to keep.

Exit: 0 every check passes; 1 a check fails; 2 refused, or nothing to run;
3 no failure but a check did not run.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import signal
import sys
import time
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harness import mame                                                     # noqa: E402
from harness.conformance import MARK                                         # noqa: E402
from harness.machine import CONFORMANCE_ENV, DEFAULT_ROM, IMAGE_ENV, IMAGE_SIZE  # noqa: E402

TESTS = REPO / "tests" / "firmware"
PREFIX = "tests.firmware."
LEFT_OUT = "OpenII only: "
PENDING = "pending_reference_measurement"
PENDING_WHY = "not measured on the reference yet: its assert is what OpenII does now"
ARCHIVES = {".zip", ".7z", ".gz", ".rar"}


def refuse(image: Path) -> str | None:
    """Why this file is not run, decided without reading it; None if it may be."""
    real = image.resolve()
    rom_dirs = [mame.AMPLE_ROMS]
    if os.environ.get("OPENII_MAME_ROMS"):
        rom_dirs.append(Path(os.environ["OPENII_MAME_ROMS"]))
    for d in rom_dirs:
        d = d.resolve()
        if real == d or d in real.parents:
            return f"it is inside the MAME ROM set's directory ({d}): reference ROMs are never run here"
    if not real.is_file():
        return "no such file"
    if real.suffix.lower() in ARCHIVES:
        return "an archive, not an image of $C000-$FFFF"
    size = real.stat().st_size
    if size != IMAGE_SIZE:
        return f"{size} bytes: an image of $C000-$FFFF is {IMAGE_SIZE}"
    return None


class CheckTimeout(Exception):
    pass


def _alarm(signum, frame):
    raise CheckTimeout("over the time limit (--limit)")


def short(test_id: str) -> str:
    return test_id[len(PREFIX):] if test_id.startswith(PREFIX) else test_id


def first_line(err) -> str:
    kind, value, _ = err
    text = str(value).strip().splitlines()
    return f"{kind.__name__}: {text[0] if text else ''}"[:300]


class Record(unittest.TestResult):
    """One record per test: pass, fail, timeout, openii_only or not_run."""

    def __init__(self, limit: float):
        super().__init__()
        self.limit, self.out, self.t0 = limit, {}, 0.0
        self.fixtures: dict[str, tuple[str, str]] = {}     # a class or module whose fixture failed

    def rec(self, test) -> dict:
        return self.out.setdefault(short(test.id()), {"outcome": "pass", "detail": ""})

    def bad(self, test, outcome: str, detail: str) -> None:
        r = self.rec(test)
        if r["outcome"] == "pass":
            r.update(outcome=outcome, detail=detail)

    def startTest(self, test):
        super().startTest(test)
        self.rec(test)
        self.t0 = time.time()
        signal.setitimer(signal.ITIMER_REAL, self.limit)

    def stopTest(self, test):
        signal.setitimer(signal.ITIMER_REAL, 0)
        self.rec(test)["s"] = round(time.time() - self.t0, 2)
        super().stopTest(test)

    def addFailure(self, test, err):
        self.bad(test, "fail", first_line(err))

    def addError(self, test, err):
        outcome = "timeout" if err[0] is CheckTimeout else "fail"
        if isinstance(test, unittest.TestCase):
            self.bad(test, outcome, first_line(err))
        else:                                    # "setUpClass (tests.firmware.test_x.TestY)": none of its tests ran
            owner = short(test.id().partition("(")[2].rstrip(")"))
            self.fixtures[owner] = (outcome, f"{test.id().split()[0]}: {first_line(err)}"[:300])

    def addSubTest(self, test, subtest, err):
        if err is not None:
            self.bad(test, "timeout" if err[0] is CheckTimeout else "fail",
                     f"{subtest._subDescription()} {first_line(err)}"[:300])

    def addSkip(self, test, reason):
        left_out = reason.startswith(LEFT_OUT)
        self.bad(test, "openii_only" if left_out else "not_run", reason[len(LEFT_OUT):] if left_out else reason)

    def addExpectedFailure(self, test, err):     # a check that is expected to fail is not a pass
        self.bad(test, "fail", "marked as an expected failure")

    def addUnexpectedSuccess(self, test):
        self.bad(test, "fail", "marked as an expected failure, and passed")


def left_out_reason(test) -> str | None:
    return getattr(type(test), MARK, None) or getattr(getattr(test, test._testMethodName), MARK, None)


def run_suite(suite: unittest.TestSuite, limit: float) -> dict:
    """A record for every test in the suite: one its class's (or module's)
    fixture kept from running fails with the fixture's error, so the count
    of checks is the same for every image."""
    old = signal.signal(signal.SIGALRM, _alarm)
    asked = list(flatten(suite))                 # a suite lets go of each test as it runs it
    result = Record(limit)
    try:
        suite.run(result)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
    for t in asked:
        tid = short(t.id())
        if tid in result.out:
            continue
        why = left_out_reason(t)
        cls = tid.rsplit(".", 1)[0]
        outcome, detail = (result.fixtures.get(cls) or result.fixtures.get(short(type(t).__module__))
                           or ("not_run", "the test did not run"))
        result.out[tid] = {"outcome": "openii_only", "detail": why, "s": 0} if why else \
                          {"outcome": outcome, "detail": detail, "s": 0}
    return result.out


def run_tests(ids: list[str], limit: float) -> dict:
    return run_suite(unittest.defaultTestLoader.loadTestsFromNames([PREFIX + i for i in ids]), limit)


def run_contracts(ids: list[str], limit: float) -> dict:
    from tools import contracts
    signal.signal(signal.SIGALRM, _alarm)        # a worker process of its own
    out = {}
    for cid in ids:
        c = json.loads((contracts.CONTRACTS / f"{cid}.json").read_text())
        if c.get("status") == PENDING:
            out["contract:" + cid] = {"outcome": "openii_only", "detail": PENDING_WHY, "s": 0}
            continue
        t = time.time()
        signal.setitimer(signal.ITIMER_REAL, limit)
        try:
            r = contracts.run_one(c)
            ok = r["verdict"] == "PASS"
            rec = {"outcome": "pass" if ok else "fail",
                   "detail": "" if ok else (r["verdict"] + ": " + "; ".join(map(str, r.get("why", []))))[:300]}
        except CheckTimeout as e:
            rec = {"outcome": "timeout", "detail": str(e)}
        except Exception as e:                   # a contract the image crashes the runner on
            rec = {"outcome": "fail", "detail": f"{type(e).__name__}: {e}"[:300]}
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        rec["s"] = round(time.time() - t, 2)
        out["contract:" + cid] = rec
    return out


def run_task(task: tuple[str, list[str]], limit: float) -> dict:
    kind, ids = task
    return (run_contracts if kind == "contracts" else run_tests)(ids, limit)


def flatten(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from flatten(t)
        else:
            yield t


def collect() -> tuple[list[str], dict[str, str], list[str]]:
    """Every firmware test's id, the reason for each one marked @openii_only,
    and the modules that could not be loaded.  Call in conformance mode."""
    ids, left_out, broken = [], {}, []
    for p in sorted(TESTS.glob("test_*.py")):
        for t in flatten(unittest.defaultTestLoader.loadTestsFromName(PREFIX + p.stem)):
            if not t.id().startswith(PREFIX):    # unittest's stand-in for a module that did not import
                broken.append(p.stem)
                continue
            tid = short(t.id())
            ids.append(tid)
            why = left_out_reason(t)
            if why:
                left_out[tid] = why
    return ids, left_out, broken


def area(check: str) -> str:
    return "contracts" if check.startswith("contract:") else check.split(".")[0]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", type=Path, default=DEFAULT_ROM, help="the 16 KiB image to judge (default: dist/)")
    ap.add_argument("-k", dest="only", action="append", default=[], metavar="TEXT",
                    help="only checks whose id contains TEXT, e.g. test_basic, contract:monitor., TestPascal")
    ap.add_argument("--list", action="store_true", help="list the tests left out as OpenII's own")
    ap.add_argument("--json", type=Path, metavar="FILE")
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    ap.add_argument("--limit", type=float, default=120.0, metavar="SECONDS",
                    help="time allowed for one check (default 120; the slowest takes a few seconds)")
    ap.add_argument("--all-failures", action="store_true", help="print every failure, not the first 40")
    a = ap.parse_args()

    why = refuse(a.image)
    if why:
        print(f"conformance: REFUSED {a.image}: {why}")
        return 2
    image = a.image.resolve()
    os.environ[CONFORMANCE_ENV] = "1"            # before any test module is imported, here or in a worker
    os.environ[IMAGE_ENV] = str(image)

    tests, left_out, broken = collect()
    from tools import contracts
    if a.list:
        for tid, reason in sorted(left_out.items()):
            print(f"{tid}\n    {reason}")
        pending = [p.stem for p in sorted(contracts.CONTRACTS.glob("*.json"))
                   if json.loads(p.read_text()).get("status") == PENDING]
        for cid in pending:
            print(f"contract:{cid}\n    {PENDING_WHY}")
        print(f"conformance: {len(left_out)} of {len(tests)} firmware tests are OpenII's own and left out; "
              f"{len(pending)} contracts are not measured yet")
        return 0
    wanted = lambda check: not a.only or any(k in check for k in a.only)
    cids = [p.stem for p in sorted(contracts.CONTRACTS.glob("*.json")) if wanted("contract:" + p.stem)]
    groups: dict[str, list[str]] = {}
    for tid in tests:
        if wanted(tid):
            groups.setdefault(tid.rsplit(".", 1)[0], []).append(tid)       # a class together: its fixture once
    tasks = [("tests", g) for g in groups.values()] + [("contracts", cids[i:i + 8]) for i in range(0, len(cids), 8)]
    if broken:
        print("conformance: could not load " + ", ".join(sorted(set(broken))))
        return 2
    if not tasks:
        print("conformance: VERDICT EMPTY  no check matches " + " ".join(a.only))
        return 2

    t0 = time.time()
    checks: dict[str, dict] = {}
    with ProcessPoolExecutor(max_workers=max(1, a.jobs), mp_context=multiprocessing.get_context("spawn")) as pool:
        for out in pool.map(run_task, tasks, [a.limit] * len(tasks)):
            checks.update(out)
    secs = time.time() - t0

    areas: dict[str, dict[str, int]] = {}
    for check, r in checks.items():
        row = areas.setdefault(area(check), {"pass": 0, "fail": 0, "not_run": 0, "openii_only": 0})
        row["fail" if r["outcome"] == "timeout" else r["outcome"]] += 1
    total = {k: sum(row[k] for row in areas.values()) for k in ("pass", "fail", "not_run", "openii_only")}
    judged = total["pass"] + total["fail"] + total["not_run"]
    verdict = "FAIL" if total["fail"] else "INCOMPLETE" if total["not_run"] else "PASS" if judged else "EMPTY"

    try:
        shown = image.relative_to(REPO)
    except ValueError:
        shown = image
    print(f"conformance: {shown}")
    print(f"  {'area':<22}{'pass':>6}{'fail':>6}{'not run':>9}   OpenII's own, left out")
    for name in sorted(areas, key=lambda n: (n != "contracts", n)):
        row = areas[name]
        print(f"  {name:<22}{row['pass']:>6}{row['fail']:>6}{row['not_run']:>9}   {row['openii_only'] or ''}")
    bad = sorted((c, r) for c, r in checks.items() if r["outcome"] in ("fail", "timeout", "not_run"))
    for check, r in bad if a.all_failures else bad[:40]:
        print(f"  {r['outcome'].upper():<8}{check}: {r['detail']}")
    if len(bad) > 40 and not a.all_failures:
        print(f"  ... and {len(bad) - 40} more (--all-failures, or --json FILE)")
    if a.json:
        a.json.write_text(json.dumps({
            "image": str(shown), "verdict": verdict, "seconds": round(secs, 1), "only": a.only,
            "counts": total, "areas": areas, "checks": dict(sorted(checks.items())),
        }, indent=1) + "\n")
    crow = areas.get("contracts", {"pass": 0, "fail": 0, "not_run": 0})
    print(f"conformance: VERDICT {verdict}  {total['pass']} of {judged} checks pass "
          f"({crow['pass']} of {crow['pass'] + crow['fail'] + crow['not_run']} contracts); "
          f"{total['openii_only']} of OpenII's own left out; {secs:.0f} s")
    return {"PASS": 0, "FAIL": 1, "EMPTY": 2, "INCOMPLETE": 3}[verdict]


if __name__ == "__main__":
    sys.exit(main())
