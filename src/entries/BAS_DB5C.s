* BAS_DB5C ($DB5C): BASIC's character output, OUTDO.  A with bit 7 set,
* and from $A0 up ORed with FLSHMK ($F3), to COUT, then SPEED='s delay;
* returns COUT's A with bit 7 clear, X and Y as COUT leaves them, C set
* (WAIT's), N clear, Z from A (basic.dos.004 answer 1, basic.dos.005,
* basic.corpus.014 answer 2).  The JSR to COUT is at $DB64: under a
* trace's "#" BASIC.SYSTEM finds the return address $DB66 on the stack
* (basic.trace.002 answer 2).  OUTSPC is BAS_DB57's load.
OUTDO       ORA   #$80
            CMP   #$A0
            BCC   OUTLOC
            ORA   FLSHMK
            ERR   *-$DB64           ; the JSR must be at $DB64
OUTLOC      JSR   OUTCH
            AND   #$7F
            JSR   SPDLY
            AND   #$FF              ; Z from A
            RTS
