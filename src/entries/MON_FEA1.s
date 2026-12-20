* $FEA1: hook at X := $00, A OR $C0; A = that byte, Y = 0 (basic.corpus.027
* answer 3).  Then (open.differences.004 answer 3) one read of $C015, whose
* bit 7 is INTCXROM and low bits the last key's: N and V are its bits 7 and
* 6, Z is set when it has no 1 bit in common with the returned A (for $FE9E
* with Z set, with A as it came: FE9EZ), C is kept; then a write of $C007
* and, unless INTCXROM was on already, one of $C006 (OUTSW, io.s).  X may
* be $FF: the high byte wraps to $00.  BASIC's PR# and IN# (apple.s) and
* the firmware's own ways (XOUT, text80.s) set hooks without the switches.
* Original OpenII code.
            ORA   #$C0
            LDY   #$00
            BIT   RDCXROM
            JMP   OUTSW
FE9EZ       BIT   RDCXROM           ; Z from A as it came
            PHP
            LDA   #>COUT1           ; (the flags kept across the load)
            PLP
            JMP   OUTSW
