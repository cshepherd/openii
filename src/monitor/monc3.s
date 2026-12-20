*==============================================================================
* monc3.s -- more of the Monitor in the internal ROM, here in the $C3 page's
* free tail (moncx.s has the rest): the command handler dispatch, the number
* parser, the mode-setting handlers and A2TOPC (L, '!').  Reached only
* through HCALLX.  Original OpenII code.
*==============================================================================

* CXCMD: command handler Y (twice its CMDCHARS index, moncx.s, below
* CMDCXN), from MONITEM (monitor.s): A = MODE and C = a number came first,
* as the handlers take them; the mode they return goes to MODE, which
* MONITEM reloads.
CXCMD       TYA
            TAX
            LDA   MODE
            JSR   :go
            STA   MODE
            RTS
:go         JMP   (ICMDTAB,X)
ICMDTAB     DA    ICMD_END,ICMD_END,ICMD_DOT,ICMD_SET,ICMD_SET
            DA    ICMD_SET,ICMD_LT
            DA    XINVCMD,XNORMCMD            ; I N (monmsg.s)
ICMDPRIN    DA    CXPRIN,CXPRIN               ; ctrl-P ($12) ctrl-K ($14) (moncx.s)
            ERR   ICMDPRIN-ICMDTAB-$12        ; CXPRIN: X EOR $38 = $2A, $2C
            DA    XREGCMD                     ; ctrl-E (monmsg.s)
            ERR   *-ICMDTAB-CMDCXN-CMDCXN     ; one entry a CMDCHARS character before CMDCXN

* MGETNUM: hex digits at INBUF,Y into A2 (the last four count).  C=1 if there
* was at least one.  Returns Y past them.  Clobbers A, X.  MGETNUM0 (for
* GETHEX, $FFA7) first sets A2 to $0000, so it is written with no digit too.
MGETNUM0    STZ   A2L
            STZ   A2H
MGETNUM     LDX   #$FF              ; X: the digits so far, less one
:digit      LDA   INBUF,Y
            EOR   #$B0              ; "0"-"9": 0-9
            CMP   #$0A
            BCC   :dec
            ORA   #$20              ; "a"-"f" as "A"-"F": $71-$76
            ADC   #$88              ; (C set) "A"-"F": $FA-$FF, the nibble
            CMP   #$FA              ;   low; nothing else reaches $FA-$FF
            BCC   :end
:dec        INX                     ; the first digit clears A2
            BNE   :shift
            STZ   A2L
            STZ   A2H
:shift      ASL                     ; the nibble high, then a marker bit:
            ASL                     ;   exactly four bits go into A2
            ASL
            ASL
            ORA   #$08
:bit        ASL
            BEQ   :next
            ROL   A2L
            ROL   A2H
            BRA   :bit
:next       INY
            BRA   :digit
:end        INX                     ; X: the digits
            CPX   #1
            RTS

* A2TOPC: PCL/PCH := A2: the address L lists from (LISTC, disasm.s) and
* the mini-assembler's "addr:" (MINIC, miniasm.s).  Keeps X, Y and C.
A2TOPC      LDA   A2L
            STA   PCL
            LDA   A2H
            STA   PCH
            RTS

* ---- the mode-setting handlers: in A = MODE, C = a number came first -----

* The mode each sets is its CMDTAB index X over 2, less 1 ('.' 4, ':' 6,
* '+' 8, '-' 10, '<' 12: M_DOT to M_LT).  Y is free (MONITEM reloads it).
            ERR   M_DOT-1
            ERR   M_COLON-2
            ERR   M_PLUS-3
            ERR   M_MINUS-4
            ERR   M_LT-5
            ERR   M_DOTOPEN-M_LTDOT-1
* '.': after "n<" the source (M_LTDOT); after a number it is opened without
* being shown, so that a command ending the range ("300.303W") shows
* nothing first (monitor.cassette.cmd.001 answer 2), a dump shows it at
* the line's end (M_DOTOPEN).  With a number it goes on as ICMD_SET with
* the X that gives that mode (EOR keeps C).
ICMD_LT     BCC   ICMDMODE
            LDA   A2L
            STA   A4L
            LDA   A2H
            STA   A4H
            CLC                     ; (on to the mode)
ICMD_DOT    BCC   ICMDMODE
            LDX   #{M_DOTOPEN+1}*2
            EOR   #M_LT
            BNE   ICMD_SET
            LDX   #{M_LTDOT+1}*2
ICMD_SET    BCC   ICMDMODE          ; ':' '+' '-': a number before opens it
            JSR   A2TOA1            ;   (keeps X)
ICMDMODE    TXA
            LSR
            DEC
            RTS
