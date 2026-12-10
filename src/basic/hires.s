* hires.s -- BASIC's high-resolution graphics statements: HGR, HGR2,
* HCOLOR=, HPLOT, DRAW, XDRAW, ROT=, SCALE=.  The drawing itself is in
* hgrcore.s, in the internal $C400-$C7FF ROM, reached through HCALLX.  Original OpenII code (MIT),
* written from the Applesoft manual (AS pp.87-99, App. L) and the IIe
* Technical Reference Manual (TRM87 pp.23-37: the display map and dot bits).
*
* The screen: 192 rows of 40 bytes; row Y starts at
*   page + $400*(Y mod 8) + $80*((Y div 8) mod 8) + $28*(Y div 64)
* (TRM87 pp.31-32, Figure 2-9).  Bits 0-6 are seven dots, bit 0 leftmost;
* bit 7 picks the colour group (TRM87 pp.23-24).
*
* Choices the manuals leave open (contract basic.hires.001): which of HCOLOR
* 5 and 6 is which group; quarter turns only for ROT=; dots off the screen
* are skipped; the collision counter counts dots a shape lands on that were
* already lit; after DRAW the pen is back where the shape started.

*@unit
* HGR2: full screen, page 2.  HGR: four text lines, page 1 (AS pp.87-88).
* Clear first, then switch the display, so the old picture never shows.
HGR2S       LDA   #$40
            JSR   HCLEAR
            LDA   MIXCLR
            LDA   HISCR
            JMP   HSHOW
HGRS        LDA   #$20
            JSR   HCLEAR
            LDA   MIXSET
            LDA   LOWSCR
HSHOW       LDA   HIRES
            LDA   TXTCLR
            RTS

*@unit
* HCLEAR: A = the page's high byte; it becomes the drawing page, blacked.
HCLEAR      STA   HPAG
            LDX   #$00
            JMP   HCALLX

*@unit
* INSLEN ($F88E): the opcode decoder in insds.s, through HCALLX; Y = 0 on
* return (monitor.f88e.insds.001).
INSLEN_I    STA   INSOP
            LDX   #$0E
            JMP   HCALLX

*@unit
* HCALLX: call hgrcore.s routine X (0, 2, 4, 6) with the internal $C100-$CFFF
* ROM switched in, then put INTCXROM back as the caller had it (TRM87
* Table 4-7: RDCXROM bit 7, SETINTCX, SETSLOTCX).
HCALLX      LDA   RDCXROM
            PHA
            STA   SETINTCX
            JSR   :go
            PLA
            BMI   :keep
            STA   SETSLOTCX
:keep       RTS
:go         LDA   {HCXTAB+$01},X
            PHA
            LDA   HCXTAB,X
            PHA
            RTS
HCXTAB      DA    {HCLRC-$01}
            DA    {HDOTC-$01}
            DA    {HLINC-$01}
            DA    {HSHPC-$01}
            DA    {HPOSC-$01}
            DA    {HPLOTC-$01}
            DA    {HFILLC-$01}
            DA    {INSDSC-$01}           ; $0E: $F88E's decoder (insds.s)
            DA    {LISTC-$01}            ; $10: the Monitor's L (disasm.s)

*@unit
* HCOLOR= 0-7 (AS p.89).  The byte is the pattern for an even byte column:
* 1 and 5 light odd dots, 2 and 6 even dots (TRM87 p.24); 4-7 set bit 7.
HCOLS       JSR   GETBYT
* HCOLX ($F6EC): HCOLOR= X from machine code: the byte to $E4 and A, X and
* Y kept; 8 or more is ?ILLEGAL QUANTITY (basic.disks.001 answer 2).
HCOLX       CPX   #$08
            BCS   :bad
            JMP   BAS_F6F0          ; the colour byte (basic.hires.f6f0.001)
:bad        JMP   FCERR
HCTAB       DB    $00,$2A,$55,$7F,$80,$AA,$D5,$FF

*@unit
* Entries programs call directly (basic.disks.001 answers 2, 4), A = the
* vertical position, X/Y = the horizontal (low/high):
* HPOSNE ($F411): the pen there; $26-$27 the row's address on page $E6,
*   $E5 the byte column, $30 the dot's bit plus bit 7, $1C HCOLOR's
*   pattern for the column.  Returns A = 0, Y = the byte column.
* HPLOTE ($F457): the same, then the dot in that pattern.
* HFILLE ($F3F6): page $E6 filled with the pattern in $1C (odd columns
*   adjusted); A ignored; returns A = 0, Y = 0, X kept.
HPOSNE      PHA
            LDA   #$08
            BRA   HPOSGO
HPLOTE      PHA
            LDA   #$0A
HPOSGO      STX   HGRX
            STY   {HGRX+$01}
            TAX
            PLA
            STA   HGRY
            JSR   HCALLX
            LDA   #$00
            LDY   HCOLB
            RTS
HFILLE      PHX
            LDX   #$0C
            JSR   HCALLX
            PLX
            LDA   #$00
            TAY
            RTS

*@unit
* ROT= and SCALE=, 0-255 each (AS p.99).
ROTS        JSR   GETBYT
            STX   HROT
            RTS

*@unit
SCALES      JSR   GETBYT
            STX   HSCALE
            RTS

*@unit
* HPLOT x,y [TO x,y ...] and HPLOT TO x,y [TO ...] (AS pp.89-90).
HPLOTS      CMP   #TOTK
            BEQ   :to
            JSR   HGETXY
            JSR   HMOVE
            LDA   HGRHC
            JSR   HDOT
:more       JSR   CHRGOT
            CMP   #TOTK
            BNE   :done
:to         JSR   CHRGET
            JSR   HGETXY
            JSR   HLINTO
            JMP   :more
:done       RTS

*@unit
* HGETXY: parse "x,y" into LINNUM (x) and X (y); x 0-279, y 0-191 (AS p.90).
HGETXY      JSR   GETNUM
            LDA   {LINNUM+$01}
            BEQ   :xok
            CMP   #$01
            BNE   :bad
            LDA   LINNUM
            CMP   #$18              ; 280 = $118
            BCS   :bad
:xok        CPX   #192
            BCS   :bad
            RTS
:bad        JMP   FCERR

*@unit
* HMOVE: $E0-$E2 and the plotting position ($26-$27, $E5, $30) to
* (LINNUM, X), as HPLOT x,y and DRAW ... AT x,y set both (basic.hires.pen.001
* answer 5).
HMOVE       LDA   LINNUM
            STA   HGRX
            LDA   {LINNUM+$01}
            STA   {HGRX+$01}
            STX   HGRY
            LDX   #$08              ; HPOSC
            JMP   HCALLX

* HPENXY: the plotting position, as $26-$27 (the row's address), $E5 (the
* byte column) and $30 (the dot's bit) hold it, back into HGRX/HGRY.  The
* position lives only in those bytes (basic.hires.pen.001 answer 2): DRAW
* without AT and HPLOT TO start from it.  Called from hgrcore.s.
* x = 7 x $E5 + the dot's bit number.
HPENXY      LDA   HMASK
            LDX   #$FF
:bit        INX
            LSR
            BCS   :gotb
            CPX   #$06
            BCC   :bit
:gotb       TXA
            STZ   {HGRX+$01}
            LDY   HCOLB
            BEQ   :xd
:x7         CLC
            ADC   #$07
            BCC   :nc
            INC   {HGRX+$01}
:nc         DEY
            BNE   :x7
:xd         STA   HGRX
* y: bits 0-2 from $27 bits 2-4, bit 3 from $26 bit 7, bits 4-5 from $27
* bits 0-1, bits 6-7 from $26 bits 5-6 (HPOSN's map, inverted).
            LDA   HBASL
            ASL
            LDA   HBASH
            AND   #$03
            ROL
            ASL
            ASL
            ASL
            STA   HGRY
            LDA   HBASH
            LSR
            LSR
            AND   #$07
            TSB   HGRY
            LDA   HBASL             ; the third: $26 bits 5-6 ($00, $28, $50)
            AND   #$60
            ASL
            TSB   HGRY
            RTS

*@unit
* HDOT: plot the pen's dot in colour byte A; it becomes the last dot.
HDOT        STA   HLASTC
            LDX   #$02
            JMP   HCALLX

*@unit
* HLINTO: from the pen to (LINNUM, X) in the last dot's colour, both ends
* drawn, the pen ending there.  There is no 'no dot yet' state: before any
* HPLOT the line starts wherever $E0-$E2 point (basic.hires.001 answer 8;
* nothing writes $EB, answer 2).
HLINTO      STX   LY2
            LDA   LINNUM
            STA   LX2
            LDA   {LINNUM+$01}
            STA   {LX2+$01}
            LDX   #$04
            JMP   HCALLX

*@unit
* DRAW n [AT x,y] and XDRAW n [AT x,y] (AS pp.92-99).  n is 1 to the table's
* count (its first byte); shape n's offset from the table is at table+2n.
DRAWS       LDA   #$00
            BEQ   HDRAWM
XDRAWS      LDA   #$80
HDRAWM      PHA
            JSR   GETBYT
            TXA
            PHA
            JSR   CHRGOT
            CMP   #ATTK
            BNE   :here
            JSR   CHRGET
            JSR   HGETXY
            JSR   HMOVE
:here       PLA
            TAX                     ; n
            PLA
            STA   DMODE
            TXA
            BEQ   :bad
            LDY   #$00
            CMP   (HSHAPE),Y
            BEQ   :ok
            BCS   :bad
:ok         ASL                     ; table + 2n, 16-bit
            STA   SPTR
            LDA   #$00
            ROL
            STA   {SPTR+$01}
            CLC
            LDA   SPTR
            ADC   HSHAPE
            STA   SPTR
            LDA   {SPTR+$01}
            ADC   {HSHAPE+$01}
            STA   {SPTR+$01}
            LDA   (SPTR),Y          ; the offset, low then high
            TAX
            INY
            LDA   (SPTR),Y
            TAY
            CLC
            TXA
            ADC   HSHAPE
            STA   SPTR
            TYA
            ADC   {HSHAPE+$01}
            STA   {SPTR+$01}
            LDX   #$06
            JMP   HCALLX
:bad        JMP   FCERR

