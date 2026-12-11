*==============================================================================
* hgrcore.s -- the hi-res drawing core, in the motherboard's internal
* $C400-$C7FF ROM.  Original OpenII code (MIT); the statements that use it,
* and the sources, are in hires.s.
*
* Reached only through HCALLX (hires.s), which switches the internal ROM in
* (INTCXROM, TRM87 Table 4-7) for the call and restores the caller's setting.
* So nothing here may do I/O (a card's firmware is out of sight) or raise a
* BASIC error (it would leave the internal ROM in).  BASIC's $D000-$FFFF
* ROM stays visible throughout.
*==============================================================================

* HCLRC: black the page HPAG (its high byte).  The plotting position in
* $26-$27 stays (basic.hires.pen.001 answer 5: HGR and HGR2 keep it).
HCLRC       LDA   HPAG
            STA   {HFP+$01}
            LDY   #$00
            STY   HFP
            TYA
            LDX   #$20              ; 8 KiB
:page       STA   (HFP),Y
            INY
            BNE   :page
            INC   {HFP+$01}
            DEX
            BNE   :page
            RTS

* HDOTC: the pen's dot in colour byte HLASTC.
HDOTC       JSR   HPOSN
            JMP   HPUT

* HPOSC ($F411's core): position the pen's dot; HTMP := HCOLOR's pattern
* for its column.  HPLOTC ($F457's): the same, then plot it in that pattern.
HPOSC       JSR   HPOSN
            LDA   HGRHC
            JMP   HCOLADJ
HPLOTC      JSR   HPOSC
            JMP   HPUTT

* HFILLC ($F3F6's core): fill page HPAG with the pattern in HTMP: even
* byte columns get HTMP, odd ones its column-adjusted form.
HFILLC      LDA   #$01              ; the odd columns' byte, into HMASK
            STA   HCOLB             ;   (scratch here)
            LDA   HTMP
            PHA
            JSR   HCOLADJ
            LDA   HTMP
            STA   HMASK
            PLA
            STA   HTMP
            LDA   HPAG
            STA   {HFP+$01}
            LDY   #$00
            STY   HFP
            LDX   #$20              ; 8 KiB
:page       TYA                     ; a row's byte columns start at even
            LSR                     ;   addresses, so Y's parity is theirs
            LDA   HTMP
            BCC   :put
            LDA   HMASK
:put        STA   (HFP),Y
            INY
            BNE   :page
            INC   {HFP+$01}
            DEX
            BNE   :page
            RTS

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
            JSR   HDOTC             ; the first dot is the position itself,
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

* HSHPC: draw the shape at SPTR from the pen.  Each byte holds sections
* A (bits 0-2), B (bits 3-5), C (bits 6-7), done in that order; a section
* is skipped when it and every later one in the byte are zero; a zero byte
* ends the shape (AS p.92).  In A and B, bit 2 means plot before moving;
* C only moves.  Directions: 0 up, 1 right, 2 down, 3 left.
HSHPC       LDA   HGRX
            STA   DSAVX
            LDA   {HGRX+$01}
            STA   {DSAVX+$01}
            LDA   HGRY
            STA   DSAVY
            LDA   HGRHC
            STA   HLASTC
            LDA   #$00
            STA   HCOLL
            JSR   HPENXY            ; start at the plotting position, which
                                    ;   a DRAW without AT inherits
            LDA   HROT              ; quarter turns, clockwise (AS p.99)
            LSR
            LSR
            LSR
            LSR
            AND   #$03
            STA   DQ
:byte       LDY   #$00
            LDA   (SPTR),Y
            BEQ   :end
            STA   SBYTE
            AND   #$07
            JSR   HVEC
            LDA   SBYTE
            LSR
            LSR
            LSR
            STA   SBYTE
            BEQ   :next
            AND   #$07
            JSR   HVEC
            LDA   SBYTE
            LSR
            LSR
            LSR
            BEQ   :next
            JSR   HVEC              ; C: 1-3, no plot bit
:next       INC   SPTR
            BNE   :byte
            INC   {SPTR+$01}
            JMP   :byte
:end        JSR   HPOSC             ; the position: where the last move left
                                    ;   it (basic.hires.pen.001 answers 1, 3)
            LDA   DSAVX             ; $E0-$E2 keep the start
            STA   HGRX
            LDA   {DSAVX+$01}
            STA   {HGRX+$01}
            LDA   DSAVY
            STA   HGRY
            RTS

* HVEC: one section (A = 0-7), SCALE times (0 means 256): plot if bit 2,
* then move one dot in the rotated direction.
HVEC        STA   DSEC
            LDA   HSCALE
            STA   DCNT
:rep        LDA   DSEC
            AND   #$04
            BEQ   :move
            JSR   HSDOT
:move       LDA   #$00
            STA   LSX
            STA   LSY
            LDA   DSEC
            CLC
            ADC   DQ
            AND   #$03
            BEQ   :up
            CMP   #$02
            BEQ   :down
            BCC   :right
            DEC   LSX               ; left
:right      JSR   HSTEPX
            JMP   :again
:up         DEC   LSY
:down       JSR   HSTEPY
:again      DEC   DCNT
            BNE   :rep
            RTS

* HSDOT: a shape's dot at the pen (the screen wraps, so always on it).
* The collision count: DRAW counts dots already lit, XDRAW dots that were
* not (basic.hires.001 answer 4).  XDRAW inverts the dot's bit alone, bit 7
* kept (answer 7); DRAW plots in HCOLOR.
HSDOT       JSR   HPOSN
            LDA   HMASK
            AND   #$7F              ; the dot's bit alone
            TAX
            LDY   HCOLB
            AND   (HBASL),Y
            BEQ   :was
            LDA   #$80              ; lit
:was        EOR   DMODE             ; DRAW: lit counts; XDRAW: unlit counts
            BPL   :nocnt
            INC   HCOLL
:nocnt      BIT   DMODE
            BMI   :xor
            JMP   HPUT
:xor        TXA
            EOR   (HBASL),Y
            STA   (HBASL),Y
            RTS
