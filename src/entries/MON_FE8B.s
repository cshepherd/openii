* MON_FE8B ($FE8B): input from slot A: KSW := $Cn00, or SETKBD's KEYIN for
* A = 0 (basic.corpus.001 answer 3).  SETKBD ($FE89) is LDA #0 falling in.
* Slot n goes on in OUTPORT ($FE95) with X = KSWL.  Original OpenII code.
            LDX   #KSWL
            TAY
            BNE   OUTPN
            JMP   SETKBD_I
