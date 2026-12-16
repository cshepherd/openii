*==============================================================================
* hclr.s -- HSTEPY and HCOLADJ, leaves of the hi-res code (hires.s,
* hgrcore.s) and HCOLOR='s table.  (ZFAC0, once here, sits on its entry
* $F000 in math.s, for $FB51's room in this pack.)  In $F800-$FFF9 for room;
* they use only zero page.  (The page fill, once here, is HFILLC in
* hgrcore.s.)  Original OpenII code.
*==============================================================================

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
* HMTAB: HPOSN's dot masks (hires.s), in this pack for room.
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
* HCTAB: HCOLOR= 0-7's bytes, the pattern for an even byte column
* ($F6F0 and HCOLOR= read it: basic.hires.f6f0.001).
HCTAB       DB    $00,$2A,$55,$7F,$80,$AA,$D5,$FF
