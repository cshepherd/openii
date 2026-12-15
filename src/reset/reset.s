*==============================================================================
* reset.s -- reset, interrupts and BRK, slot boot.
*
* Original OpenII code.  Work package A.  Pending contracts: which switches
* reset touches and in what order, what a warm reset preserves, the AN3
* state, and the BRK save details (which PC is saved, S).
*
* Interrupts and BRK are handled in the $C3/$C800 space (src/text80/c8.s),
* where language-card RAM can never hide the handler.
*==============================================================================

*@unit
* INITIO: normal video, page 1 text mode, 40 columns, full window, default
* I/O hooks, 80-column firmware off.  Clobbers A.  Preserves X, Y.
INITIO      LDA   #$FF
            STA   INVFLG
            STA   M80
            STA   CLR80COL
            STA   CLRALTCHAR        ; MIXED left alone (reset.warm.basic.001
            JSR   INIT_I            ;   answer 6)
            JSR   SETVID
            JMP   SETKBD

*@unit
* RESET: the CPU's reset vector.
RESET_I     CLD
            LDX   #$FF
            TXS
            LDY   #CLRALTCHAR-CLR80STORE  ; $C00E-$C000, the even ones:
:sw         STA   CLR80STORE,Y      ;   80STORE off, main memory read and
            DEY                     ;   written, slot ROMs, main zero page,
            DEY                     ;   slot 3's ROM, 40 columns, the
            BPL   :sw               ;   primary character set
            LDA   LCROMWBK2         ; ROM read, RAM write, bank 2 (TRM87 p.93)
            LDA   LCROMWBK2
            JSR   SETTX36           ; annunciators 0, 1 off; 2, 3 on (p.93):
*                                     $FB36's (its text window, INITIO's too)
            BIT   KBDSTRB
            BIT   CLRROM            ; peripheral $C800 ROMs off
            JSR   INITIO            ; cursor at the bottom (p.93): SETTXT
            JSR   BELL1_I
            BIT   BUTN0             ; open-apple held: force a cold start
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
            JSR   SLOTBOOT
* No bootable card: BASIC's prompt, two rows under the banner
* (reset.cold.prompt.001 answer 1).  $E000 is a fixed entry, so this
* names nothing in $D000-$F7FF (reset.f8only.001).
            JMP   BASIC_COLD

*@unit
* BRKV: the documented normal value, $FA59; SOFTEV: BASIC's warm start
* (copied by COLD; a unit of its own, to fill a small gap).
COLDVEC     DA    BRKDEF
            DA    BASIC_WARM

*@unit
* SLOTBOOT: jump to the first slot, 7 down to 1, whose ROM carries the
* boot signature ($Cn05=$03, $Cn03=$00, $Cn01=$20, read in that order;
* the first mismatch moves on).  $07F8 holds $Cn during each check, and
* $00-$01 point at $Cn00, as the slot ROM finds them (reset.slotboot.001).
* Returns if no slot has it.
SLOTBOOT    STZ   LOC0
            LDA   #$C7
:slot       STA   LOC1
            STA   MSLOT
            LDX   #$00              ; (X is $00 at the jump)
            LDY   #5                ; $Cn05 = $03, $Cn03 = $00, $Cn01 = $20,
:sig        LDA   (LOC0),Y          ;   read in that order
            CMP   SLOTSIG-1,Y
            BNE   :next
            DEY
            DEY
            BPL   :sig
            JMP   (LOC0)            ; enter with A $20, X $00, Y $FF; N and C
*                                     set, Z clear (reset.slotboot.001)
:next       LDA   LOC1
            DEC
            CMP   #$C0
            BNE   :slot
            RTS

*@unit
* By Y - 1: $Cn01, $Cn03, $Cn05 (SLOTBOOT's; a unit of its own, to fill a
* small gap).
SLOTSIG     DB    $20,$00,$00,$00,$03

*@unit
* ROMBRK: a BRK executed in ROM is an unimplemented entry (the image is
* filled with BRK): report it and enter the Monitor.  Reached from the BRK
* handler (c8.s) with BRK + 2 saved at PCL/PCH and the ROM readable.
ROMBRK      LDA   CV                ; the report stays on the cursor's row
            PHA                     ;   (INITIO's SETTXT moves it to the bottom)
            JSR   INITIO
            PLA
            JSR   TABV_I
            JSR   NEWOUT
            LDX   #MSG_UNSUP-MSGS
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
* the Monitor (monitor.brkdef.entry.001 answer 1).
BRKRPT_I    JSR   CROUT_I
            JSR   PRPCDASH
            LDX   #2
            JSR   PRBL2_I
            JSR   PRREGS
            JMP   OLDBELL           ; the bell, the Monitor (OLDRST)

