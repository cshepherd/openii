* VTABZ ($FC24): BASL/BASH for row A.  A = BASL low, X and Y kept; C, D and
* I as on entry; N and V bits 7 and 6 of the byte read at $C015 (the
* internal ROM's switch and the floating bus), Z set when that byte AND Y
* is zero (open.differences.001 answer 3; basic.corpus.014 answer 3).
* VTAB ($FC22), TABV and the cursor's moves come here too (VTAB_I).
            PHP
VTABP       JSR   BASCALW           ; (HOME, CLREOP, SETWND: P already pushed)
            PLP
            TYA
VTBIT       BIT   RDCXROM           ; (SETWND: A = 0, so Z set)
            PHP
            LDA   BASL
            PLP
VTRTS       RTS                     ; ($FC10's and $FC1A's branches end here)
