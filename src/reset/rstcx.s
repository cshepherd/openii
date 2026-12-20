*==============================================================================
* rstcx.s -- the reset's first internal call (HCALLX $30), in the internal
* ROM ($C800 now, after rstc8.s, for the room; the name is from its first
* place, $C400).
* Original OpenII code.
*==============================================================================

* XRST1 (reset.s RSTIO): the reset's and OLDRST's memory, with no switch but
* the one read of RD80VID the reference makes inside its first internal
* call (open.differences.001 answer 1, cycle 210), here BASCALW's: INVFLG
* and $04FB $FF, $48 0, the full 40-column window, the cursor on row 23.
* When $04FB had none of bits 1, 2, 4, 6 and 7 set, $05FB gets the new CV
* ($17) (open.differences.007 answer 3, .006 answer 2); otherwise it is
* left.  C carries that choice across WIN.  The reference stores the old
* CV there first; nothing can see that store (the new one follows with no
* I/O between), and the $C800 ROM has no room for it.
XRST1       LDA   M80
            AND   #$D6
            CMP   #$01              ; C clear: $05FB is written
            LDA   #$FF
            STA   INVFLG
            STA   M80
            STZ   SAVEP
            LDA   #40               ; the window (WIN, text80.s, in the $C800
            JSR   WIN               ;   ROM: HCALLX has it all in); A = 24
            DEC
            STA   CV
            BCS   :out
            STA   ROW80
:out        JMP   BASCALW
