*==============================================================================
* reset.s -- reset, interrupts and BRK, slot boot.
*
* Original OpenII code.  Work package A.  The reset's I/O, in order, is the
* reference's (open.differences.001-.003); its helpers are in the internal
* ROM (rstcx.s, rstc1.s, rstc8.s), never in $D000-$F7FF (reset.f8only.001).
*
* Interrupts and BRK are handled in the $C3/$C800 space (src/text80/c8.s),
* where language-card RAM can never hide the handler.
*==============================================================================

*@unit
* RSTIO: the reset's first accesses, and OLDRST's ($FF59): LORES, PAGE1,
* TEXT, then three calls into the internal ROM, the first reading RD80VID
* (open.differences.001 answer 1; monitor.oldrst.entry.001 answer 4): XRST1
* (rstcx.s: INVFLG and $04FB $FF, $48 0, the full window, row 23), then
* SETVK: the screen and keyboard hooks, SETVID's and SETKBD's own calls
* (no I/O with $04FB $FF).  MIXED is left alone (reset.warm.basic.001
* answer 6).  Clobbers A, X, Y.
RSTIO       LDA   LORES
            LDA   LOWSCR
            LDA   TXTSET
RSTSIG1     LDX   #$30              ; (ROMIN, c8.s, compares this operand)
            JSR   HCALLX
SETVK       JSR   SETVID            ; (also the 80-column firmware's quit,
            JMP   SETKBD            ;   text80.s)

*@unit
* RESET: the CPU's reset vector.
RESET_I     CLD
            LDX   #$FF
            TXS
* The I/O this makes, in order, is the reference's (open.differences.001
* answer 1, .002 answer 1, .003 answer 5): the hardware's reset has
* already put 80COL, ALTCHAR, the memory switches and the language card
* back (ROM read, bank 2, RAM write-enabled), so none is touched here.
            JSR   RSTIO             ; LORES, PAGE1, TEXT, three internal calls
            LDA   CLRAN0
            LDA   CLRAN1
RSTSIG2     LDX   #$32              ; XRST4A (rstc1.s): AN2, AN3 on, the
*                                     (ROMIN compares this operand too)
            JSR   HCALLX            ;   buttons, the display page; X = open-apple
            BIT   CLRROM            ; peripheral $C800 ROMs off
            BIT   KBDSTRB
            LDA   #CHR_BELL         ; through COUT1: its read of RD80VID, 871
            JSR   COUT1             ;   cycles in, then BELL1's wait and tone,
*                                     the first toggle 12,581 cycles after the
*                                     reset, before the jump through SOFTEV
*                                     (open.differences.002 answer 1); X kept
            TXA                     ; open-apple held: force a cold start
            BMI   COLD
            LDA   SOFTEV+1
            EOR   #$A5
            CMP   PWREDUP
            BNE   COLD
            JMP   (SOFTEV)

* Ctrl-Reset goes to BASIC's warm start ($E003, a fixed entry): measured
* after the no-card start (reset.warm.basic.001 answer 2).  Written before
* the slot scan; a card that boots sets its own (DOS 3.3 does).
COLD        LDX   #$03              ; BRKV and SOFTEV ($3F0-$3F3) from
:vec        LDA   COLDVEC,X         ;   COLDVEC; X ends $FF
            STA   BRKV,X
            DEX
            BPL   :vec
            JSR   SETPWRC
* The banner as $FB60 draws it, which leaves the cursor at the window's
* top left (monitor.fb60.banner.001 answer 3): a boot block finds CH and
* CV 0 and BASL $0400 (reset.slotboot.002 answer 1).
            JSR   BANNER_I
            JSR   SLOTBOOT          ; S $FD at the slot, as measured; it does
*                                     not return (no slot: BASIC's cold start)
* Not reached: with no bootable card SLOTBOOT goes to BASIC's cold start
* itself, the prompt two rows under the banner (reset.cold.prompt.001
* answer 1).  The jump stays because a unit must end with a transfer.
* $E000 is a fixed entry, so this names nothing in $D000-$F7FF
* (reset.f8only.001).
            JMP   BASIC_COLD

* COLDVEC (BRKV's and SOFTEV's cold values) is after FULLWB in text40.s,
* filling the bytes to $FB5B.

*@unit
* SLOTBOOT: jump to the first slot, 7 down to 1, whose ROM carries the
* boot signature ($Cn05=$03, $Cn03=$00, $Cn01=$20, read in that order;
* the first mismatch moves on).  $07F8 holds $Cn during each check, and
* $00-$01 point at $Cn00, as the slot ROM finds them (reset.slotboot.001).
* With no slot that has it, BASIC's cold start.
SLOTBOOT    LDX   #$00              ; X $00 at the jump (reset.slotboot.001)
            STZ   LOC0
            LDA   #$C8              ; SCANNXT goes on one page down: $C7
            STA   LOC1
* SCANNXT ($FABA): go on with the scan from the page below $01, $00 as it
* stands.  A slot ROM that cannot boot (no media) jumps here with $00-$01
* still on it, so the next slot down is tried.  A, Y and the stack are not
* used, X is kept, and only $01 and $07F8 change; with no slot left, BASIC's
* cold start (no banner, the screen kept): nothing is pushed for a return
* (reset.slotboot.003 answer 3).
SCANNXT     LDA   LOC1
            DEC
            CMP   #$C1
            BCC   :none             ; below slot 1 (also $01 $C1 itself)
            STA   LOC1
            STA   MSLOT
            LDY   #5                ; $Cn05 = $03, $Cn03 = $00, $Cn01 = $20,
:sig        LDA   (LOC0),Y          ;   read in that order
            CMP   SLOTSIG-1,Y
            BNE   SCANNXT
            DEY
            DEY
            BPL   :sig
            JMP   (LOC0)            ; enter with A $20, X kept, Y $FF; N and C
*                                     set, Z clear (reset.slotboot.001, .003)
:none       JMP   BASIC_COLD

*@unit
* By Y - 1: $Cn01, $Cn03, $Cn05 (SLOTBOOT's; a unit of its own, to fill a
* small gap).
SLOTSIG     DB    $20,$00,$00,$00,$03

*@unit
* ROMBRK: a BRK executed in ROM is an unimplemented entry (the image is
* filled with BRK): report it and enter the Monitor.  Reached from the BRK
* handler (c8.s) with BRK + 2 saved at PCL/PCH and the ROM readable.
ROMBRK      LDA   CV                ; the report stays on the cursor's row
            PHA                     ;   (RSTIO's window puts it at the bottom)
            JSR   RSTIO
            PLA
            JSR   TABV  
            JSR   NEWOUT
            LDY   #MSG_UNSUP-MSGS
            JSR   PUTMSG
            LDA   PCL               ; the BRK's address: PCL/PCH less 2
            SEC
            SBC   #2
            TAX
            LDA   PCH
            SBC   #0
            JSR   PRNTAX_I
            LDX   #$FF
            TXS
            JMP   MON_I

*@unit
* BRKRPT: what the default BRKV ($FA59, entry BRKDEF) does: a carriage
* return, the break address and the registers on one line, a bell, then
* the Monitor (monitor.brkdef.entry.001 answer 1).  The line is
* 'AAAA-    A=.. X=.. Y=.. P=.. S=..', the registers from column 9 (answer
* 3's cells; reset.brk.state.001 answer 1; basic.corpus.013).  The scratch
* bytes of answer 3: $2A, $2E and $2F as $F88E leaves them for the opcode at
* the address shown (OpenII's reading of one measurement: the line starts
* as a row of L does, and with $3A-$3B at $FF00 the three bytes are those
* of a $20, which is what READ.s keeps at $FF00); Y = 0 from there on, so
* $35 ends $00; $40-$41 at the register save area (monmsg.s).
BRKRPT_I    JSR   CROUT_I
            JSR   PRPCDASH
            LDA   (PCL)             ; the opcode there, as the user sees it
            JSR   INSLEN_I          ; ($F88E; Y = 0)
            LDX   #4
            JSR   PRBL2_I
            JSR   PRREGS
            JMP   OLDBELL           ; the bell, the Monitor (OLDRST)

