* BAS_F6EC ($F6EC): HCOLOR= X from machine code: the byte to $E4 and A, X
* and Y kept; 8 or more is ?ILLEGAL QUANTITY (basic.disks.001 answer 2).
* It runs on into BAS_F6F0, whose end holds the error exit.
HCOLX       CPX   #$08
            BCS   HCBAD
