# Testing OpenII

## The tiers

| tier | what | cost | catches |
|---|---|---|---|
| build checks | `tools/build.py` | <1 s | overruns, misplaced entries, non-65C02 opcodes, undeclared zero-page/page-3 use, bad vectors, a reference CRC, image/listing disagreement |
| unit + firmware | `python3 -m unittest discover -s tests -t .` | ~3.5 min | CPU and bus model regressions; firmware properties from public docs (every screen cell, every PRBYTE value, the WAIT formula, window-bounded scroll, screen holes untouched, stack balance) |
| memory layout | `tools/layout.py` (`--check`) | ~1 s | `docs/memory-layout.md` out of step with the build: rerun it after any change that moves or resizes code (the unit tests compare it) |
| contracts | `tools/contracts.py` | ~40 s | spec-section-8 contracts: property assertions now, reference observations when research supplies them |
| conformance | `tools/conformance.py` (`--image FILE`, `-k TEXT`, `--list`, `--json FILE`) | ~40 s at 8 jobs | the contracts and the firmware tests as any image of the ABI is judged: ABI names only, the build's symbol file unread, OpenII's own tests left out. The gate runs it on this build's image; a new work runs it on its own |
| answers | `tools/answers.py` (`--check`, `--cycles`, `--update`) | ~10 s | the prose of the per-entry contracts' answers, which the contract runner does not read: every byte written below $0800, the cells of text page 1, the stack's working space, S while a key is waited for, the switches afterwards. Differences are compared with the recorded list, `tests/answers-known.json` (a unit test does the same), so one that comes, goes or changes is seen. Stack use, S at the key wait and INTCXROM during it are left by a ruling (docs/sources.md): recorded by contract, without figures. |
| CPU conformance | `tools/cpu_conformance.py` | ~40 s | the simulator's 65C02 against Klaus Dormann's published suites; the gate runs it only when `harness/cpu65c02.py` changed |
| smoke | `tools/smoke.py` | ~30 s | scenarios on the simulator **and** MAME; screens must agree between tiers |
| corpus | `tools/corpus.py scan DIR` then `run --jobs 8 [--resume]` | ~0.35 s an image at 8 jobs (1.5-2 s each) | the user's own disk images (plain, gzip or zip; ShrinkIt not read) booted with the candidate (Disk II, slot 6); outcomes clustered by first unsupported entry, ranked by distinct titles. One title in five is held out by a hash of its name: `run` skips it, `run --held-out` validates on it alone. A held-out title whose failure was looked into is named in `SEEN` with the date and the reason, and runs with the rest from then on. Not in the gate: the images are local. Reference side NOT_RUN (lab role), so no verdict |

## Disks

Committed scenarios may mount only **generated** media (`"media": {"flop1":
"generated:openii-bootdisk"}`), never a local or third-party image (the lint
refuses it). The test disk is assembled from `tests/media/bootsector.s` at
run time. MAME boots it through the real Disk II card ROM from your ROM set.
The simulator holds no card ROM bytes, so it boots through a stand-in card
(`Machine.install_boot_card`). The stand-in follows the documented boot
convention: it finds its slot through IORTS in real 65C02 code, puts sector 0
at $0800, and enters $0801 with X = slot × 16. The two screens must agree.

Every mounted image, generated or local, is a private copy. The runner
checks afterwards that the original's SHA-256 is unchanged.

## Two tiers, and why they must agree

The simulator (`harness/`) is fast, deterministic and inspectable: hooks at
any PC, every write recorded, cycle counts exact. It is also a hypothesis
about the hardware. MAME is the arbiter. Every smoke scenario runs on both,
and a screen difference is **TIER_DISAGREE**, a harness finding that is
reported apart from a firmware FAIL. That answers fgx's second question for
every test: "how does it fail when the HARNESS is broken rather than the
product?"

The simulator's floating bus returns seeded noise, never zero (spec 4: "do
not treat floating-bus low bits as zero"). Firmware that leans on those bits
breaks deterministically instead of passing by luck.

## Verdicts are explicit

- `harness.machine` outcomes: RETURNED, TRAP_UNSUPPORTED (a BRK in ROM: a
  stub or the fill), TRAP_UNDEFINED_OPCODE, HOOK_STOP, STOPPED_AT,
  WAITING_FOR_KEY, TIMEOUT. Nothing is inferred from silence.
- Contracts: PASS / FAIL / UNSUPPORTED / ERROR, plus a count of contracts
  with reference measurements. A property PASS is not a compatibility claim.
- Smoke: PASS / FAIL / TIER_DISAGREE / HARNESS_ERROR / NOT_RUN. Exit 2 means
  the MAME tier could not run, and the gate records that as **incomplete**.
- Gate: green / red / incomplete. Only green on a clean tree is releasable.

## Conformance: the same suite for any image

The contracts and the firmware tests are also the project's executable
description of the interface. `python3 tools/conformance.py --image FILE`
runs them on any 16 KiB image of $C000-$FFFF and reports how many pass, by
area, with a VERDICT line (PASS, FAIL, INCOMPLETE or EMPTY). What keeps them
portable:

- `Machine` resolves ABI names (`abi/entries.json`) and nothing else. An
  address is an int or `'$XXXX'`; bare hex digits are refused, because
  `FADD` is a label of this build.
- A test reaches a routine the ABI does not name the way a program does:
  the Pascal 1.1 entries through the offsets at $C30D-$C310, the interrupt
  handler through $FFFE, the cassette through its soft switches, the image's
  bytes through `image_bytes()`.
- A test of this build (its labels, stubs, unused bytes, layout) or of a
  choice that is OpenII's own (its banner, its signature characters, its
  report of an unsupported entry, behaviour the reference does not share) is
  marked `@openii_only("why")` (`harness/conformance.py`). Only inside one
  does `Machine.internal(name)` give a label from `dist/openii.sym.json`.
  `tools/conformance.py --list` prints each with its reason.
- A contract still awaiting its reference measurement is left out too: its
  assert is what OpenII does now.
- Under the tool the symbol file is not read at all, marked tests are
  skipped before their `setUp`, and every other test gets a record whatever
  happens: a failed class fixture fails each of its tests, a skip is "not
  run", a check over `--limit` seconds is a timeout. So the number of checks
  is the same for every image, and an empty image scores 0.

Two limits. An unmarked test is not thereby known to hold on the reference:
that is known only where a contract's `reference` block says so, and running
the suite on the reference would be the lab's work. And the tool keeps the
clean-room rule only as far as it can: before reading a byte it refuses a
file in the MAME ROM set's directory, an archive, and any file that is not
16,384 bytes; it cannot tell a reference image kept elsewhere, so it is run
only on images written under these rules.

## Guards that have been proved able to fail

Each checker has a test that hands it a broken input (`tests/unit/test_build.py`,
`tests/unit/test_harness.py`). A checker that passes by finding nothing looks
the same as one that stopped looking.

- Smoke manifests are linted: unknown keys (misspelt keys are not silently
  dropped), no description, implicit machine configuration, an expectation
  with no positive needle, a needle that also appears in typed input (the
  echo alone would satisfy it; `echo_ok` records a deliberate exception and
  why).
- The MAME adapter refuses a run unless FNV hashes of the loaded `:maincpu`
  region include both candidate halves. MAME prints WRONG CHECKSUMS for every
  candidate; that is expected, and only the hash match counts.
- The gate's lock exits 75 and prints SKIPPED.
- Retired smoke ops (`set_pc`) are refused with the reason.
- Contracts with an unknown `outcome` are an ERROR at validation, not a crash.
- The build refuses a global label sharing a line with a `:local` operand.
- Smoke refuses control characters in typed text (MAME's natural keyboard
  drops them) and an 80-column scenario (`cols80`) without `-aux ext80`.
- The probe's 80-column reader asserts it reads only the text page,
  $0400-$07FF, of the RAM devices.
- Lab tickets (`docs/lab-brief.md`) enter only through
  `tools/contracts.py --import`, which refuses unknown keys, unreviewed
  tickets, RAM at or above $C000, more than 64 bytes, instruction text,
  listing lines and runs of hex bytes (each refusal has a test).
- `docs/lab-request.md` (every contract awaiting a reference measurement,
  with its setup and questions: the hand-off to the research role) is
  regenerated by `python3 tools/contracts.py --questions docs/lab-request.md`;
  a test fails when it is stale.
- The build refuses a packed unit that ends in a bare label (it would name
  whatever the packer puts next: M5 found three, one of which sent INPUT into
  a math table once BASIC packed by size).
- The build refuses a missing `NOTICE` or one without Microsoft's or
  OpenII's copyright line. The contract runner's `basic` mode refuses a
  contract with no `setup.lines`, and its `prints` check fails on extra or
  different lines.
- Smoke refuses non-generated media and media without a disk controller;
  the MAME runner refuses a run that changed an original image; the boot
  stand-in refuses to boot when IORTS is not an RTS (the card cannot find its
  slot).

- The answers' guards (`tests/unit/test_answers.py`): each kind of
  difference is produced from a contract that has none by changing one
  statement of its answer (a value, a byte left off the list, a text cell,
  a cell left off the list, the working space, a switch, S while waiting);
  a list with one item in prose, or a row whose count is wrong, is refused
  whole, not half read; the run is entered as the lab entered it
  (S $F0, the lab's values before the call) without overwriting the
  setup's own bytes; and a difference that comes, goes or changes against
  the recorded list is reported.

- The conformance suite's guards (`tests/unit/test_conformance.py`): a
  label of this build, bare hex and an unknown name are refused as names;
  `Machine.internal()` fails outside a marked test and for a label the build
  lacks; `@openii_only` refuses an empty reason; a fail, an error, one
  failing subtest, a skip, an expected failure, a timeout and a failed class
  fixture are each not a pass; a filter that matches nothing is EMPTY, exit
  2; a copy of the image whose COUT1 returns at once fails, with the same
  number of checks; a file in the ROM set's directory is refused while it is
  unreadable.

## Flakes have numbers

`tools/smoke.py` journals each result in `build/results/smoke.jsonl` under a
key fingerprinting its inputs (ROM, scenario, MAME version). One key seen both
PASS and FAIL is a flake by definition.

## Writing a smoke scenario

See the docstring of `tools/smoke.py`. Prefer adding an expectation to an
existing scenario's snapshot (free) over a new boot. Name every slot in
`mame_args`. Each scenario must say what product failure it catches.

## Toolchain facts (measured, Merlin32 1.1.10, MAME 0.284)

- Merlin32 exits 1 on error and writes `error_output.txt`; `DS <addr>-*` with
  a negative count is an error, which is what makes fixed-address overruns fail.
- Merlin32's `XC` does **not** reject 65816 opcodes (`XBA` assembles), so the
  build checks every Code line against the 65C02 table.
- Merlin32 resolves `PUT ../` from the directory's real path. On macOS,
  temporary directories sit behind a `/var` → `/private/var` symlink.
- Merlin32 expressions evaluate left to right; use `{}` for grouping (fgx
  `docs/merlin32-reference.md`).
- The build assembles twice: pass 1 lays every packed unit end to end at
  `$1000` to measure it, pass 2 places them. A short branch from one unit to
  another, or to a fixed entry, is out of range in pass 1 even when the final
  addresses are close ("Bad Jump ... Too long"). Routines that branch to each
  other go in one unit, laid around the entries inside it (`io.s`, GETLNZ to
  NEWOUT); between units, use `JMP`/`JSR`.
- MAME's Lua `emu.add_machine_frame_notifier` returns a subscription that
  **must stay referenced** (keep it in a global). Device handles taken at
  script load time are not safe; `probe.lua` takes them in the first callback.
- MAME 0.284 `apple2ee` segfaults before its first frame when the byte at
  $FBC0 is $00. See the learning log.
- **Merlin32 resolves a `:local` operand in the previous global label's scope
  when the global label is on the same line** (`CMD_COLON BCC :mode` branched
  to the `:mode` of the routine above, silently). `tools/build.py`
  `lint_sources` refuses that shape: put the label on its own line.
- **Merlin32 accepts a `:local` defined twice in one global's scope** and
  sends every reference to the first (an inlined helper's `:main` made
  BRK80's copy loop branch back to the handler's start). `lint_sources`
  refuses it.
- MAME's frame notifier fires mid-instruction. Writing PC from Lua lands inside
  whatever instruction is in flight, so the result depends on timing. The smoke
  op `set_pc` is retired and the lint refuses it. Enter code with the Monitor's
  `G`, as a user would.
- MAME's natural keyboard **drops control characters** (a typed ctrl-P never
  arrived) and types about **one character every 6-7 frames**. Type a whole
  input sequence in one step and wait on its final output; a second `type`
  queues behind the first.
- MAME 0.284 `apple2ee` with `-aux ext80` has no memory shares. Main RAM is the
  `:ram` device's save item `0/reinterpret_cast<u8 *>(m_pointer.get())`
  (64 KiB) and auxiliary RAM is `:aux:ext80`'s `0/m_ram` (64 KiB). The probe
  reads 80-column text from those, not from the CPU's view, which the soft
  switches change. Only names and sizes were listed to find them.
