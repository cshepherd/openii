* READ ($FEFD): cassette into A1..A2 (monitor.cassette.001, cassette.s).
* "ERR" on a bad check, then the bell either way; the data stays as read.
* Returns A = $87, X = 0, Y = $3A, C set, N and Z clear.
            TXA
            TAY
            LDX   #$20              ; CASSR.  ($FF00 is this $20: reset.s BRKRPT)
CASSGO      JSR   HCALLX            ; C: the check failed; X = 0, Y = $2C/$3A
            BCC   :bell
            JSR   PRERR_I           ; "ERR" and the bell
            BRA   :done
:bell       JSR   BELL_I
:done       CPY   #$00              ; N, Z clear, C set
            RTS
