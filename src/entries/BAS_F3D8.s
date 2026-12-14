* BAS_F3D8 ($F3D8): HGR2.  Page 2 and full screen read, then HGR2T ($F3F6's
* file): HPAG := $40 and $F3E4's tail: hi-res, graphics, the page cleared
* (basic.corpus.001 answer 3).  Ten bytes, the room before $F3E2.  Original
* OpenII code.
* Titles also enter at $F3D9, $F3DB and $F3DE (basic.corpus.027 answers 1
* and 4): page 2 cleared and HPAG $40 without showing page 2, full screen
* from the first two, MIXED as it was from the third.  $F3DB and $F3DE are
* the second and third instructions; $F3D9 is the first's operand, $55 $C0,
* which runs as EOR $C0,X (A is loaded after it).  Keep the order.
            LDA   HISCR
            LDA   MIXCLR
            LDA   #$40
            BRA   HGR2T
