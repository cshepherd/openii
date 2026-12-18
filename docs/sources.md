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
    on. Measured and not matched: with $04FB $00 and the firmware never
    started the reference's 40-column routines also write $057B and
    $05FB (which of them, and when, is not measured); and with the
    80-column display switched off by POKE 49164,0 while the firmware is
    on, ESC J and ESC K move $057B and leave CH 1 there, where CH moves
    with it here (`text80.esc.hooked.001` answer 4: which cell the cursor
    and the next character then go to is not measured). These two are
    the measured points known not to match; a new one goes in this list.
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
- **Hi-res (M5).** HCOLOR 5/6 assignment, where ROT/SCALE/page live, quarter
  turns only for ROT=, clipping at the edges, the collision counter's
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
