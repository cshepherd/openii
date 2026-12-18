* IOSAVE ($FF4A): A, X, Y, P and S (IOSAVE's own, the return address on
* top) to the register save area; CLD.  Returns A = the saved P, X = the
* saved S, Y kept (monitor.iosave.regs.001 answers 1-3).  Inline, falling
* into IORTS's RTS at $FF58.  Original OpenII code.
            STA   SAVEA
            STX   SAVEX
            STY   SAVEY
            PHP
            PLA
            STA   SAVEP
            TSX
            STX   SAVES
            CLD
