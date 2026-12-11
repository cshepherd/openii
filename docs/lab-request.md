# OpenII lab request: reference measurements wanted

4 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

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
