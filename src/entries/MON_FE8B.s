* MON_FE8B ($FE8B): input from slot A: KSW := $Cn00, or KEYIN for A = 0;
* $3E receives A (basic.corpus.001 answer 3).  SETKBD ($FE89) is LDA #0
* falling in: $3E := 0, X = $38, Y/A = KEYIN, Z set, N and V clear, C as
* it came in (monitor.setkbd.entry.001, monitor.carry.001 answer 1).
* KEYIN and COUT1 are both on page $FD, so the keyboard and the screen
* take the same way: Y the hook's low byte, then OUTPA (A to $3E) and
* OUTPZ, whose test of A picks the page-$FD hook ($FE9E with Z set) or the
* slot's ($FEA1).  OUTPORT ($FE95) comes here too, with its own X and Y.
* Original OpenII code.
            LDX   #KSWL
            LDY   #<KEYIN
OUTPA       STA   A2L
            BRA   OUTPZ
