* OUTPORT ($FE95): output to slot A: CSW := $Cn00, or COUT1 for A = 0;
* A is kept in A2L ($3E).  Returns A = CSW's high byte, X = $36, Y = its low
* byte (basic.disks.001 answer 4), Z set, N and V clear, C as it came in
* (monitor.outport.entry.001, monitor.setvid.entry.001, monitor.carry.001
* answer 1).  SETVID ($FE93) is LDA #0 falling in; SETKBD and $FE8B
* share its way (PORTY, io.s), which goes by HCALLX to XOUT or XINP
* (text80.s) and ends at OUTSET (io.s).  Clobbers A, X, Y.  It runs on
* into $FE98, $FE9E and $FEA1, which are entered too (their own files).
* Original OpenII code.
            JMP   OUTPORTX
