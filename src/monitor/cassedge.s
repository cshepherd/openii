*==============================================================================
* cassedge.s -- READ's edge wait, in the $C3 page's free tail of the internal
* ROM (see cassette.s, cassin.s; HCALLX switches the whole internal ROM in).
* Original OpenII code.
*==============================================================================

* CFIRST: CASSLVL := the input now, then CEDGE: wait for it to change,
* counting X up every 12 cycles; the new reading goes to CASSLVL.
CFIRST      LDA   TAPEIN
            STA   CASSLVL
CEDGE       INX
            LDA   TAPEIN
            EOR   CASSLVL
            BPL   CEDGE
            EOR   CASSLVL
            STA   CASSLVL
            RTS
