* SETPWRC ($FB6F): the power-up byte $03F4 := $03F3 EOR $A5; returns it in
* A, flags from A, X and Y kept (basic.disks.001 answer 1).  Inline: the
* load, falling into MON_FB72, which takes the value in A.
            LDA   {SOFTEV+$01}
