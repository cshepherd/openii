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

LISTC       LDA   #20
* LISTN: A rows (the mini-assembler's one, miniasm.s).
LISTN       PHA
:row        LDA   #$8D
            JSR   XCOUT
            LDA   PCH
            JSR   XHEX
            LDA   PCL
            JSR   XHEX
            LDA   #$AD              ; '-'
            JSR   XCOUT
            LDX   #3
            JSR   XSPC
            JSR   XLDPC0            ; the opcode, as the user's memory has it
            STA   INSOP
            JSR   INSDSC            ; INSLEN, INSMODE; X = the mode's number
            PHX
            LDY   #$00              ; the bytes field: 3 x (two digits or
:byte       CPY   INSLEN            ;   two spaces, then a space), then 3
            BEQ   :hex              ;   more spaces: 12 columns
            BCS   :none
:hex        JSR   XLDPC
            JSR   XHEX
            BRA   :sep
:none       LDX   #2
            JSR   XSPC
:sep        LDX   #1
            JSR   XSPC
            INY
            CPY   #3
            BCC   :byte
            LDX   #3
            JSR   XSPC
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
            LDX   #3
            JSR   XSPC
            PLX
            LDA   OPPRE-2,X         ; '#', '(' or nothing
            BEQ   :dol
            JSR   XCOUT
:dol        LDA   #$A4              ; '$'
            JSR   XCOUT
            CPX   #12
            BEQ   :rel
            LDY   INSLEN
:val        JSR   XLDPC             ; the operand, high byte first
            JSR   XHEX
            DEY
            BNE   :val
            BRA   :suf
:rel        LDY   #1                ; target = PC + 2 + the signed offset
            JSR   XLDPC
            PHA
            CLC
            LDA   PCL
            ADC   #2
            STA   INSMODE           ; (scratch: low byte of the target)
            LDA   PCH
            ADC   #0
            TAY
            PLA
            BPL   :fwd
            DEY
:fwd        CLC
            ADC   INSMODE
            BCC   :nc
            INY
:nc         PHA
            TYA
            JSR   XHEX
            PLA
            JSR   XHEX
            LDA   #$9D              ; leave $2E as $F88E gave it
            STA   INSMODE
:suf        LDY   OPSUF-2,X         ; the suffix: ,X  ,Y  ,X)  ),Y  )
:sc         LDA   SUFS,Y
            BEQ   :next
            JSR   XCOUT
            INY
            BRA   :sc
:next       SEC                     ; PC += the length
            LDA   PCL
            ADC   INSLEN
            STA   PCL
            BCC   :pc
            INC   PCH
:pc         PLA
            DEC
            PHA
            BEQ   :done
            JMP   :row
:done       PLA
            RTS
