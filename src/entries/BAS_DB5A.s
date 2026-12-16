* BAS_DB5A ($DB5A): a question mark through BASIC's output, whatever A
* holds (basic.corpus.003 answer 4).  Falls into BAS_DB5C (OUTDO), which
* sets bit 7.  BASIC's own OUTQST.  Original OpenII code.
OUTQST      LDA   #$3F              ; ?
