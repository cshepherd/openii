* $FC1A: the cursor up a row (basic.corpus.001 answer 1, basic.corpus.025
* answer 5).  On or above the window's top row: nothing changes, A = WNDTOP,
* C set.  Otherwise C clear and on into $FC20: CV - 1, BASL/BASH for it, A =
* BASL low, Z set.  CH, X and Y kept.  Original OpenII code.
UPLINE      LDA   WNDTOP
            CMP   CV
            BCS   VTRTS
            ERR   *-$FC20           ; $FC20: DEC CV, then VTAB
