* BAS_DB5C ($DB5C): BASIC's character output, OUTDO.  A with bit 7 set to
* COUT, then SPEED='s delay; returns A with bit 7 clear, X and Y as COUT
* leaves them (basic.dos.004 answer 1, basic.dos.005).  The JSR to COUT
* is at $DB64: under a trace's "#" BASIC.SYSTEM finds the return address
* $DB66 on the stack (basic.trace.002 answer 2).  OUTSPC fills the gap.
OUTDO       ORA   #$80
            BRA   OUTLOC
OUTSPC      LDA   #$A0
            BRA   OUTLOC
            ERR   *-$DB64           ; the JSR must be at $DB64
OUTLOC      JSR   OUTCH
            AND   #$7F
            JSR   SPDLY
            AND   #$FF              ; Z from A
            RTS
