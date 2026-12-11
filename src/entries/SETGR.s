* SETGR ($FB40): mixed lo-res graphics, the top 40 rows black, the text
* window rows 20-23, the cursor on row 23; returns as SETTXT (A = BASL,
* Y = BASH, Z set, X kept) with C set (monitor.setgr.entry.001).  Inline:
* 16 of the 27 bytes before TABV.
            LDA   TXTCLR
            LDA   MIXSET
            JSR   CLRTOP_I
            LDA   #20
            JSR   SETWND
            SEC
            RTS
