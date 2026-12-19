*==============================================================================
* cassedge.s -- READ's edge wait, in the $C3 page's free tail of the internal
* ROM (see cassette.s, cassin.s; HCALLX switches the whole internal ROM in).
* Original OpenII code.
*==============================================================================

* CFIRST: wait for the input to change from what it is now; CASSLVL is
* written only then, at the edge (monitor.read.entry.001: the reference
* writes $2F from the first edge on).  X is not counted.
CFIRST      LDA   TAPEIN
            BMI   :high
:low        LDA   TAPEIN
            BPL   :low
            BMI   :edge
:high       LDA   TAPEIN
            BMI   :high
:edge       STA   CASSLVL
            RTS
* CEDGE: wait for the input to change from CASSLVL, counting X up every 12
* cycles; the new reading goes to CASSLVL.
CEDGE       INX
            LDA   TAPEIN
            EOR   CASSLVL
            BPL   CEDGE
            EOR   CASSLVL
            STA   CASSLVL
            RTS
