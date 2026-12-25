*==============================================================================
* distab.s -- the L command's tables and helpers, in the internal
* $C100-$C2FF ROM (visible with INTCXROM, like the hi-res core).  MNGRP,
* MNSEL and MNTXT come from harness/opcodes.py (TRM87 App. A) less the 27
* encodings the 65C02 added, which L lists as ??? (monitor.list.disasm.001
* answer 3).  Original OpenII data.
*==============================================================================

* MNGRP / MNSEL: the mnemonic of an opcode aaabbbcc is MNSEL[MNGRP[bbbcc] +
* aaa], the offset of its text in MNTXT: the 6502's opcodes fall into groups
* of eight by bbbcc (the ALU group, the shifts, the branches, the flag
* instructions...), overlapped here; an entry no defined opcode reads (an
* undefined opcode's) may hold another group's byte.  Right for the 6502's
* 151 opcodes and $80 (???); INSDSC turns every other opcode into $80 for
* L.  From harness/opcodes.py; test_monitor's every-opcode listing checks
* all 256 through L.
MNGRP
            HEX   0A2A0000312A0000222A3900312A0000
            HEX   122A0000312A00001A2A04000A2A00
* (MNGRP's entry for bbbcc = 11111 is never read: cc = 11 is no 6502
* opcode, and INSDSC makes those $80.  Its byte is MNSEL's first.)
MNSEL
            HEX   3B2D2F31461F5035274377403342223D
            HEX   6E7C11571C057A085F19526C4B000B54
            HEX   1E4E14121639665C5902626461492971
            HEX   37072574740A3D6E7C3B2D2F31472A0E
            HEX   69
* MNOF: X := the offset in MNTXT of opcode INSOP's mnemonic.  Clobbers A, Y.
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

* MNTXT: the 57 mnemonics (with ???), three letters each, bit 7 set, as one
* shortest string that holds them all, overlapped where one's end is the
* next one's start ("STAX" holds STA and TAX): 127 bytes, not 171.  L and
* the mini-assembler read three letters from MNSEL's offset.
MNTXT
            ASC   "SEINXBVSBCSTYADEXBPLPHPH"
            ASC   "ABEQBVCLDX???BITXSTAXROL"
            ASC   "SRORTINCMPLASLDYJSRTSXST"
            ASC   "XADCLISEDECLCLVBMINYTAYB"
            ASC   "NEORANDEYNOPSECPYLDAJMPB"
            ASC   "RKBCCPX"

* By mode number: 0 undefined, 1 implied, 2-12 imm zp zpx zpy abs absx absy
* izx izy ind rel.  OPPRE: the prefix ('#', '('); $01 never matches and $FF
* is no operand, for the mini-assembler (miniasm.s).  OPSUF from mode 1.
OPPRE       DB    $01,$FF,$A3,0,0,0,0,0,0,$A8,$A8,$A8,0
OPSUF       DB    S0-SUFS
            DB    S0-SUFS,S0-SUFS,SX-SUFS,SY-SUFS,S0-SUFS,SX-SUFS,SY-SUFS
            DB    SXP-SUFS,SPY-SUFS,SP-SUFS,S0-SUFS
* SUFS (the suffixes' text) is at MSGS, in monmsg.s: L prints one with
* XPUTMSG.

* A2PC: G's and L's address (CXITEM, moncx.s, for G with a number; LISTC,
* disasm.s): PCL/PCH, A1 and A3 := A2, then A2 := 0 (open.differences.007
* answer 2: 300G and 300L leave A1 $0300, A2 $0000; L leaves $3A-$3B after
* the last instruction listed; A3 is not measured).  Keeps X, Y and C.
A2PC        JSR   A2TOA1            ; (A = A2H)
            STA   PCH
            LDA   A2L
            STA   PCL
            STZ   A2L
            STZ   A2H
            RTS
* A2TOA1: open A2: it becomes the last-opened (A1) and next-changeable (A3).
A2TOA1      LDA   A2L
            STA   A1L
            STA   A3L
            LDA   A2H
            STA   A1H
            STA   A3H
            RTS
