# OpenII ROM — initial engineering specification
Version 0.1 • Target: Enhanced Apple IIe, NTSC, 128 KiB, 65C02

## 1. Charter and acceptance
Produce independently implemented, freely redistributable motherboard firmware, assembled with Merlin32, usable without emulator traps on a physical IIe. First release targets the enhanced IIe; II+, unenhanced IIe, IIc and IIGS legacy firmware are later profiles. The initial experiment replaces CPU ROM only; keyboard, character generator and peripheral ROMs remain unchanged in paired tests. This is not yet a completely open machine image. Do not distribute reference ROMs or commercial disk images. Use MIT or BSD-2-Clause for original work, retain third-party notices; legal review before release.

Success gates: reproducible 16,384-byte image; reset and monitor work; unchanged Disk II card boots DOS 3.3 and ProDOS 8; 40/80-column I/O works; Applesoft programs execute; corpus results published with exact denominators; physical IIe smoke test. No claim of compatibility beyond tested behavior.

## 2. Clean-room protocol
Three isolated roles: research (R), implementation (I), review (A). R may inspect lawfully obtained ROMs, listings and traces; I sees only approved functional contracts and original test code; A reviews both. Separate repos, credentials, context histories, retrieval indexes and tool mounts. I must not access reference source, disassembly, reference ROM files or instruction traces. A test service executes reference binaries outside I's workspace. R may derive tests from source by identifying observable branches and generating inputs, not by transcribing algorithms. Review all tests for expressive text, copied code, lookup tables, artwork or substantial original output. Return minimal behavioral facts and masked observations, not raw ROM bytes or instruction sequences. Document exceptions where specific bytes are interoperability requirements; require review. Pretraining exposure cannot be excluded; independent design and similarity review remain necessary. This procedure is evidence of independence, not a legal guarantee.

Repositories: `openii-research` (private), `openii-contracts` (reviewed), `openii-rom` (public), `openii-lab` (runner; reference assets locally provisioned). Each contract records model, ROM hash, source category, observed preconditions, inputs, outputs, clobbers, side effects, tolerance, reviewer, test ID. Audit agent returns sanitized tickets only. Preserve decision logs and build provenance. Treat copyrighted manuals as references, not text to reproduce.

## 3. Physical image and address map
Raw image offset = CPU address minus $C000. First 8 KiB is CD ROM, second 8 KiB EF ROM. Enhanced IIe reference MAME identifiers: 342-0304-a.e10 (CD, CRC32 443aa7c4), 342-0303-a.e8 (EF, CRC32 95e10034). Validate actual reference files locally; do not spoof reference hashes.

| Address | Role |
|---|---|
| $0000–$01FF | zero page and stack; ALTZP selects main/aux |
| $0200–$03FF | input buffer, vectors, system workspace |
| $0400–$07FF | text page 1, main/aux for 80-column |
| $0800–$0BFF | text page 2; overlaps normal program RAM |
| $2000–$3FFF / $4000–$5FFF | hi-res pages 1/2 |
| $C000–$C0FF | I/O overlay, not executable motherboard ROM |
| $C100–$C7FF | selected internal or slot firmware |
| $C800–$CFFF | expansion ROM window, internal/external ownership |
| $D000–$F7FF | BASIC and firmware, overlayable by language-card RAM |
| $F800–$FFFF | Monitor and CPU vectors, overlayable by LC RAM |
| $FFFA/$FFFC/$FFFE | little-endian NMI/reset/IRQ vectors |

The above is an allocation baseline, not a requirement to copy Apple's private layout. Keep required external addresses and signatures fixed. Fill unused physical bytes deterministically (e.g. $FF). Do not rely on executing bytes beneath I/O. Preserve slot/C8 mapping and release behavior, including internal slot 3 selection.

## 4. Hardware interface seed table
W = write access; R = read; RW = access triggers action, unless otherwise noted. Data generally irrelevant on switch writes. Do not treat floating-bus low bits as zero.

| Address | Access | Behavior |
|---|---|---|
| C000/C001 | W | 80STORE off/on |
| C002/C003 | W | RAMRD main/aux |
| C004/C005 | W | RAMWRT main/aux |
| C006/C007 | W | INTCXROM external/internal |
| C008/C009 | W | ALTZP main/aux |
| C00A/C00B | W | SLOTC3ROM internal/external |
| C00C/C00D | W | 80COL off/on |
| C00E/C00F | W | ALTCHARSET off/on |
| C000 | R | keyboard latch; bit 7 strobe |
| C010 | RW | clear keyboard strobe; read has key-down semantics |
| C011–C019 | R | bit 7: bank2, LC RAM read, RAMRD, RAMWRT, INTCXROM, ALTZP, SLOTC3ROM, 80STORE, vertical blank status respectively; verify VBL polarity |
| C01A–C01F | R | bit 7: TEXT, MIXED, PAGE2, HIRES, ALTCHARSET, 80COL |
| C020 / C030 | RW | cassette output / speaker toggle |
| C050/C051 | RW | graphics/text |
| C052/C053 | RW | full/mixed |
| C054/C055 | RW | page 1/2 |
| C056/C057 | RW | lo-res/hi-res |
| C058–C05F | RW | annunciator pairs off/on; AN3 and double-hi-res interactions require model-specific tests |
| C060–C063 | R | cassette input, buttons/open-apple/closed-apple inputs; verify aliases |
| C064–C067 | R | paddle timer status |
| C070 | RW | trigger paddle timers |
| C080–C08F | access sequence | language-card bank/read/write control |
| C090–C0FF | device-defined | slots 1–7 I/O; base C080 + 16*slot |
| CFFF | access | release expansion-ROM selection; test exact mapping |

LC seed matrix: C080 bank2 RAM read/write disabled; C081 bank2 ROM read/write enable sequence; C082 bank2 ROM read/write disabled; C083 bank2 RAM read/write enable sequence. C088–C08B select bank1 equivalents; C084–C087 and C08C–C08F aliases. Odd-switch read sequence enables writes; characterize interruption and write-access effects. Test ALTZP selecting LC main/aux and 80STORE overriding RAMRD/RAMWRT for display ranges; PAGE2/HIRES interactions. These are hardware contracts, not features to emulate in ROM. Test emulator first with reference firmware.

## 5. Fixed-address firmware ABI seed
Names and addresses below are interface identifiers, not implementation prescriptions. Each needs a measured register/flag/stack/ZP contract; undocumented aliases are discovered by corpus instrumentation. Do not assume every routine preserves registers or returns via RTS.

| Entry | Name | Observable purpose / first tests |
|---|---|---|
| F800 | PLOT | plot lo-res block; all 40x48 positions, both nibbles |
| F819 | HLINE | horizontal lo-res line; bounds and inclusive endpoints |
| F828 | VLINE | vertical lo-res line |
| F832 | CLRSCR | clear lo-res screen |
| F836 | CLRTOP | clear upper lo-res region |
| F864 | SETCOL | set packed drawing color |
| F871 | SCRN | read lo-res pixel |
| FB1E | PREAD | paddle sampling, timeout, returned value |
| FB39 | SETTXT | text mode/window |
| FB40 | SETGR | graphics mode/window |
| FB5B | TABV | vertical cursor positioning |
| FC22 | VTAB | cursor row to screen base; verify revision |
| FC58 | HOME | clear current text window and home cursor |
| FCA8 | WAIT | delay; timing contract under nominal clock |
| FD0C | RDKEY | keyboard through input hook |
| FD1B | KEYIN | default keyboard input |
| FD6A | GETLN | prompted line input/editing |
| FD8E | CROUT | carriage return |
| FDDA | PRBYTE | two hexadecimal digits |
| FDE3 | PRHEX | hexadecimal digit |
| FDED | COUT | dispatch character via CSW |
| FDF0 | COUT1 | default screen output |
| FE89 | SETKBD | restore keyboard hook; verify address |
| FE93 | SETVID | restore video hook |
| FF3A | BELL | bell behavior; verify target revision |
| FF59 | OLDRST | legacy reset entry; verify behavior |
| FF69 | MON | Monitor entry, nonreturning |
| E000/E003 | BASIC entries | cold/warm entry hypotheses; verify exact target behavior |

Other priority contracts: reset at vector target, IRQ/NMI/BRK, monitor command parser, examine/deposit/go, input/output redirection, cassette entry points, slot scan, 80-column PR#3/IN#3, C300 entry and expansion window, firmware identification reads. Research must enumerate every documented entry and distinguish calls from data reads. Do not assume unverified seed entries are final.

### Shared RAM ABI
$20 WNDLFT, $21 WNDWDTH, $22 WNDTOP, $23 WNDBTM, $24 CH, $25 CV, $28–29 BASL/BASH, $30 COLOR (lo-res), $32 INVFLG, $33 PROMPT, $36–37 CSW, $38–39 KSW, $3C–43 monitor address operands, $0200 input buffer, $03F2–03F3 reset vector, $03F4 reset validation byte, $03FE–03FF IRQ vector. Verify enhanced IIe-specific workspace, vectors and reset validation behavior before coding. BASIC pointer seed: $67 TXTTAB, $69 VARTAB, $6B ARYTAB, $6D STREND, $6F FRETOP, $73 MEMSIZ. Discover live ranges and interactions with DOS/ProDOS. Avoid allocating private scratch in established public workspace or screen holes without contract.

Text row offset formula (zero-based): (row & 7)*$80 + floor(row/8)*$28; add $0400 or $0800 and column. Hi-res row offset: (row & 7)*$400 + ((row>>3)&7)*$80 + (row>>6)*$28. For 80 columns, verify even columns auxiliary and odd main, cursor and window behavior. Treat screen holes as preserved unless a contract explicitly permits modification.

## 6. Functional work packages
A. Reset: distinguish power-on and warm reset; establish stack, decimal mode, vectors, switches, display and slot selection; preserve warm-reset program/workspace as required. Test control-reset, open-apple reset/self-test, no boot card, different slots, LC RAM mapped, 80COL enabled. Avoid reproducing Apple logo/messages unless licensed; normalize expected branding differences.
B. Monitor: dispatch hooks, 40-col windows, scrolling, inverse/normal/flash, cursor, CR/backspace, line editing, hex formatting, memory examine/deposit, address parsing, GO, register/BRK behavior. Test hooks with synthetic routines and unusual register values.
C. Internal peripheral firmware: 80-col entry protocol, cursor and escape commands, main/aux switching, slot ROM selection and C800 ownership, restoration of state and screen holes. Test PR#3, IN#3, DOS output redirection and ProDOS text drivers.
D. Graphics/timing: lo-res, text, paddles, wait, bell; BASIC hi-res functions; ensure pixel boundaries, color parity and timing-dependent callers.
E. BASIC: tokenize/detokenize, linked line layout, statement execution, expressions, numeric format, strings, arrays, control flow, errors, I/O, graphics, memory access, ampersand hook, USR, CALL, DOS interactions and floating-point ROM entry points. Evaluate MIT-licensed Microsoft BASIC-M6502 separately, including its Apple II configuration; do not assume it implements all Applesoft extensions or exact memory ABI. If reused, preserve notices and track lineage. Test saved tokenized programs as well as typed source. Initial BASIC-free build must explicitly report unsupported calls, not silently succeed.
F. Diagnostics and ID: self-test, revision probes, fixed signature bytes where needed for interoperability, ROM checksum expectations, keyboard/aux checks. Document intentional differences. Avoid reproducing private implementation solely to satisfy checksum unless justified and reviewed.

## 7. Merlin32 build plan
Use a pinned Merlin32 release and 65C02-compatible source. Prefer a host-side image packer over ambiguous multi-ORG output behavior. Assemble fixed-address segments individually, or generate a single monotonic source with explicit padding and fixed entry stubs. Research the exact Merlin32 invocation and directives for the pinned version; the example below is schematic until a smoke build confirms it.

```
openii-rom/
  src/{reset,monitor,text40,text80,graphics,basic,slots,diagnostics}/
  targets/iie-enhanced.json
  abi/entries.json
  tools/{generate_layout.py,pack_rom.py,verify_rom.py}
  tests/{unit,contracts,integration}/
  Makefile
  dist/
```

Segment example (Merlin syntax to validate):
```
        ORG $F800
        DSK plot.bin
PLOT    JMP PlotImpl
```
The example is only meaningful when PlotImpl is defined in the same assembly or resolved by the chosen linking strategy. Generate EQU definitions for fixed exports and assigned implementation addresses from a common manifest. For closely spaced entry points, use short branches/shared entry code where needed; a three-byte JMP cannot fit every possible entry spacing. Fail on overlap, missing required symbol, unexpected file header, overrun, vector error or non-determinism. Pack raw segments into a 0x4000 FF-filled buffer; split at 0x2000. Produce `openii-iie-enhanced.rom`, `openii-cd.bin`, `openii-ef.bin`, symbol map, SHA256 and build manifest. Make targets: build, verify, test-unit, test-smoke, test-corpus, report. Reproducibility: no timestamps in ROM; record tools and commit externally.

MAME adapter: pin emulator commit, inspect apple2ee ROM declarations and use a dedicated development ROM path or custom driver/ROM definition; stock MAME may warn about changed hashes. Keep reference and candidate paths isolated, leave character/keyboard/card assets identical. Verify loaded bytes via region hash in trusted runner. AppleWin/other emulator adapters must independently verify expected ROM format. No emulator patch is part of production firmware.

## 8. Differential test contracts
Start a small RAM-resident test at $0800 or other safe workspace; ensure code doesn't collide with BASIC or display memory under test. Initialize deterministic RAM and CPU state; install synthetic hooks, set switches via actual hardware accesses. Call entry with JSR from RAM and stop at a RAM sentinel return address or expected nonreturning milestone. Capture A/X/Y/P/SP, PC outcome, selected RAM regions, touched addresses, mapped bank, device events and cycle counts where applicable. Mask only documented/observed don't-care bits. Do not compare all internal RAM blindly. Test both valid and adversarial states; separate undefined inputs.

Example contract (not measured yet):
```
id: monitor.cout.dispatch.001
entry: 0xFDED
setup: {csw: 0x0900, a: 0xC1}
hook: {address: 0x0900, behavior: record_a_then_rts}
assert: {hook_calls: 1, hook_a: 0xC1, returns: true}
measure: [registers, flags, stack_delta, writes]
status: pending_reference_measurement
```
R should generate test families from documented interfaces and from analysis of original source control-flow paths, including arithmetic boundary inputs, carry/decimal states, loops, error paths and alias entries. A approves each emitted test. Raw traces remain in R. Store expected values only for observable behavior; not arbitrary ROM contents. For BASIC, compare externally visible numeric results, token streams required for file compatibility, error category/location and state across sequences. Include randomized seeds and shrinking. For WAIT and PREAD, measure cycles at several input values, not instruction sequences. Add property tests independent of original firmware.

Initial tests: all 16 colors across every lo-res cell; every text row/column and control char; partial windows and scroll; hook dispatch; stack balance; keyboard editing; LC/aux permutations; 80-col mode transitions; reset vector valid/invalid; boot scan with multiple cards; BASIC token round trips and floating point edge cases. Import a2audit only after reviewing relevant code provenance.

## 9. Corpus runner
Create manifest of locally held .dsk/.do/.po/.nib/.woz images with SHA256, format, title, boot disk, companion disks, expected machine/RAM, input script, timeout and reference status. Group multi-disk sets and deduplicate exact hashes; report unique titles as well as disk count. No downloading or redistributing copyrighted dumps as part of public CI. Use disposable overlays; never write originals. Fix CPU speed, NTSC, RAM seed, emulator version, card types/slots and boot media; disable nondeterministic external inputs. Baseline reference runs first, then candidate, same recipe. Input scripts should wait for semantic milestones rather than absolute time whenever possible.

Execution tiers: boot at 5/15/60 emulated seconds; attract mode or prompt interaction; title-specific gameplay/application scripts; extended sessions for selected titles. Compare normalized screen text and rendered graphics at milestones, disk read/write behavior, audio events when relevant, firmware calls and return behavior. Do not require exact frame or cycle match for faster code. Use screenshot hashes only when stable; masks for blinking cursor, branding and clock, document all masks. Screen match alone is insufficient; detect loops, crashes, unexpected reset and repeated I/O failure. Run each reference twice if unstable; mark flaky separately.

Classify PASS (all specified checks), DIVERGENT, FAIL, INCONCLUSIVE, REFERENCE_FAIL, NOT_RUN. Denominator = reference-pass eligible cases; publish inconclusive separately, do not count as pass. Report boot-only vs interactive coverage. Maintain held-out corpus partition to catch overfitting. Cluster failures by first externally visible divergence, entry address and hardware profile; prioritize by number of affected distinct titles.

Instrumentation: MAME Lua memory taps can collect bus accesses; distinguish instruction fetch from data reads using CPU/debugger instrumentation rather than assuming a tap identifies them. Record RAM-to-ROM control transfers, including JMP and interrupt entry; track actual ROM mapping, not address alone. Exclude LC RAM and external card accesses from motherboard ABI counts. Record external ROM data-read address/length and consumer purpose on R side; don't export original bytes automatically. Build a heat map of undocumented ABI usage and promote frequently observed behavior into contracts. Use uninstrumented reruns for timing-sensitive titles.

Runner CLI proposal: `lab baseline --manifest corpus.jsonl`, `lab compare --rom dist/openii-iie-enhanced.rom --jobs 8`, `lab triage`, `lab report`. JSONL results: image hash, scenario ID, reference/candidate ROM hashes, emulator commit, seed, emulated duration, milestones, classification, sanitized ticket IDs. Keep raw artifacts private; publish summaries and original test code. Parallel worker processes with wall-clock watchdog and bounded emulated time; cache baseline keyed by complete machine configuration. Estimate throughput only after measuring real runner performance.

## 10. Milestones and learning log
M0: prove isolated reference runner and packer; original-vs-original paired run passes. M1: monitor reset, keyboard, display, hooks. M2: DOS 3.3/ProDOS boot with original Disk II firmware. M3: 80-col/aux/LC compatibility. M4: BASIC and graphics. M5: full corpus iterative fixes, held-out validation, physical hardware. M6: independently licensed card/character/keyboard ROMs and configurable builds. Do not conflate phase estimates with guarantees.

Record for OpenGS: number of contracts and undocumented entries, source-derived vs black-box test yield, failure categories, false positives, agent isolation incidents, bytes used per module, time per work package, physical/emulator discrepancies, performance changes and audit outcomes. Preserve a portable contract runner and build manifest scheme; do not assume IIe firmware is directly reusable in IIGS without bank/ABI adaptation.

## 11. Reference links
Public documentation and tools (research-side source listings marked restricted):
- Apple IIe Reference Manual: https://applelogic.org/files/AIIEREF.pdf
- Soft switch index: https://stason.org/TULARC/pc/apple2/programmer/004-I-d-like-to-do-some-serious-Apple-II-programming-Whe.html
- Monitor entry index: https://fileformats.org/code/program/apple2/machine-code/
- ROM disassembly (R only): https://arcarc.xmission.net/Web%20Archives/6502disassembly.com/a2-rom.html
- Apple II Source (R only): https://github.com/cmosher01/Apple-II-Source
- Microsoft BASIC MIT source: https://github.com/microsoft/BASIC-M6502
- a2audit: https://github.com/zellyn/a2audit
- Merlin32: https://github.com/digarok/merlin32
- MAME Lua memory API: https://docs.mamedev.org/luascript/ref-mem.html
- MAME source: https://github.com/mamedev/mame

This v0.1 is a seed specification, not a completed measured ABI, assembled ROM or executed test suite. Addresses marked verify and all inferred register contracts require reference validation. No reference ROM/source was executed or copied into this document. First task for research agent: produce reviewed machine-readable contracts for reset, COUT, RDKEY, HOME, PRBYTE, 80-column activation and slot boot. First task for implementation agent: build the packer and test harness without reference access.
