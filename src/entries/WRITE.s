* WRITE ($FECD): A1..A2 to cassette (monitor.cassette.001, cassette.s).  X
* sets the lead tone; the bell after.  Returns A = $87, X = 0, Y = $2C, C
* set, N and Z clear.
            TXA
            TAY
            LDX   #$1C              ; CASSW
            BRA   CASSGO
