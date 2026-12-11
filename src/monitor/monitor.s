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
*   L S W R !      documented, not implemented: says so, abandons the line
* Anything else rings the bell and abandons the rest of the line.
*==============================================================================

M_NONE      EQU   0
M_DOT       EQU   1
M_COLON     EQU   2
M_PLUS      EQU   3
M_MINUS     EQU   4
M_LT        EQU   5
M_LTDOT     EQU   6

* MON: the Monitor.  Does not return.
MON_I       CLD
            LDA   #"*"
            STA   PROMPT
MONLINE     JSR   NEWOUT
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
* OLDRST: normal video, text window (cursor at the bottom), default hooks,
* a bell and a carriage return, then the Monitor (monitor.oldrst.entry.001).
OLDRST_I    JSR   INITIO
            JSR   BELL_I
            JSR   CROUT_I
            JMP   MON_I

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
            JSR   HCALLX
            LDA   #M_NONE
            RTS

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
* XCOUT: COUT for code in the internal $C100-$CFFF ROM: the slot ROMs back
* in for the call, the internal ROM again after (HCALLX restores the
* caller's setting at the end).
XCOUT       STA   SETSLOTCX
            JSR   COUT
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
CMD_MOVE    JSR   MOVE_I
            LDA   #M_NONE
            RTS

CMD_VERIFY  JSR   VERIFY_I
            LDA   #M_NONE
            RTS

CMD_INV     JSR   SETINV
            LDA   #M_NONE
            RTS

CMD_NORM    JSR   SETNORM
            LDA   #M_NONE
            RTS

*@unit
CMD_REGS    JSR   NEWOUT
            JSR   PRREGS
            LDA   #<SAVEA
            STA   A3L
            STZ   A3H
            LDA   #M_NONE
            RTS

*@unit
CMD_PR      JSR   SLOTHOOK
            STA   CSWL
            STY   CSWH
            BCC   :done
            JSR   SETVID
:done       LDA   #M_NONE
            RTS

CMD_IN      JSR   SLOTHOOK
            STA   KSWL
            STY   KSWH
            BCC   :done
            JSR   SETKBD_I
:done       LDA   #M_NONE
            RTS

*@unit
* SLOTHOOK: slot n (the number's low three bits; none means 0) -> A/Y =
* $Cn00, and C=1 when n is 0 (the caller then installs the built-in hook).
SLOTHOOK    LDY   #0
            BCC   :have
            LDA   A2L
            AND   #$07
            TAY
:have       TYA
            BEQ   :zero
            ORA   #$C0
            TAY
            LDA   #0
            CLC
            RTS
:zero       SEC
            RTS

*@unit
CMD_USER    JSR   USRADR
            LDA   #M_NONE
            RTS

CMD_BASIC   JMP   BASIC_COLD

CMD_CONT    JMP   BASIC_WARM

*@unit
* Documented commands not implemented yet: say so, abandon the line.
CMD_TODO    JSR   NEWOUT
            LDX   #MSG_TODO-MSGS
            JSR   PUTMSG
            JSR   BELL_I
            PLA
            PLA
            JMP   MONLINE

*@unit
CMDTAB      DA    CMDCX,CMDCX       ; RETURN, space   } in moncx.s,
            DA    CMDCX,CMDCX,CMDCX,CMDCX,CMDCX  ; . : + - <  } through CMDCX
            DA    CMD_GO,CMD_MOVE,CMD_VERIFY,CMD_INV,CMD_NORM
            DA    CMD_REGS,CMD_PR,CMD_IN,CMD_USER,CMD_BASIC,CMD_CONT
            DA    CMD_LIST,CMD_TODO,CMD_TODO,CMD_TODO,CMD_TODO
            ERR   *-CMDTAB-46       ; CMDTAB must have CMDCOUNT entries

