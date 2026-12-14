* OUTPORT ($FE95): output to slot A: CSW := $Cn00, or COUT1 for A = 0;
* A is kept in A2L ($3E).  Returns A = CSW's high byte, X = $36, Y = its low
* byte (basic.disks.001 answer 4), Z set, N, V and C clear
* (monitor.outport.entry.001, monitor.setvid.entry.001).  SETVID ($FE93)
* is LDA #0 falling in; SETKBD joins at OUTSET.  Clobbers A, X, Y.
*
* Two addresses inside it are entered too (basic.corpus.027 answer 3), with
* X naming a zero-page hook: $FE9E, Z set: hook := Y, $FD, A = $FD, Y kept;
* $FE9E with Z clear, or $FEA1 whatever the flags: hook := $00, A OR $C0,
* A = that byte, Y = 0.  Both keep X and C and return Z set, N clear (the
* titles' measured returns).  So the test of A sits just before $FE9E, the
* CLC that OUTPORT's own return needs before that, and the tail sets the
* flags with a BIT, which leaves C alone.  Original OpenII code.
            STA   A2L
            LDX   #CSWL
            LDY   #<COUT1
            CMP   #$00              ; Z from A
            CLC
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
