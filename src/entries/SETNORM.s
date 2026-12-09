* SETNORM ($FE84): normal output, Y = $FF.  Exactly fills the five bytes
* before SETKBD.
            LDY   #$FF
SETIFLG     STY   INVFLG
            RTS
