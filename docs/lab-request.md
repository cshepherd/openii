# OpenII lab request: reference measurements wanted

8 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.hgr.cursor.001

After HGR, a line 'CALL 768: TEXT: PRINT ...' printed its output after seven blank rows on the reference (basic.bas_f3f6.entry.001) and after eight on OpenII. Where does HGR leave the cursor and the window, and where does TEXT then print? Here HGR, then CH, CV and WNDTOP printed in the mixed-mode window, then the same after TEXT.

- Source: owner request 2026-12-11 (round 2 of the entry tickets left these undecided by one measurement); LAB: basic.bas_f3f6.entry.001 answer 3, basic.bas_f411.entry.001 answer 3
- Setup: BASIC cold start, then type:
  - `HOME`
  - `HGR`
  - `PRINT PEEK(36);" ";PEEK(37);" ";PEEK(34)`
  - `TEXT: PRINT PEEK(36);" ";PEEK(37);" ";PEEK(34)`
- Questions:
  1. What each line prints, and on which screen row each typed line and each output line is (rows 0-23 of text page 1 after the last line, row by row).
  2. CH, CV, WNDTOP, WNDBTM and BASL/BASH right after HGR (before anything is typed), and right after TEXT.
  3. For the run of basic.bas_f3f6.entry.001: text page 1 rows 0-23 after its last line, row by row.

## basic.hires.f411.x.001

$F411 and $F457 returned X = $FB for x = 100, y = 50 (basic.bas_f411.entry.001, basic.bas_f457.entry.001). What does X depend on? Here, after HGR, $F411 for x = 0, y = 0 (A = 0, X = 0, Y = 0) through a stub typed in the Monitor that stores A, X, Y, P at $0380-$0383; one direct-mode line CALLs it and prints them.

- Source: owner request 2026-12-11 (round 2 of the entry tickets left these undecided by one measurement); LAB: basic.bas_f411.entry.001, basic.bas_f457.entry.001
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 00 A0 00 A9 00 20 11 F4 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. What the last line prints (A, X, Y and P after the call).
  2. X after $F411 (y = 0) for x = 0, 1, 6, 7, 8, 13, 14, 100, 255, 256, 262, 279; and for x = 100 with y = 0, 50, 191. The same for $F457 at x = 7 and x = 279: does X follow the same rule?
  3. Lines typed into MAME's keyboard as for basic.bas_f411.entry.001.

## monitor.cleolz.carry.001

CLEOLZ ($FC9E) returned C clear from CH = 0, Y = $0A (monitor.cleolz.entry.001: P $36), and CLREOL ($FC9C) C set from CH = $0A (monitor.clreol.entry.001: P $37); both returned Y = $28, A = $A0. What decides the carry? Here CLEOLZ with CH = $0A and Y = $0A.

- Source: owner request 2026-12-11 (round 2 of the entry tickets left these undecided by one measurement); LAB: monitor.cleolz.entry.001 and monitor.clreol.entry.001
- Setup: call `CLEOLZ` with {"mem": {"0024": "0A05"}, "text_window": true, "x": "5A", "y": "0A"}
- Questions:
  1. On return: A, X, Y and P.
  2. P (and Y) from CLEOLZ for (CH, Y on entry) = (0, $0A), ($05, $0A), ($0A, $05), (0, 0), ($27, $27), and from CLREOL for CH = 0, $05, $27.
  3. With WNDWDTH = $14 (WNDLFT 0): CLEOLZ from (0, $0A) and from ($0A, $0A): P and Y.
  4. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.init.entry.001

$FB2F (INIT): text mode, full window.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json INIT $FB2F: FFIDX
- Setup: call `INIT` with {"mem": {"0020": "0514020A"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. $20-$23 after, and the cursor.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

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

## monitor.setgr.entry.001

$FB40 (SETGR): lo-res graphics with four text lines, the top 40 rows cleared. A stub in OpenII.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json SETGR $FB40: spec-seed; FFIDX
- Setup: call `SETGR` with {"mem": {"0020": "0514020A", "0400": "C1"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. $20-$23 after, which text bytes are cleared, and the switches after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.settxt.entry.001

$FB39 (SETTXT): text mode, full window, cursor to the bottom row.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json SETTXT $FB39: spec-seed; FFIDX
- Setup: call `SETTXT` with {"mem": {"0020": "0514020A"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. $20-$23, CH, CV after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.verify.x.001

VERIFY ($FE36) returned X = $02 after one difference at $0302 (monitor.verify.entry.001), from X = $5A. Where does X come from? Here VERIFY over $0300-$0303 against $0310 with no difference, X = $5A.

- Source: owner request 2026-12-11 (round 2 of the entry tickets left these undecided by one measurement); LAB: monitor.verify.entry.001
- Setup: call `VERIFY` with {"mem": {"003C": "00030303", "0042": "1003", "0300": "11223344", "0310": "11223344"}, "text_window": true, "x": "5A", "y": "00"}
- Questions:
  1. On return: A, X, Y and P; anything printed?
  2. X (and A, Y, P) after one difference at each of $0300, $0301, $0302, $0303 (the byte at $0310 + offset changed to $55), after two differences ($0300 and $0303), and after one difference with X = $00 and with X = $FF on entry.
  3. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.
