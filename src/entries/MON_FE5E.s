* MON_FE5E ($FE5E, CALL -418): L from $3A-$3B, 20 instructions.  X = 1
* copies A1 there first, X = 0 nothing (basic.corpus.036 answer 7: other
* values copy other bytes of page zero, X = $9D from CALL $D9 to $D7).  A and
* the flags on return are not the reference's (docs/sources.md): no room.
            TXA
            BEQ   :list
:copy       LDA   A1L,X
            STA   PCL,X
            DEX
            BPL   :copy
:list       CLC
            JMP   CMD_LIST          ; (monitor.s)
