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

* MON: the Monitor.  Does not return.  At $FF69, so MONRUN is $FF70
* (CALL -144): the line already in the input buffer, as if just typed, then
* the '*' prompt (basic.corpus.025 answer 5); MONIDX and MODE are its own.
MON_I       CLD
MONPR       LDA   #"*"
            STA   PROMPT
            BRA   MONLINE
MONRUN      STZ   MONIDX
            STZ   MODE
MONITEM     LDX   #$1A              ; CXITEM (moncx.s): X = the command's
            JSR   HCALLX            ;   CMDTAB index, C = a number came first
            TXA
            BMI   MONBAD
            LDA   MODE
            JSR   MONGO             ; (the new mode is in MODE)
            LDY   MONIDX
            LDA   INBUF-1,Y
            CMP   #CHR_CR
            BNE   MONITEM
            BRA   MONPR
* The commands before CMDCXN (moncx.s CMDCHARS) are handled in the internal
* ROM (monc3.s CXCMD, which takes MODE and stores the new one itself); C
* passes through: the test keeps it for the handlers.  The others: A = MODE.
MONGO       PHP
            CPX   #CMDCXN*2
            BCS   MONTAB
            PLP
            TXA
            TAY
            LDX   #$12              ; CXCMD: on into HCALLX
* OpenII: MONGO and HCALLX here, so GETHEX falls on $FFA7.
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
* GETHEX ($FFA7): hex digits at INBUF,Y into A2, the last four counting (the
* Monitor's own reader, MGETNUM0); A2 is $0000 when there are none.  Returns
* Y one past the character it stopped at, X = $01 if there was a digit,
* else $00 (basic.corpus.032 answer 2).  A and the flags: by-products.
GETHEX      LDX   #$26              ; MGETNUM0 (cxcall.s): C = a digit came
            JSR   HCALLX
            INY
            LDA   #0
            ROL
            TAX
            RTS
MONLINE     JSR   CROUT_I           ; also at column 0: a blank row after
*                                     each line (basic.hgr.cursor.001 answer 3)
            JSR   GETLN
            BRA   MONRUN
MONBAD      JSR   BELL_I
            BRA   MONPR
* The handlers in CMDTAB leave no mode (M_NONE): it is cleared before they
* run, and they get it in Y as well.  They are entered by a jump and return
* to MONITEM, so G's target runs with S 4 below MONRUN's entry (two return
* addresses: basic.corpus.025 answer 5, FIREORGN's $F6 and $F2).
MONTAB      PLP
            TAY
            STZ   MODE
            JMP   (CMDTAB-CMDCXN-CMDCXN,X)
            ERR   M_NONE

*@unit
* A2TOA1: open A2: it becomes the last-opened (A1) and next-changeable (A3).
A2TOA1      LDA   A2L
            STA   A1L
            STA   A3L
            LDA   A2H
            STA   A1H
            STA   A3H
            RTS

* ---- handlers: in A and Y = MODE as it was (MODE itself is M_NONE by now),
* C = a number preceded the command; those in CMDTAB that return come back
* to MONITEM -------------------------------------------------------------------

*@unit
CMD_GO
            BCC   :go
            JSR   A2TOA1
:go         JSR   GOCALL
            JMP   IOSAVE_I
*@unit
* OpenII: GOCALL a unit of its own (CMD_GO's 17 bytes split, for packing).
GOCALL      JSR   IOREST_I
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
CMDHC       JMP   HCALLX
* S: the search, SRCHC (search.s), through HCALLX: it takes Y (the mode)
* and C.
CMD_SRCH    LDX   #$1E
            BRA   CMDHC

*@unit
* INSLEN ($F88E): the opcode decoder in insds.s, through HCALLX; Y = 0 on
* return (monitor.f88e.insds.001).
* $F893 (INSRTS) is called by three Tangled Tales data disks, which use
* nothing it returns: any routine there that returns serves them
* (basic.corpus.019 answer 3).  It is an RTS, which INSLEN steps over as
* the operand of a BIT ($6060, in RAM: read and ignored).
INSLEN_I    STA   INSOP
            LDX   #$0E
            DB    $2C               ; BIT abs: the next two bytes
INSRTS      RTS                     ; $F893
            DB    $60
            JMP   HCALLX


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
* XHEX: PRBYTE the same way (A as two hex digits; keeps X and Y).
XHEX        STA   SETSLOTCX
            JSR   PRBYTE_I
            JMP   XINTCX

*@unit
* XPRXD: PRXDASH (io.s) the same way, the pair at $00,X; XCRXD: a carriage
* return first (XCOUT's, as CROUT's).  Clobber A, X.
XCRXD       LDA   #CHR_CR
            JSR   XCOUT
XPRXD       STA   SETSLOTCX
            JSR   PRXDASH
            JMP   XINTCX

*@unit
* XLDA1, XSTA3: the byte at A1, and A stored at A3, for code in the internal
* ROM, with the slot ROMs in, so that $C100-$CFFF are the slots' as the
* Monitor's user sees them.  Keep A (XLDA1: the byte, flags from it).
* XLDA1 leaves Y = 0 (its callers, the examine and search commands, keep
* nothing there); XLDA1Y: the byte at (A1L),Y, for S (search.s).
XLDA1       LDY   #$00
XLDA1Y      STA   SETSLOTCX
            LDA   (A1L),Y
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
* W and R: A1..A2 to and from cassette ("300.303W": A1 from the dot, A2 the
* number before the letter, as for M and V), through WRITE and READ's work
* (CASSGO, READ.s; READ says ERR on a bad check).  The rest of the line goes
* on.  Called as the reference's Monitor calls them: X = 1 after a number,
* 0 with none, and C set (monitor.cassette.cmd.001 answers 1, 3, 5).
CMD_WRITE   LDX   #$1C              ; CASSW
            DB    $2C               ; (skips the LDX: BIT $20A2, RAM)
CMD_READ    LDX   #$20              ; CASSR
            LDA   #$00              ; the lead count, CASSGO's Y: 1 after a
            ROL                     ;   number, 0 with none
            TAY
            SEC
            JMP   CASSGO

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
            PLA                     ; MONITEM's call
            PLA
            JMP   MON_I

*@unit
* CMDTAB: by CMDCHARS (moncx.s) from CMDCXN on: G M V ctrl-Y ctrl-B ctrl-C
* L S W R !
* (M V ctrl-Y ctrl-B ctrl-C straight to MOVE, VERIFY, the user vector and
* BASIC's cold and warm starts, which reset the stack.)
CMDTAB      DA    CMD_GO,MOVE_I,VERIFY_I,USRADR,BASIC_COLD,BASIC_WARM
            DA    CMD_LIST,CMD_SRCH,CMD_WRITE,CMD_READ,CMD_MINI
            ERR   *-CMDTAB-CMDCOUNT-CMDCOUNT+CMDCXN+CMDCXN  ; one entry a character from CMDCXN


*@unit
* FB93RET ($FB93, MON_FB93): the measured part of the reference's $FB93
* (basic.corpus.034 answer 1): it returns with X, Y and S kept, C set and
* V clear, D and I kept, and touches nothing else.  PARTIAL, by the owner's
* ruling of 2026-12-16: on the reference A (with N and Z) is a function of
* A, X and D whose values the lab withheld; here A, N and Z stay as they
* came in.  ZAXXON_128K_hr calls it once and ignores the result (answer 4).
FB93RET     SEC
            CLV
            RTS
