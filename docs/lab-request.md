# OpenII lab request: reference measurements wanted

70 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.bas_d43c.entry.001

$D43C: the restart DOS 3.3 uses: the prompt, program, variables and ONERR kept. ABI note: Fixed by DOS 3.3's table or code: the prompt; program, variables and ONERR kept.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_D43C $D43C: LAB: contract basic.dos.001, reference-measured, owner-reviewed ticket 2026-12-09
- Setup: BASIC cold start, then type:
  - `10 A=5`
  - `RUN`
  - `CALL 54332`
  - `PRINT A`
  - `LIST`
- Questions:
  1. Is a carriage return printed before the ']'? Is A still 5 and the program still listed?
  2. What each line prints, and where the cursor and prompt are after the last.
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3.

## basic.bas_d43f.entry.001

$D43F: as $D43C without the carriage return before the prompt. ABI note: Fixed by BASIC.SYSTEM's calls: the prompt without the CR before it; ']' at the cursor, program and variables kept.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_D43F $D43F: LAB: contract basic.dos.002 answer 3, reference-measured, owner-reviewed ticket 2026-12-09
- Setup: BASIC cold start, then type:
  - `10 A=5`
  - `RUN`
  - `CALL 54335`
  - `PRINT A`
  - `LIST`
- Questions:
  1. Where is the ']' printed (row, column) relative to the cursor after CALL 54335?
  2. What each line prints, and where the cursor and prompt are after the last.
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3.

## basic.bas_d7d2.entry.001

$D7D2: run statements from TXTPTR (DOS 3.3 enters here). Here it is CALLed in a direct-mode line with statements after it. ABI note: Fixed by DOS 3.3's table or code: run statements from TXTPTR.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_D7D2 $D7D2: LAB: contract basic.dos.001, reference-measured, owner-reviewed ticket 2026-12-09
- Setup: BASIC cold start, then type:
  - `CALL 55250: PRINT 7`
  - `PRINT 8`
- Questions:
  1. Does the PRINT 7 after the CALL run, once or twice, or not at all? Any error?
  2. What each line prints, and where the cursor and prompt are after the last.
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3.

## basic.bas_d80e.entry.001

$D80E: TRACE's '#' print, with the return address $D812 on the stack (not an entry for callers). Here a program CALLs it. ABI note: Not an entry for callers: TRACE's '#' is printed here, by a JSR at $D810, so that the return address $D812 is on the stack (above $DB66) as BASIC.SYSTEM expects; BASIC.SYSTEM takes that as its per-statement hook, resets S from $F8 and continues at $D820. Reached by a jump from GONE.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_D80E $D80E: LAB: contract basic.trace.002 answer 2, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `10 CALL 55310: PRINT 7`
  - `20 PRINT 8`
  - `RUN`
- Questions:
  1. What is printed (a '#' and a line number?), and does the program go on after the CALL?
  2. What each line prints, and where the cursor and prompt are after the last.
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3.

## basic.bas_d820.entry.001

$D820: one statement from TXTPTR, then on through the program (BASIC.SYSTEM's re-entry). ABI note: Fixed by BASIC.SYSTEM's calls: one statement from TXTPTR (A = its first byte, flags as CHRGET leaves them), then on through the program.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_D820 $D820: LAB: contract basic.dos.002 answer 3, reference-measured, owner-reviewed ticket 2026-12-09
- Setup: BASIC cold start, then type:
  - `10 CALL 55328: PRINT 7`
  - `20 PRINT 8`
  - `RUN`
- Questions:
  1. What is printed and in which order; does the program end normally?
  2. What each line prints, and where the cursor and prompt are after the last.
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3.

## basic.bas_d865.entry.001

$D865: DOS's error entry with the error in X: ONERR, a BREAK stop if A = 3, else it returns. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Fixed by DOS 3.3's table or code: DOS's error X: ONERR, or a BREAK stop if A=3, else returns.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_D865 $D865: LAB: contract basic.dos.001, reference-measured, owner-reviewed ticket 2026-12-09
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 00 A0 00 A9 00 20 65 D8 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. With A = 0 and X = 0 and no ONERR: does it return to the stub? What do A, X, Y, P hold?
  2. With A = 3: what is printed and where does it end?
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_dafb.entry.001

$DAFB: a carriage return through BASIC's output. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Street Scenes calls it: a carriage return through BASIC's output (OUTDO, CSW); returns A = $F2, X and Y kept.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_DAFB $DAFB: LAB: contract basic.hires.002 answer 6, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 5A A0 A5 A9 11 20 FB DA 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `PRINT "A";: CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. Is the carriage return printed after the 'A'?
  2. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  4. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_db3a.entry.001

$DB3A: print the $00-ended text at A (low) + 256 Y. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Prints the $00-ended text at A (low) + 256*Y; returns A = the last character with bit 7 clear, X = 0, Y = the count.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_DB3A $DB3A: LAB: contract basic.hires.002 answer 5, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 5A A0 03 A9 90 20 3A DB 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - `390:C8 C9 00`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. Is 'HI' printed? With bit 7 clear in the text ($48 $49), what is printed?
  2. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  4. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_e301.entry.001

$E301: Y (0-255) into the FAC. Here Y = $C8. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Y (0-255) into the FAC as a number.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_E301 $E301: LAB: contract basic.hires.002 answer 5, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 5A A0 C8 A9 11 20 01 E3 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. The FAC ($9D-$A2) after.
  2. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  4. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_e6fb.entry.001

$E6FB: the FAC's integer part (0-255) into X. Here the FAC holds 200. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: The FAC's integer part (0-255) into X; ?ILLEGAL QUANTITY above 255.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_E6FB $E6FB: LAB: contract basic.hires.002 answer 5, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A9 88 85 9D A9 C8 85 9E A9 00 85 9F A9 00 85 A0`
  - `310:A9 00 85 A1 A9 00 85 A2 A2 00 A0 00 A9 00 20 FB`
  - `320:E6 08 8D 80 03 8E 81 03 8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. X after, and the FAC after.
  2. With the FAC = 256 and = -1: what is printed and where does it end?
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_ea39.entry.001

$EA39: FAC := FAC * 10 (ARG gets the old value). Here the FAC holds 200. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: FAC := FAC * 10 (ARG gets the old value).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_EA39 $EA39: LAB: contract basic.hires.002 answer 5, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A9 88 85 9D A9 C8 85 9E A9 00 85 9F A9 00 85 A0`
  - `310:A9 00 85 A1 A9 00 85 A2 A2 00 A0 00 A9 00 20 39`
  - `320:EA 08 8D 80 03 8E 81 03 8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. The FAC ($9D-$A2) and ARG ($A5-$AA) after, and $AB, $AC.
  2. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  4. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_ea69.entry.001

$EA69: FAC := ARG / FAC, entered with A = the FAC's exponent. Here ARG = 200, FAC = 10, $AB = 0. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Entered with A = the FAC's exponent (flags from it): FAC := ARG / FAC; the sign comparison byte $AB as on entry.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_EA69 $EA69: LAB: contract basic.hires.002 answer 5, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A9 84 85 9D A9 A0 85 9E A9 00 85 9F A9 00 85 A0`
  - `310:A9 00 85 A1 A9 00 85 A2 A9 88 85 A5 A9 C8 85 A6`
  - `320:A9 00 85 A7 A9 00 85 A8 A9 00 85 A9 A9 00 85 AA`
  - `330:A9 00 85 AB A2 00 A0 00 A9 84 20 69 EA 08 8D 80`
  - `340:03 8E 81 03 8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. The FAC and ARG after, and $AB, $AC.
  2. With the FAC = 0: what is printed and where does it end?
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_eb63.entry.001

$EB63: the FAC, rounded, into ARG. Here the FAC holds 200. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: The FAC, rounded, into ARG; returns A = the exponent, X = 0.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_EB63 $EB63: LAB: contract basic.hires.002 answer 5, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A9 88 85 9D A9 C8 85 9E A9 00 85 9F A9 00 85 A0`
  - `310:A9 00 85 A1 A9 00 85 A2 A9 80 85 AC A2 00 A0 00`
  - `320:A9 00 20 63 EB 08 8D 80 03 8E 81 03 8C 82 03 68`
  - `330:8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. ARG ($A5-$AA) and the FAC after; $AB and $AC after.
  2. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  4. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_ed24.entry.001

$ED24: print A*256+X unsigned in decimal. Here $012C (300). Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Called by BASIC.SYSTEM to print a trace's line number: prints A*256+X unsigned in decimal through COUT, no leading zeros or spaces; returns A = last digit with bit 7 clear, X = 0, Y = digit count, C and Z set.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_ED24 $ED24: LAB: contract basic.trace.003 answer 1, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 2C A0 A5 A9 01 20 24 ED 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. What is printed (and with A = $FF, X = $FF; A = 0, X = 0)?
  2. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  4. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_ed34.entry.001

$ED34: the FAC as decimal text in page 1, ended by $00; A (low), Y (high) point at it. Here the FAC holds 200. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: The FAC as decimal text in page 1, ended by $00; returns A (low) and Y (high) pointing at it. OpenII's text starts at $0101 for a positive number (the reference's at $0100); the pointer says where.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_ED34 $ED34: LAB: contract basic.hires.002 answer 5, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A9 88 85 9D A9 C8 85 9E A9 00 85 9F A9 00 85 A0`
  - `310:A9 00 85 A1 A9 00 85 A2 A2 00 A0 00 A9 00 20 34`
  - `320:ED 08 8D 80 03 8E 81 03 8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. The bytes from $0100 to the $00 after it, and where A/Y point.
  2. With the FAC = -2.5 and 1E10: the text and pointer.
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_f3f6.entry.001

$F3F6: fill hi-res page $E6 with the colour pattern in $1C. Here after HGR, with $1C = $2A. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Fills the hi-res page $E6 with the colour pattern in $1C (odd byte columns adjusted); A ignored; returns A = 0, Y = 0, X kept.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_F3F6 $F3F6: LAB: contract basic.disks.001 answer 2, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A9 2A 85 1C A2 5A A0 A5 A9 11 20 F6 F3 08 8D 80`
  - `310:03 8E 81 03 8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. The first 8 bytes of hi-res page 1 ($2000-$2007) and of a row's odd columns, after.
  2. Which bytes of $2000-$3FFF are written (the screen holes too?).
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_f411.entry.001

$F411: hi-res position: A = vertical, X/Y = horizontal low/high. Here A = $32, X = $64, Y = 0 after HGR: HCOLOR=3. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Hi-res position: A = vertical, X/Y = horizontal low/high; sets $E0-$E2, $26-$27 (row address on page $E6), $E5 (byte column), $30 (dot bit plus bit 7), $1C (HCOLOR's pattern for the column); returns A = 0, Y = $E5.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_F411 $F411: LAB: contract basic.disks.001 answer 4, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 64 A0 00 A9 32 20 11 F4 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR: HCOLOR=3`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. $E0-$E2, $26-$27, $E5, $30 and $1C after.
  2. Is anything drawn?
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_f457.entry.001

$F457: a hi-res dot: as $F411, then the dot in colour $E4. Here A = $32, X = $64, Y = 0 after HGR: HCOLOR=3. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: Hi-res dot: as $F411, then plots the dot in colour $E4.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_F457 $F457: LAB: contract basic.disks.001 answer 2, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 64 A0 00 A9 32 20 57 F4 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `HGR: HCOLOR=3`
  - `CALL 768: TEXT: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. $E0-$E2, $26-$27, $E5, $30 and $1C after; which byte of the page changed, to what.
  2. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  4. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.bas_f6ec.entry.001

$F6EC: HCOLOR= X from machine code. Here X = 5. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: HCOLOR= X from machine code: the colour byte to $E4 and A; X, Y kept; X of 8 or more is ?ILLEGAL QUANTITY.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BAS_F6EC $F6EC: LAB: contract basic.disks.001 answer 2, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 05 A0 A5 A9 11 20 EC F6 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. $E4 after.
  2. With X = 8: what is printed and where does it end?
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.basic_cold.entry.001

$E000: BASIC's cold start, CALLed with a program in memory. ABI note: Applesoft cold start: DOS 3.3 enters here (docs/learning-log.md, M2 corpus)

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BASIC_COLD $E000: spec-seed; FFIDX
- Setup: BASIC cold start, then type:
  - `10 PRINT 7`
  - `CALL 57344`
  - `LIST`
  - `PRINT PEEK(103)+PEEK(104)*256;" ";PEEK(115)+PEEK(116)*256`
- Questions:
  1. Is the program gone? What do TXTTAB and MEMSIZ hold after (the last line)? Is anything printed by the CALL?
  2. What each line prints, and where the cursor and prompt are after the last.
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3.

## basic.basic_warm.entry.001

$E003: BASIC's warm start, CALLed with a program and a variable. ABI note: Applesoft warm start (Monitor ctrl-C)

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BASIC_WARM $E003: spec-seed; FFIDX
- Setup: BASIC cold start, then type:
  - `10 PRINT 7`
  - `A=5`
  - `CALL 57347`
  - `LIST`
  - `PRINT A`
- Questions:
  1. Are the program and A kept? Is anything printed by the CALL (a carriage return before the ']')?
  2. What each line prints, and where the cursor and prompt are after the last.
  3. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3.

## basic.usr_ayint.entry.001

$E10C: the FAC to a signed 16-bit integer at $A0 (high), $A1 (low). Here the FAC holds 300. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: FAC to a signed 16-bit integer at $A0 (high), $A1 (low), for USR routines

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json USR_AYINT $E10C: Applesoft manual p.45
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A9 89 85 9D A9 96 85 9E A9 00 85 9F A9 00 85 A0`
  - `310:A9 00 85 A1 A9 00 85 A2 A2 00 A0 00 A9 00 20 0C`
  - `320:E1 08 8D 80 03 8E 81 03 8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. $A0-$A1 after (and the rest of the FAC, $9D-$A2).
  2. With the FAC = -300, 32767.5, 32768 and -32769: $A0-$A1, or the error printed.
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## basic.usr_givayf.entry.001

$E2F2: A (high), Y (low) as a signed integer into the FAC. Here $012C = 300. Here a stub typed at $0300 in the Monitor sets the registers (and any zero page named), JSRs the entry, and stores A, X, Y and P at $0380-$0383; back in BASIC (Monitor ctrl-C) one line CALLs it and prints them. ABI note: A (high), Y (low) as a signed integer into the FAC, for USR routines

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json USR_GIVAYF $E2F2: Applesoft manual p.45; LAB: basic.hires.002 answer 5 (Make402 calls it; sets $11 to 0)
- Setup: BASIC cold start, then type:
  - `CALL -151`
  - `300:A2 00 A0 2C A9 01 20 F2 E2 08 8D 80 03 8E 81 03`
  - `310:8C 82 03 68 8D 83 03 60`
  - ``
  - `CALL 768: PRINT PEEK(896);" ";PEEK(897);" ";PEEK(898);" ";PEEK(899)`
- Questions:
  1. The FAC ($9D-$A2) after, and $AC.
  2. With A = $FF, Y = $FF: the FAC after.
  3. What the program prints, line by line, through the final PRINT of $0380-$0383 (A, X, Y and P as the stub stored them after the call; P from PHP, so bit 4 set).
  4. Zero page before and after the CALL: every byte the entry changed, with old and new values; and page 3 except $0300-$038F.
  5. Cycles inside the entry (from its first instruction to the RTS back into the stub).

## monitor.bell.entry.001

$FF3A (BELL): print a bell (ctrl-G) through COUT.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BELL $FF3A: spec-seed; TRM87 p.220
- Setup: call `BELL` with {"text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. What reaches the output hook?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.bell1.entry.001

$FBDD (BELL1): ring the bell.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BELL1 $FBDD: REF82 p.217; TRM87 p.220
- Setup: call `BELL1` with {"text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. How many speaker clicks, at what interval?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.brkdef.entry.001

$FA59: the BRK vector's documented normal value, entered directly by a JSR. ABI note: the documented normal value of the BRK vector $3F0-$3F1; the manuals name no routine here

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BRKDEF $FA59: TRM87 Table 4-11 p.97
- Setup: call `BRKDEF` with {"a": "42", "text_window": true, "x": "17", "y": "05"}
- Questions:
  1. What is printed (a register display?), and the bytes $3A-$48 when it waits.
  2. Where does it end up (waiting for a key at a prompt, running on, stopped), and what is on the screen then?
  3. Every byte written below $0800 before it waits (zero page, page 2, page 3, text page 1 by row and column), with the old and new values, and S when it waits.
  4. Every soft switch or I/O location read or written before it waits, in order, and the display and memory switches then.
  5. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.cleolz.entry.001

$FC9E (CLEOLZ): blank from column Y to the end of the cursor row. ABI note: TRM87 OCR reads $FC9OE

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json CLEOLZ $FC9E: REF82 p.217; TRM87
- Setup: call `CLEOLZ` with {"mem": {"0024": "0005"}, "text_window": true, "x": "5A", "y": "0A"}
- Questions:
  1. Which bytes of the row are blanked; Y after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.clreol.entry.001

$FC9C (CLREOL): blank from CH to the end of the cursor row. ABI note: Branches to CLR80 in CLEOLZ's inline tail: the column from CURCOL (text80.cursor.002).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json CLREOL $FC9C: REF82 p.217; TRM87
- Setup: call `CLREOL` with {"mem": {"0024": "0A05", "0680": "C1C1C1C1C1C1C1C1C1C1C1C1C1C1C1C1"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Which bytes of the row are blanked, to what (and with INVFLG = $3F)?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.clrscr.entry.001

$F832 (CLRSCR): clear the lo-res screen (all 48 rows) to black.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json CLRSCR $F832: spec-seed; TRM87 p.220; TRM87 pp.65-68, App. B
- Setup: call `CLRSCR` with {"mem": {"0400": "C1", "0650": "C1", "07D0": "C1"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Which text page bytes are cleared (rows 20-23 too, whatever the window?), to what.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.clrtop.entry.001

$F836 (CLRTOP): clear the top 40 lo-res rows to black.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json CLRTOP $F836: spec-seed; TRM87 p.220; TRM87 pp.65-68, App. B
- Setup: call `CLRTOP` with {"mem": {"0400": "C1", "0650": "C1", "07D0": "C1"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Which text page bytes are cleared, to what (rows 20-23 kept?).
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.cr.entry.001

$FC62 (CR): carriage return: CH to the window's left, then a line feed.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json CR $FC62: FFIDX
- Setup: call `CR` with {"mem": {"0024": "0A05"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. CH, CV, BASL after; at the window's bottom row, does it scroll?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.crout.entry.001

$FD8E (CROUT): a carriage return through COUT.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json CROUT $FD8E: spec-seed; TRM87
- Setup: call `CROUT` with {"mem": {"0024": "0A05"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. CH, CV after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.crout1.entry.001

$FD8B (CROUT1): blank to the end of the row, then a carriage return.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json CROUT1 $FD8B: REF82 p.218; TRM87
- Setup: call `CROUT1` with {"mem": {"0024": "0A05", "0680": "C1C1C1C1C1C1C1C1C1C1C1C1C1C1C1C1"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Row 5 after, and CH, CV.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.getln.entry.001

$FD6A (GETLN): the prompt from $33, then a line into $0200.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json GETLN $FD6A: spec-seed; TRM87 p.56
- Setup: call `GETLN` with {"keys": "AB\r", "mem": {"0033": "BE"}, "text_window": true}
- Questions:
  1. The screen row 0 after, $0200-$0202, and A, X.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.getlnz.entry.001

$FD67 (GETLNZ): carriage return, then GETLN.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json GETLNZ $FD67: REF82 p.218; TRM87
- Setup: call `GETLNZ` with {"keys": "AB\r", "mem": {"0024": "0A", "0033": "BE"}, "text_window": true}
- Questions:
  1. The screen rows 0-1 after, and A, X.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.hline.entry.001

$F819 (HLINE): a horizontal lo-res line on row A from column Y to column $2C in COLOR ($30). Here row 5, columns 2 to 10, COLOR $DD.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json HLINE $F819: spec-seed; TRM87; TRM87 pp.65-68, App. B
- Setup: call `HLINE` with {"a": "05", "mem": {"002C": "0A", "0030": "DD"}, "text_window": true, "x": "5A", "y": "02"}
- Questions:
  1. Which text page bytes change (row 2 of the text screen: $0500-$0527), to what.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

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

## monitor.iorest.entry.001

$FF3F (IOREST): restore A, X, Y, P from $45-$48.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json IOREST $FF3F: REF82 p.219; TRM87
- Setup: call `IOREST` with {"mem": {"0045": "42170581"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. A, X, Y, P after (P $81 saved).
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.iorts.entry.001

$FF58 (IORTS): an RTS peripheral firmware calls to find its slot. ABI note: peripheral firmware JSRs here to find its slot from the stack; required by Disk II boot (M2)

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json IORTS $FF58: public-doc (peripheral slot discovery)
- Setup: call `IORTS` with {"text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Cycles; anything other than the RTS?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.lf.entry.001

$FC66 (LF): line feed: down a row, scrolling at the bottom.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json LF $FC66: FFIDX
- Setup: call `LF` with {"mem": {"0024": "0A05"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. CH, CV, BASL after; from CV = 23 with text on rows 0-1, the screen after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.move.entry.001

$FE2C (MOVE): copy A1-A2 to A4 with Y = 0. Here $0300-$0303 to $0310.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json MOVE $FE2C: REF82 p.220; TRM87 p.222; FFIDX
- Setup: call `MOVE` with {"mem": {"003C": "00030303", "0042": "1003", "0300": "11223344"}, "text_window": true, "x": "5A", "y": "00"}
- Questions:
  1. $0310-$0313 after; A1, A2, A4 after; with an overlapping move ($0300-$0303 to $0301).
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.nextcol.entry.001

$F85F (NEXTCOL): add 3 to the lo-res COLOR ($30).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json NEXTCOL $F85F: TRM87 p.222; TRM87 pp.65-68, App. B
- Setup: call `NEXTCOL` with {"mem": {"0030": "11"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. $30 after (and from $30 = $FF).
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.oldrst.entry.001

$FF59 (OLDRST): the old Monitor's reset: text, I/O to screen and keyboard, then the Monitor.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json OLDRST $FF59: spec-seed
- Setup: call `OLDRST` with {"mem": {"0036": "0009", "0038": "0009"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. What is printed (a bell?), the switches, CSW/KSW and the window when it waits.
  2. Where does it end up (waiting for a key at a prompt, running on, stopped), and what is on the screen then?
  3. Every byte written below $0800 before it waits (zero page, page 2, page 3, text page 1 by row and column), with the old and new values, and S when it waits.
  4. Every soft switch or I/O location read or written before it waits, in order, and the display and memory switches then.
  5. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.outport.entry.001

$FE95 (OUTPORT): output to slot A. Here A = 2. ABI note: Output to slot A (PR#n from machine code): CSW := $Cn00, or COUT1 for A = 0; A to $3E; returns A = CSW high, X = $36, Y = CSW low.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json OUTPORT $FE95: LAB: contract basic.disks.001 answer 4, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: call `OUTPORT` with {"a": "02", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. CSW and $3E after; with A = 0 and A = 3.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.prblnk.entry.001

$F948 (PRBLNK): print blanks (three?). ABI note: REF82 OCR gave $F94B; TRM87 and the index give $F948

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json PRBLNK $F948: TRM87 p.223; FFIDX
- Setup: call `PRBLNK` with {"text_window": true, "x": "05", "y": "A5"}
- Questions:
  1. How many blanks are printed, and does X matter (here X = 5; try X = 1)?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.pread.entry.001

$FB1E (PREAD): read paddle X; Y = its value.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json PREAD $FB1E: spec-seed; TRM87 p.224; TRM87 pp.65-68, App. B
- Setup: call `PREAD` with {"text_window": true, "x": "00"}
- Questions:
  1. Y after with MAME's paddle 0 centred (or as the run had it), and how the time depends on Y.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.prerr.entry.001

$FF2D (PRERR): print the error message and ring the bell.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json PRERR $FF2D: REF82 p.221; TRM87
- Setup: call `PRERR` with {"text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. What is printed, exactly?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.prhex.entry.001

$FDE3 (PRHEX): print A's low nibble as a hex digit.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json PRHEX $FDE3: spec-seed; TRM87
- Setup: call `PRHEX` with {"a": "3C", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. What is printed (and for A = $0A)?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.prntyx.entry.001

$F940: print Y then X as four hex digits. ABI note: named only by the fileformats.org index; not in either Apple manual

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json PRNTYX $F940: FFIDX
- Setup: call `PRNTYX` with {"text_window": true, "x": "34", "y": "12"}
- Questions:
  1. What is printed?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.rdchar.entry.001

$FD35 (RDCHAR): read a key, acting on escape sequences.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json RDCHAR $FD35: REF82 p.221; TRM87
- Setup: call `RDCHAR` with {"keys": "Q", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. A after; with keys ESC, 'K', 'Q' (the move, then Q?).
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

## monitor.scrn.entry.001

$F871 (SCRN): the lo-res colour at column Y, row A. Here row 5, column 3, with $0503 = $5A.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json SCRN $F871: spec-seed; TRM87; TRM87 pp.65-68, App. B
- Setup: call `SCRN` with {"a": "05", "mem": {"0503": "5A"}, "text_window": true, "x": "5A", "y": "03"}
- Questions:
  1. A after (and for row 4).
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.setcol.entry.001

$F864 (SETCOL): set COLOR ($30) from A's low nibble.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json SETCOL $F864: spec-seed; TRM87 p.68,225; TRM87 pp.65-68, App. B
- Setup: call `SETCOL` with {"a": "06", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. $30 after (and with A = $F6).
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

## monitor.setkbd.entry.001

$FE89 (SETKBD): input from the keyboard (KSW := KEYIN).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json SETKBD $FE89: spec-seed; FFIDX
- Setup: call `SETKBD` with {"mem": {"0038": "0009"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. KSW ($38-$39) after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.setpwrc.entry.001

$FB6F (SETPWRC): the power-up byte from the reset vector. ABI note: Street Scenes calls it: $03F4 := $03F3 EOR $A5, returned in A with flags from A; X, Y kept.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json SETPWRC $FB6F: LAB: contract basic.disks.001 answer 1, reference-measured, owner-reviewed ticket 2026-12-10
- Setup: call `SETPWRC` with {"mem": {"03F2": "3412"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. $03F4 after.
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

## monitor.setvid.entry.001

$FE93 (SETVID): output to the screen (CSW := COUT1). ABI note: Two bytes before OUTPORT ($FE95): a branch to SETVID_I through OUTPORT's file.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json SETVID $FE93: spec-seed; FFIDX
- Setup: call `SETVID` with {"mem": {"0036": "0009"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. CSW ($36-$37) and $3E after.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.tabv.entry.001

$FB5B (TABV): CV := A, then the base address.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json TABV $FB5B: spec-seed
- Setup: call `TABV` with {"a": "05", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. CV and BASL/BASH after; with A beyond the window bottom.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.verify.entry.001

$FE36 (VERIFY): compare A1-A2 with A4, printing differences. Here $0300-$0303 against $0310 with one byte different.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json VERIFY $FE36: REF82 p.223; TRM87
- Setup: call `VERIFY` with {"mem": {"003C": "00030303", "0042": "1003", "0300": "11223344", "0310": "11225544"}, "text_window": true, "x": "5A", "y": "00"}
- Questions:
  1. What is printed, exactly?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.vline.entry.001

$F828 (VLINE): a vertical lo-res line in column Y from row A to row $2D in COLOR. Here column 5, rows 2 to 10, COLOR $DD.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json VLINE $F828: spec-seed; TRM87; TRM87 pp.65-68, App. B
- Setup: call `VLINE` with {"a": "02", "mem": {"002D": "0A", "0030": "DD"}, "text_window": true, "x": "5A", "y": "05"}
- Questions:
  1. Which text page bytes change, to what.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.vtab.entry.001

$FC22 (VTAB): the base address for CV.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json VTAB $FC22: spec-seed; TRM87 p.65-68
- Setup: call `VTAB` with {"mem": {"0025": "05"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. BASL/BASH after (and with WNDLFT = 5).
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.vtabz.entry.001

$FC24 (VTABZ): the base address for row A.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json VTABZ $FC24: TRM87 Table 3-8 p.65-68
- Setup: call `VTABZ` with {"a": "05", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. BASL/BASH after; is CV changed?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.wait.entry.001

$FCA8 (WAIT): a delay depending on A.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json WAIT $FCA8: spec-seed; TRM87
- Setup: call `WAIT` with {"a": "10", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Cycles for A = $01, $10, $80, $00.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## monitor.write.entry.001

$FECD (WRITE): write A1-A2 to cassette. A stub in OpenII. ABI note: cassette

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json WRITE $FECD: REF82 p.221-223; TRM87
- Setup: call `WRITE` with {"mem": {"003C": "00030303", "0300": "11223344"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Cycles, and the $C020 toggles (count and spacing) for these 4 bytes.
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## text80.auxmove.entry.001

$C311 (AUXMOVE): copy $0300-$030F (A1-A2) to $0300 (A4) in auxiliary memory (C set: main to auxiliary).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json AUXMOVE $C311: TRM87 Tables 4-8, 4-9
- Setup: call `AUXMOVE` with {"mem": {"003C": "00030F03", "0042": "0003", "0300": "00112233445566778899AABBCCDDEEFF"}, "p": "25", "text_window": true}
- Questions:
  1. Auxiliary $0300-$030F after the call, and main $0300-$030F (unchanged?).
  2. With C clear (auxiliary to main) from auxiliary $0300 preset to $A5: main $0300-$030F after.
  3. A1, A2 and A4 after; RDRAMRD/RDRAMWRT after; is ALTZP touched?
  4. On return: A, X, Y and P, and S relative to its value before the JSR.
  5. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  6. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  7. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  8. Cycles from the JSR to the return.
  9. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## text80.basicin.entry.001

$C305, the 80-column firmware's input entry (Pascal-style table offset at $C305).

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BASICIN $C305: TRM87 Table 3-1, p.149 ($C305 = $38)
- Setup: call `BASICIN` with {"keys": "Q", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Called without PR#3 first: does it initialise, read the key ('Q'), and return it in A? What else changes?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## text80.basicout.entry.001

$C307, the 80-column firmware's output entry.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json BASICOUT $C307: TRM87 Table 3-1, p.149 ($C307 = $18)
- Setup: call `BASICOUT` with {"a": "C1", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Called without PR#3 first: does it initialise and print the 'A'? Where does the character go (40- or 80-column page), and with which switches set after?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## text80.c3init.entry.001

$C300, the 80-column firmware's entry (PR#3): initialise, then output A. ABI note: 80-column firmware entry: initialise, then input (KSW=$C300) or output A

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json C3INIT $C300: TRM87 pp.48-49 (PR#3, $C300)
- Setup: call `C3INIT` with {"a": "C1", "text_window": true}
- Questions:
  1. After the call: CSW and KSW, the 80-column switches, what is on the screen and where the cursor is; is the 'A' printed?
  2. On return: A, X, Y and P, and S relative to its value before the JSR.
  3. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  4. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  5. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  6. Cycles from the JSR to the return.
  7. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.

## text80.xfer.entry.001

$C314 (XFER): transfer control to the address in $03ED-$03EE, C clear (main memory), V clear (main zero page and stack). The routine there is an RTS, so the JSR's caller gets control back through it.

- Source: owner request 2026-12-11 (a contract for every ABI entry); abi/entries.json XFER $C314: TRM87 Tables 4-8, 4-10
- Setup: call `XFER` with {"mem": {"0340": "60", "03ED": "4003"}, "p": "24", "text_window": true}
- Questions:
  1. Does control reach $0340 (with which A, X, Y, P, S)? Does anything get pushed first?
  2. RDRAMRD, RDRAMWRT and RDALTZP when it gets there, with C/V clear and (separately) set.
  3. On return: A, X, Y and P, and S relative to its value before the JSR.
  4. Every byte written below $0800 during the call (zero page, page 2, page 3 and text page 1 by row and column; the stack page only if outside the return address), with the old and new values.
  5. Every soft switch or I/O location ($C000-$C0FF) read or written, in order, and the display and memory switches after (RDTEXT, RDMIXED, RDPAGE2, RDHIRES, RD80COL, RD80VID, RDALTCHAR, RDRAMRD, RDRAMWRT, RDCXROM, RDC3ROM).
  6. Anything passed to the output hook (CSW), in order, and CH, CV, BASL/BASH after.
  7. Cycles from the JSR to the return.
  8. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup.
