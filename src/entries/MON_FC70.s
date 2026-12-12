* MON_FC70 ($FC70): SCROLL.  The text window's rows up one, in its columns
* only, and its bottom row blanked; CV, CH and X kept.  Returns with BASL
* and BAS2L ($2A-$2B, the last row copied) on the bottom row plus WNDLFT,
* A = BASL, Y = WNDWDTH (basic.corpus.004 answer 4).  CLRROW0 (also
* text80.s's ctrl-Q) follows, to fill the room before CLREOL.  Original
* OpenII code.
SCROLL      PHX
            LDX   WNDTOP
:row        INX
            CPX   WNDBTM
            BCS   :last
            TXA
            JSR   BAS2CALC
            DEX
            TXA
            JSR   BASCALC
            JSR   COPYROW
            INX
            BNE   :row
:last       DEX
            TXA
            JSR   BASCALC
            JSR   CLRROW0           ; Y := WNDWDTH
            PLX
            LDA   BASL
            RTS
* CLRROW0: blank the row BASL points at.
CLRROW0     LDY   #0
            JMP   CLEOLZ_I
