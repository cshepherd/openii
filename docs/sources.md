# Sources

Public documents the implementation was written against. They are references
for *interfaces* (entry addresses, documented zero-page and page-3 locations,
user-visible command syntax), never text or code to copy. Codes are those used
in `abi/entries.json` `source` fields and in source comments.

| Code   | Document | Used for |
|--------|----------|----------|
| SPEC   | `OpenII-spec.md` section 5 (`spec-seed`) | the seeded entry list |
| REF82  | *Apple IIe Reference Manual* (1982), archive.org scan, OCR text | Monitor routine table (App. D), Monitor commands (ch. 5), GETLN editing |
| TRM87  | *Apple IIe Technical Reference Manual* (1987), archive.org scan, OCR text (prose and tables only) | Monitor routine table (App. C), zero page (Table 4-1), page 3 vectors (Table 4-11), BRK handling (ch. 4), Monitor commands (ch. 3), identification bytes; M3: 80-column firmware (ch. 3: activation, Tables 3-3b, 3-6, 3-9, 3-10), AUXMOVE/XFER (Tables 4-8 to 4-10), reset (p.93), slot-3 screen holes (Table 6-3), MSLOT (p.134), the interrupt handler and memory-state byte (Tables 6-8 to 6-10, pp.147-156), Pascal 1.1 protocol bytes (Tables 6-6, 6-7); M5: the hi-res display map and dot bits (pp.23-37, Figure 2-9), display and INTCXROM switches (Tables 2-9, 4-7) |
| TN-MISC-07 | Apple II Miscellaneous Technical Note #7, *Apple II Family Identification* (rev. May 1991), read at prodos8.com/docs/technote/misc/07 | identification bytes per model; $FE1F returns with RTS on 8-bit ROMs |
| TN-MISC-02 | Apple II Miscellaneous Technical Note #2, *Apple II Family Identification Routines 2.2* (rev. May 1991), prodos8.com/docs/technote/misc/02 | the identification procedure (ROM switched in, table match, $FE1F call) |
| PD8TRM | *ProDOS 8 Technical Reference Manual* (prose and tables only; its listings were not used), prodos8.com/docs/techref | MACHID's existence and meaning, 64K requirement, BASIC.SYSTEM needs Applesoft in ROM |
| FFIDX  | fileformats.org Apple II ROM entry index (public web page) | INIT, SETTXT, CR, LF, PRNTYX names |
| AS     | *Applesoft BASIC Programming Reference Manual* (Apple), archive.org OCR text (`Applesoft_BASIC_Programming_Reference_Manual_Apple_Computer`); page numbers are the printed ones | M4 BASIC: statements and their ranges, output formats (number printing, comma fields, TAB/POS, LIST spacing), error messages and codes (App. A, p.81), ONERR/RESUME and the error locations (pp.81-82, 135-136), tokens (App. F), zero page (App. L), USR/& linkage (pp.45, 122), HIMEM:/LOMEM: (pp.43-44), entry crunching and AT (pp.48, 77, 123); M5: hi-res graphics and shape tables (pp.87-99, App. L p.141) |
| CORPUS | the user's own disk images, run with the candidate (`tools/corpus.py`); RAM only, never ROM | addresses third-party software calls (DOS 3.3's fixed BASIC addresses, M5), recorded as `verify` stubs with contract questions; what the routines must do comes from the lab only (owner's decision, 2026-12-09) |
| LAB    | reference-machine observations by the research role (`docs/lab-brief.md`), as owner-reviewed tickets imported into `tests/contracts/*.json` (`reference`) by `tools/contracts.py --import` | M5: the reference's BASIC output details (prompt and error CRs, LIST spacing and line breaks, logic values, comma fields, SPEED timing, ONERR's locations) and the interfaces of the fixed BASIC and Monitor addresses DOS 3.3 and BASIC.SYSTEM call (basic.dos.001, basic.dos.002) |
| OA2FS  | *Open A2 ROM Specification*, github.com/tmcintos/OpenA2FirmwareSpecification (MIT; commit dc4a7e4, v0.1.5), a clean-room prose specification of the 8-bit Apple II firmware API; approved as a source by the owner 2026-12-10, who checked it holds no ROM code or bytes (prose and tables only) | entry contracts and register effects where the manuals are silent (recorded per contract); it does not cover $FB09-$FB10 (that rule is AF-A2FS) |
| AF-A2FS | Applefritter forum thread *Open A2 Firmware Specification*, applefritter.com/content/open-a2-firmware-specification (29 posts, Feb 2026); used: post #29 (WOZNIAC, 5 Feb 2026), a C model of ProDOS's check of $FB09-$FB10. Read for the algorithm only, through an agent told to withhold ROM byte values and not to open the thread's images, which show raw ROM bytes | the acceptance rule behind SIG_FB09 (owner's pointer, 2026-12-10); the thread disagrees on whether the check is a sum or a string compare, and says ProDOS 2.4.1 and later dropped it |
| MSB    | Microsoft BASIC for 6502 1.1, github.com/microsoft/BASIC-M6502 (MIT) | the interpreter core, ported (`third_party/BASIC-M6502/PROVENANCE.md`) |
| GPTREV | *OpenII ROM space review*, GPT-6.3 Astra, 2026-12-20 (zip sha256 fb368019...), made from OpenII's own source at ff6b9af, its listings, tests and contracts, and stated to hold no reference ROM data; allowed as an input by the owner 2026-12-20 | patch 01 only (owner's choice): FONE and TWOPI share the identical last coefficients of EXP's and SIN's polynomials, and HOME is dispatched directly (13 bytes in pack 1) |
| GPTREV2 | *OpenII monitor and internal ROM review*, GPT-6.3 Astra, 2026-12-20 (zip sha256 0d6082c8...), made from OpenII's own source (ff6b9af with GPTREV's patch 01), listings, tests and contracts, and stated to hold no reference ROM material; allowed by the owner 2026-12-20 | its patch 01, less the AUXMOVE/dump comparison shared through a subroutine (12 cycles a byte for one byte): 46 bytes outside BASIC (pack 0 36 to 69 free, cx 6, c8 3); its patches 02 (7 bytes moved from the internal ROM to pack 0) and 03 (a probe) not taken |

Not used, by rule: any ROM image, listing or disassembly, including the
spec's "R only" links (CLAUDE.md). For BASIC, also never: third-party
"Applesoft" reconstructions or source trees (e.g. msbasic forks with an
Applesoft configuration, Apple IIgs firmware sources); only Microsoft's own
repository above.

Not used, by rule, within otherwise permitted documents: TRM87 Appendix J
(pp. 306-348) is a Monitor ROM listing, and the ProDOS 8 TRM's listings
(including its global-page listing). Neither has been opened. If a
fact appears only there, it becomes a contract question.

## Where the documents disagree or OCR is unreliable

Each such entry carries `"verify": true` in `abi/entries.json` and waits for
review against a second source.

- **PRBLNK**: REF82 OCR reads $F94B; TRM87 and FFIDX give $F948. Using $F948.
- **CLEOLZ**: TRM87 OCR reads "$FC9OE"; REF82 gives $FC9E.
- **RDKEY**: both scans' OCR cannot tell O from 0; matches the spec seed.
- **PRNTYX**: in FFIDX only. Implemented as one byte (TYA) running into PRNTAX.
- **CR / LF**: in FFIDX only.
- **BRKDEF ($FA59)**: TRM87 Table 4-11 gives it as the normal BRK vector
  value; no routine name is documented. OpenII puts its break display there.
- **Identification bytes** ($FBB3, $FBC0): TN-MISC-07 gives $06 and $E0 for
  the enhanced IIe, and TRM87 agrees. Approved by the project owner on
  2026-12-09 and placed (the `approved` record in `abi/entries.json`). TN-MISC-07 also lists $FBBF = [$00] for the enhanced IIe, in
  brackets ("for your reference only"); OpenII does not place it.

## Choices the documents leave open

These are OpenII's own, each with a pending contract in `tests/contracts/`:

- The Monitor's parse state between commands lives at $31 (MODE, OA2FS zero
  page; it was at $2E, which READ uses for its check, monitor.cassette.001).
  Contract `monitor.mode.scratch.001`.
- The BRK display line is `AAAA-  A=.. X=.. Y=.. P=.. S=..`. The documents
  give the register line's format (Ctrl-E) but not the break line.
- VERIFY prints each mismatch as `AAAA-SS (DD)` (source address, source byte,
  destination byte).
- `L`, `S`, `W`, `R` and `!` print `?UNSUPPORTED MONITOR COMMAND`, ring the
  bell and drop the rest of the line, so they never silently succeed (spec 6.E).
- The bell is BELL1 ($FBDD): a wait of 11,119 cycles (WAIT with $40), then
  192 speaker accesses 546 cycles apart, 115,964 cycles in all
  (`monitor.bell1.entry.001` answer 1). $FBE2 is the tone without the wait
  (`basic.corpus.003` answer 4). COUT1's ctrl-G is BELL1
  (`monitor.cout1.print.001` answer 2: 116,055 cycles; 116,033 here).
  OpenII's own, marked in the tests: the 80-column firmware's ctrl-G is the
  same bell (its timing was not measured).
- The BRK report ($FA59) prints 'AAAA-    A=.. X=.. Y=.. P=.. S=..', the
  registers from column 9, and leaves $2A $20, $2E $82, $2F $02, $35 $00
  and $40-$41 $45 $00 in the one setup measured, where $3A-$3B held $FF00
  (`monitor.brkdef.entry.001` answers 1 and 3). OpenII's reading, marked in
  the tests: the line starts as a row of L does, the three bytes are what
  $F88E leaves for the opcode at the address shown, and Y is 0 from there
  on. That reading makes the opcode at the reference's $FF00 a $20. Here
  $FF00 is the operand of READ's `LDX`, the number of the cassette read in
  the internal call table, and that number is $20 for this reason
  (`src/monitor/cxcall.s`). $FF00 is not an entry: nothing is served
  there. No answer says what the reference leaves for another address; a
  question for the lab if it matters.
- $2A after CLREOL and CLEOLZ is the Y they were called with (answer 3 of
  `monitor.clreol.entry.001`, `monitor.cleolz.entry.001`,
  `monitor.crout1.entry.001`, `monitor.getln.entry.001`: three values of
  Y). OpenII's reading for every other value, marked in the tests.
- $C305 with the firmware off ($04FB bit 7) reads the key and sends no
  column or row out: $047B, $057B and $05FB stay
  (`text80.basicin.entry.001` answer 3, one setup). OpenII's own for other
  columns: CH comes back as it went in.
- **80-column firmware (M3).** The manual gives behaviour, not layout, so:
  - The slot-3 screen holes hold OpenII's own state (`src/defs.s`: $04FB mode
    byte, $057B saved cell, $05FB GOTOXY column, $067B/$06FB/$077B call
    results). Contract `text80.holes.001`.
  - A width change (ctrl-Q/ctrl-R, ESC 4/8) keeps the text, the cursor's
    row and its column, as measured (contracts `text80.width.001`,
    `text80.width.002`). OpenII's own: a column past the 40-column edge
    becomes 0.
  - Leaving the firmware keeps the text as well. `PR#0` with the firmware
    on gives 40 columns, each row's first 40 characters, $04FB $FF and the
    Monitor's output hook before the statement ends; the input hook is the
    Monitor's from the next key, because the firmware's input hands it back
    when it finds bit 7 of $04FB set (contract `text80.window.002`,
    `text80.esc.hooked.001` answer 4). ESC ctrl-Q and ctrl-U keep the text
    the same way, and ESC ctrl-Q cancels the line being typed: a backslash,
    a return and the prompt again (contract `text80.quit.001`). OpenII's
    own: the cancel is RDCHAR handing ctrl-X back to GETLN, and a `PR#0` in
    the middle of a line keeps the cursor's column.
  - `IN#0` and the Monitor's `0 ctrl-K` with the firmware on point the
    input hook at the firmware's input, $C305, and change nothing else
    (`text80.window.002` answer 3, `text80.quit.001` answer 4). With the
    firmware never started, `PR#0` leaves a POKEd window, the hooks and
    the screen alone whatever $04FB holds; $04FB stays at $FF and at $57,
    and $00 becomes $FF (answer 4(b)). Every $FE8B and $FE95 goes through
    one pair of internal-ROM routines for this. OpenII's reading, marked
    in the tests: the firmware counts as on when bits 7 and 6 of $04FB
    are both clear (the measured values are $01, $09 and $00 on, $FF and
    $57 not; which bit of $57 counts was not measured), and a quit
    converts the screen and sets the full window only while 80STORE is
    on.
  - The column is $057B's wherever the display and CH disagree (contract
    `text80.column.001`). With the firmware on and the display at 40
    columns (its own ESC 4, or 80COL switched off by POKE 49164,0), the
    escape moves change $057B and leave CH and $047B; the '+', the
    cursor and the next character go to $057B's column in main memory,
    and CH follows after that character (answers 1 and 2). The cursor
    there is the cell's own character in inverse ($1D over a ']'). With
    the firmware never started, the Monitor's key wait writes the
    cursor's column and row to $057B and $05FB for some values of $04FB
    ($00, $01, $08, $09, $20), and `PR#0` writes them once more as it
    turns $00 into $FF; the output never writes them and $047B is left
    (answer 3, `text80.quit.001` answer 4(b)). OpenII's reading, marked
    in the tests: the two holes are written when bits 7, 6, 4, 2 and 1
    of $04FB are all clear (fifteen values were measured); $047B takes
    CH at the key that ends escape mode, and is left after ESC 8 as
    after ESC 4; the cursor over a character other than a space in 80
    columns is that character in inverse, as on the 40-column display.
    A point measured and not matched goes in "Measured and not matched"
    at the end of this file, which is the one list.
  - The Monitor's own key input ($FD1B as the input hook) on the
    80-column display is the firmware's: a steady cursor, the cell's
    inverse form, in the 80-column cursor's cell; CH reads 0 after every
    key and escape mode stays the Monitor's, moving by CH (contract
    `text80.quit.001` answer 6). That hook comes about when $04FB is
    poked to $FF or $F7 with 80 columns on: the firmware's escape mode
    still answers there, and of its own codes only ESC ctrl-Q acts,
    leaving $F7 and a backslash under the cursor (answer 5). While the
    firmware waits for a key on the 80-column display CH reads 0, the
    column being $057B's; after ESC 8 it reads the column
    (`text80.esc.hooked.001` answer 2). OpenII's own, marked in the
    tests: the inverse form whatever the cell holds (a space and a
    backslash were measured), $047B after ESC 8, and with a card's ROM
    switched in at $C300 the Monitor's key input keeps its own cursor.
  - Pascal's status and read entries touch the keyboard and nothing else,
    so the caller's flags come back where the answer does not set them:
    V from status, V and C from read, and status request 1 returns the
    flags of a BIT on the keyboard; status takes the measured 19 and 29
    cycles (contract `basic.corpus.014` answer 7). OpenII's own, marked in
    the tests: neither writes a screen hole, $07F8 included (not measured).
  - Escape mode is the firmware's when the firmware read the ESC, wherever
    the hooks point: bit 3 of $04FB, set by its input and cleared by its
    output. The rule is OpenII's reading of `text80.esc.hooked.001`.
  - The key that ends escape mode is consumed, as in the Monitor's RDCHAR.
    Contract `text80.esc.end.001`.
  - A firmware call made with language-card RAM read switches the ROM in
    (same bank) and restores RAM read *and write-enabled*: the write state
    cannot be read back. Contract `text80.lcstate.001`.
  - The memory-state byte's bit 0 is internal Cx ROM; the scan is unclear
    there. Contract `reset.brk.save.001`.
- **Interrupts (M3).** The IRQ/BRK vector ($FFFE) points into the $C3 page:
  programs copy $FFFE into language-card RAM (TRM87 p.151), so the handler
  must live below $D000, as the manual's vector does. NMI does the same.
  Known gap: restoring another card's $C800 ownership after an interrupt
  (MSLOT) is not done, because fetching the handler from $C3xx switches the
  motherboard's $C800 ROM in.
- **BASIC (M4).** Where AS is silent, the choice is Microsoft's or OpenII's:
  - Single-byte zero-page assignments inside App. L's ranges follow
    Microsoft's layout (`src/basic/zp.s`). Contract `basic.zp.001`.
  - TRACE prints `#n ` per statement; FLASH stores $7F in INVFLG; SPEED=
    is kept complemented at $F1, default 255. Contract `basic.text.001`.
  - The jumps at $00, $03 and $0A and the & vector at $3F5 are set at cold
    start (warm start, message routine, ILLEGAL QUANTITY, SYNTAX ERROR).
    HIMEM: starts at $C000. Contract `basic.start.001`.
  - True is -1 and AND/OR work on 16-bit integers (Microsoft's). Contract
    `basic.logic.001`.
  - The unimplemented statements (HGR, HGR2, HPLOT, HCOLOR=, DRAW, XDRAW,
    ROT=, SCALE=, SHLOAD, STORE, RECALL, cassette LOAD/SAVE) report
    `?UNSUPPORTED ERROR`, code 240 (spec 6.E: never silently succeed).
    Contract `basic.errors.001`.
  - Comma fields in 80 columns, LIST's spacing around `(` and REM, and a
    blank line before error messages. Contracts `basic.print.comma.001`,
    `basic.list.spacing.001`.
  - ONERR restores the stack to the erring statement's depth before the
    handler runs. Contract `basic.onerr.001`.
  - The lo-res routines use $2A-$2B (BAS2L/H) as the row pointer and keep
    COLOR in both nibbles of $30. Contract `monitor.lores.001`.
- **Hi-res (M5).** HCOLOR 5/6 assignment, where ROT/SCALE/page live,
  clipping at the edges, the collision counter's
  meaning, the pen after DRAW, and XDRAW leaving bit 7 alone. Contract
  `basic.hires.001`. The drawing core runs from the internal $C400-$C7FF ROM
  (INTCXROM switched in and restored around each call), because $D000-$FFFF
  is full.
- **$F800-$FFFF stands alone (M5, owner requirement).** The Monitor and the
  40-column display may not depend on $D000-$F7FF, which DOS 3.3 replaces
  with Integer BASIC. The Monitor's less-used parts (number parser, examine,
  dump, store and arithmetic handlers, escape actions, messages, register
  line, $FB60's banner) run from the internal ROM ($C3 tail, $C800) through
  HCALLX and print through XCOUT. Contract `reset.f8only.001`; the build's
  `standalone` check enforces it.
- **DOS 3.3's BASIC addresses (M5).** 14 addresses DOS 3.3 calls inside
  BASIC are stubs (`BAS_xxxx`, verify) until the lab says what they do.
  Contract `basic.dos.001`.

## Measured and not matched

One list of every point where a reviewed answer says what the reference does
and OpenII does something else. It was put together on 2026-12-18 from the
source comments, the tests marked as OpenII's own, the entry table and a
reading of the whole learning log; before that such notes lay scattered, and
a sentence here said two points were all there were, which was wrong. A point
leaves the list when a test asserts the measured value: the two that sentence
meant ($04FB $00 with the firmware never started, and 80COL switched off
with the firmware on) left it that way, by contract `text80.column.001`.

Checked on the build of 2026-12-18. Contract `open.differences.001`, of the
same day, answered what the earlier answers did not determine; GETLN's N
in 80 columns, the flags of VTAB and its kin, and the forced ONERR are
matched by it (below the list), and the BRK report's reading confirmed:

- **$F000:** the zero result is matched in full since 2026-12-19
  (`open.differences.001` answer 4), the FAC's mantissa aside. Its
  non-zero results, the FAC's mantissa and $AB, $AD-$AE are withheld (the
  reference's constants), as is the rule for its ?OVERFLOW ERROR.

Found on 2026-12-18 by running the setup of each of the 48 per-entry
contracts on the build and comparing every byte written below $0800, the
cells of text page 1, the stack's working space and the switches that its
answers give (the runner compares only the registers and bytes a ticket's
`observed` holds). Four of the points it found are matched since and have
left the list: $2A after CLREOL and CLEOLZ, the screen holes $C305 wrote
with the firmware off, the BRK report's line (two blanks short of the
reference's four) and its scratch bytes. A fifth was no difference: $35
after READ is $3A here as on the reference (`monitor.cassette.001` answer
4); the $2C first listed came from running that contract's own entry,
which is WRITE, against the answer's account of READ. And one of the
older points is matched: through $FF70 (CALL -144) G reaches its target
with S 2 below the entry's, one return address (`basic.corpus.025` answer
5, FIREORGN's two calls: $F6, then $F2; `basic.corpus.036` answer 2; it
was first read as 4 below, and 4 it was to 1.0.6). And another: the cold start's USR jump
at $0A-$0C goes to $E199, which raises ?ILLEGAL QUANTITY ERROR
(`basic.start.001` answer 5; entry `BAS_E199`). And, by
`open.differences.001`: GETLN returns the flags of its carriage return's
output (N set from $8D under the 80-column firmware, C set after a scroll
on the 40-column display; answer 2); VTABZ, VTAB and TABV return N and V
from the byte read at $C015 and Z set when that byte AND Y is zero, and
HOME, CLREOP, SETWND, INIT and SETTXT N and V from it with Z set (answer
3); COUT1's carriage return V from it; and the forced ONERR goes to the
handler as $F4-$F5 stand (answer 7: the hang after a cold start, the
handler line run when an ONERR has run before, the plain message when
the POKE is a line of its own). The contract runner now starts each call
with the keyboard latch at $8D, the Return that ran the lab's code, which
the measured Z of TABV, CR and LF needs. And by `open.differences.002`:
the warm reset sounds BELL1 with its wait, the tone's first toggle about
12,400 cycles after the reset and the jump through SOFTEV at about
116,750 (reference 12,581 and 116,924); the screen's scroll belongs to
BASIC's warm start, after the jump, here as there (answer 1). And the
ONERR handler sets CURLIN to ONERR's own line before its GOTO (answer
2), which also mends a hang here: a handler line numbered below the
ONERR statement, in a higher block of 256 than the erring line, was
searched for from the ONERR line onward and never found. Left:

- **BASIC's warm start** on the reference reads RD80VID and the keyboard
  ($C000) before its carriage return's scroll (`open.differences.002`
  answer 1); OpenII's does neither. (The warm reset's own I/O is the
  reference's since 2026-12-19, below.)

That pass covered the per-entry contracts only. The answers of the other
155 contracts have not been compared value by value. It is a tool now,
`tools/answers.py`, and what it finds is recorded in
`tests/answers-known.json`, which a unit test holds the build to: when a
point above is matched, or a change brings a new one, that test fails until
this list and the recorded one (`tools/answers.py --update`) say so. The
recorded list now holds only the two kinds left by the ruling of 2026-12-18
(below), by contract and without figures. (The point above is in an answer
the tool does not read: the contract is not a per-entry one.)  Which
contracts differ in stack use moved with the change to VTABZ: CR, LF and
TABV now use the reference's figure, and CROUT, CROUT1, GETLN and GETLNZ
use one byte more than it.

Withheld by the lab, or left by a ruling:

- **$FE98 with carry clear** prints in the form of the Monitor's Verify
  command; OpenII stops at a BRK. The rule that picks between its two
  results is withheld (`monitor.carry.001` answer 2).
- **$FB93:** A, N and Z on return (`basic.corpus.034` answer 1; owner,
  2026-12-16). **$F88E:** A and X on return. **$F893:** what it returns
  (`basic.corpus.019` answer 3, struck in revision). **RND's first seed**
  (`basic.corpus.018` answer 6, struck in revision). **$04FB's other
  values** for the window's width (`text80.window.001`).
- **Stack use inside the entries** (owner, 2026-12-18: a known
  inconsistency for now; it is not certain to affect compatibility or
  what a user perceives). 41 entries have the bytes used below the return
  address measured; 18 are equal here, 14 use more (the most: $C300 30
  against 10, PRERR 15 against 6, $C305 14 against 5) and 9 fewer
  ($FF59's became equal on 2026-12-20, when the Monitor's line input
  went through GETLNZ in the compaction). S
  while the Monitor waits for a key at its prompt is $E4 on the reference
  and $E5 here (`monitor.oldrst.entry.001` answer 2,
  `monitor.brkdef.entry.001` answer 2): read as part of the same ruling,
  being stack use at that wait. The figures are `tools/answers.py`'s
  output; `tests/answers-known.json` records which contracts differ.
- **eos_game_2** (owner, 2026-12-20: not to be fixed; the disk is broken
  and does not boot whatever the firmware does). Its breaks reach the
  Monitor and its own key routine on both machines; S when that routine
  is entered is $EB after a BRK at S $F0 on the reference and $E7 here,
  and $E9 after a JSR $FF69 from S $F0 against $E8 here
  (`open.differences.004` answer 2). The break displays under its lo-res
  picture differ in S, in A on three rows and in the cell after each '*'
  (`open.differences.003` answer 6); the cell RDKEY hands over is the
  reference's (`.004` answer 1).
- **INTCXROM while the Monitor waits for a key** (owner, 2026-12-18, the
  same ruling). RDCXROM reads 1 on the reference at the prompt after
  $FF59, after $FA59 and after a warm reset (`monitor.oldrst.entry.001`
  answers 1 and 4, `monitor.brkdef.entry.001` answer 4,
  `reset.warm.basic.001` answer 6), and inside GETLN the wait lies between
  a write of $C007 and one of $C006 (`monitor.getln.entry.001` answer 4).
  Here the wait runs with the slot ROMs in and it reads 0. Matching it
  would move the Monitor's key wait into the internal ROM.
- **$F9A9** is not served (owner, 2026-12-14). **Snapshot cracks** that
  resume in the middle of a routine are not fixed (owner, 2026-12-15).
  PopEye's 263 jumps into the middle of BASIC's routines are not followed
  (`basic.corpus.027`; this one is a note of the log's, not a ruling).
- The banner's text and the eight bytes at $FB09 are OpenII's own by the
  clean-room rules.
- **Left by the owner's rulings of 2026-12-19:** ONERR without the
  manual's repair routine leaks 9 bytes of stack for each error handled on
  the reference, until ?OUT OF MEMORY and a crash; not here
  (`basic.disks.001`). Under BASIC's statements the reference's stack
  holds $D822; here it is GONEGO's own return address, which also goes on
  to the next statement (`basic.corpus.005`). $FF00 is not served
  (`basic.corpus.009`: no title uses it; OpenII's bytes there are READ's).
  The hi-res core runs in the internal ROM and switches INTCXROM, where
  the reference touches no switch (`basic.hires.switches.001`); moving it
  back would take about 1 KB the main ROM does not have.
- **The self-test** (owner, 2026-12-19: not now): with closed-apple held
  through a reset the reference runs a built-in test for about 33 s and
  shows a pass message (`open.differences.003` answer 5(g)); OpenII reads
  the button and resets as usual. **Reset helpers in $D000-$F7FF**
  (owner, 2026-12-19): not allowed; the $F800-$FFFF standalone rule
  (`reset.f8only.001`) holds for the reset too.
- CM2K1 (`basic.corpus.013` answer 2: the reference gets further) reads
  $FB09, OpenII's own signature, just before it goes another way.

Recorded in the learning log as left, and not checked again on this build
(`open.differences.003`, measured 2026-12-19, answers $FDF0's text writes,
the language card in the 80-column key wait, the warm reset from other
states, and eos_game_2's breaks. $FC68's registers when it scrolls were
already the reference's; ESC with $04FB poked is matched; the reset's I/O
is the reference's 35 accesses, in order, whatever the switches were,
with the simulator's reset putting 80COL, ALTCHAR and the language card
back as answer 5 found; $FDF0 under the firmware writes the reference's
text bytes in its order, with its switches for a character, and a card
holding a copy of OpenII's $F800-$FFFF is not switched (2026-12-20,
answers 3 and 4); eos_game_2 is left by the owner's ruling of 2026-12-20,
above):

- READ waits 9 bytes down the stack; the reference waits 8
  (`monitor.read.entry.001`; stack use, under the ruling of 2026-12-18).
  Its $2F is matched since 2026-12-19: written from the first edge on.
- While the 80-column firmware waits for a key with the card's
  $F800-$FFFF not a copy of OpenII's (answer 4(b): zeros there, the input
  hook called directly), the ROM is switched in; the reference keeps the
  language card as the caller had it and switches nothing
  (`reset.f8only.001`). With OpenII's copy there, as ProDOS makes one,
  nothing is switched here either. Pascal's calls still switch.
- `text80.width.001` answer 2 against `text80.width.002` on the column
  after a change to 40 columns: the lab flagged it for review.

Matched on 2026-12-20, in the room the compaction of that day made
(`open.differences.004` answers 3 and 4): $FE9E and $FEA1 set N and V
from a read of $C015 and Z from it AND A (A as it came at $FE9E with Z
set), keep C, and write $C007, then $C006 unless INTCXROM was on; the
firmware's own ways to the hooks (OUTPORT, SETVID, SETKBD, $FE8B, BASIC's
PR# and IN#) touch no switch there, as before. The reset writes auxiliary
$0400 twice between its $C055 and $C054 (a test value at 8 cycles,
OpenII's $A5, then the old byte at 16; the $C054 at 26). Left from
answer 4: $07F8 and $05FB, measured by `open.differences.006` (below).

Matched on 2026-12-20 too (`open.differences.005` answer 1, with
`.004` answer 5): the Monitor's displays. An examine starts at the address
typed and sets A3 to it; a dot command and a bare Return start at A1,
which every display leaves one past the last byte shown (A2 on it); a
bare Return goes to the next multiple of eight, less one. An examine's or
a dot command's display starts a new row with the address, and so does
any row at a multiple of eight; an address line starts with a carriage
return even at the left, so a blank row follows the line typed (OpenII
had put it on the next row, from the manual). A bare Return not at a
multiple of eight goes on with the bytes alone. Displays leave A3 alone
(OpenII had set it to the last byte shown). Left undetermined: what G
with no address does after an examine, which now leaves A1 one past the
address (OpenII's G uses A1, as before); measured by
`open.differences.006` (below).

Matched on 2026-12-20 as well (`open.differences.006` answers 1-3,
`open.differences.007` answers 1-3):

- **$07F8:** each RDCHAR call shifts it right one bit before the input
  hook is entered, so the line input of BASIC and of the Monitor shifts
  it once a key and once at each prompt; RDKEY alone and GET do not. The
  reset does not write it. OpenII had shifted it in GETLN after each key
  came back (text40.scroll.wide.001 answer 1): as many shifts, but a
  waiting prompt showed the old value. After an escape sequence RDCHAR
  reads the next key without a second shift (escape sequences are not
  measured).
- **$05FB:** the reset writes CV's new row ($17) there when $04FB has none
  of bits 1, 2, 4, 6 and 7 set (the 80-column firmware's PR#3 leaves
  $09), and leaves it otherwise. The reference also stores the old CV
  there first; nothing can see that store, since the new one follows with
  no I/O between, and the $C800 ROM has no room for it. When it writes,
  the reference reaches the soft-reset vector about 355 cycles later; a
  cycle figure, in the list below.
- **G and L:** G with no address starts at $3A-$3B (PCL, PCH); G or L with
  an address sets $3A-$3B and A1 to it and clears A2 (G sets A3 as well,
  as before; not measured), and L leaves $3A-$3B after its last
  instruction, as it did.

Matched on 2026-12-25 (`basic.corpus.036`, the ROM addresses the PDSOF
disks' Applesoft programs use): $D3D6, $D412, $D61A, $D6A5, $D863, $D912,
$D941, $D9C6, $DA5B, $DA7B, $E3ED, $E73D, $EAFB, $EBB4, $F94C, $FC55,
$FD5C, $FD78, $FE5E and $FFC7 are entries now, each tested on the answers'
examples. With them:

- the stack check behind $D3D6 (GOSUB, FOR and the formula evaluator use
  it) has the reference's margin, 8 bytes less than Microsoft's source;
- RUN takes one from CURLIN's high byte first, seen as the number an
  ?UNDEF'D STATEMENT error of a typed RUN 30 shows (answer 3);
- G leaves one return address above the Monitor's caller's, so $D9C6
  returns to BASIC's CALL -144. Registers are not saved when the program
  returns, as `basic.corpus.025` answer 5's list of changed bytes implies
  (OpenII had saved them); a direct measurement has not been asked for.

Not matched, from the same contract:

- **$FE5E's registers on return:** the reference gives A $00 and P $37;
  OpenII's A and flags are by-products. Four bytes, and $F800-$FFFF has no
  hole for them; no program seen uses them (BASIC's CALL ignores them).
- **$E1BC** (?OUT OF DATA, reached by STORE on the reference) is not an
  entry: on the reference the two programs that reached it on OpenII never
  do (answer 5); they did here because $E913 had lost its 1.0.

Cycle counts are a list of their own. Where an answer gives a count OpenII
is near it and seldom equal (CLRSCR about 11,000 against 217,741; MOVE 53 a
byte against 54; the 40-column scroll, the shapes and several BASIC entries
slower). The figures are in the learning log and in the timing contracts;
they are ranked for speed work under the space limit, not matched one by one.
