*==============================================================================
* cassedge.s -- READ's edge wait, in the internal $C400 ROM after cassin.s
* (see cassette.s; HCALLX switches the whole internal ROM in).  CEDGE's
* loop is counted in cycles: the three cassette modules end the region, all
* in page $C7, so that no branch of theirs crosses a page (a crossing taken
* branch costs a cycle more).  Original OpenII code.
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
* CASSEND: the end of the cassette's timed code (cassette.s's `*@nocross`).
CASSEND
