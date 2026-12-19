*==============================================================================
* hgrcore.s -- part of the hi-res drawing core (fill, plot, shapes),
* in the motherboard's internal $C400-$C7FF ROM; the line and the leaf
* routines are in hires.s, to make room here.  Original OpenII code (MIT);
* the statements that use it, and the sources, are in hires.s.
*
* Reached only through HCALLX (hires.s), which switches the internal ROM in
* (INTCXROM, TRM87 Table 4-7) for the call and restores the caller's setting.
* So nothing here may do I/O (a card's firmware is out of sight); a BASIC
* error would be safe (ERROR puts the slots' ROMs back, for tape.s) but none
* is raised here.  BASIC's $D000-$FFFF
* ROM stays visible throughout.
*==============================================================================

* HPOSC ($F411's core): position the pen's dot; HTMP := HCOLOR's pattern
* for its column.  HPLOTC ($F457's): the same, then plot it in that pattern.
HPLOTC      JSR   HPOSC
            JMP   HPUTT
HPOSC       JSR   HPOSN
            BRA   HCOLG             ; (HSHPC's end, below)

* HFILLC ($F3F6's core, through HCALLX from its stub): from HPAG x 256 up
* to the next 8 KB boundary, through HCLP ($1B ends at the boundary, $1A
* $00), HTMP ($1C) at even addresses and its partner at odd ones: HTMP
* with bits 0-6 inverted when its bits 6 and 5 differ, HTMP itself
* otherwise.  No other zero page.  Returns Y = 0; C set when bits 1-6 of
* HTMP are all set ($7E, $7F, $FF), clear otherwise; X clobbered (the stub
* keeps the caller's).  basic.corpus.001 answers 1 and 3, basic.corpus.004
* answer 1, basic.corpus.014 answer 1, basic.bas_f3f6.entry.001.
HFILLC      LDA   HTMP
            ASL
            EOR   HTMP
            AND   #$40              ; bit 6: bits 6 and 5 differ
            BEQ   :odd              ; 00 or 11, the same byte
            LDA   #$7F              ; 01 or 10: bits 0-6 inverted
:odd        EOR   HTMP
            TAX                     ; X: the odd addresses' byte
            LDA   HPAG
            STA   {HCLP+$01}
            LDY   #$00
            STY   HCLP
:by         LDA   HTMP
            STA   (HCLP),Y
            INY
            TXA
            STA   (HCLP),Y
            INY
            BNE   :by
            INC   {HCLP+$01}
            LDA   {HCLP+$01}
            AND   #$1F              ; the 8 KB boundary
            BNE   :by
            LDA   HTMP
            ASL
            CMP   #$FC              ; C: bits 1-6 of HTMP all set
            RTS

* HSHPC: draw the shape at SPTR from the pen, Y = the rotation (bits 4-5
* count).  Each byte holds sections
* A (bits 0-2), B (bits 3-5), C (bits 6-7), done in that order; a section
* is skipped when it and every later one in the byte are zero; a zero byte
* ends the shape (AS p.92).  In A and B, bit 2 means plot before moving;
* C only moves.  Directions: 0 up, 1 right, 2 down, 3 left.
* The first byte is drawn before any test for the end, so a shape that
* begins with $00 moves up once and ends at the next $00
* (basic.corpus.020 answer 3).  Bit 2 of DQ is set once a dot is plotted;
* the callers return it in C.
* The shape starts at the plotting position, which a DRAW without AT
* inherits, and moves it ($26-$27, $30, $E5: HSTEPX and HSTEPY in hires.s);
* the pen $E0-$E2 keeps the start.
HSHPC       LDA   HGRHC
            STA   HLASTC
            STZ   HCOLL
            TYA                     ; the rotation, ROT + 5 from HDRAWB:
                                    ;   quarter turns, clockwise (AS p.99)
            LSR
            LSR
            LSR
            LSR
            AND   #$03
            STA   DQ
            LDA   (SPTR)
:sec        STA   SBYTE             ; A, then B and C while what is left
            AND   #$07              ;   is not zero (C: 1-3, no plot bit)
            JSR   HVEC
            LDA   SBYTE
            LSR
            LSR
            LSR
            BNE   :sec
            INC   SPTR
            BNE   :byte
            INC   {SPTR+$01}
:byte       LDA   (SPTR)
            BNE   :sec
* The position: where the last move left it (basic.hires.pen.001 answers
* 1, 3), $1C HCOLOR's pattern there.  HCOLG: HCOLADJ for HGRHC.
HCOLG       LDA   HGRHC
            BRA   HCOLADJ

* HCOLADJ: HTMP := colour byte A for HCOLB's column (HCOLADJL: HLASTC,
* for HPUT in hires.s, through HCALLX).  The byte is for even
* columns; in odd ones a coloured pattern's dots swap (an odd column's bit
* 0 is an odd dot).  Black and white stay; bit 7 comes from the colour.
* C set for black or white in an odd column, clear otherwise.
HCOLADJL    LDA   HLASTC
HCOLADJ     STA   HTMP
            LDA   HCOLB
            LSR
            BCC   :done
            LDA   HTMP
            DEC                     ; bits 0-6 $00 (black) or $7F (white):
            AND   #$7F              ;   $7F or $7E, C set
            CMP   #$7E
            BCS   :done
            LDA   HTMP
            EOR   #$7F
            STA   HTMP
:done       RTS

* HVEC: one section (A = 0-7), SCALE times (0 means 256): plot if bit 2,
* then move one dot in the rotated direction.
HVEC        STA   DSEC
            LDA   HSCALE
            STA   DCNT
:rep        LDA   DSEC
            AND   #$04
            BEQ   :move
            TSB   DQ                ; a dot is plotted (the add below
            JSR   HSDOT             ;   takes DQ's low two bits)
:move       LDA   DSEC              ; (direction + 1) & 3: 1 up, 2 right,
            SEC                     ;   3 down, 0 left; halved, C is
            ADC   DQ                ;   vertical and A - 1 the step's
            AND   #$03              ;   sign for HSTEPX/HSTEPY ($FF up or
            LSR                     ;   left)
            DEC
            STA   LSX
            STA   LSY
            BCS   :v
            JSR   HSTEPX
            BRA   :again
:v          JSR   HSTEPY
:again      DEC   DCNT
            BNE   :rep
            RTS

* HSDOT: a shape's dot at the pen (the screen wraps, so always on it).
* The collision count: DRAW counts dots already lit, XDRAW dots that were
* not (basic.hires.001 answer 4).  XDRAW inverts the dot's bit alone, bit 7
* kept (answer 7); DRAW plots in HCOLOR.
HSDOT       LDA   HMASK
            AND   #$7F              ; the dot's bit alone
            TAX
            LDY   HCOLB
            AND   (HBASL),Y
            CMP   #$01              ; C: lit
            ROR                     ; bit 7: lit
            EOR   DMODE             ; DRAW: lit counts; XDRAW: unlit counts
            BPL   :nocnt
            INC   HCOLL
:nocnt      BIT   DMODE
            BMI   :xor
            JMP   HPUT
:xor        TXA
            EOR   (HBASL),Y
            STA   (HBASL),Y
            RTS
