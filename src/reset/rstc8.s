*==============================================================================
* rstc8.s -- the second half of the reset's last internal call, in the $C800
* ROM, which INTC8ROM keeps in sight while the slot ROMs are in (rstc1.s).
* Original OpenII code.
*==============================================================================

* XRST4B: slot 3's ROM and the slot ROMs in, the internal ROM back, the
* 80STORE and page switches read, page 1 under 80STORE, 80STORE off, slot
* 3's internal ROM: the reference's accesses at cycles 676-787 (open.
* differences.001 answer 1).  The hardware's reset has already put 80COL,
* ALTCHAR, the memory switches and the language card back (open.
* differences.003 answer 5).  HCALLX then switches the slot ROMs in.
* Keeps C.
XRST4B      STA   SETSLOTC3
            STA   SETSLOTCX
            STA   SETINTCX
            BIT   RDPAGE2
            BIT   RD80STORE
            STA   SET80STORE
            STA   HISCR
            STA   LOWSCR
            STA   CLR80STORE
            STA   SETINTC3
            RTS
