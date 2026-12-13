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
* GBCALC: A = block row 0-47 -> GBASL/GBASH = the base of its text line, no
* window offset.  Returns C = the row's low bit (set: the lower block of the
* byte), A = GBASH; preserves X, Y.
* The text line L is A>>1: GBASL = (L&$18)*5, + $80 if L is odd; GBASH =
* $04 + (L>>1)&3.  The row's low bit rides in bit 0 of twice GBASL, so the
* ROR that halves it and brings in L's low bit also hands it back in C.
GBCALC      PHA
            AND   #$31              ; (L&$18)*2 + the row's low bit
            STA   GBASL
            AND   #$30
            ASL
            ASL                     ; carry clear
            ADC   GBASL             ; (L&$18)*10 + the row's low bit
            STA   GBASL
            PLA
            LSR
            LSR                     ; C: L odd
            ROR   GBASL             ; (L&$18)*5 + $80 if odd; C: the low bit
            AND   #$03
            ORA   #$04
            STA   GBASH
            RTS

*@unit
* PLOT ($F800): a block at column Y, row A, in COLOR.  Returns A = the byte
* written; preserves X, Y.  GRMASK ($2E) := the block's nibble, $0F for an
* even row and $F0 for an odd one (monitor.lores.001 answer 1).
PLOT_I      JSR   GBCALC            ; C: the lower block
            LDA   #$0F
            BCC   :top
            LDA   #$F0
:top        STA   GRMASK
* PLOT1: the same again in the row and nibble PLOT left: HLINE's step, 28
* cycles against PLOT's 94.  Keeps C.
PLOT1       LDA   (GBASL),Y
            EOR   COLOR
            AND   GRMASK
            EOR   (GBASL),Y         ; old ^ ((old ^ colour) & mask)
            STA   (GBASL),Y
            RTS

*@unit
* HLINE ($F819): row A, columns Y through H2.  The row's address and nibble
* are worked out once (monitor.hline.entry.001 answer 3: one write of $2E,
* 468 cycles for nine columns).  Preserves X; returns A = the last byte
* written, Y = H2, Z and C set.
HLINE_I     JSR   PLOT_I
:next       CPY   H2
            BCS   :done
            INY
            JSR   PLOT1             ; (C stays clear)
            BCC   :next
:done       RTS
* VLINE ($F828): column Y, rows A through V2, a PLOT each.  Preserves X, Y;
* returns A = the last row, C set, Z set when that is V2
* (monitor.vline.entry.001).  Its RTS is $F831, which programs call to
* return at once (basic.corpus.008 answer 2).
VLNEXT      INC
VLINE_I     PHA
            JSR   PLOT_I
            PLA
            CMP   V2
            BCC   VLNEXT
VLRTS       RTS

*@unit
* CLRSCR ($F832): all 48 rows black; CLRTOP ($F836): the top 40.  COLOR := 0;
* V2 := the bottom row (47 or 39), GRMASK := $F0 and GBASL/GBASH the bottom
* row's, as the reference leaves them (monitor.clrscr.entry.001 and
* monitor.clrtop.entry.001 answer 3).  Returns A = the bottom row, Y = $FF,
* N and C set, X kept.
CLRSCR_I    LDA   #47
            BNE   CLRALL
CLRTOP_I    LDA   #39
CLRALL      STA   V2
            STZ   COLOR
            LDY   #$F0
            STY   GRMASK
            LDA   #$00
:row        PHA                     ; rows A and A+1 share a byte
            JSR   GBCALC
            LDY   #39
            LDA   #$00
:col        STA   (GBASL),Y
            DEY
            BPL   :col
            PLA
            INC
            INC
            CMP   V2
            BCC   :row              ; the bottom row's byte last
            LDA   V2
            CPY   #$00              ; Y = $FF: N and C set, Z clear
            RTS

*@unit
* NEXTCOL: COLOR + 3; SETCOL: COLOR := A (0-15).  Clobber A.
NEXTCOL_I   LDA   COLOR
            CLC
            ADC   #3
SETCOL_I    AND   #$0F
            STA   COLOR
            ASL
            ASL
            ASL
            ASL
            ORA   COLOR
            STA   COLOR
            RTS

*@unit
* SCRN: the colour (0-15) at column Y, row A, in A.  Preserves X, Y.
SCRN_I      JSR   GBCALC            ; C: the lower block
            LDA   (GBASL),Y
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
PREAD_I     LDA   PTRIG
            LDY   #$00
:count      LDA   PADDL0,X
            BPL   :done
            INY
            BNE   :count
            DEY                     ; still running: the maximum
:done       RTS
