*==============================================================================
* hclr.s -- clearing a hi-res page, for $F3F2, $F3E2 and $F3D8 (BASIC's HGR
* and HGR2), and HSTEPY, a leaf of the hi-res line (hires.s).  In
* $F800-$FFF9 for room; they use only zero page.
*
* Original OpenII code; HCLRZ to basic.corpus.001 answers 1 and 3.
*==============================================================================

*@unit
* HCLRZ ($F3F2's target): page HPAG to $00 through HCLP, which ends at the
* page's end, with $1C := 0; no soft switch.  Returns A = 0, Y = 0, Z set;
* X kept.
HCLRZ       LDA   HPAG
            STA   {HCLP+$01}
            LDY   #$00
            STY   HCLP
            STY   HTMP
:pg         TYA
:by         STA   (HCLP),Y
            INY
            BNE   :by
            INC   {HCLP+$01}
            LDA   {HCLP+$01}
            AND   #$1F              ; $40 or $60: the page's end
            BNE   :pg
            RTS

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
