# OpenII lab request: reference measurements wanted

24 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.hires.001

Hi-res graphics: the display map and dot bits (TRM87), HCOLOR= colour bytes, HPLOT lines, DRAW/XDRAW of the manual's example shape (AS p.96), the collision counter at 234.

- Source: AS pp.87-99, App. L p.141; TRM87 pp.23-37
- Setup: BASIC cold start, then type:
  - `10 HGR:HCOLOR=3:HPLOT 0,0 TO 279,191:HPLOT 0,10 TO 279,10`
  - `20 FOR I=0 TO 13:READ B:POKE 7676+I,B:NEXT`
  - `30 DATA 1,0,4,0,18,63,32,100,45,21,54,30,7,0`
  - `40 POKE 232,252:POKE 233,29:ROT=0:SCALE=1:DRAW 1 AT 140,100:DRAW 1 AT 140,100`
  - `50 PRINT PEEK(8192);"/";PEEK(16375);"/";PEEK(10368);"/";PEEK(234)`
  - `RUN`
- Questions:
  1. HCOLOR 5 and 6: which is orange (odd dots, bit 7) and which blue (even dots, bit 7)? OpenII: 5 = $AA pattern (odd), 6 = $D5 (even).
  2. Where are ROT and SCALE kept, and the drawing page? OpenII: ROT $F0, SCALE $E7, page $E6, last dot's colour $E5, 'a dot was plotted' $EB ($F3 is FLASH's mask on the reference, basic.dos.003).
  3. ROT values that are not multiples of 16, at SCALE 2 and more (AS p.99: eight orientations at SCALE=2): OpenII draws quarter turns only (ROT 20 draws as 16). Measure ROT=8 at SCALE=2.
  4. The collision counter (234): OpenII counts the dots a DRAW/XDRAW lands on that were already lit, from 0 at each DRAW. Measure it for a shape drawn twice (OpenII: 12 for the manual's shape).
  5. After DRAW n AT x,y, where is the pen for a following 'DRAW n' or 'HPLOT TO'? OpenII: back at x,y.
  6. A shape running off the screen: OpenII skips the dots outside it (Y wraps at 256). Measure DRAW near an edge.
  7. XDRAW: OpenII inverts the dot's bit and leaves bit 7 alone. Does the reference change bit 7?
  8. HPLOT TO before any dot is plotted (AS p.89: no line): OpenII moves the pen only.
  9. HGR2 with 80STORE on (80-column firmware active) would show auxiliary page 1: does the reference HGR2 change 80STORE?
  10. Is the drawing code reached the same way (internal $C400-$C7FF ROM in OpenII), i.e. does any software depend on INTCXROM staying off during HPLOT?

## basic.trace.002

BASIC traces before every statement while bit 7 of $F2 is set, and not in direct mode; a POKE mid-line takes effect from the next statement. Measured without a disk, OpenII matches (basic.trace.001 answer 3). Under BASIC.SYSTEM the trace appears or not by BASIC.SYSTEM's output routine, which reads TXTPTR, $F8, $F2 and $36-$39 when the '#' arrives; it hides the trace on the reference and shows it on OpenII, so one of those differs.

- Source: LAB: basic.trace.001 answers 2, 3 (reviewed ticket 2026-12-10)
- Setup: BASIC cold start, then type:
  - `10 PRINT "A";: POKE 242,128: PRINT "B"`
  - `20 POKE 242,0`
  - `RUN`
- Questions:
  1. Under BASIC.SYSTEM 1.5 (KVERSION $23 disk), no TRACE typed: 10 POKE 242,128: PRINT "A" / 20 PRINT "B" / RUN. Each time a '#' reaches BASIC.SYSTEM's output routine, what are TXTPTR ($B8-$B9), the byte at TXTPTR, $F8, S, $F2 and $36-$39, on the reference and on the candidate?
  2. The same after TRACE typed first, on both machines.
  3. Without a disk, a write tap on $F8 during RUN of 10 PRINT "A" / 20 PRINT "B": which values does BASIC store there, and when (before each statement, each line, at RUN)? Reference and candidate.

## id.fe1f.carry.001

Identification call $FE1F: an 8-bit ROM returns at once (RTS), leaving carry as the caller set it.

- Source: TN-MISC-07
- Setup: call `IDROUTINE` with {"a": "11", "p": "25", "text_window": true, "x": "22", "y": "33"}
- Questions:
  1. Flags on return other than carry: unchanged?
  2. ProDOS 1.0.1 (Users Disk, 3-12-85 copy) booted on the reference: what are $BF00-$BFFF and MACHID ($BF98) after 10 s? With OpenII's placeholder ID bytes ProDOS installs a different global page (vectors at $90xx) than with the documented $FBB3=$06/$FBC0=$E0 (vectors at $D0xx); MACHID read $00 in both. Which matches the reference?
  3. Does ProDOS 1.0.1 print 'APPLE ][' on the reference enhanced IIe too, or is that banner a symptom?

## monitor.clreop.cursor.001

CLREOP blanks from the cursor to the window bottom and leaves CH/CV unchanged.

- Source: REF82 p.218; TRM87
- Setup: call `CLREOP` with {"mem": {"0024": "0A", "0025": "05"}, "text_window": true, "x": "5A"}
- Questions:
  1. Y and A on return?
  2. Is BASL left at the cursor row?

## monitor.cout.dispatch.001

COUT hands A to the routine CSW points at, once, and returns. The spec's example contract.

- Source: spec-seed
- Setup: call `COUT` with {"a": "C1", "mem": {"0036": "0009"}, "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Which registers and flags does COUT itself change before dispatching?

## monitor.cout1.print.001

COUT1 puts a printable character at the cursor, advances CH, and keeps X and Y; A comes back as given under NORMAL (masked by INVFLG otherwise, basic.dos.005 answer 2).

- Source: public-doc
- Setup: call `COUT1` with {"a": "C1", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Does BASL include WNDLFT (text40.bascalc.wndlft)?
  2. Are characters below $A0 printed or treated as controls?
  3. Called directly with INVFLG $3F and A = $C1, and with INVFLG $7F: A on return ($01 and $41 expected from basic.dos.005)? And with A = $41 (bit 7 clear) and INVFLG $FF: $41 or $C1?

## monitor.home.window.001

HOME blanks the text window and puts the cursor at its top left.

- Source: spec-seed
- Setup: call `HOME` with {"mem": {"0024": "0A05", "0400": "C1C2C3"}, "text_window": true}
- Questions:
  1. Registers on return?
  2. Does HOME write blanks with INVFLG applied?

## monitor.iosave.regs.001

IOSAVE stores A X Y P S at $45-$49 and returns with A X Y unchanged.

- Source: REF82 p.219; TRM87
- Setup: call `IOSAVE` with {"a": "11", "p": "24", "text_window": true, "x": "22", "y": "33"}
- Questions:
  1. Which S is saved: the caller's (after the RTS), or IOSAVE's own?
  2. Is D cleared on return?
  3. P as saved: are B and bit 5 set?

## monitor.lores.001

Low-resolution routines: COLOR ($30) holds the colour in both nibbles; PLOT writes one nibble and keeps the other; GBASL/GBASH ($26-$27, OA2FS zero page) is the row pointer.

- Source: TRM87 pp.21-22, 65-68; OA2FS zero page ($26-$27 GBASL/GBASH, $30 COLOR)
- Setup: call `PLOT` with {"a": "0A", "mem": {"0030": "DD", "0680": "0000000000F0"}, "text_window": true, "x": "5A", "y": "05"}
- Questions:
  1. Does SETCOL leave the colour in both nibbles of $30?
  2. PREAD's count rate (OpenII: 11 cycles a count).

## monitor.mode.scratch.001

The Monitor's parser keeps its state between commands in documented locations only: $34 (input index), A1-A4, and MODE at $31 (OA2FS zero page).

- Source: TRM87 ch.3, Table 4-1; OA2FS zero page ($31 MODE)
- Setup: call `MON` with {"keys": "300.307\r", "text_window": true}
- Questions:
  1. Which zero-page bytes does the Monitor write while parsing a line? (OpenII: MODE at $31, as OA2FS documents.)

## monitor.prbl2.zero.001

PRBL2 with X=0 prints 256 blanks (X counts down through zero).

- Source: REF82 p.220; TRM87 p.223
- Setup: call `PRBL2` with {"text_window": true, "x": "00", "y": "5A"}
- Questions:
  1. Does X=0 print 256 blanks or none?
  2. X on return is 0?

## monitor.prbyte.hex.001

PRBYTE prints A as two hex digits through COUT.

- Source: spec-seed
- Setup: call `PRBYTE` with {"a": "3C", "text_window": true, "x": "11", "y": "22"}
- Questions:
  1. A on return?

## monitor.prntax.hex.001

PRNTAX prints A then X as four hex digits.

- Source: TRM87 p.68,224
- Setup: call `PRNTAX` with {"a": "12", "text_window": true, "x": "AB", "y": "5A"}
- Questions:
  1. A and X on return?

## monitor.setinv.flag.001

SETINV sets INVFLG to $3F (inverse); Y on return is the documented $3F.

- Source: REF82 p.222; TRM87
- Setup: call `SETINV` with {"text_window": true, "y": "00"}
- Questions:
  1. Y on return: documented as $3F -- confirm.
  2. A and flags on return?

## monitor.setnorm.flag.001

SETNORM sets INVFLG to $FF (normal).

- Source: REF82 p.222; TRM87
- Setup: call `SETNORM` with {"text_window": true, "y": "00"}
- Questions:
  1. Y on return: documented as $FF -- confirm.

## reset.brk.save.001

A BRK saves its address at $3A/$3B and A X Y P S at $45-$49, then jumps through $3F0.

- Source: TRM87 p.97 (Table 4-11), ch.4 BRK handling
- Setup: call `MON` with {"keys": "300:A9 42 A2 17 A0 05 00\r300G\r", "mem": {"03F0": "59FA"}, "text_window": true}
- Questions:
  1. Saved PC: the BRK's address (OpenII) or BRK+2?
  2. S as saved: before or after the interrupt pushed P/PC?
  3. Memory state byte $44 (TRM87 Table 6-10, OpenII implements it): bit 0's meaning is unclear in the scan; OpenII uses internal Cx ROM.

## reset.cold.prompt.001

A power-on reset with no bootable card validates the reset vector and waits at a prompt with default I/O hooks.

- Source: spec-seed
- Setup: power on
- Questions:
  1. Reference branding differs: normalise the banner row before comparing screens (spec 6.A).

## reset.m3.001

Reset as TRM87 p.93 lists it: annunciators 0/1 off and 2/3 on, LC reads ROM and writes RAM in bank 2, $04FB = $FF, 80-column firmware off.

- Source: TRM87 p.93, p.136
- Setup: power on, {"text_window": true}
- Questions:
  1. Order of the reset steps relative to the beep and the slot scan.

## reset.slotboot.001

Cold reset jumps to the ROM of the highest slot that carries the boot signature.

- Source: spec-seed
- Setup: power on, {"slot_rom": {"6": "boot_signature", "4": "boot_signature"}}
- Questions:
  1. Exact signature bytes the reference checks
  2. Registers and ZP state on entry to $Cn00 (the Disk II ROM depends on some)

## text40.scroll.wide.001

A scroll with a 41-column window (WNDWDTH 41, as Spanish Grammar sets) moves column 41 of rows 17-24, the screen holes $0478-$07F8, up a row and blanks $07F8. Known difference: the reference leaves $0478's old value in $07D0 (column 41 of row 16, which is also column 1 of row 24); OpenII scrolls row by row, so its blanking of row 24 comes last and $07D0 ends as a space.

- Source: LAB: text80.holes.002 answer 3 (reviewed ticket 2026-12-10)
- Setup: BASIC cold start, then type:
  - `FOR I = 0 TO 7: POKE 1144 + 128 * I,193 + I: NEXT: POKE 2000,176: POKE 1872,177`
  - `VTAB 24: POKE 33,41: PRINT: POKE 33,40: FOR I = 0 TO 7: POKE 768 + I, PEEK (1144 + 128 * I): NEXT`
- Questions:
  1. After this setup, what do $07D0 and $0750 hold (both are column 1 of rows 24 and 23 on the screen; the setup puts $B0 and $B1 there)? OpenII leaves $A0 and $C1.
  2. In what order does the reference's scroll write the window: a whole row at a time, top to bottom, or a whole column at a time? (A tap on writes to $0750, $07D0 and $07F8, in order, is enough.)
  3. Cycles for one scroll of the full 40x24 window (for OpenII's speed).

## text80.activate.001

An output call to $C300 (PR#3) turns the 80-column firmware on, links CSW/KSW to $C307/$C305, sets 80STORE, 80COL and ALTCHAR, a full 80x24 window, and prints A.

- Source: TRM87 pp.48-49 (activation), p.149 ($C305/$C307), Table 3-3b
- Setup: call `C300` with {"a": "C1", "text_window": true}
- Questions:
  1. Does the first call clear the screen before printing (OpenII: yes)?
  2. Cursor position after activation: top left of the cleared window (OpenII) or kept?

## text80.esc.end.001

Escape mode: arrows/IJKM move and stay in it; any other key ends it and is consumed; BASICIN returns the next key.

- Source: TRM87 Table 3-6
- Setup: call `C305` with {"keys": "\u001bIZk", "text_window": true}
- Questions:
  1. Is the key that ends escape mode consumed (OpenII) or returned to the caller?

## text80.lcstate.001

A BASICOUT call made with language-card RAM read comes back with LC RAM read, the same bank; OpenII restores it write-enabled.

- Source: TRM87 ch.4 (bank switching), p.151
- Setup: call `C307` with {"a": "C1", "text_window": true}
- Questions:
  1. Write-enable cannot be read back: does the reference restore LC RAM write-protected or write-enabled after a firmware call?
  2. Tested with LC RAM read in tests/firmware/test_text80.py (runner has no LC setup).

## text80.width.001

ctrl-Q through BASICOUT switches to 40 columns with the firmware still active (window 40 wide).

- Source: TRM87 Table 3-3b
- Setup: call `C307` with {"a": "91", "text_window": true}
- Questions:
  1. A width change: does the reference keep and re-lay the text (OpenII clears the screen)?
  2. Cursor position after a width change (OpenII: home).
