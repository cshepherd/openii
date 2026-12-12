* BAS_E9E3 ($E9E3): ARG := the packed number at A (low), Y (high); $AB :=
* the signs exclusive-ored; INDEX := the address; FAC kept; returns A =
* ARG's exponent, Y 0 (basic.corpus.006 answer 1).  Falls into BAS_E9E9.
* Original OpenII code.
            STA   INDEX1
            STY   {INDEX1+$01}
            LDY   #$04
