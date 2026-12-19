*==============================================================================
* cleowc.s -- CLEOLZ's 80-column case, in the internal $C800 ROM, reached
* through HCALLX (CXTAB $20).  Original OpenII code.
*==============================================================================

* CLEOWC: blank columns Y to WNDWDTH-1 of the window on the BASL row with
* the 80-column display on.  BASL has half the window's left edge
* (BASCALW, text40.s), so counted from BASL the columns are Y to WNDWDTH-1
* for an even edge and one more for an odd one.  Column c from BASL is byte
* c/2, in auxiliary memory when c is even (TRM87 p.31; STORECELL): the odd
* columns are one run of bytes in main memory, the even ones a run in
* auxiliary memory through 80STORE and PAGE2.  A window that ends beyond
* column 79 is not cut off (text80.window.001 answer 4).  The blank is $A0
* when INVFLG's bit 7 is set, else $20: $20 under INVERSE and FLASH
* (text80.clear.inverse.001 answers 1-3; 40 columns keep $A0, answer 5) and
* under any INVFLG with bit 7 clear (text80.clear.inverse.002 answer 2).  Returns Y one past the last
* byte of the even run ($28 for the full window: answer 4), or Y unchanged
* when it was not below WNDWDTH.  Clobbers A, X.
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
            AND   INVFLG
            ORA   #$20              ; $A0 or $20 by INVFLG's bit 7 (.002)
:l          STA   (BASL),Y
            INY
            DEX
            BNE   :l
:none       RTS
