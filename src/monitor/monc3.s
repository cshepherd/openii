*==============================================================================
* monc3.s -- more of the Monitor in the internal ROM, here in the $C3 page's
* free tail (moncx.s has the rest): the command handler dispatch, the number
* parser and the mode-setting handlers.  Only the Monitor's own command loop
* comes here.  Original OpenII code.
*==============================================================================

* CXCMD: command handler Y (its CMDTAB index, monitor.s), from CMDCX: A =
* MODE and C = a number came first, as the handlers take them; the mode they
* return goes to MODE, which CMDCX hands back.
CXCMD       TYA
            TAX
            AND   #$10              ; ctrl-P, ctrl-K (26, 28; the table's
            BEQ   :tab              ;   are below 16): moncx.s.  C kept
            JMP   CXPRIN
:tab        LDA   MODE
            JSR   :go
            STA   MODE
            RTS
:go         JMP   (ICMDTAB,X)
ICMDTAB     DA    ICMD_END,ICMD_END,ICMD_DOT,ICMD_COLON,ICMD_PLUS
            DA    ICMD_MINUS,ICMD_LT

* MGETNUM: hex digits at INBUF,Y into A2 (the last four count).  C=1 if there
* was at least one.  Returns Y past them.  Clobbers A, X.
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

* ---- the mode-setting handlers: in A = MODE, C = a number came first -----

ICMD_DOT
            BCC   :mode
            CMP   #M_LT
            BEQ   :source
            JMP   XOPENQ            ; opened, shown at the end (moncx.s)
:mode       LDA   #M_DOT
            RTS
:source     JSR   A2TOA1
            LDA   #M_LTDOT
            RTS

ICMD_COLON
            BCC   :mode
            JSR   A2TOA1
:mode       LDA   #M_COLON
            RTS

ICMD_PLUS
            BCC   :mode
            JSR   A2TOA1
:mode       LDA   #M_PLUS
            RTS

ICMD_MINUS
            BCC   :mode
            JSR   A2TOA1
:mode       LDA   #M_MINUS
            RTS

ICMD_LT
            BCC   :mode
            LDA   A2L
            STA   A4L
            LDA   A2H
            STA   A4H
:mode       LDA   #M_LT
            RTS
