# OpenII — working rules for agents

OpenII is clean-room firmware for the enhanced Apple IIe (spec: `OpenII-spec.md`).
**This repository is the implementation side (role I, `openii-rom`).**

## Clean-room rules (spec section 2) — not negotiable

- Never read, fetch, open, hash-dump or disassemble reference Apple ROMs, ROM
  listings or disassemblies (including the spec's "R only" links), or
  instruction traces of reference firmware. Not even "just to check".
- Never run the reference firmware to observe it. Baseline/reference runs are
  the lab/research role's job, outside this workspace.
- Inputs allowed: this spec, public manuals and technical notes (used as
  references, not text to copy), reviewed contracts in `tests/contracts/`,
  and original test code.
- MAME runs here use the user's ROM set ONLY for the unchanged character,
  keyboard and card ROMs. `harness/mame.py` puts the candidate first and
  refuses any run whose loaded region is not the candidate (it checks FNV
  hashes inside MAME; no ROM byte leaves the emulator). Keep it that way.
- If a needed fact (an address, an ID byte, a register contract) is not in a
  public document or a reviewed contract, add a `questions` entry to a
  contract or a `verify: true` entry in `abi/entries.json`. Do not fill it in
  from memory: pretraining exposure is exactly what review guards against.
- Write original code. No Apple branding or messages.

## Workflow

```bash
python3 tools/build.py          # dist/: image, halves, symbols, manifest
python3 -m unittest discover -s tests -t .   # ~3.5 min: unit, firmware, harness self-tests
python3 -m unittest tests.firmware.test_basic  # one module while working (seconds to half a minute)
python3 tools/contracts.py      # ~40 s. contracts: PASS / FAIL / UNSUPPORTED, reference denominators
python3 tools/conformance.py    # ~40 s. contracts + firmware tests as any image is judged (--image FILE)
python3 tools/smoke.py          # ~30 s. sim + MAME tiers, must agree
python3 tools/gate.py           # ~6 min. all of it, writes .gate/<sha>.json; exit 75 = lock held, retry
```

- Read the gate's VERDICT line, not just `$?`. `incomplete` (exit 3) is not green.
- A new ABI entry goes in `abi/entries.json`; the build places it and fails on
  overrun. Unimplemented entries stay `stub` (BRK): never silently succeed.
- Zero page and page 3: only addresses named in `src/defs.s`. The build
  refuses others. A new private scratch location needs a contract.
- Firmware tests name ABI entries only (`Machine` refuses any other name). A
  test of this build, or of a choice that is OpenII's own, is marked
  `@openii_only("why")`; only there does `Machine.internal()` give a label.
  `tools/conformance.py` runs only images written under the rules above:
  never a reference ROM.
- Every checker must be shown to fail (see `tests/unit/test_build.py`,
  `tests/unit/test_harness.py`). Add the failing case with the check.
- Merlin32 traps are in `docs/testing.md` ("Toolchain facts").
