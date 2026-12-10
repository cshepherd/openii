* BAS_D80E ($D80E): TRACE's "#", reached by a jump from GONE, so the stack
* is the statement loop's (S as stored in $F8).  The JSR ends at $D812:
* BASIC.SYSTEM knows a trace "#" by the return address $D812 above $DB66
* on the stack, uses it as its hook into every statement, resets S from
* $F8 and goes on at $D820 (basic.trace.002 answer 2).
            LDA   #$23              ; "#"
            ERR   *-$D810           ; the JSR must be at $D810
            JSR   OUTDO
            JSR   TRCNUM
            JMP   GONEGO
