* BAS_F3E2 ($F3E2): HGR.  Page 1 and mixed read, HPAG := $20, then HGRTAIL:
* hi-res and graphics read, and BAS_F3F2's clear (basic.corpus.001 answers
* 1, 2).  HPAG is zero page, so storing it before the last two reads leaves
* the order of switch accesses as measured.  Original OpenII code.
            LDA   LOWSCR
            LDA   MIXSET
            LDA   #$20
HGRTAIL     STA   HPAG
            LDA   HIRES
            LDA   TXTCLR
