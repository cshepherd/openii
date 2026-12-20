*==============================================================================
* rstc1.s -- the first half of the reset's last internal call, in the $C100
* ROM (HCALLX $34); rstc8.s has the rest.  Original OpenII code.
*==============================================================================

* XRST4A (reset.s RESET_I): annunciators 2 and 3 on, then both buttons, in
* the reference's order (open.differences.001 answer 1, cycles 654-669).
* Closed-apple is read and nothing more: no self-test (owner, 2026-12-19).
* C := open-apple, for the cold start (HCALLX keeps C).  The read in the
* $C300 page first sets INTC8ROM, so that XRST4B in the $C800 ROM stays in
* sight when it switches the slot ROMs in.
XRST4A      BIT   C3MAIN
            BIT   SETAN2
            BIT   SETAN3
            LDA   BUTN1
            LDA   BUTN0
            ASL
            JMP   XRST4B
