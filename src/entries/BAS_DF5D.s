* $DF5D: FAC := 0, all six bytes, and VALTYP := 0 (a number).  Returns
* A = X = Y = 0 with Z and C set, N and V clear, whatever came in
* (basic.corpus.018 answer 7; f15se calls it 300 times a second).  Original
* OpenII code.
            LDX   #$06
:zero       STZ   {FACEXP-$01},X
            DEX
            BNE   :zero
            STX   VALTYP
            TXA
            TAY
            CLV
            SEC
            RTS
