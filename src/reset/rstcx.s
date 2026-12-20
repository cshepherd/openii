*==============================================================================
* rstcx.s -- the reset's first internal call, in the $C400 ROM (HCALLX $32).
* Original OpenII code.
*==============================================================================

* XRST1 (reset.s RSTIO): the reset's and OLDRST's memory, with no switch but
* the one read of RD80VID the reference makes inside its first internal
* call (open.differences.001 answer 1, cycle 210), here BASCALW's: INVFLG
* and $04FB $FF, $48 0, the full 40-column window, the cursor on row 23.
XRST1       LDA   #$FF
            STA   INVFLG
            STA   M80
            STZ   SAVEP
            STZ   WNDTOP
            STZ   WNDLFT
            LDA   #40
            STA   WNDWDTH
            LDA   #24
            STA   WNDBTM
            DEC
            STA   CV
            JMP   BASCALW
