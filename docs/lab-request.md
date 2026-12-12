# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## monitor.cassette.cmd.001

The Monitor's W and R commands. OpenII takes the range as M and V do (A1 from the dot, A2 the number before the letter) and calls WRITE ($FECD) and READ ($FEFD) with X holding the command's table index ($28 for W, $2A for R), so W's lead tone has 39 gaps of 402 cycles. Because the dot opens A1 when a number comes before it, OpenII prints '0300- 00' on its own line before the tape starts; whether the reference does is not known. Here the Monitor deposits $00 $01 $80 $FF at $0300 and writes $0300-$0303 with W.

- Source: owner request 2026-12-11 (wire up the Monitor's W and R); LAB: monitor.cassette.001 (the format, WRITE and READ)
- Setup: call `MON` with {"keys": "300:00 01 80 FF\r300.303W\r", "max_cycles": 14000000, "text_window": true}
- Questions:
  1. After the setup ('300.303W' at the Monitor): is WRITE entered at $FECD, and with which A, X and Y? The number of 402-cycle gaps at the start of the tone, and whether the rest of the gaps are as in monitor.cassette.001 answers 1 and 3 (the data $00 $01 $80 $FF and the check byte $81).
  2. The screen rows from the line '*300.303W' down to the next prompt, as text, and every character passed to the output hook while the line runs, in order. Does anything ('0300- 00' or other) appear before the tape starts?
  3. R: with a MAME recording of question 1's output played from the moment the line is entered, $0300-$0303 set to $00, and '300.303R' typed: is READ entered at $FEFD, with which A, X and Y; $0300-$0303 after; the screen rows from '*300.303R' down to the next prompt, and the characters through the output hook in order.
  4. R with a bad check (one data bit changed, as in monitor.cassette.001 answer 5): the same list. Where does ERR appear relative to the line and the prompt? Then with '300.303R 300' typed instead: does the Monitor go on to the rest of the line after ERR (does '0300-' with its byte appear after ERR)?
  5. W and R given one address ('300W', '300R'), and with no address ('W'): what range is written or read (the number of data bytes on the tape, or the bytes that change), and what the screen shows. For R, a recording of a 1-byte WRITE is enough.
  6. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup; the Monitor entered at MON ($FF69) and the keys typed at its prompt.
