* INIT ($FB2F): $48 := 0, then $FB33's INITLR: lo-res, page 1, then
* SETTXT (monitor.init.entry.001; monitor.carry.001 answer 1 for the
* flags).  Inline, so that $FB2F-$FB32 is not a JMP and a byte unused;
* the BRA steps to $FB33.  Original OpenII code.
            STZ   SAVEP
            BRA   MON_FB33
