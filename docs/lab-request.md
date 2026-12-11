# OpenII lab request: reference measurements wanted

2 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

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

## reset.warm.basic.001

Ctrl-Reset after a power-on that started BASIC (no bootable card). Power on with slot 6 empty, as for reset.cold.prompt.001; at the ']' prompt type '10 PRINT 1' and Return; then Ctrl-Reset. Where does a warm reset go from there, and what survives? On OpenII now the cold start leaves the reset vector ($03F2-$03F3) at the Monitor, so Ctrl-Reset shows the Monitor's '*' prompt; nothing measured says whether the reference goes to BASIC instead.

- Source: owner request 2026-12-11; LAB: reset.cold.prompt.001 answer 1 (power-on with no bootable card shows BASIC's prompt)
- Setup: power on, {"keys": "10 PRINT 1\r", "warm_reset": true}
- Questions:
  1. The screen after the Ctrl-Reset: every non-blank row, which prompt it waits at (']', '*' or another), and CH and CV.
  2. $03F2-$03F4 (the reset vector and its power-up byte) just before the Ctrl-Reset and after it: does the cold start point the vector at BASIC, and does the warm reset change it?
  3. After the Ctrl-Reset, type LIST and then RUN: what each prints. Is line 10 kept?
  4. The same Ctrl-Reset after CALL -151 (at the Monitor's '*'): which prompt follows?
  5. A second Ctrl-Reset straight after the first: the same prompt and screen?
  6. Soft switches after the Ctrl-Reset (text, mixed, page 2, hi-res, 80COL, 80STORE, ALTCHAR, RAMRD, RAMWRT, ALTZP, INTCXROM, SLOTC3ROM, LC read/bank), and the zero page bytes it changed, old and new.
  7. Does it sound the bell (speaker accesses), and how many cycles from the reset to the prompt's first keyboard read?
