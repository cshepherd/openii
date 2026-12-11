*==============================================================================
* distab.s -- the L command's tables and helpers, in the internal
* $C100-$C2FF ROM (visible with INTCXROM, like the hi-res core).  MNIDX and
* MNTXT are generated from harness/opcodes.py (TRM87 App. A) less the 27 encodings the 65C02 added,
* which L lists as ??? (monitor.list.disasm.001 answer 3); a unit test
* rebuilds both tables and compares.  Original OpenII data.
*==============================================================================

* MNIDX: for each opcode, 3 x its mnemonic's number in MNTXT (0: ???).
MNIDX
            HEX   21690000006909006F69090000690900
            HEX   1E690000006909002A69000000690900
            HEX   57060000150678007506780015067800
            HEX   18060000000678008706000000067800
            HEX   7E480000004863006C48630054486300
            HEX   24480000004863003048000000486300
            HEX   8103000000037B0072037B0054037B00
            HEX   2703000000037B008D03000000037B00
            HEX   00900000969093004500A20096909300
            HEX   0C90000096909300A890A50000900000
            HEX   605A5D00605A5D009C5A9900605A5D00
            HEX   0F5A0000605A5D00335A9F00605A5D00
            HEX   3C3600003C363F00513642003C363F00
            HEX   1B36000000363F002D36000000363F00
            HEX   3984000039844B004E84660039844B00
            HEX   1284000000844B008A84000000844B00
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
