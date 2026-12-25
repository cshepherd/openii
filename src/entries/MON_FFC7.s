* MON_FFC7 ($FFC7): ready to read a line of hex: the Monitor's mode $31 and
* Y zero; A, X and C kept (basic.corpus.036 answer 8).
            LDY   #$00
            STY   MODE
            RTS
