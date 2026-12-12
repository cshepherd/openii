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
* window offset.  Returns A unchanged; preserves X, Y.
* The text line L is A>>1: GBASL = (L&$18)*5, + $80 if L is odd; GBASH =
* $04 + (L>>1)&3.  Exit C and V clear, N and Z from A, as before.
GBCALC      PHA
            AND   #$30              ; (L&$18)*2
            STA   GBASL
            ASL
            ASL
            ADC   GBASL             ; (L&$18)*10, carry clear, V clear
            STA   GBASL
            PLA
            PHA
            LSR
            LSR                     ; C: L odd
            ROR   GBASL             ; (L&$18)*5 + $80 if odd; C clear
            AND   #$03
            ORA   #$04
            STA   GBASH
            PLA
            RTS

*@unit
* PLOT: a block at column Y, row A, in COLOR.  Clobbers A; preserves X, Y.
PLOT_I      JSR   GBCALC
            LSR
            LDA   (GBASL),Y
            EOR   COLOR
            BCS   :bottom
            AND   #$0F
            BRA   :put
:bottom     AND   #$F0
:put        EOR   (GBASL),Y         ; old ^ ((old ^ colour) & mask)
            STA   (GBASL),Y
            RTS

*@unit
* HLINE: row A, columns Y through H2.  Preserves X; returns A = the last
* byte written, Y = H2, Z and C set (monitor.hline.entry.001).
HLINE_I     PHA
:next       PLA
            PHA
            JSR   PLOT_I            ; A = the byte written
            CPY   H2
            BCS   :done
            INY
            BNE   :next
:done       PLY                     ; the row
            LDY   H2
            CPY   H2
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
* CLRSCR: all 48 rows black; CLRTOP: the top 40.  COLOR := 0; returns
* A = the bottom row (47 or 39), Y = $FF, N and C set, X kept
* (monitor.clrscr.entry.001, monitor.clrtop.entry.001).
CLRSCR_I    LDA   #47
            BNE   CLRALL
CLRTOP_I    LDA   #39
CLRALL      STZ   COLOR
            PHA
            JSR   CLRROWS           ; (GBCALC takes rows in pairs: 47 is 46)
            PLA
            LDY   #$FF              ; N set, Z clear
            SEC
            RTS
*@unit
CLRROWS     JSR   GBCALC            ; rows A and A+1 share a byte
            LDY   #39
            PHA
            LDA   #$00
:col        STA   (GBASL),Y
            DEY
            BPL   :col
            PLA
            DEC
            DEC
            BPL   CLRROWS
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
