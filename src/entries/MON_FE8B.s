* MON_FE8B ($FE8B): input from slot A: KSW := $Cn00, or KEYIN for A = 0;
* $3E receives A (basic.corpus.001 answer 3).  SETKBD ($FE89) is LDA #0
* falling in: $3E := 0, X = $38, Y/A = KEYIN, Z set, N and V clear, C as
* it came in (monitor.setkbd.entry.001, monitor.carry.001 answer 1).
* KEYIN and COUT1 are both on page $FD, so the keyboard and the screen
* take the same way, XINP and XOUT in the internal ROM (text80.s, through
* PORTY, io.s): Y the hook's low byte, A to $3E, then OUTPZ, whose test of
* A picks the page-$FD hook ($FE9E with Z set) or the slot's ($FEA1).  With
* the 80-column firmware on, slot 0 is the firmware's input instead, $C305
* (text80.quit.001 answer 4).  Two of the eight bytes are spare.
* Original OpenII code.
            TAY
            LDX   #$2C              ; XINP
            JMP   PORTY
