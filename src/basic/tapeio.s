*==============================================================================
* tapeio.s -- the records of BASIC's tape statements (tape.s), in BASIC's
* ROM for room.  Run only from tape.s, through HCALLX, so the internal ROM
* (CASSW, CASSR, XPUTMSG) is in sight.  Original OpenII code.
*==============================================================================

* TBODY: the second record, ARYPNT to LOWTR + LINNUM, lead 0, the carry set
* for SAVE alone (answers 1, 2, 5).  TEMPPT back to its rest first: RECALL's
* first record overwrote it.
TBODY       LDA   #TEMPST
            STA   TEMPPT
            LDA   ARYPNT
            STA   A1L
            LDA   {ARYPNT+$01}
            STA   A1H
            CLC
            LDA   LOWTR
            ADC   LINNUM
            STA   A2L
            LDA   {LOWTR+$01}
            ADC   {LINNUM+$01}
            STA   A2H
            LDY   #0
            CPY   TSTMT             ; C: SAVE ($00)
* TIO: A1..A2 to tape, or from it (TSTMT bit 7), lead Y, carry C; then "ERR"
* if a read's check failed, and the bell.  SHLOAD's reads are quiet.
TIO         BIT   TSTMT
            BVS   :quiet
            BMI   :read
            JSR   CASSW
            BRA   :bell
:read       JSR   CASSR
            BCC   :bell
            LDY   #MSG_ERR-MSGS
            JSR   XPUTMSG
:bell       LDA   #CHR_BELL
            JMP   XCOUT
:quiet      JMP   CASSR
