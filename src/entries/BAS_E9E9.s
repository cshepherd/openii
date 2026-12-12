* BAS_E9E9 ($E9E9): the same with the address in INDEX and Y the offset
* of the number's last byte; Y comes back 4 lower.  CONUPK's body leaves A
* as FAC's exponent: the measured A is ARG's (basic.corpus.006 answer 1).
* Original OpenII code.
            JSR   CONUPY
            LDA   ARGEXP
            RTS
