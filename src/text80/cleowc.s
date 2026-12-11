*==============================================================================
* cleowc.s -- CLEOLZ's 80-column case, in the internal $C400 ROM, reached
* through HCALLX (CXTAB $20).  Original OpenII code.
*==============================================================================

* CLEOWC: blank columns Y to WNDWDTH-1 of the BASL row with the 80-column
* display on.  Column c is byte c/2 from BASL, in auxiliary memory when c is
* even (TRM87 p.31; STORECELL, text40.s): the odd columns are one run of
* bytes in main memory, the even ones a run in auxiliary memory through
* 80STORE and PAGE2, as STORECELL reaches them.  Returns Y = WNDWDTH when
* Y was below it, else Y unchanged.  Clobbers A, X.
CLEOWC      CPY   WNDWDTH
            BCS   :out
            PHY
            TYA
            LSR
            TAY                     ; floor(Y/2): the first odd column's byte
            LDA   WNDWDTH
            LSR                     ; past the last: floor(WNDWDTH/2)
            JSR   :run
            PLA
            INC
            LSR
            TAY                     ; the first even column's: ceil(Y/2)
            LDA   WNDWDTH
            INC
            LSR                     ; past the last: ceil(WNDWDTH/2)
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
