*==============================================================================
* miniasm.s -- the Monitor's '!' (monitor.miniasm.001): one line of the
* mini-assembler, in the internal ROM, reached through HCALLX from CMD_MINI
* (monitor.s), which reads the lines.  Original OpenII code, written from
* the contract's answers.
*
* "addr:instr" sets the address (PCL/PCH, which L's row advances) and
* assembles there; " instr" assembles at the address reached.  An accepted
* line is shown as L's row for it, over the typed line; one that is not
* stays, with a caret under the place and a bell, and nothing is stored nor
* the address moved (answers 1-6).  The 6502's instructions, as L lists
* them.
*
* An operand is an optional '#' or '(', hex digits (an optional '$'; the
* last four count), then the rest of one of L's forms (OPPRE, OPSUF,
* distab.s).  One pass over the 256 opcodes takes the first whose mnemonic,
* form and size fit: a value below $100 takes a zero-page form where there
* is one, as its opcode comes first, and a branch's value is its target.
* The caret (answers 4-6): at the first character of a line that starts
* with neither "addr:" nor a space; where the mnemonic should start if there
* is none; after the number if no form of any instruction has that text;
* else (an unknown mnemonic, a form the mnemonic lacks, a value too large, a
* branch out of reach) under the line's last character.
*
* Scratch: A1L the mnemonic's index in the line, A1H the opcode (then the
* operand in A2L-A2H: the three bytes in order), A3L the index after the
* number, A3H the prefix ($FF: no operand), A4L the mnemonic's end, A4H
* nonzero once a form has fitted.
*==============================================================================

* MINIC: the line in INBUF.  C=1 if it is empty (the mini-assembler ends).
* The instruction at INBUF,Y is assembled at PCL/PCH in line (:ins on);
* a line that is not stored ends at :cy with the caret's index in Y.
MINIC       LDY   #0
            LDA   INBUF
            CMP   #CHR_CR
            BEQ   :rts              ; C=1
            CMP   #CHR_SPACE
            BEQ   :ins
            JSR   MGETNUM           ; "addr:"
            LDA   INBUF,Y
            CMP   #":"
            BNE   :err0
            LDA   A2L
            STA   PCL
            LDA   A2H
            STA   PCH
            INY
:ins        JSR   MSKIP
            CMP   #CHR_CR
            BEQ   :cy               ; no mnemonic
            STY   A1L
            LDX   #3                ; the mnemonic, in capitals in place
:up         LDA   INBUF,Y
            CMP   #CHR_CR
            BEQ   :cy               ; short
            JSR   UPCASE
            STA   INBUF,Y
            INY
            DEX
            BNE   :up
            STY   A4L
            JSR   MSKIP             ; the operand
            LDX   #$FF
            CMP   #CHR_CR
            BEQ   :imp              ; none
            LDX   #0
            CMP   #"#"
            BEQ   :p
            CMP   #"("
            BNE   :np
:p          TAX
            INY
:np         STX   A3H
            LDA   INBUF,Y
            CMP   #"$"
            BNE   :num
            INY
:num        JSR   MGETNUM
            BCS   :got
            DB    $2C               ; no number: the caret after it (steps
*                                     over the LDY: BIT $00A0, RAM)
:err0       LDY   #0                ; no "addr:": the caret at the start
:cy         TYA                     ; not stored: spaces to the caret's
            TAX                     ;   column (the prompt is column 0),
            INX                     ;   '^', the bell
            JSR   XSPC
            LDA   #"^"
            JSR   XCOUT
            LDA   #CHR_BELL
            JSR   XCOUT
            CLC
:rts        RTS
:imp        STX   A3H
:got        STY   A3L
            STZ   A4H
            STZ   A1H
:op         LDA   A1H
            JSR   INSDSA            ; X: its mode (0 undefined)
            LDA   OPPRE,X
            CMP   A3H
            BNE   :nx
            LDY   A3L
            LDA   OPSUF-1,X
            TAX
:sf         LDA   SUFS,X            ; the form's rest, then the line's end
            BEQ   :end
            EOR   INBUF,Y
            AND   #$DF              ; either case
            BNE   :nx
            INX
            INY
            BRA   :sf
:end        JSR   MSKIP
            CMP   #CHR_CR
            BNE   :nx
            STA   A4H               ; a form fits
            JSR   MNOF              ; X: its mnemonic's text
            LDY   A1L
:mc         LDA   MNTXT,X
            CMP   INBUF,Y
            BNE   :nx
            INX
            INY
            CPY   A4L
            BCC   :mc
            LDA   INSMODE           ; its bit 0: one operand byte (INSLEN's):
            LSR                     ;   a branch, or a value below $100
            BCC   :st
            CMP   #$4E              ; relative ($9D, INSCODE) halved
            BEQ   :rel
            LDA   A2H
            BEQ   :st
:nx         INC   A1H
            BNE   :op
            LDY   A3L               ; none fitted
            LDA   A4H
            BEQ   :cy               ; no form: after the number
            DEY                     ; else the last character: the one
:sc         LDA   INBUF+1,Y         ;   before the CR
            CMP   #CHR_CR
            BEQ   :cy
            INY
            BRA   :sc
:rel        CLC                     ; the offset: target - PC - 2
            LDA   A2L
            SBC   PCL
            TAX
            LDA   A2H
            SBC   PCH               ; A:X = target - PC - 1: the offset + 1
            CPX   #$81              ; in reach: high byte $00 with X up to
            ADC   #0                ;   $80, $FF with X from $81
            BNE   :nx
            DEX                     ; the offset
            STX   A2L
:st         LDY   INSLEN            ; opcode, operand: A1H, A2L, A2H
:s          LDA   A1H,Y
            STA   (PCL),Y
            DEY
            BPL   :s
            JSR   XSPC3             ; stored.  As the reference shows it
*                                     (answer 3): three spaces, up two
            DEC   CV                ;   rows, then L's row over the typed
            DEC   CV                ;   line (its CR first)
            LDA   #1
            JSR   LISTN
            LDA   INSLEN
            BNE   :done
            JSR   XSPC3             ; no operand: three spaces more
:done       CLC
            RTS

* MSKIP: Y past spaces in INBUF; A = the character there.  Here since
* basic.corpus.001's $FB36 needed its room in $F800.
MSKIPN      INY
MSKIP       LDA   INBUF,Y
            CMP   #CHR_SPACE
            BEQ   MSKIPN
            RTS
