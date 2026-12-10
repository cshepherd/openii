# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## reset.f8only.001

The Monitor ROM page set $F800-$FFFF stands alone. A program may put its own code in the language card at $D000-$F7FF and keep only a copy of $F800-$FFFF above it (the owner states DOS 3.3 does this to run Integer BASIC); every Monitor routine must then still work, so nothing reachable from $F800-$FFFF may call, jump to or read tables in $D000-$F7FF. The internal ROM at $C100-$CFFF is not part of the language card and stays available. Here language-card RAM is read (bank 2, write-protected), $F800-$FFFF in it is a copy of the ROM's, and all of $D000-$F7FF (both $D000 banks) is $00. A Monitor session then stores and runs a program that prints through COUT and PRBYTE, moves memory, dumps it, adds two numbers and lists 20 instructions (scrolling the screen). Each result must match the same session run from ROM.

- Source: owner requirement 2026-12-10: $F800-$FFFF works on its own, with $D000-$F7FF replaced by anything, so that DOS 3.3's Integer BASIC works; LAB: the reference measurement and the DOS 3.3 questions below
- Setup: call `MON` with {"keys": "300:A9 C1 20 ED FD A9 0A 20 DA FD 60\r300G\r310<300.30AM\r300.30A\r12+34\r300L\r", "lc_f8_only": "00", "text_window": true}
- Questions:
  1. With the setup's language-card state, does the reference reach the prompt waiting for a key with $0310-$031A equal to $0300-$030A, and is the whole screen the same, character for character, as the same session run with ROM read (no language-card setup)? Report yes/no and, if not, the first row that differs.
  2. During that session, does the reference read or execute any address in $D000-$F7FF (a read tap on $D000-$F7FF from the MON entry until the final wait): yes/no, and the count of accesses if yes. Accesses in $C100-$CFFF (internal ROM) need not be listed.
  3. The same session with the fill $60 (RTS) and with $EA (NOP) in place of $00: same answer?
  4. The same setup, then a BRK from RAM (e.g. 3A0:00 then 3A0G), a ctrl-Y with $3F8-$3FA = 4C 69 FF, and PR#3 typed as 3 then ctrl-P to turn on the 80-column firmware and print a line: does each behave as from ROM?
  5. Boot the DOS 3.3 master disk in the corpus on the reference IIe (128K) and type INT: does Integer BASIC start and run a short program (10 PRINT 2+3 / RUN, then LIST)?
  6. During that INT: which language-card state is set when the '>' prompt appears ($C011/$C012 reads), and which of $D000-$FFFF did DOS write while loading it: does it write only $D000-$F7FF, or $F800-$FFFF too? If $F800-$FFFF in the card was written, is it byte-identical to the ROM's $F800-$FFFF (yes/no only, no bytes)?
  7. Under Integer BASIC, which addresses in $F800-$FFFF does it call (a count per page $F8-$FF is enough), and does anything it runs reach $C100-$CFFF?
  8. From Integer BASIC, CALL -151 to the Monitor, then 3D0G back to DOS: does each step work, and which language-card state is set at the '*' prompt?
