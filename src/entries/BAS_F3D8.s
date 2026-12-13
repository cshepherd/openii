* BAS_F3D8 ($F3D8): HGR2.  Page 2 and full screen read, then HGR2T ($F3F6's
* file): HPAG := $40 and $F3E4's tail: hi-res, graphics, the page cleared
* (basic.corpus.001 answer 3).  Ten bytes, the room before $F3E2.  Original
* OpenII code.
            LDA   HISCR
            LDA   MIXCLR
            LDA   #$40
            BRA   HGR2T
