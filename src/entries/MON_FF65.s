* $FF65: the Monitor with a bell (basic.corpus.007 answer 1): falls into
* MON ($FF69), which sets the '*' prompt and takes command lines.
            CLD
OLDBELL     JSR   BELL              ; (OLDRST's and reset.s's BRKRPT's too)
