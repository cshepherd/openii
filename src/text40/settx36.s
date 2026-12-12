*==============================================================================
* settx36.s -- $FB36's switch accesses before INIT's tail.
*
* Original OpenII code.  The order of accesses is basic.corpus.001
* answer 3's; what each switch does is not this routine's concern.
*==============================================================================

*@unit
* SETTX36 ($FB36): page 1, text, annunciators 0 and 1 off and 2 and 3 on,
* page 2 then page 1 written, then INITP1: page 1 read, text, whole-screen
* window, CV 23.  X kept.
SETTX36     LDA   LOWSCR
            LDA   TXTSET
            LDA   CLRAN0
            LDA   CLRAN1
            LDA   SETAN2
            LDA   SETAN3
            STA   HISCR
            STA   LOWSCR
            JMP   INITP1
