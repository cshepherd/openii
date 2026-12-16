*==============================================================================
* monc3.s -- more of the Monitor in the internal ROM, here in the $C3 page's
* free tail (moncx.s has the rest): the command handler dispatch, the number
* parser and the mode-setting handlers.  Only the Monitor's own command loop
* comes here.  Original OpenII code.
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
            DA    CXPRIN,CXPRIN               ; ctrl-P ($12) ctrl-K ($14) (moncx.s)
            DA    XREGCMD                     ; ctrl-E (monmsg.s)
            ERR   *-ICMDTAB-CMDCXN-CMDCXN     ; one entry a CMDCHARS character before CMDCXN

* MGETNUM: hex digits at INBUF,Y into A2 (the last four count).  C=1 if there
* was at least one.  Returns Y past them.  Clobbers A, X.  MGETNUM0 (for
* GETHEX, $FFA7) first sets A2 to $0000, so it is written with no digit too.
MGETNUM0    STZ   A2L
            STZ   A2H
MGETNUM     LDX   #0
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
            ADC   #$09              ; (C clear) A-F: $CA-$CF, the nibble low
:dec        CPX   #0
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
:next       INX
            INY
            BRA   :digit
:end        CPX   #1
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
ICMD_SET    BCC   ICMDMODE          ; ':' '+' '-': a number before opens it
            JSR   A2TOA1            ;   (keeps X)
            BRA   ICMDMODE
ICMD_LT     BCC   ICMDMODE
            LDA   A2L
            STA   A4L
            LDA   A2H
            STA   A4H
ICMDMODE    TXA
            LSR
            DEC
            RTS
* '.': after "n<" the source (M_LTDOT); after a number it is opened without
* being shown, so that a command ending the range ("300.303W") shows
* nothing first (monitor.cassette.cmd.001 answer 2), a dump shows it at
* the line's end (M_DOTOPEN).
ICMD_DOT    BCC   ICMDMODE
            LDY   #M_LTDOT
            CMP   #M_LT
            BEQ   :src
            INY                     ; M_DOTOPEN
:src        JSR   A2TOA1
            TYA
            RTS

* XSPC: X spaces, through XCOUT, for code in the internal ROM (L, '!');
* keeps Y.  Here since basic.corpus.001's $FB36 needed its room in $F800.
* XSPC3: three.
XSPC3       LDX   #3
XSPC        LDA   #$A0
            JSR   XCOUT
            DEX
            BNE   XSPC
            RTS
