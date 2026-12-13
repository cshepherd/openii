* BAS_F3E4 ($F3E4): HPAG := A, then $C054, $C053, $C057, $C050 read in that
* order and the page cleared from A x 256 to the next 8 KB boundary
* ($F3F2) (basic.corpus.014 answer 1).  HGRTAIL, HGR2's way in, reads the
* last two.  HPAG is zero page, so storing it first leaves the order of
* switch accesses as measured.  Original OpenII code.
            STA   HPAG
            LDA   LOWSCR
            LDA   MIXSET
HGRTAIL     LDA   HIRES
            LDA   TXTCLR
