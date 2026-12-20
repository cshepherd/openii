*==============================================================================
* rstcx.s -- the reset's first internal call (HCALLX $30), in the internal
* ROM ($C100 now, for the room; the name is from its first place, $C400).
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
            LDA   #40               ; the window (WIN, text80.s, in the $C800
            JSR   WIN               ;   ROM: HCALLX has it all in); A = 24
            DEC
            STA   CV
            JMP   BASCALW
