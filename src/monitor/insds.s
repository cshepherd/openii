*==============================================================================
* insds.s -- $F88E's opcode decoder, in the internal $C400-$C7FF ROM for
* room, reached like the hi-res core through HCALLX (hires.s), which
* switches INTCXROM in for the call and restores it.  Original OpenII code.
*==============================================================================

* INSLEN ($F88E): A = an opcode -> the 6502's decoding of it, as the
* Monitor's disassembler would use it (monitor.f88e.insds.001):
*   $2E (INSMODE) the addressing-mode code, its low two bits the operand
*       byte count; $2F (INSLEN) that count, the length less one;
*   $2A (INSOP) the opcode, or $80 for an opcode the 6502 does not define.
* Only the 151 6502 opcodes are defined; BRK and the 27 encodings the
* 65C02 added decode as one byte (answer 2; SD040a.dsk's relocator walks
* code with it).  Y = 0 on return; A and X changed.  Opcodes and modes:
* harness/opcodes.py (TRM87 App. A) less the 65C02 additions; mode codes
* from answer 1.  The mode's number (0 undefined, 1 implied or accumulator,
* an index into INSCODE) is, for an opcode aaabbbcc, the one most opcodes
* with its bbbcc have (INSTAB's first 32 nibbles, even bbbcc low) unless
* the opcode is one of the 21 in INSXOP, whose numbers follow there.
* INSDSC: the core; the opcode is in INSOP (HCALLX changes A).  Leaves X =
* the mode's number.  INSXOP is in ascending order, so the search from its
* end stops at the first entry below the opcode; BRK ($00) is the first
* entry, which ends every search.  (Up to 21 rounds of 9 to 11 cycles: a
* table of every opcode's nibble took 128 bytes.)
INSDSA      STA   INSOP             ; (from the internal ROM: A = the opcode)
INSDSC      LDA   INSOP
            LDX   #INSXN+31         ; nibble 32 + its index, for an exception
:x          CMP   {INSXOP-32},X
            BEQ   :exc
            BCS   :col              ; above every exception left
            DEX
            BNE   :x                ; (BRK, entry 0, ends it first)
:col        AND   #$1F              ; bbbcc: its usual mode
            DB    $24               ; (skips the TXA: BIT $8A, zero page)
:exc        TXA
            LSR
            TAY
            LDA   INSTAB,Y
            BCC   :even
            LSR
            LSR
            LSR
            LSR
:even       AND   #$0F
            TAX                     ; X: the mode's number, for L (disasm.s)
            BNE   :def
            LDA   #$80              ; undefined
            STA   INSOP
:def        LDA   INSCODE,X
            STA   INSMODE
            AND   #$03
            STA   INSLEN
            LDY   #$00
            RTS
INSTAB      HEX   9200330321016606AC00400481007007
            HEX   016001010B401520547108
INSXOP      HEX   00040C20404460646C808994969A9EA2
            HEX   B4B6BABCBE
INSXN       EQU   *-INSXOP

* INSCODE: the $2E mode code for each mode number (INSDSC above; L reads
* it too, through INSDSC's X).
INSCODE     DB    $00,$00,$21,$81,$91,$85,$82,$92,$86,$59,$4D,$4A,$9D
