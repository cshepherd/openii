*==============================================================================
* tapeio.s -- the second record of BASIC's tape statements (tape.s), and
* LOAD's end, in BASIC's ROM for room; the record I/O itself (TIO) is in
* tio.s, in $C100.
* Run only from tape.s, through HCALLX.  Original OpenII code.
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
            JMP   TIO               ; (tio.s, in $C100)

*@unit
* TLOADE: LOAD's end (tape.s), here for the internal ROM's room: VARTAB :=
* A2 (A = A2L), the program's end, then FINI.
TLOADE      STA   VARTAB
            LDA   A2H
            STA   {VARTAB+$01}
            JMP   FINI

*@unit
* TAPOM: ?OUT OF MEMORY from the internal ROM: the slots' ROMs back first.
TAPOM       STA   SETSLOTCX
            JMP   OMERR
