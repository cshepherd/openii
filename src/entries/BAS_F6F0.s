* BAS_F6F0 ($F6F0): the hi-res colour from X with no range check: $E4 and
* A := HCOLOR='s byte for X, N and Z from it; X, Y kept; only $E4 written;
* 19 cycles with the JSR (basic.hires.f6f0.001; X of 8 or more reads past
* the table, as the reference returns non-colour bytes there).  $F6EC
* checks X, then comes here (answer 4).
            LDA   HCTAB,X
            STA   HGRHC
            RTS
HCBAD       JMP   FCERR             ; ($F6EC's)
