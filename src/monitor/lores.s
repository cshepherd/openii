*==============================================================================
* lores.s -- low-resolution graphics and the paddles.
*
* Original OpenII code.  Calling conventions: TRM87 pp.65-68 and App. B
* (PLOT, HLINE, VLINE, CLRSCR, CLRTOP, NEXTCOL, SETCOL, SCRN, PREAD).
* The screen: 40 columns by 48 block rows on text page 1; a byte holds two
* blocks, the low nibble on top (TRM87 pp.21-22).
*
* COLOR ($30) holds the colour in both nibbles, so a block is written by
* masking.  GBASL/GBASH ($26-$27, OA2FS) is the row pointer PLOT works
* through.  Whether software relies on the colour detail: contract
* monitor.lores.001.
*==============================================================================

*@unit
* GBASCALC ($F847): A = text row -> GBASL/GBASH = that row's address, no
* window offset and no range check ($18 gives $0478).  Returns A = GBASL,
* C clear; N and Z from GBASL; V set for an odd row and kept for an even
* one.  Preserves X, Y; one byte of stack (basic.corpus.019 answer 1: 46
* cycles for an even row with the call, 47 for an odd one).
* GBASL = (row&$18)*5, + $80 if the row is odd; GBASH = $04 + (row>>1)&3.
GBASCALC    PHA
            LSR                     ; C: an odd row
            AND   #$03
            ORA   #$04
            STA   GBASH
            PLA
            AND   #$18
            BCC   :even
            ADC   #$7F              ; + $80
:even       STA   GBASL
            ASL
            ASL                     ; (row&$18)*4: the $80 goes out, C clear
            ORA   GBASL
            STA   GBASL
            RTS

*@unit
* PLOT ($F800): a block at column Y, row A, in COLOR.  Returns A = the byte
* written, with N and Z from it and C clear; V is kept for an even row and
* clear after an odd one; preserves X, Y (monitor.lores.002 answer 3).
* GRMASK ($2E) := the block's nibble, $0F for an even row and $F0 for an
* odd one (monitor.lores.001 answer 1).
PLOT_I      LSR                     ; the text row; C: the lower block
            PHP
            JSR   GBASCALC
            PLP
            LDA   #$0F
            BCC   :top
            ADC   #$E0              ; $F0, with C and V clear
:top        STA   GRMASK
* PLOT1: the same again in the row and nibble PLOT left: HLINE's step, 28
* cycles against PLOT's 98.  Keeps C.
PLOT1       LDA   (GBASL),Y
            EOR   COLOR
            AND   GRMASK
            EOR   (GBASL),Y         ; old ^ ((old ^ colour) & mask)
            STA   (GBASL),Y
PLOTRTS     RTS                     ; $F818, called to return at once
*                                     (basic.corpus.008 answer 2)

*@unit
* HLINE ($F819): row A, columns Y through H2.  The row's address and nibble
* are worked out once (monitor.hline.entry.001 answer 3: one write of $2E,
* 468 cycles for nine columns).  Preserves X; returns A = the last byte
* written, Y = H2, Z and C set.  Entered with Y at or past H2 it plots that
* one cell and returns Y as given, the flags from Y against H2
* (monitor.lores.002 answer 1).
HLINE_I     JSR   PLOT_I
:next       CPY   H2
            BCS   :done
            INY
            JSR   PLOT1             ; (C stays clear)
            BCC   :next
:done       RTS
* VLINE ($F828): column Y, rows A through V2, a PLOT each.  Preserves X, Y;
* returns A = the last row, C set, Z set when that is V2
* (monitor.vline.entry.001); entered with A past V2, one cell and A as
* given (monitor.lores.002 answer 2).  Its RTS is $F831, which programs
* call to return at once (basic.corpus.008 answer 2).  The first row is
* here, the rest in VLLOOP: the branch's offset, $6D at $F830, is also
* ADC abs, which takes $F831 and $F832 as its operand (a read of $4C60,
* RAM) and runs on at $F833, inside CLRSCR's first instruction (below).
* So a call to $F830 clears the screen and sets $07F8 to $00
* (basic.corpus.027 answer 1, basic.corpus.035 answer 6; KUNGFU depends
* on the clear).
VLNEXT      INC                     ; $F827: INC, then VLINE, as before
VLINE_I     PHA
            JSR   PLOT_I
            PLA
            CMP   V2
            BCC   VLLOOP            ; $F831 + $6D: VLLOOP's fixed place
VLRTS       RTS

*@unit
* CLRSCR ($F832): all 48 rows black; CLRTOP ($F836): the top 40.  COLOR := 0;
* V2 := the bottom row (47 or 39), GRMASK := $F0 and GBASL/GBASH the bottom
* row's, as the reference leaves them (monitor.clrscr.entry.001 and
* monitor.clrtop.entry.001 answer 3).  Returns A = the bottom row, Y = $FF,
* N and C set, V clear, X kept.  The rows' loop is CLRROWS: GBASCALC's
* place is $F847, 15 bytes after CLRTOP.
* CLRSCR's four bytes are a jump to CLRFULL and the high byte of F830X.
* CLRFULL is at $FA4C, so read from $F833, where a call to $F830 comes
* (VLINE, above), they are 4C FA F9: a jump to F830X at $F9FA.
CLRSCR_I    JMP   CLRFULL
            DB    >F830X
CLRTOP_I    LDA   #39
CLRALL      STA   V2
            STZ   COLOR
            LDY   #$F0
            STY   GRMASK
            LDA   #$00
            JMP   CLRROWS

*@unit
* CLRROWS: text rows A/2 through V2/2 to $00, a row of 40 at a time (the
* reference plots each block: 217,741 cycles for CLRSCR against about
* 11,000 here).
CLRROWS     PHA                     ; rows A and A+1 share a byte
            LSR
            JSR   GBASCALC
            LDY   #39
            LDA   #$00
:col        STA   (GBASL),Y
            DEY
            BPL   :col
            PLA
            INC
            INC
            CMP   V2
            BCC   CLRROWS           ; the bottom row's byte last
            LDA   V2
            CLV                     ; as after a PLOT in the bottom row
            CPY   #$00              ; Y = $FF: N and C set, Z clear
            RTS

*@unit
*@at $FA4C
* CLRFULL: CLRSCR's bottom row.  Its address is read two ways (CLRSCR_I):
* the low byte is a JMP's opcode, the high byte F830X's low byte.
CLRFULL     LDA   #47
            JMP   CLRALL

*@unit
*@at $F9FA
* F830X: where a call to $F830 comes: $07F8 := $00, then as CLRSCR
* (basic.corpus.035 answer 6).
F830X       STZ   MSLOT
            BRA   CLRFULL

*@unit
*@at $F89E
* VLLOOP: VLINE's rows after the first, the same instructions, on one page
* with the branch to it, so each row costs what it did (461 cycles for
* four rows: monitor.lores.002 answer 2).  Its address is VLINE's branch
* offset, $6D, which $F830 needs (above).
VLLOOP      INC
            PHA
            JSR   PLOT_I
            PLA
            CMP   V2
            BCC   VLLOOP
            RTS

*@unit
* NEXTCOL: COLOR + 3; SETCOL: COLOR := A (0-15).  Clobber A.
* SETCOL2 ($F866) is SETCOL without the mask: COLOR := A OR A*16, which is
* also A on return; C = bit 4 of A as given, V kept (basic.corpus.019
* answer 2; Gumball).
NEXTCOL_I   LDA   COLOR
            CLC
            ADC   #3
SETCOL_I    AND   #$0F
SETCOL2     STA   COLOR
            ASL
            ASL
            ASL
            ASL
            ORA   COLOR
            STA   COLOR
            RTS

*@unit
* SCRN: the colour (0-15) at column Y, row A, in A.  Preserves X, Y.  Z is
* set for colour 0, N clear, V kept; C is clear for an even row and bit 3
* of the screen byte for an odd one (monitor.lores.002 answer 4: 77 and 84
* cycles).
SCRN_I      LSR                     ; the text row; C: the lower block
            PHP
            JSR   GBASCALC
            LDA   (GBASL),Y
            PLP
            BCC   :top
            LSR
            LSR
            LSR
            LSR
:top        AND   #$0F
            RTS

*@unit
* PREAD: paddle X (0-3) as 0-255 in Y, by counting while its timer runs
* (about 3 ms full scale, TRM87 p.42: 11 cycles a count).  Clobbers A.
* Held to one page: a taken branch onto another costs a cycle a count.
*@samepage PREAD_I PREADZ
PREAD_I     LDA   PTRIG
            LDY   #$00
:count      LDA   PADDL0,X
            BPL   PREADZ
            INY
            BNE   :count
            DEY                     ; still running: the maximum
PREADZ      RTS
