# OpenII lab request: reference measurements wanted

4 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.lowercase.001

Lowercase typed at BASIC's prompt: whether keywords and variable names are accepted as uppercase, what a stored line lists as, and what GETLN leaves in the input buffer. OpenII today: lowercase keywords give ?SYNTAX ERROR (a stored line is kept as typed).

- Source: owner request 2026-12-10; no manual or reviewed contract covers lowercase input
- Setup: BASIC cold start, then type:
  - `10 print "hi":a=1:PRINT A`
  - `LIST`
  - `RUN`
- Questions:
  1. Are lowercase keywords accepted, in direct statements (print 1+2) and in program lines? What do the setup's LIST and RUN print?
  2. How does LIST show line 10: are the keywords tokenized, and is the lowercase text inside the quotes kept?
  3. Are lowercase variable names the same variables as uppercase ones (a=1:PRINT A)?
  4. What does GETLN leave at $0200 for lowercase keys, before BASIC sees the line? Does it depend on 40/80 columns or on the firmware being active?
  5. Does the Monitor treat lowercase hex digits and commands as uppercase (300.30f, 300l)?

## monitor.f88e.insds.001

$F88E decodes the opcode in A: $2F = its length less one, $2E the Monitor's addressing-mode code and $2A a byte the reference also writes (OpenII leaves $2E and $2A). Measured so far: $D8 and $02 give $2E $00, $A9 $21, $20 and $AD $82; $2A holds the opcode for the four defined ones and $80 for $02. The owner states that BRK ($00) and the opcodes the 65C02 added decode as length 1, as on the 6502; OpenII today gives them their 65C02 lengths (BRK 2), from harness/opcodes.py.

- Source: LAB: basic.disks.001 answer 4 (five opcodes measured); owner 2026-12-10: length 1 for BRK and for the 65C02's added encodings (22, by the owner's count), as the 6502's decoder gave
- Setup: call `MON_F88E` with {"a": "A9", "text_window": true, "x": "00", "y": "5A"}
- Questions:
  1. What does $2E encode: which bits give the addressing mode, which the operand length, and how are they split? Give the code for one opcode of each 65C02 addressing mode (immediate, zero page, zp,X, zp,Y, absolute, abs,X, abs,Y, (zp,X), (zp),Y, (zp), (abs), (abs,X), relative, implied, accumulator, and the zp/relative form of BBR/BBS if the reference decodes it).
  2. Which opcodes give length 1 ($2F = 0)? The owner expects BRK ($00) and every encoding the 65C02 added to the 6502 (22 by the owner's count) to give 1, as undefined ones do. Which of these give $2F = 0, and do any others ($1A, $3A, $5A, $DA, $7A, $FA, $64, $74, $9C, $9E, $80, $89, $34, $3C, $04, $0C, $14, $1C, $7C and the (zp) forms $12, $32, $52, $72, $92, $B2, $D2, $F2)? And give $2E and $2A for BRK and for these.
  3. $2A: is it always the opcode for a defined opcode and $80 for an undefined one, or does it vary otherwise?
  4. A and X on return: what are they in general ($D8 gave A $1B, X $88)? Flags?
  5. Does $F88E read or write anything else (other zero page, PCL/PCH at $3A-$3B)?

## monitor.fb60.banner.001

$FB60 clears the screen and prints the power-on screen (OpenII would print its own banner, never the reference's text). A stub until the reference is measured.

- Source: owner request 2026-12-10: $FB60 clears the screen and prints the boot screen (verify: true in abi/entries.json)
- Setup: call `MON_FB60` with {"mem": {"0024": "0A05", "0400": "C1C2C3"}, "text_window": true}
- Questions:
  1. Does $FB60 return to its caller? Registers and flags on return, and cycles?
  2. What does it clear: the whole screen or the window, and does it first reset the window, text mode, page, 80-column state or INVFLG?
  3. Where is the banner placed (row, column, centring) and where is the cursor left (CH, CV, BASL)?
  4. Does it print through COUT (CSW) or store to the screen directly? Does it beep?
  5. Which zero-page and page-3 bytes does it write?
  6. Which software calls $FB60 (any in the corpus)?

## monitor.list.disasm.001

The Monitor's L command lists memory as disassembled 65C02 instructions. OpenII has no disassembler yet and answers ?UNSUPPORTED MONITOR COMMAND; this contract asks the reference's output format and state so one can be written.

- Source: TRM87 ch.3 (Monitor commands); owner request 2026-12-10
- Setup: call `MON` with {"keys": "300:A9 42 8D 00 C0 B1 3C 6C 00 03 D0 FE 02 1A 80 FA 60\r300L\r", "text_window": true}
- Questions:
  1. The screen after '300L', row by row: how many instructions are listed, and the exact layout of a row (address, separator, the instruction's bytes, mnemonic, operand), with the columns each part starts at.
  2. How each addressing mode's operand is written (immediate, zero page, absolute, indexed, (zp,X), (zp),Y, (zp), (abs), (abs,X), accumulator, implied), and a relative branch: is the target address shown, the offset, or both?
  3. The 65C02's added opcodes ($1A INC A, $80 BRA, $B2 (zp), $DA PHX ...): are they listed with mnemonics? How are undefined opcodes ($02 here) shown, and how many bytes does the listing step over them?
  4. A second 'L' with no address: does it continue after the last instruction listed? Where is that address kept ($3A-$3B PCL/PCH?), and what other zero page does L write ($2A, $2E, $2F, others)?
  5. In 80 columns (after PR#3), does the row layout or the number of rows change?
  6. Does L list through COUT (CSW), so that output can go to a printer slot?
