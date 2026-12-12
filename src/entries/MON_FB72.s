* MON_FB72 ($FB72): $03F4 := A EOR $A5, returned in A with N and Z from
* it; X and Y kept; $03F3 not read (basic.corpus.001 answers 1, 2).
* SETPWRC falls into it.  Original OpenII code.
            EOR   #$A5
            STA   PWREDUP
            RTS
