* GETLN ($FD6A): COUT the prompt, then GETLN1.  Falls into GETLN1: the
* five bytes between the two entries are exactly these two instructions.
            LDA   PROMPT
            JSR   COUT
