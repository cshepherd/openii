*==============================================================================
* io.s -- hooks, hex and blank output, keyboard, escape sequences, line
* input, register save/restore, block move and verify.
*
* Original OpenII code, written to the Apple IIe Reference Manual (1982) and
* Technical Reference Manual (1987) descriptions: see docs/sources.md.
* Register/flag contracts are pending reference measurement.
*==============================================================================

*@unit
* OUTPORTX, PORTY: OUTPORT ($FE95) and $FE8B go on here, the slot in Y
* (HCALLX takes A).  XOUT and XINP (text80.s) set the hook in the internal
* ROM, where there is room for what slot 0 means with the 80-column
* firmware on: PR#0 leaves 80 columns, IN#0 keeps the firmware's input.
* They set the hook and leave X = its address and Y its low byte; A and
* the flags are set here (HCALLX takes both).
OUTPORTX    TAY
            LDX   #$2A              ; XOUT
PORTY       JSR   HCALLX
            LDA   $01,X             ; the hook's high byte
            BIT   OUTZ              ; a $00 (MON_FE98.s): Z set, N and V
            RTS                     ;   clear, C kept (the measured returns)

*@unit
* OUTSW: $FE9E's and $FEA1's tail (MON_FEA1.s), the flags already set by
* their read of $C015: the hook at X := Y, A; then a write of $C007 and,
* unless that read's bit 7 (N) says INTCXROM was on, one of $C006
* (open.differences.004 answer 3).  Stores leave the flags alone.
OUTSW       STY   $00,X
            STA   $01,X
            STA   SETINTCX
            BMI   :in
            STA   SETSLOTCX
:in         RTS

*@unit
* BELL: a bell character (ctrl-G) through COUT.
BELL_I      LDA   #CHR_BELL
            JMP   COUT


*@unit
* OUTF (HCALLX $0A: COUT1's, Y = the character) and OUTFA (FOUT80's, A =
* the character): the 80-column firmware's output of one character, with
* the screen holes written in the reference's order (open.differences.003
* answer 3): the character to $067B, the row to $05FB, the column in;
* then for a printed one PUTF (text80.s: $057B, the cell, $057B again, and
* on a wrap the line's end), for a control its action and then $057B and $05FB
* (OUT80A, text80.s); RD80VID read, and on the 80-column display CH left 0;
* $04FB with b3 clear; CH to $047B.  Returns C and V as the character's
* action left them, N and Z from CH; clobbers A, X and Y (ctrl-] through the firmware
* stores CV at $2A, CLREOL's Y: OpenII's, not measured).
OUTF        TYA
OUTFA       STA   R80A
            TAX
            JSR   ROWCV
            JSR   COLIN80           ; WRAP80's choice, internal ROM visible
            STA   CH
            TXA
            JSR   OUT80A
            LDA   RD80VID           ; (a load: C and V stay as OUT80A left them)
            BPL   :keep
            STZ   CH
:keep       LDA   #$08              ; b3 of $04FB off: $FF becomes $F7, an
            TRB   M80               ;   active $01 stays (text80.basicout
            LDA   CH                ;   .entry.001 answer 3)
            STA   CHSEEN
            RTS

*@unit
* HOLES: COL80 ($057B) := CH, then ROWCV: the 80-column firmware's column
* and row out (WRAP80, XOUT), and the Monitor's key wait below.
* ROWCV: ROW80 ($05FB) := CV, for SCROLL on the 80-column display (which
* SCROLL, in its room at $FC70, tests itself).  Preserves A, X and C;
* clobbers Y.
HOLES       LDY   CH
            STY   COL80
ROWCV       LDY   CV
            STY   ROW80
            RTS

*@unit
* CLRCOL: the column CLREOL and CLREOP clear from.  On the 80-column
* display ROW80 ($05FB) takes CV (text80.window.002 answer 6), and a CH
* that is no longer what the firmware left there (HTAB, POKE 36) is the
* column, and COL80 takes it (text80.window.001 answers 4, 5: HTAB 5 then
* CLREOL clears from column 4 and leaves both at 4); else it is CURCOL's.
* Preserves X; clobbers Y.
CLRCOL      BIT   RD80VID
            BPL   CURCOL
            JSR   ROWCV
            LDA   CH
            CMP   CHSEEN
            BEQ   CURCOL
            STA   COL80
* CURCOL: the cursor's column: COL80 on the 80-column display, where CH is
* left 0 (text80.cursor.001), else CH.  Flags from A.  Preserves X, Y.
CURCOL      BIT   RD80VID
            BMI   :wide
            LDA   CH
            RTS
:wide       LDA   COL80
            RTS

*@unit
* PRNTAX ($F941): A then X as four hex digits: exactly the seven bytes
* before PRBLNK.  (PRNTYX is inline: TYA, falling in.)
PRNTAX_I    JSR   PRBYTE_I
            TXA
            JMP   PRBYTE_I

*@unit
* COUTW: COUT1's way on the 80-column display (below).  The unit is laid
* around five entries: PRBYTE, PRHEX, COUT, COUT1 and COUTZ.
COUTW       PHA
            TAY                     ; (HCALLX takes A)
            LDX   #$0A              ; OUTF (above)
            JSR   HCALLX
            BRA   COUTX
* PRBYTE ($FDDA): A as two hex digits through COUT.  Clobbers A.
PRBYTE_I    PHA
            LSR
            LSR
            LSR
            LSR
            JSR   PRHEX_I
            PLA
* PRHEX ($FDE3): the low nibble of A as one hex digit through COUT.
* Clobbers A.
PRHEX_I     AND   #$0F
            ORA   #$B0
            CMP   #$BA
            BCC   COUT_I
            ADC   #$06
* COUT ($FDED): A through the output hook CSW.  The three routines are
* the 22 bytes from $FDDA to COUT1.
COUT_I      JMP   (CSWL)
* COUT1: the default output hook.  Saves Y in YSAV1 ($35).  Preserves X,
* Y; A too, except that $A0-$FF come back masked by INVFLG, as they went
* to the screen ($C1 under INVERSE returns $01).  monitor.cout1.print.001
* answers 2, 3.  N and Z come from Y (it is reloaded last), C as the
* character's path left it: clear for a printed one or a return, set for
* the bell (monitor.prhex.entry.001, .prntyx, .crout1, .bell, .prerr).
* COUTZ ($FDF6) is the same without the mask: A goes to the screen and
* comes back as given (basic.corpus.019 answer 6; David's Midnight Magic).
* RD80VID is read first, as the reference reads it in every call
* (monitor.prhex.entry.001, .bell.entry.001; open.differences.003 answer
* 3).  On the 80-column display the character goes to the firmware's
* output in the internal ROM (OUTF, above), unmasked, and comes back as
* given.  On the 40-column one the store reads nothing more (PUTRAW), so
* a character costs one read of $C01F, as measured.  COUTZ is the same
* with C clear: no mask.
* The two run on from COUT, each on its own address; COUT1's six bytes take
* the cycles its jump there took (the reset's bell is timed through it).
COUT1_I     SEC
            STY   YSAV1
            PHX
            BRA   COUTB
            ERR   *-COUT1_I-6
COUTZ       CLC
            STY   YSAV1
            PHX
COUTB       BIT   RD80VID           ; (keeps C)
            BMI   COUTW
            BCC   COUTP
            CMP   #$A0
            BCC   COUTP
            AND   INVFLG            ; never $80-$9F after the mask
COUTP       PHA
            JSR   STOADV
COUTX       PLA
            PLX
            LDY   YSAV1
            RTS

*@unit
* PRBL2: X blanks through COUT; X = 0 gives 256.  (PRBLNK is inline: X = 3.)
* PRBL2C ($F94C): the character in A, then X-1 blanks (basic.corpus.036
* answer 8).
PRBL2_I     LDA   #CHR_SPACE
PRBL2C      JSR   COUT
            LDA   #CHR_SPACE        ; (A on return, whatever was printed)
            DEX
            BNE   PRBL2C
            RTS

*@unit
* PRERR: "ERR" and the bell.  Preserves X, Y (monitor.prerr.entry.001).
PRERR_I     PHX
            PHY
            LDY   #MSG_ERR-MSGS
            JSR   PUTMSG
            PLY
            PLX
            JMP   BELL_I

*@unit
* PUTMSG: COUT the zero-terminated message at MSGS+Y (moncx.s XPUTMSG).
PUTMSG      LDX   #$14
            DB    $2C               ; BIT $16A2 skips PRREGS selection
* PRREGS: the BRK report's registers, "A=.. X=.. Y=.. P=.. S=.." from the
* register save area, and A3 := that area (monmsg.s XREGS).
PRREGS      LDX   #$16
            JMP   HCALLX

*@unit
* PRA1DASH / PRPCDASH: A1 / the saved break address (PCL/PCH) as four hex
* digits and a dash; PRXDASH: the pair at $00,X (low first).  Clobber A, X.
PRPCDASH    LDX   #PCL
            DB    $2C               ; (skips the LDX: BIT $3CA2, RAM)
PRA1DASH    LDX   #A1L
PRXDASH     LDA   $01,X
            JSR   PRBYTE_I
            LDA   $00,X
            JSR   PRBYTE_I
            LDA   #"-"
            JMP   COUT

* (IOSAVE, $FF4A, is inline: src/entries/IOSAVE.s.)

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
* NXTA4 ($FCB4): A4 := A4 + 1, then NXTA1 (basic.corpus.020 answer 4).
* NXTA1 ($FCBA): C := (A1 >= A2), then A1 := A1 + 1.  Both preserve X, Y.
NXTA4       INC   A4L
            BNE   NXTA1
            INC   A4H
NXTA1       LDA   A1L
            CMP   A2L
            LDA   A1H
            SBC   A2H
            INC   A1L
            BNE   :done
            INC   A1H
:done       RTS

*@unit
* MOVE: copy A1..A2 inclusive to A4, ascending (so a destination inside the
* source replicates a pattern, as documented).  Leaves A1 = A2+1 and A4 past
* the copy.  NXTA4 steps A4 on the way into NXTA1: 53 cycles a byte against
* the reference's 54 (basic.disks.timing.001 answer 3).
MOVE_I      LDA   (A1L)
            STA   (A4L)
            JSR   NXTA4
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
            JSR   PRBYSP            ; (VERIFY fills the bytes to $FE5E)
            LDA   #"("
            JSR   COUT
            LDA   (A4L)
            JSR   PRBYTE_I
            LDA   #")"
            JSR   COUT
            LDX   A1L               ; X: the last difference's low byte
:same       JSR   NXTA4             ;   (monitor.verify.x.001 answer 2)
            BCC   VERIFY_I
            RTS

*@unit
PRBYSP      JSR   PRBYTE_I          ; VERIFY's: a byte in hex, then a space
            LDA   #CHR_SPACE
            JMP   COUT

*@unit
* RDKEY: one key through the input hook, entered with A = the main-memory
* byte at (BASL),CH and Y = CH.  In 40 columns that byte is the cell under
* the cursor, and RDKEY shows the cursor first, the cell in its flashing
* form; putting it back is the hook's job (monitor.rdkey.dispatch.001).  On
* the 80-column display it draws nothing (text80.cursor.002 answer 2).
* $FD10 (RDKEYH) is the hook alone, A, X and Y as given.
* The unit is laid around the two entries: RDKEY's four bytes at $FD0C,
* then the hook's jump at $FD10; the cursor's code is before them.
RDKSHOW     LDA   (BASL),Y
            BIT   RD80VID
            BMI   RDKEYH
            PHA
            AND   #$3F
            ORA   #$40
            STA   (BASL),Y
            PLA
            BRA   RDKEYH
RDKEY_I     LDY   CH
            BRA   RDKSHOW
RDKEYH      JMP   (KSWL)

*@unit
* KEYIN: the default input hook.  Entered from RDKEY with the cursor shown
* and A = the character under it; stirs RNDL/RNDH while it waits, puts A
* back at CH, clears the strobe, returns the key in A with bit 7 set.
* Preserves X.  Clobbers Y.
KEYIN_I     PHA                     ; the cell's character
:on         JSR   KEYWAITF          ; the cursor: the cell alternates between
            BCS   KEYGOT            ;   $FF and A, about four times a second
*                                       (monitor.keyin.key.001 answers 2, 3)
            PLA
            PHA
            JSR   KEYWAIT
            BCC   :on
* KEYGOT: also the end of text80.s's key wait.
KEYGOT      PLA                     ; A stays in the cell; Y = CH
            LDY   CH
            JSR   STORECELL
            LDA   KBD
            BIT   KBDSTRB
            RTS

*@unit
* KEYWAIT: A into the cell at CH, then wait for a key (C=1) or for 64
* carries out of RNDL, about a quarter of a second (C=0).  Stirs RNDL/RNDH.
* KEYWAITF: the same with $FF, the cursor's block (KEYIN is then the 26
* bytes from $FD1B to RDCHAR).
KEYWAITF    BIT   RD80VID
            BPL   KEYOWN
            BIT   RDC3ROM           ; (OpenII: a card's ROM at $C300 is not
            BPL   KEYWIDE           ;   the firmware: the cursor stays here)
* While it waits here the cursor's column and row go to $057B and $05FB,
* unless one of b7, b6, b4, b2 and b1 of $04FB is set: written with $00,
* $01, $08, $09 and $20 there, not with $FF (a cold start) or $02, $04, $10,
* $3F, $40, $7F, $80, $F7, $FE; the output does not write them, and $047B is
* never written (text80.column.001 answer 3; which bits count is OpenII's
* reading of those fifteen values).
KEYOWN      LDA   #$D6
            BIT   M80
            BNE   :own
            JSR   HOLES
:own        LDA   #$FF
KEYWAIT     LDY   CH                ; (40 columns only: the cell is main
            STA   (BASL),Y          ;   memory's)
KEYPOLL     LDY   #64               ; (text80.s: the wait alone)
:wait       INC   RNDL
            BNE   :poll
            INC   RNDH
            DEY
            BEQ   :half
:poll       LDA   KBD
            BPL   :wait
:half       CPY   #1                ; C: a key (Y is 1 to 64), clear at the
            RTS                     ;   end of the count (0)
* KEYWIDE: KEYIN on the 80-column display is the firmware's (KIN80,
* text80.s): its cursor is in the cell the firmware's column names, which
* this code cannot reach by CH.  KEYIN's return address goes; the cell's
* character, pushed by KEYIN, is the A that WRAP80 finds on the stack.
KEYWIDE     PLA
            PLA
            LDA   #F_KEYIN
            JMP   C3WRAP

*@unit
* UPCASE: a-z (bit 7 set) to A-Z.  Other codes unchanged.
UPCASE      CMP   #$E1
            BCC   :done
            CMP   #$FB
            BCS   :done
            AND   #$DF
:done       RTS

*@unit
* RDCHAR: a key through RDKEY with escape sequences acted on, not returned.
* ESC @ A B C D E F act once; ESC I J K M stay in escape mode until another
* key, which ends it and is discarded.  X is kept across escape mode:
* GETLN's buffer index (monitor.getln.edit.001 answer 2, ESC K Return then
* Ctrl-U stores from index 0; ESCKEY's table search changes X).
* One escape code hands a key back: the 80-column firmware's ESC ctrl-Q
* ends with A = ctrl-X, which cancels GETLN's line (backslash, return, the
* prompt again: text80.quit.001 answer 1).  No other code ends with it.
* Each call first shifts $07F8 right one bit, before the input hook is
* entered (open.differences.007 answer 1; RDKEY alone does not).  After
* an escape sequence the next key is read without a second shift: once a
* call, as measured with keys alone (escape sequences are not measured).
RDCHAR_I    LSR   MSLOT
:key        JSR   RDKEY
            CMP   #CHR_ESC
            BNE   :done
:esc        PHX
            JSR   ESCKEY
            PLX                     ; (C, escape mode on, survives)
            BCS   :esc
            CMP   #CHR_CANCEL
            BNE   :key
:done       CLV                     ; V clear (monitor.rdchar.entry.001)
            RTS


*@unit
* GETLN1: read a line into INBUF through RDCHAR, echoing, with no prompt.
* Every key is stored first; all but Return are then echoed through COUT,
* controls included, and acted on (monitor.fd75.getln.001 answers 4-6;
* GETLN and GETLN1 alike, monitor.getln.edit.001 answer 2):
*   left arrow   echoed, back one, below the starting index too; from index
*                0 it cancels: return, prompt again, no backslash
*   right arrow  the screen byte under the cursor, as it is (getln.pick.001)
*   ctrl-X       echoed, then backslash, return, prompt again from index 0
*   a bell after each character stored at $F8 or above; the 256th cancels.
* Return clears the rest of the row (answer 4) and ends the line: X at it,
* A = $8D, Y = the cleared row's end (the window's width in 40 columns), and
* the flags as the carriage return's output left them: N and Z from Y and C
* set after a scroll on the 40-column display, N and Z from A ($8D) under
* the 80-column firmware (monitor.getln.edit.001 answer 3;
* open.differences.001 answer 2).
* The unit runs from GETLNZ at $FD67 to past NEWOUT, laid around the
* entries inside it: GETLNX at $FD75, CROUT1 at $FD8B and CROUT at $FD8E.
* GLWAIT ($FD5C, CALL -676): the bell, then a line read as GETLN goes on
* after a key: into the buffer from X + 1, no prompt (basic.corpus.036
* answer 7).  Programs wait for Return with it.
GLWAIT      JSR   BELL_I
            BRA   GLMORE
* NEWOUT: start a fresh output line unless the cursor is already at the left.
NEWOUT      JSR   CURCOL
            BNE   CROUT_I
            RTS
* GETLNZ ($FD67): a return, then GETLN.  GETLN ($FD6A): COUT the prompt,
* then GETLN1 ($FD6F).
GETLNZ_I    JSR   CROUT_I
GETLN_I     LDA   PROMPT
            JSR   COUT
GETLN1_I    LDX   #$01              ; (through GLLEFT's test: X 0 at GETLNX)
GLLEFT      TXA                     ; left arrow: from index 0 it cancels,
            BEQ   GLREDO            ;   no backslash; else back one
            DEX
* GETLNX ($FD75): the same from buffer index X, with no prompt
* (monitor.fd75.getln.001).  Integer BASIC reads its lines here
* (reset.f8only.001 answer 7).
GETLNX      JSR   RDCHAR_I          ; (which shifts $07F8 for each key, before
*                                     the wait: text40.scroll.wide.001 answer
*                                     1, open.differences.007 answer 1)
GLKEY       CMP   #CHR_FWD          ; $FD78: with the first key in A
            BEQ   GLPICK
GLSTOR      STA   INBUF,X
            CMP   #CHR_CR
            BEQ   CROUT1_I          ; CR goes straight to the clear and return
            JSR   COUT              ; every other key is echoed, then acted on
            LDA   INBUF,X           ; (the hook need not keep A; here, so that
            BRA   GLREST            ;   CROUT1 stays on $FD8B)
* CROUT1 ($FD8B): blank to the end of the line, then CROUT.
CROUT1_I    JSR   CLREOL
* CROUT ($FD8E): a carriage return through COUT.
CROUT_I     LDA   #CHR_CR
            JMP   COUT
GLREST      CMP   #CHR_BS
            BEQ   GLLEFT
            CMP   #CHR_CANCEL
            BEQ   GLBSL
            CPX   #$F8
            BCC   GLMORE
            JSR   BELL_I
GLMORE      INX
            BNE   GETLNX
GLBSL       LDA   #"\"             ; ctrl-X, or the 256th character: cancel
            JSR   COUT
GLREDO      BRA   GETLNZ_I          ; a return, then the prompt again
* GLPICK: right arrow: the screen byte under the cursor, stored and echoed
* as it is, so each cell keeps its video (normal, inverse or flashing;
* monitor.getln.pick.001 answers 1-5; 80 columns: COL80's cell).
GLPICK      JSR   CURCOL
            TAY
            JSR   LOADCELL
            BRA   GLSTOR
