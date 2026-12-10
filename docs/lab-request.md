# OpenII lab request: reference measurements wanted

36 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.crunch.001

Entry drops spaces outside strings, REM and DATA, matches keywords across spaces, and splits AT as documented: 'IF BETA THEN 20' lists as 'IF BET AT HEN20'.

- Source: AS pp.48, 77, 123; App. F
- Setup: BASIC cold start, then type:
  - `10 IF BETA THEN 20`
  - `LIST`
- Questions:
  1. OpenII: AT directly followed by N or O is not AT (ATN; 'A TO'); with a space between, it is. Is that the reference's whole rule?
  2. Are spaces inside DATA items kept on entry?

## basic.dos.001

DOS 3.3 uses fixed addresses inside BASIC: an address table in its own RAM ($9D56-$9D6B: $D865, $E000, $D43C, $D4F2, $E836, $E3E3, $E000, $E003) and direct JMP/JSR to $D345, $D7D2, $D665, $D670, $D6A5, $D821, $E105, $E1D0, $F088. OpenII has a stub (BAS_xxxx, verify) at each, so DOS stops with a named report instead of running into unrelated code. This contract stays UNSUPPORTED until the routines are specified.

- Source: CORPUS: DOS 3.3's RAM in a candidate run (2026-12-09); no public document used here describes these routines
- Setup: call `BAS_D4F2` with {}
- Questions:
  1. For each address above: what the reference routine does as DOS uses it (entry registers and zero page read; results; whether it returns), stated as an interface, not as code.
  2. Which other software (ProDOS BASIC.SYSTEM, common programs) calls fixed BASIC addresses, and which ones?
  3. By the project owner's decision (2026-12-09) these contracts come from the lab, not from reading DOS's code or third-party books.

## basic.errors.001

Errors: '?XX ERROR' in immediate mode, '?XX ERROR IN n' in a program; the long messages, whose table offsets are the documented codes.

- Source: AS pp.81, 115
- Setup: BASIC cold start, then type:
  - `10 GOTO 50`
  - `RUN`
- Questions:
  1. Does the reference start an error message with a carriage return when the cursor is at column 0 (a blank line)? OpenII: only when it is not.
  2. Does an error ring the bell?
  3. Unimplemented statements (SHLOAD, STORE, RECALL, cassette LOAD/SAVE) report OpenII's own '?UNSUPPORTED ERROR' (code 240): not a reference behaviour.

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
  2. Where are ROT and SCALE kept, and the drawing page? OpenII: ROT $F0, SCALE $E7, page $E6, last dot's colour $E5, 'a dot was plotted' $F3.
  3. ROT values that are not multiples of 16, at SCALE 2 and more (AS p.99: eight orientations at SCALE=2): OpenII draws quarter turns only (ROT 20 draws as 16). Measure ROT=8 at SCALE=2.
  4. The collision counter (234): OpenII counts the dots a DRAW/XDRAW lands on that were already lit, from 0 at each DRAW. Measure it for a shape drawn twice (OpenII: 12 for the manual's shape).
  5. After DRAW n AT x,y, where is the pen for a following 'DRAW n' or 'HPLOT TO'? OpenII: back at x,y.
  6. A shape running off the screen: OpenII skips the dots outside it (Y wraps at 256). Measure DRAW near an edge.
  7. XDRAW: OpenII inverts the dot's bit and leaves bit 7 alone. Does the reference change bit 7?
  8. HPLOT TO before any dot is plotted (AS p.89: no line): OpenII moves the pen only.
  9. HGR2 with 80STORE on (80-column firmware active) would show auxiliary page 1: does the reference HGR2 change 80STORE?
  10. Is the drawing code reached the same way (internal $C400-$C7FF ROM in OpenII), i.e. does any software depend on INTCXROM staying off during HPLOT?

## basic.list.spacing.001

LIST puts a space before a keyword (unless one is already there) and one after it: '10 C = + 5 / - 6:B = - 5'.

- Source: AS p.48
- Setup: BASIC cold start, then type:
  - `10 C=+5/-6:B=-5`
  - `LIST`
- Questions:
  1. A space after a keyword ending in '(' (TAB(, SPC(, SCRN() and before '(' after ATN etc.: OpenII prints 'ATN (1)'.
  2. A trailing space after a line's last keyword (OpenII prints it; a 40-character line then wraps).
  3. REM: OpenII keeps the typed text after REM verbatim (two spaces in LIST for '10 REM X'). The manual says LIST puts one space after REM.
  4. Does LIST start a listed line with a carriage return when the cursor is already at column 0? OpenII: no.

## basic.logic.001

The value of a true comparison, and AND/OR/NOT: Microsoft's (true = -1, AND/OR on 16-bit integers) until measured.

- Source: AS pp.33, 36, 76 (silent on the value)
- Setup: BASIC cold start, then type:
  - `PRINT 3>2;" ";NOT 0;" ";5 AND 3`
- Questions:
  1. PRINT 3>2, NOT 0, 5 AND 3, 4 OR 1 on the reference.
  2. FRE(0) above 32767 is negative (AS p.53): confirm the value with no program.

## basic.onerr.001

ONERR GOTO: the code at 222, the line at 218-219, RESUME retries the statement.

- Source: AS pp.81-82, 135-136
- Setup: BASIC cold start, then type:
  - `10 ONERR GOTO 100`
  - `20 X = 1/Y`
  - `30 END`
  - `100 PRINT PEEK(222);" ";PEEK(218)+PEEK(219)*256: Y=4: RESUME`
  - `RUN`
- Questions:
  1. Which bytes of $D8-$DF and $F4-$F8 hold what on the reference? OpenII: $D8 flag, $DA-$DB line, $DC-$DD statement start for RESUME, $DE code, $DF the stack mark the manual's CALL 768 routine reloads, $F4-$F5 the ONERR's GOTO.
  2. OpenII restores the stack to the erring statement's depth before the handler runs, so repeated errors do not use it up. Measure the reference's stack pointer after each of several ONERR jumps.
  3. Do RUN, CLEAR or NEW clear the ONERR flag?

## basic.print.comma.001

PRINT's comma: fields at positions 1, 17 and 33; the third only when the cursor is before position 25; past that, a new line.

- Source: AS p.70
- Setup: BASIC cold start, then type:
  - `PRINT "A","B","C","D"`
- Questions:
  1. The same fields in 80 columns, or more of them?
  2. Past the last field: a carriage return (OpenII), or the next field on the next line?

## basic.print.number.001

Numbers print with no sign space and no trailing space; E notation as 1E+09.

- Source: AS pp.2, 4, 6, 22, 59
- Setup: BASIC cold start, then type:
  - `PRINT 1;2;3;" ";-1;2;-3;" ";1000000000;" ";LEN(STR$(33333.157))`
- Questions:
  1. AS p.32 shows PRINT 11.11111145 as 11.1111115 and 11.1111114519 as 11.1111114. OpenII (Microsoft 1.1's FOUT) prints 11.1111114 for both: both inputs give the same stored value (exponent $84, mantissa $31C71CCD), so the reference must differ in input conversion or output rounding. Measure the stored bytes of X=11.11111145 and the printed form of each.

## basic.start.001

Cold start (BASIC_COLD, Monitor ctrl-B): the ']' prompt alone, HIMEM: at the top of main RAM ($C000), the program at $0801, USR and & jumps installed.

- Source: Applesoft manual (AS) pp.35, 43, 140; App. L
- Setup: BASIC cold start, then type:
  - `PRINT PEEK(115)+PEEK(116)*256;" ";PEEK(103)+PEEK(104)*256`
- Questions:
  1. Does the reference print anything (a banner) at cold start? The manual names none.
  2. HIMEM: after cold start with no DOS: $C000? And what does DOS 3.3 set it to after its boot enters $E000?
  3. What does the reference put at $3F5-$3F7 (the & vector) at cold start, if anything? OpenII: JMP to the syntax error.
  4. What do the jumps at $00-$02 and $03-$05 lead to? OpenII: $00 warm start, $03 Microsoft's message routine.
  5. Is $0A-$0C (USR) set at cold start, and to what? OpenII: JMP to ILLEGAL QUANTITY.
  6. Corpus (2026-12-09): four DOS 3.3 titles (the SNES-adapter disks) jump to $D4F4 after boot, which in OpenII is inside a math constant table. Which BASIC routine does the reference have at $D4F4, and who calls it (DOS 3.3, or the disks' own program)? Fixed internal BASIC addresses that software uses need a verify entry in abi/entries.json.
  7. Corpus: ProDOS 8 1.0.1's BASIC.SYSTEM now reports 'UNABLE TO EXECUTE BASIC SYSTEM' (before M4 it reached the hand-off). What does it check in the ROM to accept BASIC (bytes at fixed addresses, an ID)?

## basic.text.001

TRACE prints '#n ' before each statement; FLASH stores $7F in INVFLG; SPEED=255 is no delay.

- Source: AS pp.40, 50-54
- Setup: BASIC cold start, then type:
  - `10 X=1: Y=2`
  - `20 END`
  - `TRACE: RUN`
- Questions:
  1. TRACE's exact output (the manual gives none).
  2. FLASH's INVFLG value.
  3. SPEED='s delay per character for each value, and where SPEED is kept (OpenII: $F1, complemented).

## basic.zp.001

BASIC's zero page: the named pointers at their documented addresses (TXTTAB $67, VARTAB $69, MEMSIZ $73, PRGEND $AF, FAC $9D, CHRGET $B1, TXTPTR $B8, RNDX $C9).

- Source: AS App. L (pp.140-141)
- Setup: BASIC cold start, then type:
  - `10 REM`
  - `PRINT PEEK(175)+PEEK(176)*256-PEEK(105)-PEEK(106)*256`
- Questions:
  1. Within App. L's ranges ($0D-$17, $50-$61, $85-$9C, $A4, $AC-$AE) the single bytes are Microsoft's layout less its three terminal bytes: which software reads them, and do they match?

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

COUT1 puts a printable character at the cursor, advances CH, and keeps A, X and Y.

- Source: public-doc
- Setup: call `COUT1` with {"a": "C1", "text_window": true, "x": "5A", "y": "A5"}
- Questions:
  1. Does BASL include WNDLFT (text40.bascalc.wndlft)?
  2. Are characters below $A0 printed or treated as controls?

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

## monitor.keyin.key.001

KEYIN returns the pressed key with bit 7 set and clears the keyboard strobe.

- Source: public-doc
- Setup: call `KEYIN` with {"keys": "Q", "text_window": true, "x": "77"}
- Questions:
  1. Is Y preserved?
  2. Does the enhanced IIe's KEYIN change the screen cell under the cursor permanently?

## monitor.lores.001

Low-resolution routines: COLOR ($30) holds the colour in both nibbles; PLOT writes one nibble and keeps the other; BAS2L/BAS2H is the work pointer.

- Source: TRM87 pp.21-22, 65-68
- Setup: call `PLOT` with {"a": "0A", "mem": {"0030": "DD", "0680": "0000000000F0"}, "text_window": true, "x": "5A", "y": "05"}
- Questions:
  1. Where does the reference keep the lo-res base pointer (GBASL/GBASH are not documented)? OpenII uses $2A-$2B.
  2. Does SETCOL leave the colour in both nibbles of $30?
  3. PREAD's count rate (OpenII: 11 cycles a count).

## monitor.mode.scratch.001

The Monitor's parser keeps its state between commands in documented locations only. OpenII uses $34 (input index, documented), A1-A4 and $2E (documented CHKSUM, reused as the parse mode).

- Source: TRM87 ch.3, Table 4-1
- Setup: call `MON` with {"keys": "300.307\r", "text_window": true}
- Questions:
  1. Which zero-page bytes does the Monitor write while parsing a line? Is $2E among them?
  2. Does any documented program rely on $2E surviving a Monitor command line?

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

## monitor.rdkey.dispatch.001

RDKEY reads a key through the KSW hook.

- Source: spec-seed
- Setup: call `RDKEY` with {"mem": {"0038": "0009"}, "text_window": true, "x": "77"}
- Questions:
  1. Does RDKEY on the enhanced IIe draw a cursor itself before dispatching, or is the cursor KEYIN's job?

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

## text80.holes.001

The firmware's slot-3 screen-hole use: $04FB mode byte $00 when active, MSLOT ($07F8) = $C3 while it owns $C800.

- Source: TRM87 Table 6-3, p.134 (MSLOT), p.136 ($04FB)
- Setup: call `C300` with {"a": "A0", "text_window": true}
- Questions:
  1. OpenII's meaning for each slot-3 hole ($04FB mode bits, $057B saved cell, $05FB GOTOXY x, $067B/$06FB/$077B call results) is its own: do programs read any of them?
  2. Value of $04FB while active in the reference (OpenII: $00 plus mode bits).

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
