*==============================================================================
* cassin.s -- READ's byte input, in the internal $C400 ROM between
* cassette.s, which has the rest, and the edge wait (cassedge.s).  HCALLX
* switches the whole internal ROM in.  Original OpenII code.
*==============================================================================

* CRBYTE: a byte, most-significant bit first, a bit's two half-waves
* together: over about 760 cycles is a 1 (answer 7: half-waves to 376 read
* as 0, from 386 as 1).
CRBYTE      LDA   #$01              ; a marker bit: done when it leaves
:bit        PHA
            LDX   #0
            JSR   CEDGE
            JSR   CEDGE
            PLA
            CPX   #59
            ROL
            BCC   :bit
            RTS
