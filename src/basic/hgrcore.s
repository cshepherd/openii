*==============================================================================
* hgrcore.s -- part of the hi-res drawing core (clear, fill, plot, shapes),
* in the motherboard's internal $C400-$C7FF ROM; the line and the leaf
* routines are in hires.s, to make room here.  Original OpenII code (MIT);
* the statements that use it, and the sources, are in hires.s.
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
