* OUTPORT ($FE95): output to slot A: CSW := $Cn00, or COUT1 for A = 0;
* A is kept in A2L ($3E).  Returns A = CSW's high byte, X = $36, Y = its low
* byte (basic.disks.001 answer 4).  SETVID ($FE93, two bytes) branches to
* SETVIDJ below.
            STA   A2L
            LDX   #CSWL
            TAY
            BEQ   :scr
            ORA   #$C0
            LDY   #$00
            BRA   :set
:scr        LDY   #<COUT1
            LDA   #>COUT1
:set        STY   $00,X
            STA   $01,X
            RTS
SETVIDJ     JMP   SETVID_I
