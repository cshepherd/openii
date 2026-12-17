#!/usr/bin/env python3
"""gate.py -- build, test, and record the verdict for this commit LOCALLY.

  python3 tools/gate.py            the gate
  python3 tools/gate.py --no-mame  everything but the MAME tier (receipt: incomplete)

Steps (each logs to .gate/<sha>.<step>.log):
  build       tools/build.py
  tests       unit + firmware property tests (includes build fault-injection and reproducibility)
  contracts   tests/contracts against the candidate (UNSUPPORTED is counted, not failed)
  conformance tools/conformance.py: the contracts and firmware tests as any image of the ABI
              is judged (ABI names only, the build's symbol file unread)
  cpu         Klaus Dormann's suites, only when harness/cpu65c02.py changed since its last pass
  smoke       tests/smoke on the simulator AND MAME; the two tiers must agree

Lessons carried over from ../fgx (docs/testing.md there):
  * NO RECEIPT IS NOT GREEN.  .gate/<sha>.json is what a release reads; a gate
    that did not run leaves none.
  * NOT RUN IS NOT GREEN.  A step that could not run (no MAME, no network)
    makes the verdict "incomplete", which is not releasable.
  * A VERDICT IS NEVER ERASED.  Every run appends to .gate/history.jsonl, and a
    green receipt records reds_before: how often this commit failed first.
  * A HELD LOCK EXITS 75 (EX_TEMPFAIL) and prints SKIPPED, so a caller that
    reads only $? is not told "passed" by a gate that never ran.
  * A dirty tree gets a receipt marked dirty: it describes no commit.

Exit: 0 green, 1 red, 3 incomplete, 75 another gate holds the lock.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GATE = REPO / ".gate"
LOCK = Path(os.environ.get("OPENII_GATE_LOCK", REPO / ".gate.lock"))
PY = sys.executable


def git(*args) -> str:
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def step(name: str, sha: str, cmd: list[str]) -> tuple[int, float, str]:
    t = time.time()
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    log = p.stdout + p.stderr
    (GATE / f"{sha}.{name}.log").write_text(log)
    tail = [ln for ln in log.strip().splitlines() if ln.strip()][-1:] or [""]
    return p.returncode, time.time() - t, tail[0]


def main() -> int:
    no_mame = "--no-mame" in sys.argv
    GATE.mkdir(exist_ok=True)
    try:
        LOCK.mkdir()
    except FileExistsError:
        msg = f"gate: SKIPPED: {LOCK} is held by another gate (rmdir it if that gate is dead)"
        print(msg)
        print(msg, file=sys.stderr)
        return 75
    try:
        return run(no_mame)
    finally:
        LOCK.rmdir()


def run(no_mame: bool) -> int:
    sha = git("rev-parse", "HEAD") or "nocommit"
    dirty = bool(git("status", "--porcelain", "--untracked-files=no")) or sha == "nocommit"
    steps: dict[str, dict] = {}
    incomplete: list[str] = []

    def record(name, rc, secs, tail, ok_codes=(0,), notrun_codes=()):
        state = "pass" if rc in ok_codes else "not_run" if rc in notrun_codes else "fail"
        steps[name] = {"state": state, "rc": rc, "s": round(secs, 1), "last": tail}
        print(f"gate: {name:<10} {state.upper():<8} {secs:6.1f}s  {tail}")
        if state == "not_run":
            incomplete.append(name)
        return state == "pass"

    if record("build", *step("build", sha, [PY, "tools/build.py"])):
        record("tests", *step("tests", sha, [PY, "-m", "unittest", "discover", "-s", "tests", "-t", "."]))
        record("contracts", *step("contracts", sha, [PY, "tools/contracts.py"]))
        # the firmware tests and contracts again as another image is judged:
        # ABI names only, the build's symbol file unread (exit 3: a check did not run)
        record("conformance", *step("conformance", sha, [PY, "tools/conformance.py"]), notrun_codes=(3,))

        core = hashlib.sha256((REPO / "harness/cpu65c02.py").read_bytes()).hexdigest()[:16]
        stamp = GATE / f"cpu-conformance.{core}.ok"
        if stamp.exists():
            steps["cpu"] = {"state": "pass", "rc": 0, "s": 0, "last": f"cached: core {core} passed before"}
            print(f"gate: {'cpu':<10} PASS        0.0s  cached for core {core}")
        elif record("cpu", *step("cpu", sha, [PY, "tools/cpu_conformance.py"]), notrun_codes=(2,)):
            stamp.write_text("")

        if no_mame:
            steps["smoke"] = {"state": "not_run", "rc": None, "s": 0, "last": "--no-mame"}
            incomplete.append("smoke")
            print(f"gate: {'smoke':<10} NOT_RUN     0.0s  --no-mame")
        else:
            record("smoke", *step("smoke", sha, [PY, "tools/smoke.py"]), notrun_codes=(2,))

    failed = [n for n, s in steps.items() if s["state"] == "fail"]
    verdict = "red" if failed else "incomplete" if incomplete else "green"
    history = GATE / "history.jsonl"
    reds_before = 0
    if history.exists():
        for ln in history.read_text().splitlines():
            try:
                h = json.loads(ln)
            except json.JSONDecodeError:
                continue
            reds_before += h.get("sha") == sha and h.get("verdict") == "red"
    rom = REPO / "dist/openii-iie-enhanced.rom"
    receipt = {
        "sha": sha, "dirty": dirty, "verdict": verdict, "failed": failed, "not_run": incomplete,
        "steps": steps, "reds_before": reds_before,
        "rom_sha256": hashlib.sha256(rom.read_bytes()).hexdigest() if rom.exists() else None,
        "releasable": verdict == "green" and not dirty, "ts": int(time.time()),
    }
    (GATE / f"{sha}.json").write_text(json.dumps(receipt, indent=1) + "\n")
    with open(history, "a") as f:
        f.write(json.dumps({k: receipt[k] for k in ("sha", "dirty", "verdict", "failed", "not_run", "ts")}) + "\n")
    why = f" (failed: {', '.join(failed)})" if failed else f" (not run: {', '.join(incomplete)})" if incomplete else ""
    print(f"gate: VERDICT {verdict.upper()}{why}  {sha[:12]}{' DIRTY' if dirty else ''}"
          f"{'  releasable' if receipt['releasable'] else ''}")
    return {"green": 0, "red": 1, "incomplete": 3}[verdict]


if __name__ == "__main__":
    sys.exit(main())
