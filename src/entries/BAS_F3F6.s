* BAS_F3F6 ($F3F6): the page HPAG filled from $1C by HFILLC (hgrcore.s, in
* the internal ROM), which leaves Y = 0 and C; X kept, A = 0, Z set, N
* clear (basic.bas_f3f6.entry.001, basic.corpus.014 answer 1).  HGR2T
* follows, in the room before $F411: HGR2's HPAG := $40 and the join with
* HGR ($F3D8 and $F3E4 are too close together for it).  Original OpenII
* code.
            PHX
            LDX   #$0C
            JSR   HCALLX
            PLX
            LDA   #$00
            RTS
HGR2T       STA   HPAG
            BRA   HGRTAIL
