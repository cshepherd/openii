* BAS_DB5A ($DB5A): a question mark through BASIC's output, whatever A
* holds (basic.corpus.003 answer 4).  Falls into BAS_DB5C (OUTDO), which
* sets bit 7.  Original OpenII code.
            LDA   #$3F              ; ?
