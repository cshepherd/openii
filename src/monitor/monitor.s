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
MONITEM     LDY   MONIDX
            JSR   MGETNUM
            PHP
            LDA   INBUF,Y
            INY
            STY   MONIDX
            JSR   UPCASE
            LDX   #CMDCOUNT-1
:find       CMP   CMDCHARS,X
            BEQ   :found
            DEX
            BPL   :find
            PLP
            JSR   BELL_I
            BRA   MONLINE
:found      TXA
            ASL
            TAX
            LDA   MODE
            PLP
            JSR   :go
            STA   MODE
            LDY   MONIDX
            LDA   INBUF-1,Y
            CMP   #CHR_CR
            BNE   MONITEM
            BRA   MONLINE
:go         JMP   (CMDTAB,X)

*@unit
* OLDRST: normal video, text window, default hooks, then the Monitor.
OLDRST_I    JSR   INITIO
            JMP   MON_I

*@unit
* MGETNUM: hex digits at INBUF,Y into A2 (the last four count).  C=1 if there
* was at least one.  Returns Y past them.  Clobbers A, X.
MGETNUM      LDX   #0
:digit      LDA   INBUF,Y
            JSR   UPCASE
            CMP   #$B0
            BCC   :end
            CMP   #$BA
            BCC   :dec
            CMP   #$C1
            BCC   :end
            CMP   #$C7
            BCS   :end
            SBC   #$B6
            BRA   :nibble
:dec        AND   #$0F
:nibble     CPX   #0
            BNE   :shift
            STZ   A2L
            STZ   A2H
:shift      ASL   A2L
            ROL   A2H
            ASL   A2L
            ROL   A2H
            ASL   A2L
            ROL   A2H
            ASL   A2L
            ROL   A2H
            ORA   A2L
            STA   A2L
            INX
            INY
            BRA   :digit
:end        CPX   #1
            RTS

*@unit
* A2TOA1: open A2: it becomes the last-opened (A1) and next-changeable (A3).
A2TOA1      LDA   A2L
            STA   A1L
            STA   A3L
            LDA   A2H
            STA   A1H
            STA   A3H
            RTS

*@unit
* OPENA2: open A2 and show it: "AAAA- XX" on a fresh line.
OPENA2      JSR   A2TOA1
            JSR   NEWOUT
            JSR   PRA1DASH
* PRBYTEA1: " XX", the byte at A1.
PRBYTEA1    LDA   #CHR_SPACE
            JSR   COUT
            LDA   (A1L)
            JMP   PRBYTE_I

*@unit
* DUMPTO: show A1+1 .. A2.  A line starts "AAAA-" at multiples of eight, and
* also when the dump starts with the cursor at the left (".addr", RETURN).
DUMPTO      LDA   A1L
            CMP   A2L
            LDA   A1H
            SBC   A2H
            BCS   :done
            INC   A1L
            BNE   :line
            INC   A1H
:line       JSR   CURCOL
            BEQ   :addr
            LDA   A1L
            AND   #$07
            BNE   :byte
:addr       JSR   NEWOUT
            JSR   PRA1DASH
:byte       JSR   PRBYTEA1
            BRA   DUMPTO
:done       LDA   A1L
            STA   A3L
            LDA   A1H
            STA   A3H
            RTS

* ---- handlers: in A = MODE, C = a number preceded the command -------------

*@unit
* RETURN and space end a number: what it means depends on the mode.
CMD_END
            BCS   :number
            CMP   #M_NONE
            BNE   :keep
            LDX   MONIDX            ; RETURN alone on the line: dump on
            CPX   #1
            BNE   :keep
            LDA   INBUF
            CMP   #CHR_CR
            BNE   :keep
            LDA   A1L
            CLC
            ADC   #1
            ORA   #$07
            STA   A2L
            LDA   A1H
            ADC   #0
            STA   A2H
            JSR   DUMPTO
            LDA   #M_NONE
:keep       RTS
:number     CMP   #M_DOT
            BEQ   :dump
            CMP   #M_COLON
            BEQ   :store
            CMP   #M_PLUS
            BEQ   :plus
            CMP   #M_MINUS
            BEQ   :minus
            JSR   OPENA2
            LDA   #M_NONE
            RTS
:dump       JSR   DUMPTO
            LDA   #M_NONE
            RTS
:store      LDA   A2L
            STA   (A3L)
            INC   A3L
            BNE   :stored
            INC   A3H
:stored     LDA   #M_COLON
            RTS
:plus       LDA   A1L
            CLC
            ADC   A2L
            BRA   PRSUM
:minus      LDA   A1L
            SEC
            SBC   A2L
PRSUM       PHA
            JSR   NEWOUT
            LDA   #"="
            JSR   COUT
            PLA
            JSR   PRBYTE_I
            LDA   #M_NONE
            RTS

*@unit
CMD_DOT
            BCC   :mode
            CMP   #M_LT
            BEQ   :source
            JSR   OPENA2
:mode       LDA   #M_DOT
            RTS
:source     JSR   A2TOA1
            LDA   #M_LTDOT
            RTS

CMD_COLON
            BCC   :mode
            JSR   A2TOA1
:mode       LDA   #M_COLON
            RTS

CMD_PLUS
            BCC   :mode
            JSR   A2TOA1
:mode       LDA   #M_PLUS
            RTS

CMD_MINUS
            BCC   :mode
            JSR   A2TOA1
:mode       LDA   #M_MINUS
            RTS

CMD_LT
            BCC   :mode
            LDA   A2L
            STA   A4L
            LDA   A2H
            STA   A4H
:mode       LDA   #M_LT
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
            JSR   SETVID_I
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
CMDCHARS    DB    CHR_CR,CHR_SPACE
            ASC   ".:+-<GMVIN"
            DB    $85,$90,$8B,$99,$82,$83        ; ctrl-E P K Y B C
            ASC   "LSWR!"
CMDCOUNT    EQU   23
CMDTAB      DA    CMD_END,CMD_END
            DA    CMD_DOT,CMD_COLON,CMD_PLUS,CMD_MINUS,CMD_LT
            DA    CMD_GO,CMD_MOVE,CMD_VERIFY,CMD_INV,CMD_NORM
            DA    CMD_REGS,CMD_PR,CMD_IN,CMD_USER,CMD_BASIC,CMD_CONT
            DA    CMD_TODO,CMD_TODO,CMD_TODO,CMD_TODO,CMD_TODO
            ERR   *-CMDTAB-46       ; CMDTAB must have CMDCOUNT entries

*@unit
MSGS
MSG_BANNER  ASC   "OPENII ROM - M4"
            DB    0
MSG_UNSUP   ASC   "OPENII: UNSUPPORTED ROM ENTRY $"
            DB    0
MSG_TODO    ASC   "?UNSUPPORTED MONITOR COMMAND"
            DB    0
MSG_ERR     ASC   "ERR"
            DB    0

*@unit
* INSLEN ($F88E): A = an opcode -> $2F = its length less one (0, 1 or 2);
* opcodes the 65C02 does not define count as one byte.  Y kept; A and X
* changed (basic.disks.001 answer 4, basic.hires.002 answer 5: Make402
* reads only $2F).  Lengths: the 65C02 instruction set (TRM87 App. A), as
* harness/opcodes.py holds it; two bits an opcode, opcode&3 the field.
INSLEN_I    PHY
            TAX
            LSR
            LSR
            TAY
            LDA   INSTAB,Y
            PHA
            TXA
            AND   #$03
            TAY
            PLA
:shift      DEY
            BMI   :got
            LSR
            LSR
            BRA   :shift
:got        AND   #$03
            STA   INSLEN
            PLY
            RTS
INSTAB
            HEX   0515042A1515082A0615042A1515082A
            HEX   0414042A151408280415042A1515082A
            HEX   0515042A1515082A1515042A1515082A
            HEX   0515042A151408280515042A15140828
