* OUTPORT ($FE95): output to slot A: CSW := $Cn00, or COUT1 for A = 0;
* A is kept in A2L ($3E).  Returns A = CSW's high byte, X = $36, Y = its low
* byte (basic.disks.001 answer 4), Z set, N and V clear, C as it came in
* (monitor.outport.entry.001, monitor.setvid.entry.001, monitor.carry.001
* answer 1).  SETVID ($FE93) is LDA #0 falling in; SETKBD and $FE8B
* share its way (PORTY, io.s).  Clobbers A, X, Y.
*
* Three addresses inside it are entered too.  $FE9E, Z set: hook := Y, $FD,
* A = $FD, Y kept; $FE9E with Z clear, or $FEA1 whatever the flags:
* hook := $00, A OR $C0, A = that byte, Y = 0 (basic.corpus.027 answer 3).
* $FE98 with C set does what $FEA1 does (monitor.carry.001 answer 2, the
* title's call and the examples); with C clear the reference prints in the
* form of the Monitor's Verify command, which OpenII does not do: it stops
* at the BRK at $FE9A, reported as $FE9A.  All keep X and C and return Z
* set, N and V clear (the measured returns), so the tail sets the flags
* with a BIT, which leaves C alone.  OUTPORT's own path, which steps over
* $FE98, goes by OUTPORTX (io.s) to XOUT (text80.s), which sets X and Y
* and comes back to OUTPZ.  Original OpenII code.
            JMP   OUTPORTX
            ERR   *-$FE98           ; $FE98
            BCS   OUTPN
            BRK                     ; $FE9A: $FE98 with C clear
            BRK                     ; (not an entry)
OUTPZ       ORA   #$00              ; Z from A, C kept
            ERR   *-$FE9E           ; $FE9E
            BEQ   :scr
            NOP                     ; (so that $FEA1 starts an instruction)
            ERR   *-$FEA1           ; $FEA1
OUTPN       ORA   #$C0              ; $FEA1 ($FE8B joins here for KSW)
OUTP0       LDY   #$00
            DB    $2C               ; BIT $FDA9: steps over the LDA (OUTSET
:scr        LDA   #>COUT1           ;   sets the flags again)
OUTSET      STY   $00,X
            STA   $01,X
            BIT   OUTP0+1           ; a $00: Z set, N and V clear, C kept
            RTS
