*==============================================================================
* hclr.s -- HPENXY, a leaf of the hi-res code (hires.s, hgrcore.s), and
* its tables HMTAB and HCTAB (HCOLOR='s).  (HCOLADJ is in hgrcore.s.  ZFAC0, once here, sits on its entry
* $F000 in math.s, for $FB51's room in this pack.)  In $F800-$FFF9 for room;
* they use only zero page.  (The page fill, once here, is HFILLC in
* hgrcore.s.)  Original OpenII code.
*==============================================================================

*@unit
* HPENXY ($F5CB): the plotting position, as $26-$27 (the row's address),
* $E5 (the byte column) and $30 (the dot's bit) hold it, back into
* HGRX/HGRY.  The position lives only in those bytes (basic.hires.pen.001
* answer 2): DRAW without AT and HPLOT TO start from it, and a program
* calls this after DRAW to read where the shape ended (basic.corpus.018
* answer 4).  Returns A = x's low byte, C set for 256 or more; keeps Y.
* (In $F800-$FFF9 for room: zero page only.)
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

*@unit
* HMTAB: HPOSN's dot masks.
HMTAB       DB    $81,$82,$84,$88,$90,$A0,$C0   ; bit 7 too, as $F411 leaves $30

*@unit
* HCTAB: HCOLOR= 0-7's bytes, the pattern for an even byte column
* ($F6F0 and HCOLOR= read it: basic.hires.f6f0.001).
HCTAB       DB    $00,$2A,$55,$7F,$80,$AA,$D5,$FF
