* CLEOLZ ($FC9E): blank from column Y to the end of the window's row.
* $2A takes the Y it is called with, here and at $FC9C
* (monitor.cleolz.entry.001 and monitor.clreol.entry.001, answer 3 of each).
            STY   BAS2L
            JMP   CLEOLZ_I
* CLR80: CLREOL's continuation (2 bytes at $FC9C leave no room for a call).
* CLREOL returns C set, CLEOLZ C clear (monitor.cleolz.carry.001 answer 2).
CLR80       STY   BAS2L
            JMP   CLREOLX
