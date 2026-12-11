* CLEOLZ ($FC9E): blank from column Y to the end of the window's row.
            JMP   CLEOLZ_I
* CLR80: CLREOL's continuation (2 bytes at $FC9C leave no room for a call).
* CLREOL returns C set, CLEOLZ C clear (monitor.cleolz.carry.001 answer 2).
CLR80       JSR   CURCOL
            TAY
            JMP   CLREOLX
