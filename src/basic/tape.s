*==============================================================================
* tape.s -- BASIC's cassette statements SAVE, LOAD, STORE, RECALL and SHLOAD
* (contract basic.tape.001), in the internal ROM, reached through HCALLX
* (CXTAB $22) from their entries in apple.s, which find STORE's and RECALL's
* array first (TFIND).  Original OpenII code.
*
* What goes on the tape is the reference's layout, as measured: it has to
* be, for a tape made on a real machine to load here.
*   SAVE, LOAD:     a first record of three bytes, $50-$52: the program's
*                   length (PRGEND - TXTTAB, low byte first) and $55 (it is
*                   TEMPPT, $55 whenever a statement starts); then TXTTAB to
*                   TXTTAB + that length, one byte past the program.
*   STORE, RECALL:  the same first record with the array's length less one,
*                   then its elements alone, from the first element to the
*                   array's start + that number.
*   SHLOAD:         two bytes, a length L; then L + 1 bytes just below HIMEM.
* Each record is WRITE's or READ's work (cassette.s), with the lead and the
* carry the reference calls them with (answers 1, 2, 5), then READ's "ERR"
* on a bad check and the bell, through XCOUT.  SHLOAD sends nothing (answer
* 4).  No key stops a statement (answer 7).
*
* BASIC's routines are called here with the internal ROM in: none does I/O.
* ?OUT OF MEMORY goes through ERROR, and LOAD ends in FINI: both put the
* slots' ROMs back first.  The records themselves are in tapeio.s, in the
* $C800 ROM, for room.
*==============================================================================

TSTMT       EQU   A4L               ; the statement: bit 7 read, bit 6 SHLOAD, bit 0 an array

* TAPEC: statement Y: $00 SAVE, $80 LOAD, $01 STORE, $81 RECALL, $40 SHLOAD.
TAPEC       STY   TSTMT
            LDX   #LINNUM           ; the first record: $50-$52
            STX   A1L
            INX
            INX
            STX   A2L
            STZ   A1H
            STZ   A2H
            BIT   TSTMT
            BVS   SHLDC
            TYA
            LSR
            BCS   TARRAY
* SAVE and LOAD: the program, from TXTTAB.  C is set from here on: PRGEND
* is not below TXTTAB.
            LDA   TXTTAB
            STA   LOWTR
            STA   ARYPNT
            SEC
            LDA   PRGEND
            SBC   TXTTAB
            STA   LINNUM
            LDA   {TXTTAB+$01}
            STA   {LOWTR+$01}
            STA   {ARYPNT+$01}
            LDA   {PRGEND+$01}
            SBC   {TXTTAB+$01}
            STA   {LINNUM+$01}
            LDY   #5                ; the first record's lead (answers 1, 2)
            BIT   TSTMT
            BPL   TWREC
* LOAD: the third byte to RUNFLG, then the program; the pointers as for a
* program typed in, by FINI, which runs it if RUNFLG's bit 7 is set (answer
* 2).
            JSR   TIO
            LDA   TEMPPT
            STA   RUNFLG
            JSR   TBODY
            LDA   A2L
            STA   VARTAB
            LDA   A2H
            STA   {VARTAB+$01}
            JMP   FINI

* STORE and RECALL: the array TFIND found (LOWTR, ARYPNT).  C is set (LSR).
TARRAY      BIT   TSTMT
            BMI   TRECALL
            LDY   #2                ; its length less one
            LDA   (LOWTR),Y
            SBC   #1
            STA   LINNUM
            INY
            LDA   (LOWTR),Y
            SBC   #0
            STA   {LINNUM+$01}
            LDY   #0                ; lead
TWREC       JSR   TIO
TJBODY      JMP   TBODY             ; (tapeio.s)
* RECALL: the tape's length must be less than the array's, or ?OUT OF
* MEMORY before the second record; a smaller one leaves the rest (answer 5).
TRECALL     JSR   TIO               ; lead $81 (the reference's is arbitrary)
            LDY   #2
            LDA   LINNUM
            CMP   (LOWTR),Y
            INY
            LDA   {LINNUM+$01}
            SBC   (LOWTR),Y
            BCC   TJBODY
            JMP   OMERR

* SHLOAD: the table read to end just below HIMEM, which then marks its
* start, as FRETOP and the shape-table pointer do (answer 4).
SHLDC       DEC   A2L               ; the first record is two bytes
            JSR   TIO
            CLC                     ; HIMEM - L - 1
            LDA   MEMSIZ
            SBC   LINNUM
            STA   LOWTR
            STA   ARYPNT
            STA   MEMSIZ
            STA   FRETOP
            STA   HSHAPE
            LDA   {MEMSIZ+$01}
            SBC   {LINNUM+$01}
            STA   {LOWTR+$01}
            STA   {ARYPNT+$01}
            STA   {MEMSIZ+$01}
            STA   {FRETOP+$01}
            STA   {HSHAPE+$01}
            BRA   TJBODY
