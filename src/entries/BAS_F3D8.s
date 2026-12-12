* BAS_F3D8 ($F3D8): HGR2.  Page 2 and full screen read, HPAG := $40, then
* $F3E2's tail: hi-res, graphics, the page cleared (basic.corpus.001 answer
* 3).  Ten bytes, the room before $F3E2.  Original OpenII code.
            LDA   HISCR
            LDA   MIXCLR
            LDA   #$40
            BRA   HGRTAIL
