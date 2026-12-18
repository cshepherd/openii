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
* into A2, then its character looked up.  Returns X = its CMDTAB index ($FE
* if none: negative), C = a number came first; MONIDX past it.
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
            BPL   :find             ; none: X = $FE below
:found      TXA
            ASL
            TAX
            PLP
            RTS
* Those handled in the internal ROM (CXCMD, monc3.s) first, up to CMDCXN;
* then those in monitor.s's CMDTAB.
CMDCHARS    DB    CHR_CR,CHR_SPACE
            ASC   ".:+-<IN"
            DB    $90,$8B,$85                    ; ctrl-P K E: CXPRIN tells P
*                                                  from K by bit 2 of X
CMDCXN      EQU   12
            ASC   "GMV"
            DB    $99,$82,$83                    ; ctrl-Y B C
            ASC   "LSWR!"
CMDCOUNT    EQU   23

* (XESCAPE, an escape key's action, is in text80.s: one table and one search
* for the Monitor's escape mode and the 80-column firmware's.)

* ---- the examine/dump/store/arithmetic handler: in A = MODE, C = a number
* preceded the command (dispatched by CXCMD, monc3.s) ----------------------

* RETURN (X = 0) and space (X = 2) end a number: what it means depends on
* the mode.
ICMD_END
            BCS   :number
            TXA                     ; RETURN alone on the line (index 0,
            ORA   MODE              ;   no mode): dump on
            BNE   :keep
            LDY   MONIDX
            DEY
            BNE   :keep
            LDA   A1L
            CLC
            ADC   #1
            ORA   #$07
            STA   A2L
            LDA   A1H
            ADC   #0
            STA   A2H
            BRA   :dump
:keep       LDA   MODE
            RTS
:number     CMP   #M_DOTOPEN        ; (C clear below M_DOTOPEN)
            BEQ   :open
            DEC                     ; M_DOT .. M_MINUS: 1 .. 4
            BEQ   :dump
            DEC
            BEQ   :store
            DEC
            BEQ   :plus
            DEC
            BEQ   :minus
            JSR   A2TOA1            ; else open A2 and show it (the dump
:open       JSR   XSHOWA1           ;   then shows nothing more); "300.303":
:dump       JSR   XDUMPTO           ;   the opened line first
:none       LDA   #M_NONE
            RTS
:store      LDA   A2L
            JSR   XSTA3
            INC   A3L
            BNE   :stored
            INC   A3H
:stored     LDA   #M_COLON
            RTS
:plus       LDA   A1L               ; (C clear)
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
            BRA   :none

* CXPRIN: ctrl-P (X = 26) / ctrl-K (X = 28): output / input to slot n, the
* number's low three bits (none: 0), by $FE95 or $FE8B: slot n hooks $Cn00,
* slot 0 the screen or the keyboard (or what the 80-column firmware makes
* of slot 0: XOUT, XINP in text80.s).  $3E takes the slot number, as from
* any call of those two.  Returns A = M_NONE.
CXPRIN      LDY   #0
            BCC   :have
            LDA   A2L
            AND   #$07
            TAY
:have       TXA
            AND   #$04              ; ctrl-K
            BNE   :in
            TYA
            JSR   OUTPORT
            BRA   :done
:in         TYA
            JSR   MON_FE8B
:done       LDA   #M_NONE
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
:addr       JSR   XSHOWA1           ; a fresh line, "AAAA-", " XX"
            BRA   XDUMPTO
:byte       JSR   XPRBA1
            BRA   XDUMPTO
:done       LDA   A1L
            STA   A3L
            LDA   A1H
            STA   A3H
            RTS

* XSHOWA1: A1 shown, "AAAA- XX" on a fresh line.
XSHOWA1     JSR   XNEWOUT
            LDX   #A1L
            JSR   XPRXD
* XPRBA1: " XX", the byte at A1.
XPRBA1      LDA   #CHR_SPACE
            JSR   XCOUT
            JSR   XLDA1
            JMP   XHEX

* XSPC: X spaces, through XCOUT, for code in the internal ROM (L, '!');
* keeps Y.  In the internal ROM since basic.corpus.001's $FB36 needed its
* room in $F800.  XSPC3: three.
XSPC3       LDX   #3
XSPC        LDA   #$A0
            JSR   XCOUT
            DEX
            BNE   XSPC
            RTS

* XPUTMSG: the zero-terminated message at MSGS+Y (PUTMSG, io.s; the text is
* in monmsg.s).  Here for the room CLEOWC needed in $C400 (cleowc.s).
XPUTMSG     LDA   MSGS,Y
            BEQ   :done
            JSR   XCOUT
            INY
            BNE   XPUTMSG
:done       RTS
