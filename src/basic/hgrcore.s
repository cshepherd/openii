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

* HPOSC ($F411's core, and $F457's, which then plots with HPUTT in
* hires.s): position the pen's dot; HTMP := HCOLOR's pattern for its
* column.
* HPOSN: HBASL/H, HCOLB and HMASK for the pen (HGRX, HGRY), on page HPAG;
* X = x mod 7 (HDOTB in hires.s through HCALLX, $2E).  In pack 1 until
* 2026-12-19, for room here.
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
* HMTAB: the dot masks, bit 7 set too, as $F411 leaves $30.
HMTAB       DB    $81,$82,$84,$88,$90,$A0,$C0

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
*@nocross HFILLC HSHPC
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
            TYA                     ; the rotation, as the caller gave it:
                                    ;   quarter turns, clockwise (AS p.99)
            LSR
            LSR
            LSR
            LSR
            AND   #$03
            STA   DQ
            TYA                     ; ROT's low four bits, 0-15, turn by
            AND   #$0F              ;   5.625 degrees each
            TAY                     ;   (basic.hires.rot.001)
            LDA   HSIN,Y
            STA   DM
            TYA
            EOR   #$0F
            TAY
            LDA   HSIN+1,Y          ; the cosine, 256 as 0
            DEC
            STA   {DM+$01}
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

* HVEC: one section (A = 0-7), SCALE times (0 means 256).  Each time
* the quarter turn's fraction gains the cosine, then the clockwise one the
* sine, both from one half; a carry moves one dot that way, plotting first
* if bit 2 (basic.hires.rot.001 answers 1-5).  A quarter turn's cosine,
* 256, always carries and its sine, 0, never does.
HVEC        STA   DSEC
            LDA   #$80
            STA   DF
            STA   {DF+$01}
            LDA   HSCALE
            STA   DCNT
:rep        LDX   #$01              ; the cosine, then the sine
:half       LDA   DF,X
            CPX   #$01              ; C for the cosine: its step less 1
            ADC   DM,X
            STA   DF,X
            BCC   :next
            JSR   DSTEP
:next       DEX
            BPL   :half
            DEC   DCNT
            BNE   :rep
            RTS

* DSTEP: one dot, X = 1 in the quarter turn's direction, 0 a quarter
* further clockwise; plotting first if the section's bit 2 is set.  X kept.
DSTEP       LDA   DSEC
            AND   #$04
            BEQ   :move
            TSB   DQ                ; a dot is plotted
            PHX
            JSR   HSDOT
            PLX
:move       TXA                     ; (direction + 1) & 3: 1 up, 2 right,
            EOR   #$01              ;   3 down, 0 left; halved, C is
            SEC                     ;   vertical and A - 1 the step's
            ADC   DSEC              ;   sign ($FF up or left)
            ADC   DQ
            AND   #$03
            LSR
            DEC
            STA   LSX
            STA   LSY
            BCS   :v
            JMP   HSTEPX
:v          JMP   HSTEPY

* HSIN: 256 x sin(n x 5.625 degrees), n = 0-16, rounded; 256 is kept as 0.
HSIN        DB    $00,$19,$32,$4A,$62,$79,$8E,$A2,$B5,$C6,$D5,$E2,$ED,$F5,$FB,$FF,$00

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
