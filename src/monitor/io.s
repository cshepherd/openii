*==============================================================================
* io.s -- hooks, hex and blank output, keyboard, escape sequences, line
* input, register save/restore, block move and verify.
*
* Original OpenII code, written to the Apple IIe Reference Manual (1982) and
* Technical Reference Manual (1987) descriptions: see docs/sources.md.
* Register/flag contracts are pending reference measurement.
*==============================================================================

*@unit
* SETKBD: KSW := KEYIN.  Preserves X, Y.
SETKBD_I    LDA   #<KEYIN
            STA   KSWL
            LDA   #>KEYIN
            STA   KSWH
            RTS

*@unit
* SETPWRC ($FB6F): the power-up byte $03F4 := $03F3 EOR $A5; returns it in
* A, flags from A, X and Y kept (basic.disks.001 answer 1).
SETPWRC_I   LDA   {SOFTEV+$01}
            EOR   #$A5
            STA   PWREDUP
            RTS

*@unit
* SETVID: CSW := COUT1.  Preserves X, Y.
SETVID_I    LDA   #<COUT1
            STA   CSWL
            LDA   #>COUT1
            STA   CSWH
            RTS

*@unit
* BELL: a bell character (ctrl-G) through COUT.
BELL_I      LDA   #CHR_BELL
            JMP   COUT

*@unit
* CROUT: a carriage return through COUT.
CROUT_I     LDA   #CHR_CR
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
            BEQ   :done
            JMP   CROUT_I
:done       RTS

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
* PRERR: "ERR" and the bell.
PRERR_I     LDX   #MSG_ERR-MSGS
            JSR   PUTMSG
            JMP   BELL_I

*@unit
* PUTMSG: COUT the zero-terminated message at MSGS+X.
PUTMSG      LDA   MSGS,X
            BEQ   :done
            JSR   COUT
            INX
            BNE   PUTMSG
:done       RTS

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
PRREGS      LDX   #0
:reg        LDA   REGNAMES,X
            JSR   COUT
            LDA   #"="
            JSR   COUT
            LDA   SAVEA,X
            JSR   PRBYTE_I
            CPX   #4
            BEQ   :done
            LDA   #CHR_SPACE
            JSR   COUT
            INX
            BRA   :reg
:done       RTS

*@unit
REGNAMES    ASC   "AXYPS"

* IOSAVE: A, X, Y, P and the caller's S to the register save area; CLD.
* Returns with A, X, Y as they came.
IOSAVE_I    STA   SAVEA
            STX   SAVEX
            STY   SAVEY
            PHP
            PLA
            STA   SAVEP
            TSX
            INX
            INX
            STX   SAVES
            LDX   SAVEX
            LDA   SAVEA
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
* the copy.
MOVE_I      LDA   (A1L)
            STA   (A4L)
            JSR   NXTA4
            JSR   NXTA1
            BCC   MOVE_I
            RTS

*@unit
* VERIFY: compare A1..A2 with A4..; for each mismatch print
* "AAAA-SS (DD)": source address, source byte, destination byte.
VERIFY_I    LDA   (A1L)
            CMP   (A4L)
            BEQ   :same
            JSR   NEWOUT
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
:same       JSR   NXTA4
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
:esc        JSR   RDKEY
            JSR   UPCASE
            JSR   ESCAPE
            BCS   :esc
            BRA   RDCHAR_I
:done       RTS

*@unit
* ESCAPE: act on the escape code in A.  C=1 if escape mode continues.
ESCAPE      LDX   #ESCCOUNT-1
:find       CMP   ESCCHARS,X
            BEQ   :hit
            DEX
            BPL   :find
            CLC
            RTS
:hit        PHX
            TXA
            ASL
            TAX
            JSR   :go
            PLX
            CPX   #ESCSTAY
            RTS
:go         JMP   (ESCTAB,X)

*@unit
ESCCHARS    ASC   "@ABCDEFIJKM"
ESCCOUNT    EQU   11
ESCSTAY     EQU   7
ESCTAB      DA    HOME_I,ADVANCE,BACKSP,LINEFEED,UPLINE,CLREOL,CLREOP_I
            DA    UPLINE,BACKSP,ADVANCE,LINEFEED

* GETLN1: read a line into INBUF through RDCHAR, echoing, with no prompt.
* (GETLN is inline: COUT the PROMPT, falling in.  GETLNZ: CROUT first.)
*   left arrow   rub out; with nothing to rub out, cancel the line
*   right arrow  take the character under the cursor
*   ctrl-X       cancel: backslash, return, prompt again
*   controls are stored but not echoed; past 240 characters each key rings
*   the bell; a 256th character cancels.
* Returns X = length, INBUF,X = CR.
GETLN1_I    LDX   #0
:next       JSR   RDCHAR_I
            LSR   MSLOT             ; each key shifts $07F8 right one bit
*                                     (text40.scroll.wide.001 answer 1)
            CMP   #CHR_BS
            BEQ   :back
            CMP   #CHR_CANCEL
            BEQ   :cancel
            CMP   #CHR_FWD
            BNE   :store
            JSR   CURCOL            ; the 80-column display: COL80
            TAY
            JSR   LOADCELL
            JSR   SCR2ASC
:store      STA   INBUF,X
            CMP   #CHR_CR
            BEQ   :done
            PHA
            AND   #$7F
            CMP   #$20
            PLA
            BCC   :quiet
            JSR   COUT
:quiet      CPX   #240
            BCC   :more
            JSR   BELL_I
:more       INX
            BNE   :next
:cancel     LDA   #"\"
            JSR   COUT
            JSR   CROUT_I
            JMP   GETLN
:back       CPX   #0
            BEQ   :cancel
            DEX
            JSR   COUT
            BRA   :next
:done       JMP   CROUT_I
