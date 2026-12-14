* $FC10 (CALL -1008): the cursor a column left (basic.corpus.025 answer 5).
* CH - 1, returning with A, X, Y and C kept, Z set when CH becomes 0.  From
* CH 0 (or past $7F) CH := WNDWDTH - 1 and on into $FC1A, up a row unless
* on or above the window's top.  The 40-column cursor's ctrl-H too
* (BACKSP).  Original OpenII code.
BACKSP      DEC   CH
            BPL   VTRTS
            LDA   WNDWDTH
            DEC
            STA   CH
            NOP                     ; ($FC19: $FC1A follows)
            ERR   *-$FC1A
