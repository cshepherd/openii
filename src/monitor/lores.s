*==============================================================================
* lores.s -- low-resolution graphics and the paddles.
*
* Original OpenII code.  Calling conventions: TRM87 pp.65-68 and App. B
* (PLOT, HLINE, VLINE, CLRSCR, CLRTOP, NEXTCOL, SETCOL, SCRN, PREAD).
* The screen: 40 columns by 48 block rows on text page 1; a byte holds two
* blocks, the low nibble on top (TRM87 pp.21-22).
*
* COLOR ($30) holds the colour in both nibbles, so a block is written by
* masking.  BAS2L/BAS2H is the work pointer (the text routines use it only
* while scrolling).  Whether software relies on either detail: contract
* monitor.lores.001.
*==============================================================================

*@unit
* GBCALC: A = block row 0-47 -> BAS2L/BAS2H = the base of its text line, no
* window offset.  Returns A unchanged; preserves X, Y.
GBCALC      PHA
            LSR                     ; the text line L
            PHA
            LSR
            AND   #$03
            ORA   #$04
            STA   BAS2H             ; $04 + (L>>1)&3
            PLA
            PHA
            AND   #$18
            STA   BAS2L
            ASL
            ASL
            ADC   BAS2L             ; (L&$18)*5, carry clear
            STA   BAS2L
            PLA
            LSR                     ; L odd: +$80
            LDA   #$00
            ROR
            ORA   BAS2L
            STA   BAS2L
            PLA
            RTS

*@unit
* PLOT: a block at column Y, row A, in COLOR.  Clobbers A; preserves X, Y.
PLOT_I      JSR   GBCALC
            LSR
            LDA   (BAS2L),Y
            EOR   COLOR
            BCS   :bottom
            AND   #$0F
            BRA   :put
:bottom     AND   #$F0
:put        EOR   (BAS2L),Y         ; old ^ ((old ^ colour) & mask)
            STA   (BAS2L),Y
            RTS

*@unit
* HLINE: row A, columns Y through H2.  Clobbers A, Y; preserves X.
HLINE_I     PHA
:next       PLA
            PHA
            JSR   PLOT_I
            CPY   H2
            INY
            BCC   :next
            PLA
            RTS

*@unit
* VLINE: column Y, rows A through V2.  Clobbers A; preserves X, Y.
VLINE_I     PHA
            JSR   PLOT_I
            PLA
            CMP   V2
            BCS   :done
            ADC   #1
            BCC   VLINE_I
:done       RTS

*@unit
* CLRSCR: all 48 rows black; CLRTOP: the top 40.  COLOR is unchanged.
* Clobbers A, Y; preserves X.
CLRSCR_I    LDA   #46
            BNE   CLRROWS
CLRTOP_I    LDA   #38
CLRROWS     JSR   GBCALC            ; rows A and A+1 share a byte
            LDY   #39
            PHA
            LDA   #$00
:col        STA   (BAS2L),Y
            DEY
            BPL   :col
            PLA
            SEC
            SBC   #2
            BCS   CLRROWS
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
SCRN_I      JSR   GBCALC
            LSR
            LDA   (BAS2L),Y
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
