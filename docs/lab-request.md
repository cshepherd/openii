# OpenII lab request: reference measurements wanted

6 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.bas_f3f6.entry.001

$F3F6: fill hi-res page $E6 with the colour pattern in $1C. Here after HGR, with $1C = $2A. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Fills the hi-res page $E6 with the colour pattern in $1C (odd byte columns adjusted); A ignored; returns A = 0, Y = 0, X kept. Reissued 2026-12-11: the setup now starts with HOME. The earlier measurement (in git at d5007ef) matched OpenII's values but not the blank rows above them, which depend on how BASIC was entered (the reference's start path, the harness's ctrl-B from the Monitor on OpenII; basic.hires.switches.001 notes); after HOME both should type from row 1 (basic.hgr.cursor.001 answer 1).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_F3F6 $F3F6: LAB: contract basic.disks.001 answer 2, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `HOME`
  - `CALL -151`
  - `300:A9 2A 85 1C A2 5A A0 A5 A9 11 20 F6 F3 08 8D 80`
  - `310:03 8E 81 03 8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. Only change from the measured version: the HOME line first. What the last line prints, as screen lines from the row after the typed line to the prompt, blank rows included; and the row the typed 'CALL -151' landed on.
  2. Do A, X, Y and P differ from the earlier measurement? (They should not: HOME is the only change.)

## basic.bas_f411.entry.001

$F411: hi-res position: A = vertical, X/Y = horizontal low/high. Here A = $32, X = $64, Y = 0 after HGR: HCOLOR=3. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Hi-res position: A = vertical, X/Y = horizontal low/high; sets $E0-$E2, $26-$27 (row address on page $E6), $E5 (byte column), $30 (dot bit plus bit 7), $1C (HCOLOR's pattern for the column); returns A = 0, Y = $E5. Reissued 2026-12-11: the setup now starts with HOME. The earlier measurement (in git at d5007ef) matched OpenII's values but not the blank rows above them, which depend on how BASIC was entered (the reference's start path, the harness's ctrl-B from the Monitor on OpenII; basic.hires.switches.001 notes); after HOME both should type from row 1 (basic.hgr.cursor.001 answer 1).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_F411 $F411: LAB: contract basic.disks.001 answer 4, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `HOME`
  - `CALL -151`
  - `300:A2 64 A0 00 A9 32 20 11 F4 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR: HCOLOR=3`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. Only change from the measured version: the HOME line first. What the last line prints, as screen lines from the row after the typed line to the prompt, blank rows included; and the row the typed 'CALL -151' landed on.
  2. Do A, X, Y and P differ from the earlier measurement? (They should not: HOME is the only change.)

## basic.bas_f457.entry.001

$F457: a hi-res dot: as $F411, then the dot in colour $E4. Here A = $32, X = $64, Y = 0 after HGR: HCOLOR=3. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Hi-res dot: as $F411, then plots the dot in colour $E4. Reissued 2026-12-11: the setup now starts with HOME. The earlier measurement (in git at d5007ef) matched OpenII's values but not the blank rows above them, which depend on how BASIC was entered (the reference's start path, the harness's ctrl-B from the Monitor on OpenII; basic.hires.switches.001 notes); after HOME both should type from row 1 (basic.hgr.cursor.001 answer 1).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_F457 $F457: LAB: contract basic.disks.001 answer 2, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `HOME`
  - `CALL -151`
  - `300:A2 64 A0 00 A9 32 20 57 F4 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR: HCOLOR=3`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. Only change from the measured version: the HOME line first. What the last line prints, as screen lines from the row after the typed line to the prompt, blank rows included; and the row the typed 'CALL -151' landed on.
  2. Do A, X, Y and P differ from the earlier measurement? (They should not: HOME is the only change.)

## basic.hcolor.e4.001

$F411 returned A = $00 on the reference in basic.hires.f411.x.001, whose setup never sets HCOLOR. A is the colour pattern taken from HCOLOR='s byte ($E4, App. L), and on OpenII $E4 is whatever power-up memory held (the simulator randomises it). Is $E4 set by BASIC's cold start, by HGR, or only by HCOLOR=, and what does the reference's MAME RAM hold at power-up? Typed: PEEK(228) after the start, after HCOLOR=3, and after HGR.

- Source: owner request 2026-12-11; LAB: basic.hires.f411.x.001 answer 1
- Setup: BASIC cold start, then type:
  - `PRINT PEEK(228)`
  - `HCOLOR=3`
  - `HGR`
  - `TEXT: PRINT PEEK(228)`
- Questions:
  1. What the two PRINT lines print.
  2. Every write to $E4 from power-on to the first BASIC prompt (a write tap): the value each writes and which entry or statement was running (named by its documented address or statement, no code).
  3. Do HGR, HGR2 or TEXT write $E4? Answer with a write tap during each statement, also with HCOLOR=3 set first.
  4. What MAME's emulated RAM holds at power-up in this configuration (all zero, a pattern, random), for zero page and for $2000-$3FFF; and whether it depends on a MAME option.
  5. In basic.hires.f411.x.001's run, what $E4 held just before the CALL.

## basic.hires.f411.x.001

$F411 and $F457 returned X = $FB for x = 100, y = 50 (basic.bas_f411.entry.001, basic.bas_f457.entry.001). What does X depend on? Here, after HGR, $F411 for x = 0, y = 0 (A = 0, X = 0, Y = 0) through a stub typed in the Monitor that stores A, X, Y, P at $0380-$0383; one direct-mode line CALLs it and prints them. Reissued 2026-12-11: the setup now starts with HOME. The earlier measurement (in git at d5007ef) matched OpenII's values but not the blank rows above them, which depend on how BASIC was entered (the reference's start path, the harness's ctrl-B from the Monitor on OpenII; basic.hires.switches.001 notes); after HOME both should type from row 1 (basic.hgr.cursor.001 answer 1).

- Source: owner request 2026-12-11 (round 2 of the entry tickets left these undecided by one measurement); LAB: basic.bas_f411.entry.001, basic.bas_f457.entry.001
- Setup: BASIC cold start, then type:
  - `HOME`
  - `CALL -151`
  - `300:A2 00 A0 00 A9 00 20 11 F4 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. Only change from the measured version: the HOME line first. What the last line prints, as screen lines from the row after the typed line to the prompt, blank rows included; and the row the typed 'CALL -151' landed on.
  2. Do A, X, Y and P differ from the earlier measurement? (They should not: HOME is the only change.)

## monitor.read.entry.001

$FEFD (READ): read cassette data into A1-A2. A stub in OpenII. ABI note: cassette

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json READ $FEFD: REF82 p.221-223; TRM87
- Setup: call `READ` with {"mem": {"003C": "00030303"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. With no cassette input: does it return, after how many cycles, and with which flags? $0300-$0303 after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.
