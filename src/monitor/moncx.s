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
            DB    $90,$8B,$85                    ; ctrl-P K E: CXPRIN turns
*                                                  their X, $12 $14, into XOUT's
*                                                  and XINP's CXTAB index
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
* the mode.  Z comes from CXCMD's load of MODE (monc3.s).
ICMD_END
            BCS   :number
            BNE   :rts              ; RETURN alone on the line (index 0,
            DEX                     ;   no mode): dump on; else A = MODE
            BPL   :rts
            LDY   MONIDX
            DEY
            BNE   :rts
            LDX   A1H               ; A2 := (A1 + 1) OR 7
            LDA   A1L
            INC
            BNE   :nc
            INX
:nc         ORA   #$07
            STA   A2L
            STX   A2H
            BRA   XDUMPTO
:number     CMP   #M_DOTOPEN        ; (C clear below M_DOTOPEN)
            BEQ   XSHOWA1           ; the opened line first
            DEC                     ; M_DOT .. M_MINUS: 1 .. 4
            BEQ   XDUMPTO
            DEC
            BEQ   :store
            DEC
            BEQ   :plus
            DEC
            BEQ   :minus
            JSR   A2TOA1            ; else open A2 and show it (the dump
            BRA   XSHOWA1           ;   then shows nothing more)
:store      LDA   A2L
            JSR   XSTA3
            INC   A3L
            BNE   :stored
            INC   A3H
:stored     LDA   #M_COLON
:rts        RTS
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
            BRA   CXNONE

* CXPRIN: ctrl-P (X = $12) / ctrl-K (X = $14): output / input to slot n,
* the number's low three bits (none: 0), as $FE95 or $FE8B: slot n hooks
* $Cn00, slot 0 the screen or the keyboard (or what the 80-column firmware
* makes of slot 0: XOUT, XINP in text80.s).  $3E takes the slot number, as
* from any call of those two: they are entered at PORTY (io.s) with Y = the
* slot and X = $2A (XOUT) or $2C (XINP), X EOR $38.  Returns A = M_NONE.
CXPRIN      LDY   #0
            BCC   :have
            LDA   A2L
            AND   #$07
            TAY
:have       TXA
            EOR   #$38
            TAX
            JSR   PORTY
            BRA   CXNONE

* XDUMPTO: show A1+1 .. A2.  A line starts "AAAA-" at multiples of eight,
* and also when the dump starts with the cursor at the left (".addr",
* RETURN).  A3 := the last shown.  XSHOWA1: A1 shown first, "AAAA- XX" on
* a fresh line.  Both return A = M_NONE.
XDUMPTO     LDA   A1L
            CMP   A2L
            LDA   A1H
            SBC   A2H
            BCS   XDUMPEND
            INC   A1L
            BNE   :line
            INC   A1H
:line       JSR   CURCOL
            BEQ   XSHOWA1
            LDA   A1L
            AND   #$07
            BNE   XPRBA1
XSHOWA1     JSR   XNEWOUT           ; a fresh line, "AAAA-", " XX"
            LDX   #A1L
            JSR   XPRXD
* XPRBA1: " XX", the byte at A1.
XPRBA1      LDA   #CHR_SPACE
            JSR   XCOUT
            JSR   XLDA1
            JSR   XHEX
            BRA   XDUMPTO
XDUMPEND    LDA   A1L
            STA   A3L
            LDA   A1H
            STA   A3H
CXNONE      LDA   #M_NONE
CXRTS       RTS

* XNEWOUT: a carriage return through XCOUT (monitor.s) unless the cursor is
* already at the left.  Here since $F800-$FFF9 had no room left.
XNEWOUT     JSR   CURCOL
            BEQ   CXRTS
            LDA   #CHR_CR
            JMP   XCOUT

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
