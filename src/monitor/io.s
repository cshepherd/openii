*==============================================================================
* io.s -- hooks, hex and blank output, keyboard, escape sequences, line
* input, register save/restore, block move and verify.
*
* Original OpenII code, written to the Apple IIe Reference Manual (1982) and
* Technical Reference Manual (1987) descriptions: see docs/sources.md.
* Register/flag contracts are pending reference measurement.
*==============================================================================

*@unit
* SETKBD: KSW := KEYIN and $3E := 0, returning as OUTPORT does: X = $38,
* Y/A = KEYIN, Z set, N and C clear (monitor.setkbd.entry.001).
SETKBD_I    STZ   A2L
            LDX   #KSWL
            LDY   #<KEYIN
            LDA   #>KEYIN
            JMP   OUTSET

*@unit
* SETPWRC ($FB6F): the power-up byte $03F4 := $03F3 EOR $A5; returns it in
* A, flags from A, X and Y kept (basic.disks.001 answer 1).
SETPWRC_I   LDA   {SOFTEV+$01}
            EOR   #$A5
            STA   PWREDUP
            RTS


*@unit
* BELL: a bell character (ctrl-G) through COUT.
BELL_I      LDA   #CHR_BELL
            JMP   COUT


*@unit
* CURCOL: the cursor's column: COL80 on the 80-column display, where CH is
* left 0 (text80.cursor.001), else CH.  Flags from A.  Preserves X, Y.
CURCOL      BIT   RD80VID
            BMI   :wide
            LDA   CH
            RTS
:wide       LDA   COL80
            RTS

*@unit
* NEWOUT: start a fresh output line unless the cursor is already at the left.
NEWOUT      JSR   CURCOL
            BEQ   NEWOUTX
* CROUT: a carriage return through COUT.
CROUT_I     LDA   #CHR_CR
            JMP   COUT
NEWOUTX     RTS

*@unit
* PRNTAX: A then X as four hex digits.  (PRNTYX is inline: TYA, falling in.)
PRNTAX_I    JSR   PRBYTE_I
            TXA
* PRBYTE: A as two hex digits through COUT.  Clobbers A.
PRBYTE_I    PHA
            LSR
            LSR
            LSR
            LSR
            JSR   PRHEX_I
            PLA
* PRHEX: the low nibble of A as one hex digit through COUT.  Clobbers A.
PRHEX_I     AND   #$0F
            ORA   #$B0
            CMP   #$BA
            BCC   :out
            ADC   #$06
:out        JMP   COUT

* PRBL2: X blanks through COUT; X = 0 gives 256.  (PRBLNK is inline: X = 3.)
PRBL2_I     LDA   #CHR_SPACE
            JSR   COUT
            DEX
            BNE   PRBL2_I
            RTS

*@unit
* PRERR: "ERR" and the bell.  Preserves X, Y (monitor.prerr.entry.001).
PRERR_I     PHX
            PHY
            LDX   #MSG_ERR-MSGS
            JSR   PUTMSG
            PLY
            PLX
            JMP   BELL_I

*@unit
* PUTMSG: COUT the zero-terminated message at MSGS+X (moncx.s XPUTMSG).
PUTMSG      TXA
            TAY
            LDX   #$14
            JMP   HCALLX

* PRA1DASH: A1 as four hex digits and a dash.
PRA1DASH    LDA   A1H
            JSR   PRBYTE_I
            LDA   A1L
            JSR   PRBYTE_I
            LDA   #"-"
            JMP   COUT

*@unit
* PRPCDASH: the saved break address (PCH/PCL) the same way.
PRPCDASH    LDA   PCH
            JSR   PRBYTE_I
            LDA   PCL
            JSR   PRBYTE_I
            LDA   #"-"
            JMP   COUT

*@unit
* PRREGS: "A=.. X=.. Y=.. P=.. S=.." from the register save area.
*   (moncx.s XPRREGS)
PRREGS      LDX   #$16
            JMP   HCALLX

*@unit
* IOSAVE: A, X, Y, P and S (IOSAVE's own, the return address on top) to
* the register save area; CLD.  Returns A = the saved P, X = the saved S,
* Y kept (monitor.iosave.regs.001 answers 1-3).
IOSAVE_I    STA   SAVEA
            STX   SAVEX
            STY   SAVEY
            PHP
            PLA
            STA   SAVEP
            TSX
            STX   SAVES
            CLD
            RTS

*@unit
* IOREST: A, X, Y and P from the register save area.
IOREST_I    LDA   SAVEP
            PHA
            LDA   SAVEA
            LDX   SAVEX
            LDY   SAVEY
            PLP
            RTS

*@unit
* NXTA1: C := (A1 >= A2), then A1 := A1 + 1.  Preserves X, Y.
NXTA1       LDA   A1L
            CMP   A2L
            LDA   A1H
            SBC   A2H
            INC   A1L
            BNE   :done
            INC   A1H
:done       RTS

* NXTA4: A4 := A4 + 1.
NXTA4       INC   A4L
            BNE   :done
            INC   A4H
:done       RTS

* MOVE: copy A1..A2 inclusive to A4, ascending (so a destination inside the
* source replicates a pattern, as documented).  Leaves A1 = A2+1 and A4 past
* the copy.  NXTA4 is inline: 53 cycles a byte against the reference's 54
* (basic.disks.timing.001 answer 3: 65 with the call).
MOVE_I      LDA   (A1L)
            STA   (A4L)
            INC   A4L
            BNE   :next
            INC   A4H
:next       JSR   NXTA1
            BCC   MOVE_I
            RTS

*@unit
* VERIFY: compare A1..A2 with A4..; for each mismatch a carriage return and
* "AAAA-SS (DD)": source address, source byte, destination byte.
VERIFY_I    LDA   (A1L)
            CMP   (A4L)
            BEQ   :same
            JSR   CROUT_I           ; always (monitor.verify.entry.001)
            JSR   PRA1DASH
            LDA   (A1L)
            JSR   PRBYTE_I
            LDA   #CHR_SPACE
            JSR   COUT
            LDA   #"("
            JSR   COUT
            LDA   (A4L)
            JSR   PRBYTE_I
            LDA   #")"
            JSR   COUT
            LDX   A1L               ; X: the last difference's low byte
:same       JSR   NXTA4             ;   (monitor.verify.x.001 answer 2)
            JSR   NXTA1
            BCC   VERIFY_I
            RTS

*@unit
* RDKEY: one key through the input hook, entered with A = the main-memory
* byte at (BASL),CH and Y = CH.  In 40 columns that byte is the cell under
* the cursor, and RDKEY shows the cursor first, the cell in its flashing
* form; putting it back is the hook's job (monitor.rdkey.dispatch.001).  On
* the 80-column display it draws nothing (text80.cursor.002 answer 2).
* $FD10 (RDKEYH) is the hook alone, A, X and Y as given.
RDKEY_I     LDY   CH
            LDA   (BASL),Y
            BIT   RD80VID
            BMI   RDKEYH
            PHA
            AND   #$3F
            ORA   #$40
            STA   (BASL),Y
            PLA
RDKEYH      JMP   (KSWL)

*@unit
* KEYIN: the default input hook.  Entered from RDKEY with the cursor shown
* and A = the character under it; stirs RNDL/RNDH while it waits, puts A
* back at CH, clears the strobe, returns the key in A with bit 7 set.
* Preserves X.  Clobbers Y.
KEYIN_I     PHA                     ; the cell's character
:on         LDA   #$FF              ; the cursor: the cell alternates between
            JSR   KEYWAIT           ;   $FF and A, about four times a second
            BCS   :key              ;   (monitor.keyin.key.001 answers 2, 3)
            PLA
            PHA
            JSR   KEYWAIT
            BCC   :on
:key        PLA                     ; A stays in the cell; Y = CH
            LDY   CH
            JSR   STORECELL
            LDA   KBD
            BIT   KBDSTRB
            RTS

* KEYWAIT: A into the cell at CH, then wait for a key (C=1) or for 64
* carries out of RNDL, about a quarter of a second (C=0).  Stirs RNDL/RNDH.
KEYWAIT     LDY   CH
            JSR   STORECELL
            LDY   #64
:wait       INC   RNDL
            BNE   :poll
            INC   RNDH
            DEY
            BEQ   :half
:poll       LDA   KBD
            BPL   :wait
            SEC
            RTS
:half       CLC
            RTS

*@unit
* UPCASE: a-z (bit 7 set) to A-Z.  Other codes unchanged.
UPCASE      CMP   #$E1
            BCC   :done
            CMP   #$FB
            BCS   :done
            AND   #$DF
:done       RTS

* SCR2ASC: a screen code to the character code that would print it.
SCR2ASC     CMP   #$80
            BCS   :done
            AND   #$3F
            CMP   #$20
            BCS   :high
            ORA   #$40
:high       ORA   #$80
:done       RTS

* RDCHAR: a key through RDKEY with escape sequences acted on, not returned.
* ESC @ A B C D E F act once; ESC I J K M stay in escape mode until another
* key, which ends it and is discarded.
RDCHAR_I    JSR   RDKEY
            CMP   #CHR_ESC
            BNE   :done
:esc        JSR   ESCKEY
            BCS   :esc
            BRA   RDCHAR_I
:done       CLV                     ; V clear (monitor.rdchar.entry.001)
            RTS


*@unit
* GETLN1: read a line into INBUF through RDCHAR, echoing, with no prompt.
* (GETLN is inline: COUT the PROMPT, falling in.  GETLNZ: CROUT first.)
* Every key is stored first, then acted on and echoed through COUT, controls
* included (monitor.fd75.getln.001 answers 4-6; GETLN and GETLN1 alike,
* monitor.getln.edit.001 answer 2):
*   left arrow   echoed, back one, below the starting index too; from index
*                0 it cancels: return, prompt again, no backslash
*   right arrow  the character under the cursor, bit 7 clear
*   ctrl-X       echoed, then backslash, return, prompt again from index 0
*   a bell after each character stored at $F8 or above; the 256th cancels.
* Return clears the rest of the row (answer 4) and ends the line: X at it,
* A = $8D, Y = the cleared row's end (the window's width in 40 columns) and
* N, Z, C clear (answer 3).
GETLN1_I    LDX   #0
* GETLNX ($FD75): the same from buffer index X, with no prompt
* (monitor.fd75.getln.001).  Integer BASIC reads its lines here
* (reset.f8only.001 answer 7).
GETLNX      JSR   RDCHAR_I
            LSR   MSLOT             ; each key shifts $07F8 right one bit
*                                     (text40.scroll.wide.001 answer 1)
            CMP   #CHR_FWD
            BNE   :store
            JSR   CURCOL            ; the 80-column display: COL80
            TAY
            JSR   LOADCELL
            JSR   SCR2ASC
            AND   #$7F
:store      STA   INBUF,X
            CMP   #CHR_CR
            BEQ   :done
            CMP   #CHR_BS
            BEQ   :back
            CMP   #CHR_CANCEL
            BEQ   :cancel
            JSR   COUT
            CPX   #$F8
            BCC   :more
            JSR   BELL_I
:more       INX
            BNE   GETLNX
            LDA   #"\"              ; the 256th character: cancel
            BRA   :bsl
:cancel     JSR   COUT              ; the ctrl-X itself
            LDA   #"\"
:bsl        JSR   COUT
:redo       JSR   CROUT_I
            JMP   GETLN
:back       JSR   COUT              ; the left arrow itself
            TXA
            BEQ   :redo
            DEX
            BRA   GETLNX
:done       JSR   CROUT1            ; the rest of the row, then Return
            CPY   #$00              ; N, Z from Y; C clear
            CLC
            RTS
