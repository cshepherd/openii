*==============================================================================
* text40.s -- 40-column text output: row base, cursor motion, scroll, clear,
* text mode and window setup.  Packed with the Monitor into $F800-$FFF9:
* the Monitor must work with $D000-$F7FF replaced (reset.f8only.001).
*
* Original OpenII code.  Behaviour is written to the public descriptions of
* these interfaces; every register and flag contract is pending reference
* measurement (tests/contracts/).
*
* Window model: CH is relative to WNDLFT, so BASL holds the row base PLUS
* WNDLFT and (BASL),CH addresses the cursor cell.  Pending contract
* text40.bascalc.wndlft decides whether callers rely on that.
*==============================================================================

*@unit
* TABV: A -> CV, then VTAB.  Preserves X, Y.
TABV_I      STA   CV
* VTAB_I: BASL/BASH := base of row CV, the window's left edge added.
* Preserves X, Y.  Returns A = BASL, with N, Z and C clear: the last step
* is BASH's (monitor.vtab.entry.001, .vtabz, .tabv, .cr, .lf).  (The VTAB
* entry is inline: LDA CV falling into VTABZ.)
VTAB_I      LDA   CV
            JSR   BASCALW
            LSR   BASH              ; $04-$07 out and back:
            ROL   BASH              ;   N, Z and C clear
            RTS
* BASCALW: BASL/BASH := the base of row A plus WNDLFT.  Returns A = BASL,
* C clear.  Preserves X, Y.
BASCALW     JSR   BASCALC
            ADC   WNDLFT            ; no carry in or out: BASL + WNDLFT < $100
            STA   BASL
            RTS

*@unit
* BASCALC ($FBC1): A = row -> BASL/BASH, that row's address with no window
* offset and no range check.  Row offset is (row&7)*$80 + (row>>3)*$28.
* Returns A = BASL and C clear; N and Z from BASL; V set for an odd row and
* kept for an even one.  Preserves X, Y; one byte of stack
* (monitor.lores.002 answer 5: 46 and 47 cycles with the call).
BASCALC     PHA
            LSR                     ; C: an odd row
            AND   #$03
            ORA   #$04
            STA   BASH
            PLA
            AND   #$18
            BCC   :even
            ADC   #$7F              ; + $80
:even       STA   BASL
            ASL
            ASL                     ; (row&$18)*4: the $80 goes out, C clear
            ORA   BASL
            STA   BASL
            RTS

*@unit
* INIT: $48 := 0, lo-res, page 1, then SETTXT (monitor.init.entry.001).
INIT_I      STZ   SAVEP
* INITLR ($FB33's target) and INITP1 ($F399's, and $FB36's tail): INIT
* without its first steps (basic.corpus.001 answers 2, 3).
INITLR      LDA   LORES
INITP1      LDA   LOWSCR
* SETTXT: text mode and a full-screen window, the cursor on the bottom row.
* Returns A = BASL, Y = BASH, Z set, N and C clear; X kept
* (monitor.settxt.entry.001).
SETTXT_I    LDA   TXTSET
* FULLWND ($FB3C's target): the same without the switch (basic.corpus.001
* answer 1: no soft switch is touched).
FULLWND     LDA   #0
* SETWND: window rows A-23, full width, cursor on row 23.
SETWND      STA   WNDTOP
            STZ   WNDLFT
            LDA   #40
            STA   WNDWDTH
            LDA   #24
            STA   WNDBTM
            DEC
            STA   CV
            JSR   VTAB_I            ; C clear
            LDY   BASH
            BIT   #$00              ; Z set
            RTS

*@unit
* CLEOLZ: blank from column Y to the window's right edge on the BASL row.
* (The CLREOL entry is inline: LDY CH falling into CLEOLZ.)
* 80 columns: CLEOWC (cleowc.s), a run per memory bank (basic.disks.timing.001
* answer 3: HOME and $C300 cost three times the reference's).
* Preserves X.  Returns A = blank.  Clobbers Y.
CLEOLZ_I    BIT   RD80VID
            BPL   :narrow
            PHX
            LDX   #$02              ; CLEOWC: Y := WNDWDTH
            JSR   HCALLX
            PLX
:narrow     LDA   #CHR_SPACE
:loop       CPY   WNDWDTH
            BCS   :done
            STA   (BASL),Y          ; 40 columns: STORECELL's narrow case
            INY
            BNE   :loop
:done       CLC                     ; Y = WNDWDTH, Z set, C clear
            RTS
*@unit
* CLREOLX: CLREOL's ending (from CLR80, $FCA1): the same with C set.
CLREOLX     JSR   CLEOLZ_I
            SEC
            RTS

*@unit
* STORECELL: A -> the cell in column Y of the BASL row.  With the 80-column
* display on, even columns are in auxiliary memory, odd ones in main (TRM87
* p.31), reached through 80STORE and PAGE2; the 80-column firmware sets
* 80STORE and supports only full-width windows.  Preserves A, X, Y.
STORECELL   BIT   RD80VID
            BMI   :wide
            STA   (BASL),Y
            RTS
:wide       PHY
            PHA
            TYA
            LSR
            TAY
            PLA
            BCS   :main
            STA   HISCR
            STA   (BASL),Y
            STA   LOWSCR
            PLY
            RTS
:main       STA   (BASL),Y
            PLY
            RTS

*@unit
* LOADCELL: A <- the cell in column Y of the BASL row.  Preserves X, Y.
LOADCELL    BIT   RD80VID
            BMI   :wide
            LDA   (BASL),Y
            RTS
:wide       PHY
            TYA
            LSR
            TAY
            BCS   :main
            STA   HISCR
            LDA   (BASL),Y
            STA   LOWSCR
            PLY
            RTS
:main       LDA   (BASL),Y
            PLY
            RTS

*@unit
* HOME: blank the window and put the cursor at its top left: the cursor
* there, then CLREOP.  Preserves X; returns A = BASL's low byte, Y = 0.
HOME_I      LDA   WNDTOP
            JSR   TABV_I
            STZ   CH
            BIT   RD80VID           ; the 80-column display: its column too
            BPL   CLREOP_I          ;   (CH alone would not move it)
            STZ   COL80
* CLREOP: blank from the cursor to the end of the window.  The cursor stays.
* Preserves X.
CLREOP_I    LDA   CV
            PHA
            JSR   CURCOL            ; COL80 on the 80-column display
            TAY                     ;   (text80.cursor.002 answer 1)
            JSR   CLEOLZ_I
:row        INC   CV
            LDA   CV
            CMP   WNDBTM
            BCS   :done
            JSR   VTAB_I
            LDY   #0
            JSR   CLEOLZ_I
            BRA   :row
:done       PLA
            STA   CV
* VTABAY: BASL for CV, then A = BASL's low byte and Y = 0, as CLREOP and
* HOME return (monitor.clreop.cursor.001, monitor.home.window.001).
VTABAY      JSR   VTAB_I
            LDY   #0
            LDA   BASL
            RTS


* SCROLL and CLRROW0 are at $FC70 (src/entries/MON_FC70.s).

*@unit
* SCROLLDN: move window rows down one and blank the top row.  The cursor
* stays.  Clobbers A, X, Y.
SCROLLDN    LDX   WNDBTM
:row        DEX
            CPX   WNDTOP
            BEQ   :first
            BCC   :first
            DEX
            TXA
            JSR   BAS2CALC
            INX
            TXA
            JSR   BASCALW
            JSR   COPYROW
            BRA   :row
:first      LDA   WNDTOP
            JSR   BASCALW
            LDY   #0
            JSR   CLEOLZ_I
            JMP   VTAB_I

*@unit
* BAS2CALC: BAS2L/BAS2H := the base of row A.  Preserves X.
BAS2CALC    JSR   BASCALW
            LDA   BASL
            STA   BAS2L
            LDA   BASH
            STA   BAS2H
            RTS

*@unit
* COPYROW: the window's width of row BAS2 into row BASL; in 80 columns both
* halves (the window is the full width there).  Preserves X.
COPYROW     BIT   RD80VID
            BPL   :narrow
            STA   HISCR
            JSR   :forty
            STA   LOWSCR
:forty      LDY   #39
            BRA   :col
:narrow     LDY   WNDWDTH
            DEY
:col        LDA   (BAS2L),Y
            STA   (BASL),Y
            DEY
            BPL   :col
            RTS

*@unit
* COUT1: the default output hook.  Saves Y in YSAV1 ($35).  Preserves X,
* Y; A too, except that $A0-$FF come back masked by INVFLG, as they went
* to the screen ($C1 under INVERSE returns $01).  monitor.cout1.print.001
* answers 2, 3.  N and Z come from Y (it is reloaded last), C as the
* character's path left it: clear for a printed one or a return, set for
* the bell (monitor.prhex.entry.001, .prntyx, .crout1, .bell, .prerr).
* COUTZ ($FDF6) is the same without the mask: A goes to the screen and
* comes back as given (basic.corpus.019 answer 6; David's Midnight Magic).
COUT1_I     CMP   #$A0
            BCC   COUTZ
            AND   INVFLG            ; never $80-$9F after the mask
COUTZ       STY   YSAV1
            PHX
            PHA
            JSR   STOADV
            PLA
            PLX
            LDY   YSAV1
            RTS

*@unit
* STOADV ($FBFD): one character to the 40-column window: A at the cursor
* exactly as given, then advance; $80-$9F are controls, with Y = the
* character.  Clobbers A, X, Y.  $00-$7F are stored as they are, screen
* codes; COUT1 applies INVFLG to $A0-$FF first (monitor.cout1.print.001
* answers 2, 3).  After PUTRAW, A = the new CH and Y = the old one, N set,
* Z and C clear (ADVANCE's compare), or VTAB's return after a wrap
* (basic.corpus.014 answer 4).
STOADV      TAY
            CMP   #$A0
            BCS   PUTRAW
            CMP   #$80
            BCS   PUTCTRL
* PUTRAW: screen code A at the cursor, then advance.
PUTRAW      LDY   CH
            JSR   STORECELL
* ADVANCE: cursor right, to the next line at the window's edge.
ADVANCE     INC   CH
            LDA   CH
            CMP   WNDWDTH
            BCS   NEWLINE
            RTS
PUTCTRL     ORA   #$80
            CMP   #CHR_CR
            BEQ   NEWLINE
            CMP   #CHR_LF
            BEQ   LINEFEED
            CMP   #CHR_BS
            BEQ   BACKSP
            CMP   #CHR_BELL
            BEQ   BELL1_I
            RTS

* NEWLINE: column 0 of the next line, scrolling at the window bottom.
NEWLINE     STZ   CH
* LINEFEED: next line, same column.
LINEFEED    INC   CV
            LDA   CV
            CMP   WNDBTM
            BCC   LFVTAB
            DEC   CV
* SCRLVT (also text80.s's ctrl-W): C comes back set after a scroll, as
* COUT1 returns it (basic.corpus.019 answer 6).
SCRLVT      JSR   SCROLL
            JSR   VTAB_I
            SEC
            RTS
LFVTAB      JMP   VTAB_I

* UPLINE: cursor up a line, stopping at the window top.
UPLINE      LDA   CV
            CMP   WNDTOP
            BEQ   :done
            DEC   CV
            JMP   VTAB_I
:done       RTS

* BACKSP: cursor left; from column 0 to the previous line's last column.
BACKSP      DEC   CH
            BPL   :done
            LDA   WNDWDTH
            DEC
            STA   CH
            BRA   UPLINE
:done       RTS

* BELL1: about a tenth of a second of 1 kHz tone.  Preserves X; returns
* Y = 0, Z and C set (WAIT's carry), A the last speaker read
* (monitor.bell1.entry.001).
BELL1_I     LDY   #$C0
:cycle      LDA   #$0C
            JSR   WAIT
            LDA   SPKR
            DEY
            BNE   :cycle
            RTS

*@unit
* ESCKEY: RDCHAR's escape key and its action; C=1 if escape
* mode continues.  RDCHAR, not the input hook, runs escape mode
* (text80.esc.end.001 answer 1); with the internal 80-column firmware as the hook ($C305, slot-3 ROM
* internal) the firmware reads and acts on the key.
ESCKEY      LDA   KSWH
            CMP   #$C3
            BNE   :std
            LDA   KSWL
            CMP   #$05
            BNE   :std
            BIT   RDC3ROM
            BMI   :std
            JMP   ESC3
:std        JSR   RDKEY
            JSR   UPCASE
            TAY
            LDX   #$04              ; XESCAPE (moncx.s)
            JMP   HCALLX

*@unit
* BANNER ($FB60): clear the text window and put the banner on screen row 0,
* centred, stored straight into main screen memory in normal characters
* (not through COUT, INVFLG ignored; in 80 columns it shows letter-spaced).
* Modes and the window stay; the cursor ends at the window's top left.
* Returns A = $C1, X kept, Y = 0, Z set, C clear (monitor.fb60.banner.001).
* The text is OpenII's own (the reference's is not copied).
* The banner itself is drawn in the internal ROM (moncx.s XBANNER).
BANNER_I    PHX
            LDX   #$18
            JSR   HCALLX
            PLX
            LDA   #$C1
            CLC
            LDY   #$00
            RTS
