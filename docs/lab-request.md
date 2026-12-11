# OpenII lab request: reference measurements wanted

2 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## monitor.cassette.001

The cassette format, so that WRITE ($FECD) and READ ($FEFD) can be written. monitor.write.entry.001 gives WRITE's header tone, a sync gap, and each bit as a pair of $C020 gaps of about 250 or about 500 cycles, plus one byte more than asked; it does not say which length is a 0, the bit order, or what the extra byte is. monitor.read.entry.001 covers READ only with no input. OpenII will not take the format from manuals' descriptions or from memory: these questions are the measurement. The local run is WRITE on four bytes chosen to show the bit order ($00 $01 $80 $FF); it stays UNSUPPORTED until WRITE is written.

- Source: owner request 2026-12-11 (finish READ and WRITE); LAB: monitor.write.entry.001 answer 1, monitor.read.entry.001 answer 1
- Setup: call `WRITE` with {"mem": {"003C": "00030303", "0300": "000180FF"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. WRITE with the setup ($0300-$0303 = $00 $01 $80 $FF): every gap between consecutive $C020 accesses from the last gap of the header tone to the last $C020 access, in order, in cycles, grouped as you read them (sync, then per byte, then the extra byte). Which gap length stands for a 0 bit and which for a 1, and is each byte sent most- or least-significant bit first?
  2. The extra byte after the data, as its 8 bits, for this setup and for these runs of WRITE: A1 = A2 = $0300 holding $00; the same holding $FF; the same holding $A5; and A1 = $0300, A2 = $0301 holding $12 $34. If it is not plain from these, two more runs of your choice that tell its rule apart.
  3. The header tone: the number of gaps and their lengths for the 1-byte runs against the 4-byte setup, and whether anything on entry (A, X, Y, the data) changes it. The exact length of the first gap and of the sync gap(s) between the tone and the first data bit.
  4. READ round trip: record WRITE's output for the setup to a cassette image in MAME (say how, and the sample rate), then set $0300-$0303 to $00, A1 = $0300, A2 = $0303 ($3C-$3F = 00 03 03 03) and call READ with the recording playing from its start. Does it return? A, X, Y and P, and S relative to its value before the JSR; the bytes at $0300-$0303; every byte written below $0800 (stack page only outside the return address); every soft switch or I/O location read or written, in order, apart from the run of $C060 reads (give their count), and the display and memory switches after; everything passed to the output hook (CSW), in order; cycles from the JSR to the return, and from the end of the recorded signal to the return.
  5. READ with a bad check: the same recording with one data bit changed (or the extra byte changed, whichever the image allows; say which). The same list as in question 4. What goes through the output hook, is there a bell, and do the data bytes still land in memory?
  6. READ asked for more than was recorded: a recording of WRITE on $0300-$0301 only, read back with A1 = $0300, A2 = $0303. Does it return (within 30 s), and with what in memory, through the output hook, and in A, X, Y, P?
  7. READ's tolerance, with a generated signal (not a recording of any ROM) for a 1-byte transfer of $A5: the shortest header (in half-waves of about 650 cycles) after which READ still reads correctly; the range of half-wave lengths it takes as each bit value; and the range it accepts as the sync. To within about 20 cycles and 16 half-waves is enough. Say how the signal was made.
  8. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup (for READ, as each question gives them).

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
