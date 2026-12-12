* OUTPORT ($FE95): output to slot A: CSW := $Cn00, or COUT1 for A = 0;
* A is kept in A2L ($3E).  Returns A = CSW's high byte, X = $36, Y = its low
* byte (basic.disks.001 answer 4), Z set, N and C clear
* (monitor.outport.entry.001, monitor.setvid.entry.001).  SETVID ($FE93)
* is LDA #0 falling in; SETKBD joins at OUTSET.  Clobbers A, X, Y.
            STA   A2L
            LDX   #CSWL
            TAY
            BEQ   :scr
OUTPN       ORA   #$C0              ; ($FE8B joins here for KSW)
            LDY   #$00
            BRA   OUTSET
:scr        LDY   #<COUT1
            LDA   #>COUT1
OUTSET      STY   $00,X
            STA   $01,X
            CMP   $01,X             ; Z set, N clear
            CLC
            RTS
