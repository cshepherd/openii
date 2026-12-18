* BELL1 ($FBDD): a hundredth of a second of silence, then the tone at $FBE2.
* The first speaker access comes 11664 cycles after the call and the whole
* takes 115964 (monitor.bell1.entry.001 answer 1); the tone alone, entered at
* $FBE2, has no such wait (basic.corpus.003 answer 4).  WAIT's public
* formula, (26 + 27A + 5A*A)/2 cycles, gives 11117 for A = $40.  Inline: all
* 5 bytes before $FBE2.
            LDA   #$40
            JSR   WAIT
