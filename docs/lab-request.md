# OpenII lab request: reference measurements wanted

3 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.disks.timing.001

Where OpenII spends the extra time on two disks of the 46-disk set. Measured contracts put OpenII's text output at 1.5-3.5 times the reference's cycles (CLEOLZ 1045 vs 561, $C300 121554 vs 34500, one 80-column character 430 vs 274), mostly in clearing cells one at a time; whether that is what slows these disks is not known. The local run is only a stand-in: CLEOLZ on the 40-column screen returns.

- Source: owner request 2026-12-11; owner approves running the candidate (dist/openii-iie-enhanced.rom at the commit named in the request) for this contract; LAB: basic.disks.002 answer 2 (The Struggle for Guadalcanal ~2.5 s behind, Make402 ~0.25 s)
- Setup: call `CLEOLZ` with {"text_window": true, "y": "0A"}
- Questions:
  1. The Struggle for Guadalcanal (the ProDOS 8 V1.8 disk), on the reference and on the candidate, from power-on to the 'Is this a (N)ew or (S)aved Game?' screen: every ROM entry called from RAM (the address in $C100-$FFFF that a JSR or JMP from RAM reached), with the number of calls and the total cycles until control came back to RAM. The 20 entries with the most cycles, on each ROM, by address (no code).
  2. For the same run on each ROM: the emulated time to that screen, the total cycles with the PC in $C100-$FFFF, and the share of those in the slot 6 ROM ($C600-$C6FF).
  3. For the five entries that differ most in total cycles between the two ROMs: the display state while they run (80VID, 80STORE, TEXT, HIRES) and, if they write the text page, the number of text-page bytes written per call.
  4. The same as question 1 for Make402 (the MOVE8 disk) up to its final 80-column screen, top 10 only.

## basic.input.prefix.001

INPUT after a BASIC.SYSTEM command that answers through input: on a ProDOS 1.1.1 + BASIC.SYSTEM disk, 10 PRINT CHR$(4);"PREFIX" / 20 INPUT A$ / 30 PRINT "<";A$;">" leaves the row where INPUT would prompt blank on the reference; OpenII shows '?' there, and BASIC.SYSTEM re-installs its hooks ($36-$39) once more on OpenII. What INPUT passes to the hooks, and when, decides it; OpenII will not infer it from BASIC.SYSTEM's code. The local run is only a stand-in without a disk (INPUT waits at its prompt); the questions are the measurement.

- Source: owner request 2026-12-11; LAB: basic.disks.002 answer 1 (rerun on cb4b95c)
- Setup: BASIC cold start, then type:
  - `INPUT A$`
- Questions:
  1. On the reference, booted from a ProDOS 1.1.1 + BASIC.SYSTEM disk, RUN the three-line program above. During line 20 (from the first instruction of INPUT to the start of line 30), every call made through the output hook ($36-$37) and the input hook ($38-$39), in order: for each, which hook, the address it jumped to, and A (the character) on entry; and the value of $36-$39 before each call.
  2. The same with line 10 removed (INPUT with nothing pending from BASIC.SYSTEM): the same list. Which characters does INPUT send through the output hook before it reads, and does '?' go through the hook in both runs?
  3. Between the two runs, does anything else INPUT reads or writes differ: $33 (the prompt character) before and after, and any zero-page byte INPUT changes?
  4. What the screen shows after RUN in both runs, row by row (blank rows included), and what line 30 prints.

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
