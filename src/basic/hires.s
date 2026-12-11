* hires.s -- BASIC's high-resolution graphics statements: HGR, HGR2,
* HCOLOR=, HPLOT, DRAW, XDRAW, ROT=, SCALE=.  Most of the drawing is in
* hgrcore.s, in the internal $C400-$C7FF ROM, reached through HCALLX; the
* line and the routines it shares with hgrcore.s are here.  Original OpenII code (MIT),
* written from the Applesoft manual (AS pp.87-99, App. L) and the IIe
* Technical Reference Manual (TRM87 pp.23-37: the display map and dot bits).
*
* The screen: 192 rows of 40 bytes; row Y starts at
*   page + $400*(Y mod 8) + $80*((Y div 8) mod 8) + $28*(Y div 64)
* (TRM87 pp.31-32, Figure 2-9).  Bits 0-6 are seven dots, bit 0 leftmost;
* bit 7 picks the colour group (TRM87 pp.23-24).
*
* Choices the manuals leave open (contract basic.hires.001): which of HCOLOR
* 5 and 6 is which group; quarter turns only for ROT=; dots off the screen
* are skipped; the collision counter counts dots a shape lands on that were
* already lit; after DRAW the pen is back where the shape started.

*@unit
* HGR2: full screen, page 2.  HGR: four text lines, page 1 (AS pp.87-88).
* Clear first, then switch the display, so the old picture never shows.
HGR2S       LDA   #$40
            JSR   HCLEAR
            LDA   MIXCLR
            LDA   HISCR
            JMP   HSHOW
HGRS        LDA   #$20
            JSR   HCLEAR
            LDA   MIXSET
            LDA   LOWSCR
HSHOW       LDA   HIRES
            LDA   TXTCLR
            RTS

*@unit
* HCLEAR: A = the page's high byte; it becomes the drawing page, blacked.
HCLEAR      STA   HPAG
            LDX   #$00
            JMP   HCALLX

*@unit
* HCOLOR= 0-7 (AS p.89).  The byte is the pattern for an even byte column:
* 1 and 5 light odd dots, 2 and 6 even dots (TRM87 p.24); 4-7 set bit 7.
HCOLS       JSR   GETBYT
* HCOLX ($F6EC): HCOLOR= X from machine code: the byte to $E4 and A, X and
* Y kept; 8 or more is ?ILLEGAL QUANTITY (basic.disks.001 answer 2).
HCOLX       CPX   #$08
            BCS   :bad
            JMP   BAS_F6F0          ; the colour byte (basic.hires.f6f0.001)
:bad        JMP   FCERR
HCTAB       DB    $00,$2A,$55,$7F,$80,$AA,$D5,$FF

*@unit
* Entries programs call directly (basic.disks.001 answers 2, 4), A = the
* vertical position, X/Y = the horizontal (low/high):
* HPOSNE ($F411): the pen there; $26-$27 the row's address on page $E6,
*   $E5 the byte column, $30 the dot's bit plus bit 7, $1C HCOLOR's
*   pattern for the column.
* HPLOTE ($F457): the same, then the dot in that pattern.
* HFILLE ($F3F6): page $E6 filled with the pattern in $1C (odd columns
*   adjusted); A ignored; returns A = 0, Y = 0, X kept.
*   ($F411 returns A = the pattern, $F457 the byte written; both X = $F9 +
*   x mod 7, Y = the byte column, N Z C clear: basic.hires.f411.x.001.)
HPOSNE      STA   HGRY
            LDA   #$08
            JSR   HPOSGO
            LDA   HTMP
            RTS
HPLOTE      STA   HGRY
            LDA   #$0A
            JSR   HPOSGO
            LDA   (HBASL),Y
            RTS
HPOSGO      STX   HGRX
            STY   {HGRX+$01}
            TAX
            JSR   HCALLX            ; X = x mod 7 (HPOSN)
            TXA
            SEC
            SBC   #$07
            TAX                     ; C clear
            LDY   HCOLB
            RTS
HFILLE      PHX
            LDX   #$0C
            JSR   HCALLX
            PLX
            LDA   #$00
            TAY
            CLC                     ; basic.bas_f3f6.entry.001
            RTS

*@unit
* ROT= and SCALE=, 0-255 each (AS p.99).
ROTS        JSR   GETBYT
            STX   HROT
            RTS

*@unit
SCALES      JSR   GETBYT
            STX   HSCALE
            RTS

*@unit
* HPLOT x,y [TO x,y ...] and HPLOT TO x,y [TO ...] (AS pp.89-90).
HPLOTS      CMP   #TOTK
            BEQ   :to
            JSR   HGETXY
            JSR   HMOVE
            LDA   HGRHC
            JSR   HDOT
:more       JSR   CHRGOT
            CMP   #TOTK
            BNE   :done
:to         JSR   CHRGET
            JSR   HGETXY
            JSR   HLINTO
            JMP   :more
:done       RTS

*@unit
* HGETXY: parse "x,y" into LINNUM (x) and X (y); x 0-279, y 0-191 (AS p.90).
HGETXY      JSR   GETNUM
            LDA   {LINNUM+$01}
            BEQ   :xok
            CMP   #$01
            BNE   :bad
            LDA   LINNUM
            CMP   #$18              ; 280 = $118
            BCS   :bad
:xok        CPX   #192
            BCS   :bad
            RTS
:bad        JMP   FCERR

*@unit
* HMOVE: $E0-$E2 and the plotting position ($26-$27, $E5, $30) to
* (LINNUM, X), as HPLOT x,y and DRAW ... AT x,y set both (basic.hires.pen.001
* answer 5).
HMOVE       LDA   LINNUM
            STA   HGRX
            LDA   {LINNUM+$01}
            STA   {HGRX+$01}
            STX   HGRY
            LDX   #$08              ; HPOSC
            JMP   HCALLX

* HPENXY: the plotting position, as $26-$27 (the row's address), $E5 (the
* byte column) and $30 (the dot's bit) hold it, back into HGRX/HGRY.  The
* position lives only in those bytes (basic.hires.pen.001 answer 2): DRAW
* without AT and HPLOT TO start from it.  Called from hgrcore.s.
* x = 7 x $E5 + the dot's bit number.
HPENXY      LDA   HMASK
            LDX   #$FF
:bit        INX
            LSR
            BCS   :gotb
            CPX   #$06
            BCC   :bit
:gotb       TXA
            STZ   {HGRX+$01}
            LDY   HCOLB
            BEQ   :xd
:x7         CLC
            ADC   #$07
            BCC   :nc
            INC   {HGRX+$01}
:nc         DEY
            BNE   :x7
:xd         STA   HGRX
* y: bits 0-2 from $27 bits 2-4, bit 3 from $26 bit 7, bits 4-5 from $27
* bits 0-1, bits 6-7 from $26 bits 5-6 (HPOSN's map, inverted).
            LDA   HBASL
            ASL
            LDA   HBASH
            AND   #$03
            ROL
            ASL
            ASL
            ASL
            STA   HGRY
            LDA   HBASH
            LSR
            LSR
            AND   #$07
            TSB   HGRY
            LDA   HBASL             ; the third: $26 bits 5-6 ($00, $28, $50)
            AND   #$60
            ASL
            TSB   HGRY
            RTS

*@unit
* HDOT: plot the pen's dot in colour byte A; it becomes the last dot.
HDOT        STA   HLASTC
HDOTB       JSR   HPOSN             ; (HLINC: in HLASTC already)
            JMP   HPUT

*@unit
* HLINE53 ($F53A): a line from the plotting position to (A + 256 X, Y) in
* the colour in $1C, exactly as HPLOT TO there (basic.hires.f53a.001
* answers 1-4); returns X = 0, Y = the end dot's byte column ($E5), Z set,
* N clear (answer 5).
HLINE53     STA   LX2
            STX   {LX2+$01}
            STY   LY2
            JSR   HLINEC
            LDY   HCOLB
            LDX   #$00
            RTS

*@unit
* HLINTO: from the pen to (LINNUM, X) in the last dot's colour, both ends
* drawn, the pen ending there.  There is no 'no dot yet' state: before any
* HPLOT the line starts wherever $E0-$E2 point (basic.hires.001 answer 8;
* nothing writes $EB, answer 2).
HLINTO      STX   LY2
            LDA   LINNUM
            STA   LX2
            LDA   {LINNUM+$01}
            STA   {LX2+$01}
            JMP   HLINC

*@unit
* DRAW n [AT x,y] and XDRAW n [AT x,y] (AS pp.92-99).  n is 1 to the table's
* count (its first byte); shape n's offset from the table is at table+2n.
DRAWS       LDA   #$00
            BEQ   HDRAWM
XDRAWS      LDA   #$80
HDRAWM      PHA
            JSR   GETBYT
            TXA
            PHA
            JSR   CHRGOT
            CMP   #ATTK
            BNE   :here
            JSR   CHRGET
            JSR   HGETXY
            JSR   HMOVE
:here       PLA
            TAX                     ; n
            PLA
            STA   DMODE
            TXA
            BEQ   :bad
            LDY   #$00
            CMP   (HSHAPE),Y
            BEQ   :ok
            BCS   :bad
:ok         ASL                     ; table + 2n, 16-bit
            STA   SPTR
            LDA   #$00
            ROL
            STA   {SPTR+$01}
            CLC
            LDA   SPTR
            ADC   HSHAPE
            STA   SPTR
            LDA   {SPTR+$01}
            ADC   {HSHAPE+$01}
            STA   {SPTR+$01}
            LDA   (SPTR),Y          ; the offset, low then high
            TAX
            INY
            LDA   (SPTR),Y
            TAY
            CLC
            TXA
            ADC   HSHAPE
            STA   SPTR
            TYA
            ADC   {HSHAPE+$01}
            STA   {SPTR+$01}
            LDX   #$06
            JMP   HCALLX
:bad        JMP   FCERR

*@unit
* The hi-res core's leaf routines, moved from the internal ROM (hgrcore.s)
* to make room there: its routines call them here, with this ROM visible.
* HPOSN: HBASL/H, HCOLB and HMASK for the pen (HGRX, HGRY), on page HPAG.
HPOSN       LDA   HGRY
            AND   #$C0              ; 64 * (Y div 64)
            LSR                     ; 32 *, carry clear
            STA   HBASL
            LSR
            LSR                     ; 8 *
            ADC   HBASL             ; 40 * (Y div 64), below $80
            STA   HBASL
            LDA   HGRY
            AND   #$08              ; (Y div 8) odd: + $80
            BEQ   :even
            LDA   #$80
            ORA   HBASL
            STA   HBASL
:even       LDA   HGRY
            AND   #$07
            ASL
            ASL                     ; 4 * (Y mod 8): $400 steps
            STA   HBASH
            LDA   HGRY
            LSR
            LSR
            LSR
            LSR
            AND   #$03              ; ((Y div 8) mod 8) div 2: $100 steps
            ORA   HBASH
            ORA   HPAG
            STA   HBASH
            LDY   #$00              ; column = X div 7, dot = X mod 7
            LDA   HGRX
            LDX   {HGRX+$01}
            BEQ   :div
            LDY   #36               ; 256 = 36 * 7 + 4
            CLC
            ADC   #$04
:div        CMP   #$07
            BCC   :got
            SBC   #$07
            INY
            BNE   :div
:got        STY   HCOLB
            TAX
            LDA   HMTAB,X
            STA   HMASK
            RTS
HMTAB       DB    $81,$82,$84,$88,$90,$A0,$C0   ; bit 7 too, as $F411 leaves $30

*@unit
* HCOLADJ: HTMP := colour byte A for HCOLB's column.  The byte is for even
* columns; in odd ones a coloured pattern's dots swap (an odd column's bit
* 0 is an odd dot).  Black and white stay; bit 7 comes from the colour.
HCOLADJ     STA   HTMP
            LDA   HCOLB
            LSR
            BCC   :done
            LDA   HTMP
            AND   #$7F
            BEQ   :done             ; black
            CMP   #$7F
            BEQ   :done             ; white
            LDA   HTMP
            EOR   #$7F
            STA   HTMP
:done       RTS

*@unit
* HPUT: write the dot at HPOSN's place in colour byte HLASTC (HPUTT: in
* the pattern already in HTMP).  Bit 7 comes from the colour.
HPUT        LDA   HLASTC
            JSR   HCOLADJ
HPUTT       LDY   HCOLB
            LDA   (HBASL),Y
            EOR   HTMP
            AND   HMASK             ; the dot's bit and bit 7
            EOR   (HBASL),Y         ; old with the replaced bits from HTMP
            STA   (HBASL),Y
            RTS

*@unit
* HSTEPX / HSTEPY: the pen one dot along LSX / LSY.  The screen wraps: off
* the right edge to x = 0, the left to 279, and at 192 rows (basic.hires.001
* answer 6, for shapes; a line never leaves the screen).
HSTEPX      BIT   LSX
            BMI   :left
            INC   HGRX
            BNE   :r
            INC   {HGRX+$01}
:r          LDA   {HGRX+$01}
            BEQ   :done
            LDA   HGRX
            CMP   #$18              ; 280
            BCC   :done
            STZ   HGRX
            STZ   {HGRX+$01}
:done       RTS
:left       LDA   HGRX
            ORA   {HGRX+$01}
            BNE   :l
            LDA   #$17              ; 279
            STA   HGRX
            LDA   #$01
            STA   {HGRX+$01}
            RTS
:l          LDA   HGRX
            BNE   :low
            DEC   {HGRX+$01}
:low        DEC   HGRX
            RTS

*@unit
HSTEPY      BIT   LSY
            BMI   :up
            INC   HGRY
            LDA   HGRY
            CMP   #192
            BCC   :d
            STZ   HGRY
:d          RTS
:up         LDA   HGRY
            BNE   :u
            LDA   #192
            STA   HGRY
:u          DEC   HGRY
            RTS

*@unit
* The line (moved from the internal ROM, hgrcore.s, to make room there).
* HLINC: a line from the pen to (LX2, LY2) in colour byte HLASTC, both ends
* drawn, the pen ending there.  Each step moves across or down, never both
* (basic.hires.001 answer 1: 0,0 TO 279,191 lights 279 + 191 + 1 dots).
* Across while the line at the next column is still within the next row:
* with the absolute deltas A and B, after i steps across and j down,
* across iff (i+1)B <= (j+1)A.  LERR keeps 2((i+1)B - (j+1)A),
* starting at 2(B - A); across adds 2B, down takes 2A.
* HLINEC ($F53A's core): HLINC in the colour HTMP ($1C) holds for the pen's
* column: the last dot's, or HCOLOR's after $F411 (basic.hires.f53a.001
* answer 4).  HCOLADJ undoes its own column adjustment.
HLINEC      LDA   HTMP
            JSR   HCOLADJ
            LDA   HTMP
            STA   HLASTC
HLINC       STZ   LSX
            STZ   LSY
            SEC                     ; |dX| and the X step
            LDA   LX2
            SBC   HGRX
            STA   LABX
            LDA   {LX2+$01}
            SBC   {HGRX+$01}
            STA   {LABX+$01}
            BCS   :xpos
            DEC   LSX
            SEC
            LDA   #$00
            SBC   LABX
            STA   LABX
            LDA   #$00
            SBC   {LABX+$01}
            STA   {LABX+$01}
:xpos       SEC                     ; |dY| and the Y step
            LDA   LY2
            SBC   HGRY
            BCS   :ypos
            DEC   LSY
            EOR   #$FF
            ADC   #$01              ; carry was clear
:ypos       STA   LABY
            SEC                     ; LERR := 2(B - A)
            LDA   LABY
            SBC   LABX
            STA   LERR
            LDA   #$00
            SBC   {LABX+$01}
            ASL   LERR
            ROL
            STA   {LERR+$01}
            CLC                     ; LCNT := A + B steps
            LDA   LABX
            ADC   LABY
            STA   LCNT
            LDA   {LABX+$01}
            ADC   #$00
            STA   {LCNT+$01}
            JSR   HPENXY            ; from the plotting position, with the
                                    ;   deltas from $E0-$E2 (pen.001 answer 4)
            JSR   HDOTB             ; the first dot is the position itself,
                                    ;   lit or not (pen.001 answer 4)
:loop       LDA   LCNT
            ORA   {LCNT+$01}
            BEQ   :end
            LDA   {LERR+$01}
            BMI   :x
            ORA   LERR
            BNE   :y
:x          JSR   HSTEPX
            LDX   #$01
:xa         CLC
            LDA   LERR
            ADC   LABY
            STA   LERR
            BCC   :xb
            INC   {LERR+$01}
:xb         DEX
            BPL   :xa
            BRA   :plot
:y          JSR   HSTEPY
            LDX   #$01
:ya         SEC
            LDA   LERR
            SBC   LABX
            STA   LERR
            LDA   {LERR+$01}
            SBC   {LABX+$01}
            STA   {LERR+$01}
            DEX
            BPL   :ya
:plot       JSR   HPOSN
            JSR   HPUT
            LDA   LCNT
            BNE   :dec
            DEC   {LCNT+$01}
:dec        DEC   LCNT
            BRA   :loop
:end        LDA   LX2               ; $E0-$E2 := the target
            STA   HGRX
            LDA   {LX2+$01}
            STA   {HGRX+$01}
            LDA   LY2
            STA   HGRY
            RTS
