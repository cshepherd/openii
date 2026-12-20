*==============================================================================
* rstc8.s -- the reset's last internal call (HCALLX $32), in the $C800 ROM,
* which INTC8ROM keeps in sight while the slot ROMs are in.  Original
* OpenII code.
*==============================================================================

* XRST4A (reset.s RESET_I): annunciators 2 and 3 on, then both buttons, in
* the reference's order (open.differences.001 answer 1, cycles 654-669).
* Closed-apple is read and nothing more: no self-test (owner, 2026-12-19).
* X := open-apple's byte, for the cold start (HCALLX keeps X).  The read in the
* $C300 page first sets INTC8ROM, so that this code stays in sight when
* XRST4B switches the slot ROMs in.
XRST4A      BIT   C3MAIN
            BIT   SETAN2
            BIT   SETAN3
            LDA   BUTN1
            LDX   BUTN0
* XRST4B: slot 3's ROM and the slot ROMs in, the internal ROM back, the
* 80STORE and page switches read, page 1 under 80STORE, 80STORE off, slot
* 3's internal ROM: the reference's accesses at cycles 676-787 (open.
* differences.001 answer 1).  The hardware's reset has already put 80COL,
* ALTCHAR, the memory switches and the language card back (open.
* differences.003 answer 5).  HCALLX then switches the slot ROMs in.
* With PAGE2 on under 80STORE, auxiliary $0400 is written twice: a test
* value 8 cycles after the $C055, then its old byte back at 16, and the
* $C054 at 26 (open.differences.004 answer 4: aux $0400-$07FF ends as it
* was; the reference's test value is withheld, $A5 is OpenII's).  Keeps X;
* A and Y are not kept.
XRST4B      STA   SETSLOTC3
            STA   SETSLOTCX
            STA   SETINTCX
            BIT   RDPAGE2
            BIT   RD80STORE
            STA   SET80STORE
            LDA   #$A5              ; the test value
            STA   HISCR             ; cycle 0 (each store writes on its
            LDY   $0400             ;   last cycle): the old byte, aux
            STA   $0400             ; 8: the test value
            NOP                     ; (spacing, to the reference's cycles)
            NOP
            STY   $0400             ; 16: the old byte back
            NOP
            NOP
            NOP
            STA   LOWSCR            ; 26
            STA   CLR80STORE
            STA   SETINTC3
            RTS
