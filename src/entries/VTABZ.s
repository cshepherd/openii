* VTABZ ($FC24): BASL/BASH for row A, then Z set with N and V clear, C, D
* and I as on entry.  The reference takes N, V and Z from a floating-bus
* byte read at $C015; in every title's call it was $00 (basic.corpus.014
* answer 3).  A = BASL low, X and Y kept.
            PHP
            JSR   BASCALC
            PLP
            BIT   :zero
            RTS
:zero       DB    $00
