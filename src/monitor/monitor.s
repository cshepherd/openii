*==============================================================================
* monitor.s -- the Monitor's command loop.
*
* Original OpenII code.  Command syntax is the user-visible one described in
* the Apple IIe Reference Manual (1982) ch. 5 and the Technical Reference
* Manual (1987) ch. 3: see docs/sources.md.
*
* A line holds any number of commands.  Hex digits (the last four count) are
* parsed into A2; the character after them selects a handler, which is
* called with A = MODE and C = "a number came before me", and returns the
* new MODE in A.
*
*   addr           examine: "AAAA- XX"; addr becomes the last-opened (A1)
*                  and next-changeable (A3) location
*   addr.addr      dump from the opened location through the second address,
*                  at most eight bytes a line, lines after the first starting
*                  at multiples of eight
*   RETURN alone   dump on to the next multiple of eight
*   addr:vv vv     store from addr; ":vv" stores at the next-changeable
*   dest<s.eM / V  move / verify
*   addrG, G       JSR with the saved registers; RTS comes back here
*   I, N           inverse / normal output
*   v+v, v-v       one-byte hex arithmetic: "=XX"
*   ctrl-E         saved registers; then ":vv" changes them from A on
*   n ctrl-P/K     output / input to slot n (0: screen / keyboard)
*   ctrl-Y         JSR to the user vector at $3F8
*   ctrl-B/ctrl-C  BASIC cold / warm entry
*   A1.A2S         search A1..A2 for the two bytes in A4 (V<A1.A2S)
*   L, W, R        list; write, read cassette
*   !              the mini-assembler, a line at a time until an empty line
*                  (miniasm.s, monitor.miniasm.001)
* Anything else rings the bell and abandons the rest of the line.
*==============================================================================

M_NONE      EQU   0
M_DOT       EQU   1
M_COLON     EQU   2
M_PLUS      EQU   3
M_MINUS     EQU   4
M_LT        EQU   5
M_LTDOT     EQU   6
M_DOTOPEN   EQU   7                 ; "300." : A1 opened, shown at the line's end

* MON: the Monitor.  Does not return.
MON_I       CLD
            LDA   #"*"
            STA   PROMPT
MONLINE     JSR   CROUT_I           ; also at column 0: a blank row after
*                                     each line (basic.hgr.cursor.001 answer 3)
            JSR   GETLN
            STZ   MONIDX
            STZ   MODE
MONITEM     LDX   #$1A              ; CXITEM (moncx.s): X = the command's
            JSR   HCALLX            ;   CMDTAB index, C = a number came first
            TXA
            BMI   :bad
            LDA   MODE
            JSR   :go
            STA   MODE
            LDY   MONIDX
            LDA   INBUF-1,Y
            CMP   #CHR_CR
            BNE   MONITEM
            BRA   MONLINE
:bad        JSR   BELL_I
            BRA   MONLINE
:go         JMP   (CMDTAB,X)

*@unit
* A2TOA1: open A2: it becomes the last-opened (A1) and next-changeable (A3).
A2TOA1      LDA   A2L
            STA   A1L
            STA   A3L
            LDA   A2H
            STA   A1H
            STA   A3H
            RTS

* ---- handlers: in A = MODE, C = a number preceded the command -------------

*@unit
* CMDCX: the handlers in the internal ROM (moncx.s CXCMD), for CMDTAB index
* X; A = MODE and C pass through, the new mode comes back in A.
CMDCX       TXA
            TAY
            LDX   #$12
            JSR   HCALLX
            LDA   MODE
            RTS

*@unit
CMD_GO
            BCC   :go
            JSR   A2TOA1
:go         JSR   :call
            JSR   IOSAVE_I
            LDA   #M_NONE
            RTS
:call       JSR   IOREST_I
            JMP   (A1L)

*@unit
* CMD_LIST: L lists 20 instructions from the address typed, or after the
* last listed (PCL/PCH, monitor.list.disasm.001 answer 4); disasm.s.
CMD_LIST
            BCC   :cont
            LDA   A2L
            STA   PCL
            LDA   A2H
            STA   PCH
:cont       LDX   #$10
CMDHC       JSR   HCALLX
            LDA   #M_NONE
            RTS
* S: the search, SRCHC (search.s), through HCALLX: it reads MODE and C.
CMD_SRCH    LDX   #$20
            BRA   CMDHC

*@unit
* INSLEN ($F88E): the opcode decoder in insds.s, through HCALLX; Y = 0 on
* return (monitor.f88e.insds.001).
INSLEN_I    STA   INSOP
            LDX   #$0E
            JMP   HCALLX

*@unit
* HCALLX: call internal-ROM routine X (an even index into CXTAB, cxcall.s)
* with the internal $C100-$CFFF ROM switched in, then put INTCXROM back as
* the caller had it (TRM87 Table 4-7: RDCXROM bit 7, SETINTCX, SETSLOTCX).
* Here, not with BASIC, because the Monitor's L and $F88E use it and must
* work with $D000-$F7FF replaced (reset.f8only.001).  Clobbers A; C and X,
* Y come back as the routine left them.
HCALLX      LDA   RDCXROM
            PHA
            STA   SETINTCX
            JSR   CXGO
            PLA
            BMI   :keep
            STA   SETSLOTCX
:keep       RTS

*@unit
* XNEWOUT: for code in the internal ROM, a carriage return through XCOUT
* unless the cursor is already at the left.
XNEWOUT     JSR   CURCOL
            BEQ   XCOUTX
            LDA   #CHR_CR
* XCOUT: COUT for code in the internal $C100-$CFFF ROM: the slot ROMs back
* in for the call, the internal ROM again after (HCALLX restores the
* caller's setting at the end).
XCOUT       STA   SETSLOTCX
            JSR   COUT
            STA   SETINTCX
XCOUTX      RTS

*@unit
* XSPC: X spaces, through XCOUT, for code in the internal ROM (L, '!');
* keeps Y.  In this ROM for room.
XSPC        LDA   #$A0
            JSR   XCOUT
            DEX
            BNE   XSPC
            RTS

*@unit
* MSKIP: Y past spaces in INBUF; A = the character there.  For '!'
* (miniasm.s), in this ROM for room.
MSKIP       LDA   INBUF,Y
            CMP   #CHR_SPACE
            BNE   :r
            INY
            BRA   MSKIP
:r          RTS

*@unit
* XHEX: PRBYTE the same way (A as two hex digits; keeps X and Y).
XHEX        STA   SETSLOTCX
            JSR   PRBYTE_I
            STA   SETINTCX
            RTS

*@unit
* XPRXD: PRXDASH (io.s) the same way, the pair at $00,X; XCRXD: a carriage
* return first.  Clobber A, X.
XCRXD       STA   SETSLOTCX
            JSR   CROUT_I
            BRA   :pr
XPRXD       STA   SETSLOTCX
:pr         JSR   PRXDASH
            STA   SETINTCX
            RTS

*@unit
* XLDA1, XSTA3: the byte at A1, and A stored at A3, for code in the internal
* ROM, with the slot ROMs in, so that $C100-$CFFF are the slots' as the
* Monitor's user sees them.  Keep A (XLDA1: the byte, flags from it).
XLDA1       STA   SETSLOTCX
            LDA   (A1L)
            BRA   XINTCX
XSTA3       STA   SETSLOTCX
            STA   (A3L)
            BRA   XINTCX
* XLDPC: the byte at (PCL),Y the same way, for L (disasm.s); XLDPC0: Y = 0.
XLDPC0      LDY   #$00
XLDPC       STA   SETSLOTCX
            LDA   (PCL),Y
XINTCX      STA   SETINTCX
            RTS

*@unit
* (Each its own small unit: they fill the packer's small gaps.)
CMD_MOVE    JSR   MOVE_I
            LDA   #M_NONE
            RTS

*@unit
CMD_VERIFY  JSR   VERIFY_I
            LDA   #M_NONE
            RTS

*@unit
CMD_INV     JSR   SETINV
            LDA   #M_NONE
            RTS

*@unit
CMD_USER    JSR   USRADR
            LDA   #M_NONE
            RTS

*@unit
CMD_REGS    JSR   NEWOUT
            JSR   PRREGS
            LDA   #<SAVEA
            STA   A3L
            STZ   A3H
            BRA   CMDNONE

CMD_NORM    JSR   SETNORM
CMDNONE     LDA   #M_NONE
            RTS

*@unit
CMD_BASIC   JMP   BASIC_COLD

*@unit
CMD_CONT    JMP   BASIC_WARM

*@unit
* W and R: A1..A2 to and from cassette ("300.303W": A1 from the dot, A2 the
* number before the letter, as for M and V), through WRITE and READ's work
* (CASSGO, READ.s; READ says ERR on a bad check).  The rest of the line goes
* on.  Called as the reference's Monitor calls them: X = 1 after a number,
* 0 with none, and C set (monitor.cassette.cmd.001 answers 1, 3, 5).
CMD_WRITE   LDA   #$1C              ; CASSW
            BRA   CMDCASS
CMD_READ    LDA   #$1E              ; CASSR
CMDCASS     LDY   #$00              ; the lead count, X: 0 with no number
            BCC   :none
            INY                     ;   1 after one
:none       TAX
            SEC
            JSR   CASSGO
            LDA   #M_NONE
            RTS

*@unit
* XLDA1Y: the byte at (A1L),Y as XLDA1 reads A1's, for S (search.s).
XLDA1Y      STA   SETSLOTCX
            LDA   (A1L),Y
            STA   SETINTCX
            RTS

*@unit
* !: the mini-assembler (monitor.miniasm.001): a prompt '!' and a line at
* a time to MINIC (miniasm.s) through HCALLX, until an empty line; then the
* Monitor again, its prompt after a CR (answers 1, 6).
CMD_MINI    LDA   #"!"
            STA   PROMPT
:line       JSR   GETLNZ
            LDX   #$24
            JSR   HCALLX
            BCC   :line
            PLA
            PLA
            JMP   MON_I

*@unit
CMDTAB      DA    CMDCX,CMDCX       ; RETURN, space   } in moncx.s,
            DA    CMDCX,CMDCX,CMDCX,CMDCX,CMDCX  ; . : + - <  } through CMDCX
            DA    CMD_GO,CMD_MOVE,CMD_VERIFY,CMD_INV,CMD_NORM
            DA    CMD_REGS,CMDCX,CMDCX,CMD_USER,CMD_BASIC,CMD_CONT  ; ctrl-P, K: CXPRIN
            DA    CMD_LIST,CMD_SRCH,CMD_WRITE,CMD_READ,CMD_MINI  ; L S W R !
            ERR   *-CMDTAB-46       ; CMDTAB must have CMDCOUNT entries

