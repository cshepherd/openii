*==============================================================================
* cleowc.s -- CLEOLZ's 80-column case, in the internal $C400 ROM, reached
* through HCALLX (CXTAB $20).  Original OpenII code.
*==============================================================================

* CLEOWC: blank columns Y to WNDWDTH-1 of the window on the BASL row with
* the 80-column display on.  BASL has half the window's left edge
* (BASCALW, text40.s), so counted from BASL the columns are Y to WNDWDTH-1
* for an even edge and one more for an odd one.  Column c from BASL is byte
* c/2, in auxiliary memory when c is even (TRM87 p.31; STORECELL): the odd
* columns are one run of bytes in main memory, the even ones a run in
* auxiliary memory through 80STORE and PAGE2.  A window that ends beyond
* column 79 is not cut off (text80.window.001 answer 4).  Returns
* Y = WNDWDTH when Y was below it, else Y unchanged.  Clobbers A, X.
CLEOWC      CPY   WNDWDTH
            BCS   :out
            LDA   WNDLFT
            LSR                     ; C: an odd left edge
            LDA   WNDWDTH
            BCC   :even
            INY
            INC
:even       PHA                     ; past the last column
            PHY                     ; the first
            LSR                     ; past the last odd column's byte
            TAX
            TYA
            LSR
            TAY                     ; the first odd column's
            TXA
            JSR   :run
            PLA
            INC
            LSR
            TAY                     ; the first even column's byte
            PLA
            INC
            LSR                     ; past the last even column's
            STA   HISCR
            JSR   :run
            STA   LOWSCR
            LDY   WNDWDTH
:out        RTS
* :run: blank bytes Y to A-1 of the BASL row (none when A = Y).
:run        PHY
            TSX
            SEC
            SBC   $0101,X           ; the count
            PLY
            TAX
            BEQ   :none
            LDA   #CHR_SPACE
:l          STA   (BASL),Y
            INY
            DEX
            BNE   :l
:none       RTS
