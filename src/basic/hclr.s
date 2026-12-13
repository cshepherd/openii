*==============================================================================
* hclr.s -- HSTEPY and HCOLADJ, leaves of the hi-res code (hires.s,
* hgrcore.s), and ZFAC0 ($F000).  In $F800-$FFF9 for room; they use only
* zero page.  (The page fill, once here, is HFILLC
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

*@unit
* ZFAC0 ($F000's target): not an interface on the reference (basic.corpus.014
* answer 1: the middle of a longer calculation, depending on much of zero
* page).  This matches the one call measured, Blitzkrieg's from $0220
* (basic.corpus.016 answer 2): it returns, with the FAC zero (exponent
* $00), A, X and Y $00, Z set, N and C clear.  The FAC's other bytes, ARG
* and the scratch bytes the reference leaves are not reproduced.
ZFAC0       STZ   FAC
            LDA   #$00
            TAX
            TAY
            CLC
            RTS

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
