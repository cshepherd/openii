* MON_FC70 ($FC70): SCROLL.  The text window's rows up one, in its columns
* only, and its bottom row blanked; CV, CH and X kept.  Returns with BASL
* and BAS2L ($2A-$2B, the last row copied) on the bottom row plus WNDLFT,
* A = BASL, Y = WNDWDTH (basic.corpus.004 answer 4).  A window of fewer
* than two rows: its row is blanked and BAS2L is that row too
* (text80.window.002 answer 7).  On the 80-column display $05FB takes CV
* (answer 6).  Original OpenII code.
SCROLL      PHX
            BIT   RD80VID
            BPL   :go
            JSR   ROWCV             ; $05FB := CV (text80.window.002 answer 6)
:go         LDA   WNDTOP
            TAX
            JSR   BASCALW           ; BASL: the window's top row
:row        LDA   BASL              ; the row to fill is the one just read:
            STA   BAS2L             ;   one row address a row, not two
            LDA   BASH
            STA   BAS2H
            INX
            CPX   WNDBTM
            BCS   :last
            TXA
            JSR   BASCALW           ; the row below it
            JSR   COPYROW           ; BASL's row into BAS2's
            BRA   :row
:last       JSR   CLRROW0           ; BASL: the bottom row.  Y := WNDWDTH
            PLX
            LDA   BASL
            RTS
