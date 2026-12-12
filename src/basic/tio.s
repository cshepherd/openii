*==============================================================================
* tio.s -- the record I/O of BASIC's tape statements (tape.s, tapeio.s), in
* the internal $C100 ROM for room.  Reached only under HCALLX.  Original
* OpenII code.
*==============================================================================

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
