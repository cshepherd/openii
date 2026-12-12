* BAS_D566 ($D566): RUN without a line number (basic.corpus.005 answer 1):
* RUNC clears the variables and puts TXTPTR before the first line; its
* STKINI drops the caller's stack (S $F8) and returns here, and NEWSTT
* runs the program.  It never returns to its caller.  Original OpenII code.
            JSR   RUNC
            JMP   NEWSTT
