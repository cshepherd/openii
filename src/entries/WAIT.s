* WAIT ($FCA8): delay.  For 1 <= A <= 255 the call, from JSR to the end of
* RTS, takes 13 + 27A/2 + 5A^2/2 cycles, the public formula.  Returns A = 0,
* carry set.  Inline so the entry costs no JMP.
            SEC
:outer      PHA
:inner      SBC   #1
            BNE   :inner
            PLA
            SBC   #1
            BNE   :outer
            RTS
