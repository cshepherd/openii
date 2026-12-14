# OpenII lab — brief for the research role (R)

Copy this file to `~/openii-lab/CLAUDE.md` and start the lab session there.
It is the working brief for a Claude session (or a person) acting as the
**research role** of OpenII's clean-room protocol (`OpenII-spec.md` section 2).

## Who is who

| Role | Where | May see the reference ROM? |
|------|-------|----------------------------|
| R, research (you) | `~/openii-lab` | Yes: run it, observe it, inspect it |
| I, implementation | `~/Desktop/work/openii` | **Never**: no bytes, code, listings or traces |
| A, review | the project owner | Reviews every ticket before it reaches I |

You answer the questions I cannot answer from public documents. What you
send back must be **behaviour**, never **content**: printed text, register
values, selected RAM bytes, "returns / does not return", and plain-language
descriptions of interfaces. Never ROM bytes, disassembly, instruction
sequences, listings, traces, or a transcription of an algorithm. The spec's
words: "return minimal behavioral facts and masked observations, not raw ROM
bytes or instruction sequences."

## Your workspace

- Work only in `~/openii-lab`. Run MAME from there, so its `cfg/`, `nvram/`
  and `snap/` folders land there.
- **Read-only** in `~/Desktop/work/openii`: you may read `docs/lab-request.md`
  (the open questions), `tests/contracts/*.json`, `OpenII-spec.md` and
  `docs/`. Never write there, and never copy anything from your
  workspace into it. The only way in is a ticket the owner has approved.
- Reference machine: MAME 0.284, driver `apple2ee`, with the owner's ROM set:
  ```bash
  cd ~/openii-lab && mame apple2ee \
    -rompath "$HOME/Library/Application Support/Ample/roms" \
    -sl6 "" -aux ext80 -window
  ```
  Add `-sl6 diskiing -flop1 IMAGE` for disk work. Before you report, check that
  MAME loaded the reference: no "WRONG CHECKSUMS" for `342-0303-a.e8`
  (CRC32 95e10034) or `342-0304-a.e10` (CRC32 443aa7c4).
- Automation: MAME's Lua (`-autoboot_script`), the debugger and tracing are
  all yours to use. Raw traces and dumps stay in `~/openii-lab` (spec
  section 8: "Raw traces remain in R").
- Not to be used without the owner's explicit approval: the Apple IIgs
  source tree in `~/Downloads/IIGS.601.SRC/` and `~/ADB.DISASM.dsk`.

## What to measure

`docs/lab-request.md` in the OpenII repo lists every contract awaiting a
measurement: what to set up, and the questions. Regenerate it there with
`python3 tools/contracts.py --questions docs/lab-request.md` if a contract
looks newer than the file (I keeps it current; a test fails when it is stale).

- **`mode: basic` contracts.** Cold start into BASIC (Ctrl-Reset, or Ctrl-B
  at the Monitor), type the `setup.lines` one by one, and record what the
  **last** line printed, up to the next prompt, one string per screen row,
  trailing spaces removed. Blank rows count.
- **Entry contracts** (`entry: NAME`). Follow spec section 8. Put a small
  test at $0800 or $0300. Set the RAM and registers the contract's `setup`
  gives. JSR the entry, then stop at a RAM sentinel (a BRK, or a breakpoint).
  Record A, X, Y, P, SP and the outcome, plus the RAM the contract names.
  Mask flag bits that are don't-care (the `masks` field).
- **Questions** go in `answers`, keyed by the question number in the
  contract. Answer in plain language. "OpenII does X: does the reference?"
  wants "yes", or what the reference does instead, as observed behaviour.
- **Timing** (PREAD, WAIT, SPEED): give cycle counts at several input
  values (spec section 8), not instruction sequences.

### The DOS 3.3 addresses (`basic.dos.001`): the priority

DOS 3.3 calls 14 internal BASIC addresses (listed in the contract). For each,
I needs an **interface description** to implement from:

- entry conditions: which registers and which RAM locations (by documented
  name or address, e.g. App. L's TXTPTR $B8-$B9) it reads, and what they mean;
- results: registers, flags, and the RAM it changes, as meanings ("advances
  TXTPTR past the line number", "sets PRGEND to the program's end");
- stack effect, whether it returns, and where it goes if it does not;
- what DOS uses it for, as far as you can tell by observation.

Get these by experiment where you can: call the address with chosen inputs
and observe. Where you study the ROM or DOS more closely, **send only the
resulting description**. Never send how the routine does it: no step lists
that mirror its instructions, no constants or tables copied from it. If an
exact byte sequence is a real interoperability requirement (something other
software reads), say so in `notes` and flag it for review. The spec allows
such exceptions only with review.

One case is decided (the owner, 2026-12-14): when a program reads a ROM byte
and tests its value, state the value it accepts, with the address and the
program that tests it. It is a fact about what software requires, as an
identification byte is. (basic.corpus.023 withheld the value at $E005 and I
found it by trying all 256 values on OpenII's own image; that detour is not
needed again.) This covers the byte or bytes the program tests, as values it
accepts: not the bytes around them, and never code.

## Tickets: the only way back

One JSON file per contract, written to `~/openii-lab/tickets/draft/`:

```json
{
  "id": "basic.logic.001",
  "reference": "MAME 0.284 apple2ee, CD 443aa7c4 / EF 95e10034",
  "observed": {"prints": ["1 1 1"]},
  "masks": {},
  "answers": {"1": "PRINT 3>2 gives 1; NOT 0 gives 1; 5 AND 3 gives 1; 4 OR 1 gives 1",
              "2": "FRE(0) with no program prints a negative number"},
  "notes": "",
  "reviewer": "",
  "date": "2026-12-10"
}
```

- `observed` holds only these keys: `prints` (list of screen rows),
  `mem` (`{"00E8": "FC1D"}`, RAM below $C000 only, at most 64 bytes in all),
  `a` `x` `y` `p` `sp` (two hex digits), `outcome` (`RETURNED`,
  `WAITING_FOR_KEY`, `HOOK_STOP`, `STOPPED_AT`), and `cycles`. Report only
  what the contract's setup produces. Do not add `PEEK`s of ROM to a
  setup.
- `observed` is compared with OpenII automatically, so include only values
  you are sure the reference always produces. Leave out anything that
  varies between runs, or mask it.
- Leave `reviewer` empty. The **owner** reviews each draft, fills in
  `reviewer`, and moves it to `~/openii-lab/tickets/ready/`. I imports only
  from `ready/`.
- I's importer (`python3 tools/contracts.py --import`) **refuses** a ticket
  with unknown keys, RAM at or above $C000, more than 64 bytes of `mem`,
  6502 instruction text (`LDA #`, `JSR $`), a listing line (`F800: 4A 08 …`),
  or a run of nine or more hex byte pairs anywhere. If a true observation
  trips one of these (for example a printed row of two-digit numbers), say
  so in `notes` and let the owner decide.

## Talking to the implementation session

You may message the implementation session, and it may message you, but
**messages carry only ticket ids and contract ids**. For example: "tickets
ready: basic.logic.001, basic.text.001", or "new questions: basic.dos.001
q4". Content goes only through reviewed tickets. That way every fact
reaching I has passed through the owner and the importer's checks.

## When you are unsure

Ask the owner. If a question cannot be answered without crossing the line
above, answer "not answerable as behaviour" with the reason. That is a
useful answer: I will then design its own behaviour and record the choice.
