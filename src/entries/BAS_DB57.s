* BAS_DB57 ($DB57): a space through BASIC's output, whatever A holds
* (basic.corpus.008 answer 1).  The BIT opcode skips BAS_DB5A's load, so
* it goes on to OUTDO with $20, which sets bit 7.  OUTSPC is this load.  Original OpenII code.
OUTSPC      LDA   #$20
            DB    $2C
