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
* 5 and 6 is which group; dots off the screen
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
            LDA   #$08              ; HPOSC, as $F411
            JSR   HPOSGO
            JMP   HPUTT             ; the dot: A the byte written, N and Z
*                                     from it; X, Y (HCOLB) and C kept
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
* HDOT: plot the pen's dot in colour byte A; it becomes the last dot.
HDOT        STA   HLASTC
HDOTB       LDX   #$2E              ; HPOSN (hgrcore.s), then the dot (HLINC:
            JSR   HCALLX            ;   in HLASTC already)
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
* The hi-res core's leaf routines, here for the internal ROM's room: its
* routines call them with this ROM visible.
* HPUT: write the dot at HPOSN's place in colour byte HLASTC (HPUTT: in
* the pattern already in HTMP).  Bit 7 comes from the colour.  Clobbers X
* (HCOLADJ is in the internal ROM, for room).
HPUT        LDX   #$28              ; HCOLADJL: HTMP for HCOLB's column
            JSR   HCALLX
HPUTT       LDY   HCOLB
            LDA   (HBASL),Y
            EOR   HTMP
            AND   HMASK             ; the dot's bit and bit 7
            EOR   (HBASL),Y         ; old with the replaced bits from HTMP
            STA   (HBASL),Y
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
            STA   HLASTC
            LDX   #$28              ; HCOLADJL
            JSR   HCALLX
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
:plot       JSR   HPUT              ; (the steps moved the position)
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
* HMOVES: the plotting position ($26-$27 the row's address, $30 the dot's
* bit plus bit 7, Y the byte column, $E5 kept equal to it) moved one dot,
* and plotted, as the entries at $F48A, $F49C, $F4B3, $F4D5 and $F504 do
* (basic.corpus.035 answers 3 and 4; basic.corpus.025 answer 7).  One unit
* over $F461-$F532, so that each entry is on its address: the offsets are
* checked below.  The screen wraps: right from byte 39's last dot to byte 0,
* left the other way, up from row 0 to row 191 of the same page, down from
* 191 to 0.  The moves keep X; the flags are not an interface.
* HSTEPX / HSTEPY, the shape's and the line's steps, are these moves by the
* sign of LSX / LSY; the pen ($E0-$E2) is not touched (the line sets it at
* its end, a shape leaves it).  Original OpenII code.
HMOVES
* HSTEPX: right, or left when LSX is negative.
HSTEPX      LDY   HCOLB
            BIT   LSX
            BPL   HMVRT
* HMVLT: left: $30's dot bit down one; from bit 0, $C0 in the byte to the
* left (Y - 1, from 0 to 39), $E5 := Y.  (The reference's move left past
* bit 0 was not measured.)
HMVLT       LDA   HMASK
            AND   #$7F
            LSR
            BNE   HMSET0            ; still in this byte
            DEY
            BPL   :y
            LDY   #39
:y          STY   HCOLB
            LDA   #$C0
            BRA   HMSET
* HMVRW: right, from bit 6: $81 in the next byte (Y + 1, after 39 0),
* $E5 := Y, A = $FE (answer 3).
HMVRW       INY
            CPY   #40
            BCC   :y
            LDY   #$00
:y          STY   HCOLB
            LDA   #$81
            STA   HMASK
            EOR   #$7F              ; $FE
            RTS
            DS    {HMOVES+41}-*
* HMVRT ($F48A): right: $30's dot bit up one, bit 7 set ($01 or $81 to $82,
* $A0 to $C0), A = the new $30; Y and $E5 kept.  From bit 6, HMVRW.
HMVRT       LDA   HMASK
            ASL
            BMI   HMVRW             ; bit 6 was the dot
HMSET0      ORA   #$80
HMSET       STA   HMASK
            RTS
HMRL        BEQ   HMVRT             ; HMVDIR's 1 and 3
            BRA   HMVLT
* HSTEPY: down, or up when LSY is negative.
HSTEPY      BIT   LSY
            BRA   HSTUD
            ERR   *-HMOVES-59
* HXPLT ($F49C): with $D1 bit 2 set, XDRAW's dot first: the byte EORed
* with $30 AND $1C; the collision count $EA + 1 when the dot (bits 0-6 of
* $30) was off.  Then HMVDIR.
HXPLT       LDA   #$04
            BIT   HDIR
            BEQ   HMVDIR
            LDA   (HBASL),Y
            AND   HMASK
            ASL                     ; the dot alone (bit 7 out)
            BNE   :on
            INC   HCOLL
:on         LDA   HMASK
            AND   HTMP
            EOR   (HBASL),Y
            BRA   HXSTO
            ERR   *-HMOVES-82
* HDPLT ($F4B3): with $D1 bit 2 set, DRAW's dot first: $30's bits take
* $1C's, the others stay; $EA + 1 when the byte is unchanged.  Then HMVDIR.
HDPLT       LDA   #$04
            BIT   HDIR
            BEQ   HMVDIR
            LDA   (HBASL),Y
            EOR   HTMP
            AND   HMASK
            BNE   :chg
            INC   HCOLL
:chg        EOR   (HBASL),Y
HXSTO       STA   (HBASL),Y
* HMVDIR: one move, ($D1 + $D3) AND 3: 0 up, 1 right, 2 down, 3 left
* ($D3 $FF turns right into up: answer 4).
HMVDIR       LDA   HDIR
            CLC
            ADC   HDIRA
            AND   #$03
            LSR
            BCS   HMRL              ; 1 right, 3 left
            DEC                     ; 0 up: N set; 2 down: N clear
            NOP                     ; (HSTUD and HUP at their places)
HSTUD       BPL   HDOWN
            ERR   *-HMOVES-116
* HUP ($F4D5): $26-$27 the row above's address, on the same page; from row
* 0, row 191.  A = the new $27, C set; X and Y kept (answer 4).
HUP         LDA   HBASH
            BIT   #$1C
            BEQ   :grp              ; the first row of a group of eight
            SEC
            SBC   #$04
            BRA   HDNHI
:grp        ORA   #$1C              ; the last row of the group above:
            ASL   HBASL             ;   $26 bit 7 is the group's low bit
            BCC   :even
            LSR   HBASL             ; odd: the even one, same $27 bits 0-1
            BRA   HUPC
:even       SEC                     ; even: the odd one below it
            ROR   HBASL
            BIT   #$03
            BEQ   :third
            DEC
            BRA   HUPC
:third      ORA   #$03              ; the third above's last group
            PHA
            LDA   HBASL             ; C clear (ROR's bit 0)
            SBC   #$27              ;   - $28
            BMI   :lo
            LDA   #$D0              ; from the first third, the last
:lo         STA   HBASL
            PLA
            BRA   HDNHI
            ERR   *-HMOVES-163
* HDOWN ($F504): $26-$27 the row below's address (basic.corpus.025 answer
* 7).  Within a group of eight $27 + 4; from a group's last row the next
* group's first, its page from HPAG ($E6); after the third third's last
* group, row 0.  Writes only $26-$27; returns A = $27, X and Y kept.
HDOWN       LDA   HBASH
            CLC
            ADC   #$04              ; the next of eight
            BIT   #$1C
            BNE   HDNHI             ; still within the group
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
HDNHI       STA   HBASH
            RTS
* HUPC: HUP's end where C would be clear: the reference's C is set
* (basic.corpus.035 answer 4).  (HDOWN's C is as measured: answer 7 of
* basic.corpus.025.)
HUPC        SEC
            BRA   HDNHI

*@unit
* HPENXY ($F5CB): the plotting position, as $26-$27 (the row's address),
* $E5 (the byte column) and $30 (the dot's bit) hold it, back into
* HGRX/HGRY.  The position lives only in those bytes (basic.hires.pen.001
* answer 2): DRAW without AT and HPLOT TO start from it, and a program
* calls this after DRAW to read where the shape ended (basic.corpus.018
* answer 4).  Returns A = x's low byte, C set for 256 or more; keeps Y.
* y: bits 0-2 from $27 bits 2-4, bit 3 from $26 bit 7, bits 4-5 from $27
* bits 0-1, bits 6-7 from $26 bits 5-6 (HPOSN's map, inverted).
HPENXY      LDA   HBASL
            ASL                     ; C: $26 bit 7; the third, $26 bits 5-6
            AND   #$C0              ;   ($00, $28, $50), now bits 6-7
            STA   HGRY
            LDA   HBASH
            AND   #$03
            ROL                     ; (C is still the ASL's)
            ASL
            ASL
            ASL
            TSB   HGRY
            LDA   HBASH
            LSR
            LSR
            AND   #$07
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
