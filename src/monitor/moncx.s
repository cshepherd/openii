*==============================================================================
* moncx.s -- the Monitor's less-used parts, in the internal $C800 ROM: the
* command lookup, the examine/dump/store/arithmetic handler, escape-key
* actions, the messages, the register line and the $FB60 banner (the parser
* and the other handlers are in monc3.s).  $F800-$FFF9 must hold the whole
* Monitor and the 40-column display, standing alone (reset.f8only.001), and
* has no room for these.  Reached through HCALLX (CXTAB, cxcall.s), so they
* run with INTCXROM on: output goes through XCOUT, and bytes the user names
* are read and stored through XLDA1/XSTA3, with the slot ROMs in as the
* Monitor itself sees them.  Original OpenII code.
*==============================================================================

* CXITEM: the next command on the line (MONITEM, monitor.s): its number
* into A2, then its character looked up.  Returns X = its CMDTAB index ($FF
* if none), C = a number came first; MONIDX past it.
CXITEM      LDY   MONIDX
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
            RTS
:found      TXA
            ASL
            TAX
            PLP
            RTS
CMDCHARS    DB    CHR_CR,CHR_SPACE
            ASC   ".:+-<GMVIN"
            DB    $85,$90,$8B,$99,$82,$83        ; ctrl-E P K Y B C
            ASC   "LSWR!"
CMDCOUNT    EQU   23

* XESCAPE: act on the escape code in Y (ESCKEY, text40.s).  C=1 if escape
* mode continues; X = the code's index ($FF: none).  The actions are the
* display's, in $F800-$FFFF; none reaches a slot ROM.
XESCAPE     TYA
            LDX   #ESCCOUNT-1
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
ESCCHARS    ASC   "@ABCDEFIJKM"
ESCCOUNT    EQU   11
ESCSTAY     EQU   7
ESCTAB      DA    HOME_I,ADVANCE,BACKSP,LINEFEED,UPLINE,CLREOL,CLREOP_I
            DA    UPLINE,BACKSP,ADVANCE,LINEFEED

* ---- the examine/dump/store/arithmetic handler: in A = MODE, C = a number
* preceded the command (dispatched by CXCMD, monc3.s) ----------------------

* RETURN and space end a number: what it means depends on the mode.
ICMD_END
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
            JSR   XDUMPTO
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
            JSR   XOPENA2
            LDA   #M_NONE
            RTS
:dump       JSR   XDUMPTO
            LDA   #M_NONE
            RTS
:store      LDA   A2L
            JSR   XSTA3
            INC   A3L
            BNE   :stored
            INC   A3H
:stored     LDA   #M_COLON
            RTS
:plus       LDA   A1L
            CLC
            ADC   A2L
            BRA   :sum
:minus      LDA   A1L
            SEC
            SBC   A2L
:sum        PHA
            JSR   XNEWOUT
            LDA   #"="
            JSR   XCOUT
            PLA
            JSR   XHEX
            LDA   #M_NONE
            RTS

* XDUMPTO: show A1+1 .. A2.  A line starts "AAAA-" at multiples of eight,
* and also when the dump starts with the cursor at the left (".addr",
* RETURN).  A3 := the last shown.
XDUMPTO     LDA   A1L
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
:addr       JSR   XNEWOUT
            JSR   XPRA1D
:byte       JSR   XPRBA1
            BRA   XDUMPTO
:done       LDA   A1L
            STA   A3L
            LDA   A1H
            STA   A3H
            RTS

* XOPENA2: open A2 and show it: "AAAA- XX" on a fresh line.
XOPENA2     JSR   A2TOA1
            JSR   XNEWOUT
            JSR   XPRA1D
* XPRBA1: " XX", the byte at A1.
XPRBA1      LDA   #CHR_SPACE
            JSR   XCOUT
            JSR   XLDA1
            JMP   XHEX

* XPRA1D: A1 as four hex digits and a dash.
XPRA1D      LDA   A1H
            JSR   XHEX
            LDA   A1L
            JSR   XHEX
            LDA   #"-"
            JMP   XCOUT

* XNEWOUT: a carriage return unless the cursor is already at the left.
XNEWOUT     JSR   CURCOL
            BEQ   :done
            LDA   #CHR_CR
            JMP   XCOUT
:done       RTS

* XPUTMSG: the zero-terminated message at MSGS+Y (PUTMSG, io.s).
XPUTMSG     LDA   MSGS,Y
            BEQ   :done
            JSR   XCOUT
            INY
            BNE   XPUTMSG
:done       RTS

* XPRREGS: "A=.. X=.. Y=.. P=.. S=.." from the register save area (PRREGS).
XPRREGS     LDX   #0
:reg        LDA   REGNAMES,X
            JSR   XCOUT
            LDA   #"="
            JSR   XCOUT
            LDA   SAVEA,X
            JSR   XHEX
            CPX   #4
            BEQ   :done
            LDA   #CHR_SPACE
            JSR   XCOUT
            INX
            BRA   :reg
:done       RTS
REGNAMES    ASC   "AXYPS"

* XBANNER ($FB60's body, BANNER_I in text40.s): clear the window, then the
* banner on screen row 0, centred, stored straight into main screen memory
* in normal characters (not through COUT, INVFLG ignored).
BANLEN      EQU   MSG_UNSUP-MSG_BANNER-1
XBANNER     JSR   HOME_I
            LDX   #BANLEN-1
:put        LDA   MSG_BANNER,X
            ORA   #$80
            STA   {$0400+{40-BANLEN}/2},X
            DEX
            BPL   :put
            RTS

MSGS
MSG_BANNER  ASC   "OPENII ROM - M4"
            DB    0
MSG_UNSUP   ASC   "OPENII: UNSUPPORTED ROM ENTRY $"
            DB    0
MSG_TODO    ASC   "?UNSUPPORTED MONITOR COMMAND"
            DB    0
MSG_ERR     ASC   "ERR"
            DB    0
