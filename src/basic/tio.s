*==============================================================================
* tio.s -- the record I/O of BASIC's tape statements (tape.s, tapeio.s), in
* the internal $C100 ROM for room.  Reached only under HCALLX.  Original
* OpenII code.
*==============================================================================

* TIO: A1..A2 to tape, or from it (TSTMT bit 7), lead Y, carry C; then "ERR"
* if a read's check failed, and the bell.  SHLOAD's reads are quiet.
* (WRITE's work returns C clear: no "ERR".)
TIO         LDX   #$20              ; CASSR (cxcall.s's numbers)
            BIT   TSTMT
            BVS   :quiet
            BMI   :go
            LDX   #$1C              ; CASSW
:go         JSR   CXGO
            BCC   :bell
            LDY   #MSG_ERR-MSGS
            JSR   XPUTMSG
:bell       LDA   #CHR_BELL
            JMP   XCOUT
:quiet      JMP   CASSR
