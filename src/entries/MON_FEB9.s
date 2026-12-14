* $FEB9 (CALL -327): A, X, Y and P from SAVEA-SAVEP ($45-$48), then on to
* the address in PCL/PCH ($3A-$3B) with nothing pushed, so a routine there
* that returns goes back to $FEB9's caller; S as it was (basic.corpus.027
* answer 1: WingsOutOfShadow and vaults_of_zurich run the Monitor's MOVE
* this way).  Original OpenII code.
            LDA   SAVEP
            PHA
            LDA   SAVEA
            LDX   SAVEX
            LDY   SAVEY
            PLP
            JMP   (PCL)
