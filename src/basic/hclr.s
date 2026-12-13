*==============================================================================
* hclr.s -- HSTEPY, a leaf of the hi-res line (hires.s).  In $F800-$FFF9
* for room; it uses only zero page.  (The page fill, once here, is HFILLC
* in hgrcore.s.)  Original OpenII code.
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
