* MON_FC70 ($FC70): SCROLL.  The text window's rows up one, in its columns
* only, and its bottom row blanked; CV, CH and X kept.  Returns with BASL
* and BAS2L ($2A-$2B, the last row copied) on the bottom row plus WNDLFT,
* A = BASL, Y = WNDWDTH (basic.corpus.004 answer 4).  A window of fewer
* than two rows has nothing to move: its row is blanked and BAS2L is left
* as it was.  Original OpenII code.
SCROLL      PHX
            LDX   WNDTOP
            TXA
            JSR   BASCALW           ; BASL: the window's top row
            INX
            CPX   WNDBTM
            BCS   :last             ; fewer than two rows: nothing moves, BAS2 is kept
:row        LDA   BASL              ; the row to fill is the one just read:
            STA   BAS2L             ;   one row address a row, not two
            LDA   BASH
            STA   BAS2H
            CPX   WNDBTM
            BCS   :last
            TXA
            JSR   BASCALW           ; the row below it
            JSR   COPYROW           ; BASL's row into BAS2's
            INX
            BRA   :row
:last       JSR   CLRROW0           ; BASL: the bottom row.  Y := WNDWDTH
            PLX
            LDA   BASL
            RTS
