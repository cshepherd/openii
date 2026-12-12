*==============================================================================
* distab.s -- the L command's tables and helpers, in the internal
* $C100-$C2FF ROM (visible with INTCXROM, like the hi-res core).  MNGRP,
* MNSEL and MNTXT come from harness/opcodes.py (TRM87 App. A) less the 27
* encodings the 65C02 added, which L lists as ??? (monitor.list.disasm.001
* answer 3).  Original OpenII data.
*==============================================================================

* MNGRP / MNSEL: the mnemonic of an opcode aaabbbcc is MNSEL[MNGRP[bbbcc] +
* aaa], 3 x its number in MNTXT: the 6502's opcodes fall into nine groups of
* eight by bbbcc (the ALU group, the shifts, the branches, the flag
* instructions...), overlapped here.  Right for the 6502's 151 opcodes and
* $80 (???); INSDSC turns every other opcode into $80 for L.  Generated
* from harness/opcodes.py; test_monitor's every-opcode listing checks all
* 256 through L.
MNGRP
            HEX   00081000370810001808200037081000
            HEX   280800003708100030083B0000081000
MNSEL
            HEX   21577E8100603C3969064803905A3684
            HEX   0978637B935D3F4B6F756C72459C514E
            HEX   0978637BA29942661E1824270C0F1B12
            HEX   2A87308DA8332D8A15545496603C39A5
            HEX   9F0000
* MNOF: X := 3 x the mnemonic number of opcode INSOP, the offset of its
* text in MNTXT.  Clobbers A, Y.
MNOF        LDA   INSOP
            AND   #$1F
            TAY
            LDA   INSOP
            LSR
            LSR
            LSR
            LSR
            LSR                     ; aaa
            CLC
            ADC   MNGRP,Y
            TAY
            LDX   MNSEL,Y
            RTS

* MNTXT: the mnemonics, three letters each, bit 7 set.
MNTXT
            ASC   "???ADCANDASLBCCBCSBEQBIT"
            ASC   "BMIBNEBPLBRKBVCBVSCLCCLD"
            ASC   "CLICLVCMPCPXCPYDECDEXDEY"
            ASC   "EORINCINXINYJMPJSRLDALDX"
            ASC   "LDYLSRNOPORAPHAPHPPLAPLP"
            ASC   "ROLRORRTIRTSSBCSECSEDSEI"
            ASC   "STASTXSTYTAXTAYTSXTXATXS"
            ASC   "TYA"
MNTXTEND

* XHEX: A as two hex digits.  XSPC: X spaces.  Both keep Y.
XHEX        PHA
            LSR
            LSR
            LSR
            LSR
            JSR   :dig
            PLA
            AND   #$0F
:dig        ORA   #$B0
            CMP   #$BA
            BCC   :out
            ADC   #$06
:out        JMP   XCOUT
XSPC        LDA   #$A0
            JSR   XCOUT
            DEX
            BNE   XSPC
            RTS

* By mode number 2-12: imm zp zpx zpy abs absx absy izx izy ind rel.
OPPRE       DB    $A3,0,0,0,0,0,0,$A8,$A8,$A8,0      ; '#', '('
OPSUF       DB    S0-SUFS,S0-SUFS,SX-SUFS,SY-SUFS,S0-SUFS,SX-SUFS,SY-SUFS
            DB    SXP-SUFS,SPY-SUFS,SP-SUFS,S0-SUFS
SUFS
SX          ASC   ",X"
S0          DB    0
SY          ASC   ",Y"
            DB    0
SXP         ASC   ",X)"
            DB    0
SPY         ASC   "),Y"
            DB    0
SP          ASC   ")"
            DB    0

* INSCODE: the $2E mode code for each mode number (INSDSC, insds.s; here
* for room in the $C400 ROM).
INSCODE     DB    $00,$00,$21,$81,$91,$85,$82,$92,$86,$59,$4D,$4A,$9D
