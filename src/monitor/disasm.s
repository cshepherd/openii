*==============================================================================
* disasm.s -- the Monitor's L command: 20 instructions from PCL/PCH, one a
* row, through COUT (monitor.list.disasm.001).  In the internal $C400 ROM,
* reached through HCALLX; COUT is reached through XCOUT, which puts the slot
* ROMs back for the call (a printer card in a slot must see its own ROM).
* Original OpenII code.
*
* A row: a CR, then the address, '-', three spaces; the bytes from column
* 8, two digits each, one space between, the field padded to column 20;
* the mnemonic; then, if there is an operand, three spaces and the operand
* from column 26 (answers 1, 2).  Opcodes the 6502 does not define,
* including the 65C02's additions, show '???' and take one byte (answer 3).
* A branch shows its target.  PCL/PCH end after the last row (answer 4).
*==============================================================================

* LISTC: L; C set when an address was typed (A2), else on from PCL/PCH.
LISTC
            BCC   :cont
            LDA   A2L
            STA   PCL
            LDA   A2H
            STA   PCH
:cont       LDA   #20
* LISTN: A rows (the mini-assembler's one, miniasm.s).
LISTN       PHA
:row        LDX   #PCL              ; a CR, "AAAA-"
            JSR   XCRXD
            JSR   XSPC3
            JSR   XLDPC0            ; the opcode, as the user's memory has it
            JSR   INSDSA            ; INSLEN, INSMODE; X = the mode's number
            PHX                     ; (INSDSC leaves Y = 0)
:byte       JSR   XLDPC             ; the bytes: two digits and a space each
            JSR   XHEX
            LDX   #1
            JSR   XSPC
            CPY   INSLEN
            INY
            BCC   :byte
:pad        JSR   XSPC3             ; three spaces for each byte there is
            INY                     ;   not, and three more: 12 columns
            CPY   #4
            BCC   :pad
            JSR   MNOF              ; the mnemonic ($80, ???, if undefined)
            LDY   #3
:mn         LDA   MNTXT,X
            JSR   XCOUT
            INX
            DEY
            BNE   :mn
            PLX                     ; the mode's number
            CPX   #2
            BCC   :next             ; undefined or implied: no operand
            PHX
            JSR   XSPC3
            PLX
            LDA   OPPRE,X           ; '#', '(' or nothing
            BEQ   :dol
            JSR   XCOUT
:dol        LDA   #$A4              ; '$'
            JSR   XCOUT
            LDY   INSLEN            ; (1 for a branch)
            CPX   #12
            BEQ   :rel
:val        JSR   XLDPC             ; the operand, high byte first
            JSR   XHEX
            DEY
            BNE   :val
            BRA   :suf
:rel        JSR   XLDPC             ; target = PC + 2 + the signed offset:
*                                     Y the high byte
            LDY   PCH
            CMP   #$80
            BCC   :fwd
            DEY
:fwd        SEC                     ; PCL + offset + 1
            ADC   PCL
            BCC   :nc
            INY
:nc         INC                     ; + 1
            BNE   :hi
            INY
:hi         PHA
            TYA
            JSR   XHEX
            PLA
            JSR   XHEX
:suf        LDY   OPSUF-1,X         ; the suffix: ,X  ,Y  ,X)  ),Y  )
            JSR   XPUTMSG           ;   (SUFS is MSGS: monmsg.s)
:next       SEC                     ; PC += the length
            LDA   PCL
            ADC   INSLEN
            STA   PCL
            BCC   :pc
            INC   PCH
:pc         PLA
            DEC
            BEQ   :done
            JMP   LISTN             ; (its PHA)
:done       RTS
