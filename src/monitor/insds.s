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
* from answer 1.  INSTAB: a nibble an opcode (even opcode low), an index
* into INSCODE (0 undefined, 1 implied or accumulator).
* INSDSC: the core; the opcode is in INSOP (HCALLX changes A).  Leaves X =
* the INSTAB nibble, the mode's number.
INSDSA      STA   INSOP             ; (from the internal ROM: A = the opcode)
INSDSC      LDA   INSOP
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
INSTAB
            HEX   9100300321016006AC00400481007007
            HEX   9600330321016606AC00400481007007
            HEX   9100300321016606AC00400481007007
            HEX   9100300321016B06AC00400481007007
            HEX   9000330301016606AC00440581017000
            HEX   9202330321016606AC00440581017708
            HEX   9200330321016606AC00400481007007
            HEX   9200330321016606AC00400481007007

* INSCODE: the $2E mode code for each mode number (INSDSC above; L reads
* it too, through INSDSC's X).
INSCODE     DB    $00,$00,$21,$81,$91,$85,$82,$92,$86,$59,$4D,$4A,$9D
