# OpenII lab request: reference measurements wanted

5 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.hires.f6f0.001

$F6F0 sets the hi-res colour from X without checking it (owner): X = 0-7 puts that colour's byte in HGR.COLOR ($E4) and returns it in A, with N and Z set from it; X and Y are kept, nothing else is written, and the call takes 19 cycles with its JSR. X of 8 or more gives bytes that are not colours. $F6EC, the checked form OpenII has, gives ?ILLEGAL QUANTITY for X of 8 or more (basic.disks.001 answer 2), as the HCOLOR= statement does (AS p.115). The colour bytes are HCOLOR='s: 0 $00, 1 $2A, 2 $55, 3 $7F, 4 $80, 5 $AA, 6 $D5, 7 $FF (5 and 6 measured, basic.hires.001 answer 1). A stub in OpenII until reviewed.

- Source: owner 2026-12-10; AS p.89 (HCOLOR= colours 0-7; not changed by HGR, HGR2 or RUN; indeterminate before the first HCOLOR=), AS App. C p.115 (graphics functions: ILLEGAL QUANTITY for an improper argument), AS App. L ($E4 the hi-res colour byte); LAB: basic.disks.001 answer 2 ($F6EC), basic.hires.001 answer 1 (HCOLOR=5 and 6 give $E4 $AA and $D5). OA2FS and the FFIDX page do not mention $F6F0.
- Setup: call `BAS_F6F0` with {"a": "00", "mem": {"00E4": "00"}, "text_window": true, "x": "05", "y": "5A"}
- Questions:
  1. For X = 0 to 7: A and $E4 on return, P (N and Z from A?), cycles with the JSR, and confirm X, Y kept and no other write.
  2. For X = 8 or more, do not report the values (they would be ROM bytes read through the routine). Only: does it return normally, keep X and Y, and write only $E4?
  3. Which software calls $F6F0 (lab corpus, static search), and does any of it call it with X of 8 or more?
  4. Does the reference's $F6EC, given X = 0-7, leave the same A, P and $E4 as $F6F0, so that $F6EC is the range check followed by $F6F0's work?

## basic.hires.pen.001

After DRAW the plotting position is where the shape's last vector left it, while $E0-$E2 keep the AT point (basic.hires.001 answer 5). A following DRAW starts there, and HPLOT TO starts there with the direction and length from $E0-$E2 to its target. OpenII puts the position back at the AT point. This contract asks for enough detail to implement it.

- Source: LAB: basic.hires.001 answer 5 (reference-measured, owner-reviewed 2026-12-10); owner request 2026-12-10
- Setup: BASIC cold start, then type:
  - `10 HGR:HCOLOR=3`
  - `20 FOR I=0 TO 13:READ B:POKE 7676+I,B:NEXT`
  - `30 DATA 1,0,4,0,18,63,32,100,45,21,54,30,7,0`
  - `40 POKE 232,252:POKE 233,29:ROT=0:SCALE=1:DRAW 1 AT 140,100`
  - `50 PRINT PEEK(224);"/";PEEK(225);"/";PEEK(226);"/";PEEK(38)+256*PEEK(39);"/";PEEK(229);"/";PEEK(48);"/";PEEK(28)`
  - `RUN`
- Questions:
  1. The setup's printed values ($E0, $E1, $E2, $26-$27, $E5, $30, $1C) after DRAW 1 AT 140,100. Which of them describe the shape's end position, and what is that position (x, y)?
  2. Is the plotting position kept only in $26-$27, $E5 and $30 (and $1C for the colour), so that a POKE to them moves where the next DRAW or HPLOT TO starts? Does anything else hold the row (y) of the position?
  3. DRAW 1 (no AT) three times after the setup: where does each one start? Do the offsets accumulate, and do $E0-$E2 change?
  4. HPLOT TO x,y after a DRAW: give the first and last dot for HPLOT TO 0,0 and HPLOT TO 279,191 after the setup's DRAW, and $E0-$E2 after each. Is every dot of the line offset by the same amount from where the same HPLOT TO would draw without the DRAW?
  5. Which statements reset the position to $E0-$E2: HPLOT x,y, DRAW n AT x,y, XDRAW n AT x,y, HGR, HGR2, HCOLOR=? Does XDRAW without AT move the position as DRAW does?
  6. A shape that ends off the screen edge (it wraps, answer 6 of basic.hires.001): is the stored end position the wrapped one?

## basic.hires.rot.001

Shape rotation finer than a quarter turn: at SCALE=2 ROT=8 draws the manual's shape turned 45 degrees (24 dots) and ROT=4, 12, 20 another 36-dot shape (basic.hires.001 answer 3). OpenII turns by quarters only (ROT / 16). This contract asks for the rule that places each dot.

- Source: LAB: basic.hires.001 answer 3 (reference-measured, owner-reviewed 2026-12-10); AS p.99; owner request 2026-12-10
- Setup: BASIC cold start, then type:
  - `10 HGR:HCOLOR=3`
  - `20 FOR I=0 TO 13:READ B:POKE 7676+I,B:NEXT`
  - `30 DATA 1,0,4,0,18,63,32,100,45,21,54,30,7,0`
  - `40 POKE 232,252:POKE 233,29:ROT=8:SCALE=2:DRAW 1 AT 140,100`
  - `50 PRINT PEEK(234)`
  - `RUN`
- Questions:
  1. For the setup (ROT=8, SCALE=2, AT 140,100) and for ROT=4, SCALE=2: every lit dot, as (x, y) relative to 140,100, in drawing order if it can be told.
  2. The same for a one-vector shape (one plotting move up, then end) at SCALE=4 and SCALE=8 for ROT = 0 to 16 in steps of 1 or 2: where each dot of the move lands. Is a move a straight line of SCALE dots in the turned direction, and how are its positions rounded?
  3. At SCALE=1, which ROT values give which of the four directions: is ROT rounded or truncated to a multiple of 16, and where are the boundaries?
  4. Does the turn's resolution depend on SCALE (finer at larger SCALE), and how: is ROT used in full at every SCALE, with the rounding hiding the difference at small ones?
  5. Is the turn clockwise for increasing ROT (AS p.99), and does ROT=64 equal ROT=0?

## basic.hires.switches.001

The reference's HPLOT, HPLOT TO, DRAW and XDRAW access no soft switch (basic.hires.001 answer 10). OpenII's hi-res code is in the internal $C400 ROM and switches INTCXROM on for each call, restoring it after; $F88E and the Monitor's L do the same. Moving the hi-res core into the main ROM needs about 620 bytes there (the $F88E decoder 176 more, L's code and tables about 800), and the main ROM has no such room: this contract asks whether the difference is visible to software, to decide whether it is worth it.

- Source: LAB: basic.hires.001 answers 9, 10 (reference-measured, owner-reviewed 2026-12-10); owner request 2026-12-10
- Setup: BASIC cold start, then type:
  - `10 HGR:HCOLOR=3:HPLOT 10,10 TO 100,50`
  - `20 PRINT PEEK(49173)`
  - `RUN`
- Questions:
  1. The soft switches each of these accesses on the reference, as a list per statement: HGR, HGR2, HCOLOR=, HPLOT x,y, HPLOT TO, DRAW, XDRAW, ROT=, SCALE=, and the entries $F3F6, $F411, $F457, $F6EC and $F88E.
  2. In the lab corpus, does any program draw hi-res while a card in slots 4-7 has its $C800 ROM selected and relies on it staying selected (mouse, clock, serial or disk-controller firmware called between drawing statements)? A static search for programs that both call the hi-res entries and a slot 4-7 card's $Cn00 page is enough to start.
  3. If the owner approves a candidate run later: on such a program, does the candidate (which switches INTCXROM around each drawing call) behave differently from the reference?

## reset.brk.state.001

The BRK handler's memory-state byte at $44. The reference set bit 0 with INTCXROM on and bit 6 with 80STORE and PAGE2 both on, and $00 in the plain and HIRES states (reset.brk.save.001 answer 3); the other states were not tried. OpenII encodes TRM87 Table 6-10 (bit 7 ALTZP, 6 80STORE and PAGE2, 5 RAMRD, 4 RAMWRT, 3 language-card RAM read, 2 bank 1, 1 bank 2, 0 INTCXROM). Here the program turns RAMWRT on, then BRKs.

- Source: TRM87 Table 6-10; LAB: reset.brk.save.001 answer 3 (reference-measured, owner-reviewed 2026-12-10); owner request 2026-12-10
- Setup: call `MON` with {"keys": "300:8D 05 C0 00\r300G\r", "mem": {"03F0": "59FA"}, "text_window": true}
- Questions:
  1. $44 after the setup (RAMWRT on at the BRK).
  2. $44 for each of these states at a BRK, one at a time: RAMRD on (the program and BRK in auxiliary memory too), ALTZP on, language-card RAM read bank 1, bank 1 write-enabled, bank 2 read, bank 2 write-enabled, ROM read with RAM write-enabled, SLOTC3ROM on, 80STORE on with PAGE2 off.
  3. Combinations: do the bits OR together (e.g. RAMWRT with ALTZP, language-card bank 2 with INTCXROM)?
  4. Does the handler put these states back before it returns or jumps through $3F0 (as the switches read in the user's BRK routine), and which ones does the Monitor's register display show changed?
  5. Is $44 written for an IRQ that is not a BRK, and with what?
