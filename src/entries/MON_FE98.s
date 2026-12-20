* $FE98 with C set does what $FEA1 does (monitor.carry.001 answer 2,
* basic.corpus.035 answer 2: the hook, A, Y, and C set, N and V clear; the
* two RAM bytes the reference also changes are withheld).  With C clear the
* reference prints in the form of the Monitor's Verify command, which
* OpenII does not do: it stops at the BRK at $FE9A, reported as $FE9A.
* Original OpenII code.
            BCS   MON_FEA1
            BRK                     ; $FE9A: $FE98 with C clear
            BRK                     ; (not an entry)
OUTZ        DB    $00,$00           ; ($FE9C-$FE9D: BRK; PORTY's BIT, io.s)
