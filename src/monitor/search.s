*==============================================================================
* search.s -- the Monitor's S, in the internal $C400 ROM, reached through
* HCALLX from CMD_SRCH (monitor.s).  Original OpenII code.
*
* S looks for the two bytes in A4 ($42-$43, set by "V<"): for each address
* from A1 to A2 whose byte and the next one are A4L, A4H it shows a row
* "AAAA-" (a carriage return first).  A1 ends one past the last address
* checked; keys do not stop it (monitor.cmd.s.001 answers 1, 2, 4).
* "A1.A2S" or "V<A1.A2S" checks the range, "A1S" A1 alone (opening it, as a
* number does), "S" alone A1 as the last command left it.  Memory is read as
* the user sees it, slot ROMs in (XLDA1, XLDA1Y).
*==============================================================================

SRCHC
            BCC   :one              ; no number: A1 alone
            CPY   #M_LTDOT          ; Y: the mode, from MONTAB (monitor.s);
            BCS   :scan             ;   M_LTDOT, M_DOTOPEN: the range
            DEY                     ; M_DOT (1), after a dot: the range
            BEQ   :scan
            JSR   A2TOA1
:one        LDA   A1L
            STA   A2L
            LDA   A1H
            STA   A2H
:scan       LDY   #$01              ; the byte after A1 first, as the
:cmp        JSR   XLDA1Y            ;   reference reads it (monitor.cmd.s.001
            CMP   A4L,Y             ;   answer 4), then A1's
            BNE   :next
            DEY
            BPL   :cmp
            LDX   #A1L              ; a CR, "AAAA-"
            JSR   XCRXD
:next       JSR   NXTA1
            BCC   :scan
            RTS

* MSKIP: Y past spaces in INBUF; A = the character there, Z set if it is
* the CR (the mini-assembler's, miniasm.s).  Here for the room WRAP80
* needed in $C800 (text80.basicin.entry.001); both spaces are in sight
* whenever either runs.
MSKIPN      INY
MSKIP       LDA   INBUF,Y
            CMP   #CHR_SPACE
            BEQ   MSKIPN
            CMP   #CHR_CR
            RTS
