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

* HGR and HGR2 (AS pp.87-88) are $F3E2 and $F3D8 (basic.corpus.001 answers 1
* and 3): the display switched, then the page cleared (hclr.s).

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
* (HCTAB, HCOLOR='s eight bytes, is in hclr.s.)

*@unit
* Entries programs call directly (basic.disks.001 answers 2, 4), A = the
* vertical position, X/Y = the horizontal (low/high):
* HPOSNE ($F411): the pen there; $26-$27 the row's address on page $E6,
*   $E5 the byte column, $30 the dot's bit plus bit 7, $1C HCOLOR's
*   pattern for the column.
* HPLOTE ($F457): the same, then the dot in that pattern.
*   ($F411 returns A = the pattern, $F457 the byte written; both X = $F9 +
*   x mod 7, Y = the byte column, N Z C clear: basic.hires.f411.x.001.)
HPOSNE      STA   HGRY
            LDA   #$08
            JSR   HPOSGO
            LDA   HTMP
            RTS
*@unit
HPLOTE      STA   HGRY
            LDA   #$0A
            JSR   HPOSGO
            LDA   (HBASL),Y
            RTS
*@unit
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
*@unit
* ROT= and SCALE=, 0-255 each (AS p.99).
ROTS        JSR   GETBYT
ROTSX       STX   HROT              ; $F724 (basic.corpus.006)
            RTS

*@unit
SCALES      JSR   GETBYT
SCALESX     STX   HSCALE            ; $F72A (basic.corpus.006)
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
            BRA   :more
:done       RTS

*@unit
* HGETXY ($F6B9): parse "x,y" from the character at TXTPTR; x 0-279, y 0-191
* (AS p.90).  Returns as programs that call it read it (basic.corpus.031
* answer 1): X/Y = x (low/high, also in LINNUM), A = y (also in $A0-$A1),
* N and Z from A, C clear (the last test's), TXTPTR after y.
HGETXY      JSR   GETNUM
            LDY   {LINNUM+$01}      ; Y = x's high byte, as it returns
            BEQ   :xok
            DEY
            BNE   :bad
            LDA   LINNUM
            CMP   #$18              ; 280 = $118
            BCS   :bad
            INY
:xok        CPX   #192
            BCS   :bad
            PHX
            LDX   LINNUM
            PLA                     ; N Z from A; C as it was
            RTS
:bad        JMP   FCERR

*@unit
* HMOVE: $E0-$E2 and the plotting position ($26-$27, $E5, $30) to
* (LINNUM, A), as HPLOT x,y and DRAW ... AT x,y set both (basic.hires.pen.001
* answer 5).
HMOVE       STA   HGRY
            LDA   LINNUM
            STA   HGRX
            LDA   {LINNUM+$01}
            STA   {HGRX+$01}
            LDX   #$08              ; HPOSC
            JMP   HCALLX

*@unit
* HPENXY ($F5CB): the plotting position, as $26-$27 (the row's address),
* $E5 (the byte column) and $30 (the dot's bit) hold it, back into
* HGRX/HGRY.  The position lives only in those bytes (basic.hires.pen.001
* answer 2): DRAW without AT and HPLOT TO start from it, and a program
* calls this after DRAW to read where the shape ended (basic.corpus.018
* answer 4).  Returns A = x's low byte, C set for 256 or more; keeps Y.
* Called from hgrcore.s.
* y: bits 0-2 from $27 bits 2-4, bit 3 from $26 bit 7, bits 4-5 from $27
* bits 0-1, bits 6-7 from $26 bits 5-6 (HPOSN's map, inverted).
HPENXY      LDA   HBASL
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
* x = 7 x $E5 + the number of the highest bit set in $30's bits 0-6 (0
* when none is).
            LDA   HMASK
            AND   #$7F
            LDX   #$FF
:bit        INX
            LSR
            BNE   :bit
            STX   HGRX
            LDA   HCOLB             ; n, 0-39: 2n, 3n, 6n fit a byte
            ASL
            ADC   HCOLB
            ASL
            ADC   HGRX
            ADC   HCOLB             ; 7n + the bit; C: 256 or more
            STA   HGRX
            STZ   {HGRX+$01}
            BCC   :lo
            INC   {HGRX+$01}
:lo         RTS

*@unit
* HDOT: plot the pen's dot in colour byte A; it becomes the last dot.
HDOT        STA   HLASTC
HDOTB       JSR   HPOSN             ; (HLINC: in HLASTC already)
            JMP   HPUT

*@unit
* HLINE53 ($F53A): a line from the plotting position to (A + 256 X, Y) in
* the colour in $1C, exactly as HPLOT TO there (basic.hires.f53a.001
* answers 1-4); returns X = 0, Y = the end dot's byte column ($E5), Z set,
* N clear (answer 5).  HXYRET: the same return for the shape entries,
* which also give A = 0 (basic.corpus.006 answer 1, 018 answer 2).
HLINE53     STA   LX2
            STX   {LX2+$01}
            STY   LY2
            JSR   HLINEC
HXYRET      LDY   HCOLB
            LDX   #$00
            TXA
            RTS

*@unit
* HLINTO: from the pen to (LINNUM, X) in the last dot's colour, both ends
* drawn, the pen ending there.  There is no 'no dot yet' state: before any
* HPLOT the line starts wherever $E0-$E2 point (basic.hires.001 answer 8;
* nothing writes $EB, answer 2).
HLINTO      STA   LY2
            LDA   LINNUM
            STA   LX2
            LDA   {LINNUM+$01}
            STA   {LX2+$01}
            JMP   HLINC

*@unit
* DRAW n [AT x,y] and XDRAW n [AT x,y] (AS pp.92-99).  n is 1 to the table's
* count (its first byte); shape n's offset from the table is at table+2n.
DRAWS       LDA   #$00
            DB    $2C               ; BIT abs: skip XDRAW's load
XDRAWS      LDA   #$80
            PHA
            JSR   GETBYT
            PHX
            JSR   CHRGOT
            CMP   #ATTK
            BNE   :here
            JSR   CHRGET
            JSR   HGETXY
            JSR   HMOVE
:here       PLX                     ; n
            BEQ   :bad
            JSR   SHPLK             ; A = ROT
            PLX                     ; $00 DRAW, $80 XDRAW
            BRA   HDRAWB
:bad        JMP   FCERR
* HDRAWXY ($F601): DRAW the shape at X (low), Y (high) from the plotting
* position, A = the rotation; ROT ($F9) is not read.  HDRAWA ($F605): the
* same with the shape's address already in SPTR ($1A-$1B).  Both return
* A = X = 0, Y = $E5, Z set, SPTR on the shape's closing $00 and $E0-$E2
* as they were (basic.corpus.018 answer 2, basic.corpus.006 answer 1); C
* is set when the shape plotted a dot and clear when it only moved
* (basic.corpus.020 answer 3).
HDRAWXY     STX   SPTR
            STY   {SPTR+$01}
HDRAWA      LDX   #$00
HDRAWB      STX   DMODE
            TAY                     ; HSHPC takes the rotation in Y
            LDX   #$06
            JSR   HCALLX
            LDA   DQ                ; bit 2: a dot was plotted
            CMP   #$04
            JMP   HXYRET

*@unit
* XDRAWXY ($F65D) and XDRAWA ($F661): HDRAWXY and HDRAWA for XDRAW
* (basic.corpus.020 answer 3, basic.corpus.006 answer 1).
XDRAWXY     STX   SPTR
            STY   {SPTR+$01}
XDRAWA      LDX   #$80
            JMP   HDRAWB

*@unit
* SHPLK ($F730's target): X = a shape number, 0 to the table's count (its
* first byte; more is ?ILLEGAL QUANTITY).  SPTR ($1A-$1B) := the table +
* the 16-bit offset at table + 2X (X = 0: the count byte and the next),
* then CHRGOT.  Returns A = ROT with N and Z from it, X = the new $1A, Y =
* 2X + 1, C clear (basic.corpus.014 answer 1).
SHPLK       TXA
            LDY   #$00
            CMP   (HSHAPE),Y
            BEQ   :ok
            BCS   SHPBAD
:ok         ASL
            TAY                     ; 2X; C: table + 2X's page carry
            LDA   HSHAPE
            STA   SPTR
            LDA   {HSHAPE+$01}
            ADC   #$00
            STA   {SPTR+$01}
            INY
            LDA   (SPTR),Y          ; the offset, high
            TAX
            DEY
            LDA   (SPTR),Y          ; and low
            CLC
            ADC   HSHAPE
            STA   SPTR
            TXA
            ADC   {HSHAPE+$01}
            STA   {SPTR+$01}
            INY
            LDX   SPTR
            JSR   CHRGOT
            LDA   HROT
            CLC
            RTS
SHPBAD      JMP   FCERR

*@unit
* The hi-res core's leaf routines, moved from the internal ROM (hgrcore.s)
* to make room there: its routines call them here, with this ROM visible.
* HPOSN: HBASL/H, HCOLB and HMASK for the pen (HGRX, HGRY), on page HPAG.
HPOSN       LDA   HGRY
            AND   #$C0              ; 64 * (Y div 64)
            STA   HBASL
            LSR
            LSR                     ; 16 *, carry clear
            ADC   HBASL             ; 80 * (Y div 64), at most $A0
            STA   HBASL
            LDA   HGRY
            AND   #$07
            ASL
            ASL                     ; 4 * (Y mod 8): $400 steps
            ORA   HPAG
            STA   HBASH
            LDA   HGRY
            LSR
            LSR
            LSR
            LSR                     ; C: (Y div 8) odd
            ROR   HBASL             ; 40 * (Y div 64), + $80 if odd; C clear
            AND   #$03              ; ((Y div 8) mod 8) div 2: $100 steps
            TSB   HBASH
            LDY   #$00              ; column = X div 7, dot = X mod 7
            LDA   HGRX
            LDX   {HGRX+$01}
            BEQ   :div
            LDY   #36               ; 256 = 36 * 7 + 4 (C clear)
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

* HSTEPY is in hclr.s ($F800-$FFF9, for room).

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

*@unit
* HDOWN ($F504's target): HBASL/HBASH ($26-$27), a hi-res row's address,
* made the row below's (basic.corpus.025 answer 7).  Within a group of
* eight rows $27 + 4; from a group's last row the next group's first, its
* page from HPAG ($E6); after the third third's last group, row 0.  Writes
* only $26-$27; returns A = $27, X and Y kept; the flags are not an
* interface.  Original OpenII code.
HDOWN       LDA   HBASH
            CLC
            ADC   #$04              ; the next of eight
            BIT   #$1C
            BNE   :hi               ; still within the group
            LDA   HBASL             ; the next group: $80 more
            ADC   #$80              ;   (C clear: the page bit took the carry)
            STA   HBASL
            LDA   HBASH
            AND   #$03
            ADC   #$00
            CMP   #$04
            BCC   :page             ; within the third
            LDA   HBASL             ; the next third: $00, $28 or $50, + $28
            ADC   #$27              ;   (C set)
            CMP   #$78
            BCC   :lo
            LDA   #$00              ; past the last: row 0
:lo         STA   HBASL
            LDA   #$00              ; the third's first group
:page       ORA   HPAG
:hi         STA   HBASH
            RTS
