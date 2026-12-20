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
* WNDLFT and (BASL),CH addresses the cursor cell.  With the 80-column
* display on a byte holds two columns, so BASL is the row base plus HALF of
* WNDLFT, rounded down, and the cell for column c of the window is counted
* from there with one more for an odd left edge (STORECELL): the window is
* columns WNDLFT to WNDLFT + WNDWDTH - 1 exactly (text80.window.001
* answers 3, 4).  Nothing stops a window that ends beyond column 79: the
* bytes after a row are the row eight further down (the same answer).
*==============================================================================

*@unit
* TABV ($FB5B, inline: src/entries/TABV.s) is A -> CV, then VTAB_I: the
* VTAB entry, $FC22 (VTAB.s), LDA CV and on into VTABZ: BASL/BASH := base
* of row CV, the window's left edge added; X and Y kept, A = BASL, the
* flags as VTABZ.s says.

*@unit
* BASCALW: BASL/BASH := the base of row A plus WNDLFT, or plus half of it
* with the 80-column display on.  Returns A = BASL, C clear.  Preserves
* X, Y.
BASCALW     JSR   BASCALC           ; C clear
            LDA   WNDLFT
            BIT   RD80VID
            BPL   :add
            LSR
            CLC
:add        ADC   BASL              ; no carry out: the sum < $100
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
*@at $F8A9
* Preserve INITP1 at $F8AC, the destination encoded at $F399.
* INIT ($FB2F, inline: src/entries/INIT.s) is $48 := 0, then INITLR.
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
* SETWND: window rows A-23, full width, cursor on row 23.  C, D and I come
* back as they went in, Z set, N and V clear (monitor.carry.001 answer 1,
* INIT; SETTXT and the other entries into this path were measured with C
* clear, which this keeps).  The width is
* the display's, whatever the window was: 80 with the 80-column display on
* and the firmware's mode byte not saying it is off, and then $057B is
* cleared; else 40 (text80.window.001 answers 1, 2: 80 for $04FB = $00 and
* $01, 40 for $FF).  Which of its bits the reference looks at is not known
* here.  OpenII takes bit 6: both values the firmware leaves when it is off
* have it ($FF, $F7), and no state it is on in does, but between the two
* bytes of a Pascal GOTOXY.
SETWND      PHP
            STA   WNDTOP
            STZ   WNDLFT
            LDA   #40
            BIT   RD80VID
            BPL   SETWW
            BIT   M80
            BVS   SETWW
            STZ   COL80
            ASL
SETWW       STA   WNDWDTH
            LDA   #24
            STA   WNDBTM
            DEC
            STA   CV                ; CV 23
            LDY   #$07              ; (row 23's BASH, whatever WNDLFT is)
            JSR   BASCALW
            PLP
            LDA   #0                ; N and V from $C015's byte, Z set
            JMP   VTBIT             ;   (open.differences.001 answer 3)

*@unit
* FULLWB ($FB51): the window's width 40 (whatever the display) and bottom
* 24, the cursor on row 23 (BASL = that row plus WNDLFT); WNDLFT, WNDTOP,
* CH and INVFLG stay.  A = BASL, Y = BASH ($07), X kept, N and V clear, C
* and I kept (basic.corpus.033 answer 1).  Z is a by-product: set here.
FULLWB      PHP
            LDA   #40
            JMP   SETWW
* COLDVEC (reset.s COLD): BRKV, the documented normal value, $FA59; SOFTEV,
* BASIC's warm start.  Here to fill $FB57-$FB5A, up to TABV.
COLDVEC     DA    BRKDEF
            DA    BASIC_WARM

*@unit
* CLRCUR: blank from the cursor's column (CLREOL and CLREOP): CLEOLZ from
* CLRCOL's column, COL80 on the 80-column display (text80.cursor.002
* answer 1).
CLRCUR      JSR   CLRCOL
            TAY
            DB    $2C               ; (skips the LDY: BIT $00A0, zero page)
* CLRROW0: blank the row BASL points at (the scrolls, CLREOP's rows, and
* text80.s's ctrl-Q): CLEOLZ from column 0.
CLRROW0     LDY   #0
* CLEOLZ: blank from column Y to the window's right edge on the BASL row.
* (The CLREOL entry is inline: LDY CH falling into CLEOLZ.)
* 80 columns: CLEOWC (cleowc.s), a run per memory bank (basic.disks.timing.001
* answer 3: HOME and $C300 cost three times the reference's), with the blank
* $A0 or $20 by INVFLG's bit 7 and Y one past the last byte
* (text80.clear.inverse.001, .002).
* Preserves X.  Returns A = blank, Z set, C clear.  Clobbers Y.
CLEOLZ_I    BIT   RD80VID
            BMI   CLRWIDE
            LDA   #CHR_SPACE
* (A loop on two pages costs a cycle a cell: 960 a 40-column HOME.)
*@samepage CLRLOOP CLRLEND
CLRLOOP     CPY   WNDWDTH
            BCS   CLRLEND
            STA   (BASL),Y          ; 40 columns: STORECELL's narrow case
            INY
            BRA   CLRLOOP           ; (Y never wraps: the CPY ends it first)
CLRWIDE     PHX
            LDX   #$02              ; CLEOWC
            JSR   HCALLX
            LDA   #CHR_SPACE
            AND   INVFLG            ; its blank: $A0 or $20 by bit 7
            ORA   #$20              ;   (text80.clear.inverse.002)
            PLX
            BIT   #$40              ; Z set: no blank has bit 6 ($FC9C's
*                                     P $37, answer 4); on into CLRLEND
CLRLEND     CLC                     ; 40 columns: Y = WNDWDTH; Z set, C clear
            RTS

*@unit
* CLREOLX: CLREOL's ending (from CLR80, $FCA1): the same with C set.
CLREOLX     JSR   CLRCUR
            SEC
            RTS

*@unit
* STORECELL: A -> the cell in column Y of the window on the BASL row.  With
* the 80-column display on, even columns are in auxiliary memory, odd ones
* in main (TRM87 p.31), reached through 80STORE and PAGE2: 80STORE is
* turned on and PAGE2 read on and off, as the reference stores a character
* (open.differences.003 answer 3: $C01F, $C001 written, $C055 and $C054
* read).  Preserves A, X, Y.
STORECELL   BIT   RD80VID
            BMI   :wide
            STA   (BASL),Y
            RTS
:wide       STA   SET80STORE
            PHY
            PHA
            JSR   WIDEY
            PLA
            STA   (BASL),Y
            BRA   CELLX
* LOADCELL: A <- the cell in column Y of the window on the BASL row.
* Preserves X, Y.  Leaves PAGE2 off.
LOADCELL    BIT   RD80VID
            BMI   :wide
            LDA   (BASL),Y
            RTS
:wide       PHY
            JSR   WIDEY
            LDA   (BASL),Y
CELLX       LDY   LOWSCR            ; (a read: A is kept)
            PLY
            RTS
*@unit
* WIDEY: Y, a column of the window on the 80-column display, becomes its
* byte from BASL, with PAGE2 on if the byte is in auxiliary memory.  BASL
* has half the left edge (BASCALW), so an odd edge is one column more here.
WIDEY       LDA   WNDLFT
            LSR                     ; C: an odd left edge
            TYA
            ADC   #$00
            LSR                     ; the byte; C: an odd column, main memory
            TAY
            BCS   :main
            LDA   HISCR
:main       RTS

*@unit
* HOME: blank the window and put the cursor at its top left: the cursor
* there, then CLREOP.  Preserves X; returns A = BASL's low byte, Y = 0,
* C, D and I as they came in, Z set, N and V clear (monitor.carry.001
* answer 1).  HOME and CLREOP push P on entry; VTABAY, their way out,
* restores it.
HOME_I      PHP
            LDA   WNDTOP
            JSR   TABV
            STZ   CH
            BIT   RD80VID           ; the 80-column display: its column too
            BPL   CLREOPP           ;   (CH alone would not move it)
            STZ   COL80
* After the clear, CH := $057B and $05FB := CV: a window past column 79
* blanks the screen holes too, and then CH is $A0 (text80.window.002).
            JSR   CLREOP_I
            LDA   COL80
            STA   CH
            JSR   ROWCV
            TYA                     ; (ROWCV leaves Y = CV)
            BRA   VTABAY
* CLREOP: blank from the cursor to the end of the window.  The cursor stays.
* Preserves X; returns as HOME.
CLREOP_I    PHP
CLREOPP     LDA   CV
            PHA
            JSR   CLRCUR
:row        INC   CV
            LDA   CV
            CMP   WNDBTM
            BCS   :done
            JSR   VTAB_I
            JSR   CLRROW0
            BRA   :row
:done       PLA
            STA   CV
* VTABAY: BASL for CV (in A), then A = BASL's low byte and Y = 0, as CLREOP
* and HOME return (monitor.clreop.cursor.001, monitor.home.window.001), in
* VTABZ's ending ($FC24, VTABZ.s): P as the caller pushed it; with Y 0, Z
* set and N and V from $C015's byte; C, D and I left alone.
VTABAY      LDY   #0
            JMP   VTABP


* SCROLL is at $FC70 (src/entries/MON_FC70.s).

*@unit
* SCROLLDN: move window rows down one and blank the top row.  The cursor
* stays.  Clobbers A, X, Y.
SCROLLDN    LDX   WNDBTM
            DEX
:row        CPX   WNDTOP            ; X: the row to fill
            BEQ   :first
            BCC   :first
            TXA
            JSR   BASCALW           ; the row to fill
            STA   BAS2L
            LDA   BASH
            STA   BAS2H
            DEX
            TXA
            JSR   BASCALW           ; from the row above it, the next to fill
            JSR   COPYROW
            BRA   :row
:first      LDA   WNDTOP
            JSR   BASCALW
            JSR   CLRROW0
            JMP   VTAB_I

*@unit
* COPYROW: the window's width of row BASL into row BAS2.  Preserves X.
* With the 80-column display on, a window of W columns is the first
* (W+1)/2 bytes from BASL in auxiliary memory and the first W/2 in main
* memory.  That is right for an even left edge.  From an odd one the window
* starts a column later and the halves change places (text80.window.001
* answer 4): main memory's first (W+1)/2 bytes, and auxiliary memory's
* bytes 1 to W/2, its byte 0 being the column left of the window: copied
* with the rest and put back.  (From an even edge byte 0 is written
* again with what it was copied as.)
COPYROW     LDA   WNDWDTH
            BIT   RD80VID
            BPL   :all              ; 40 columns: WNDWDTH bytes
            LSR                     ; W/2; C: an odd width
            PHA                     ; main memory's count
            ADC   #$00              ; (W+1)/2: auxiliary memory's
            TAY
            STA   HISCR
            LDA   WNDLFT
            LSR
            LDA   (BASL)            ; an even edge: byte 0 as copied
            BCC   :keep
            PLA                     ; an odd edge: W/2 + 1 in auxiliary
            PHY                     ;   memory, then (W+1)/2 in main
            TAY
            INY
            LDA   (BAS2L)           ; the byte left of the window, kept
:keep       PHA
            JSR   :run
            PLA
            STA   (BAS2L)
            STA   LOWSCR
            PLA
:all        TAY
:run        DEY
            BMI   COPYEND
* A page crossing here costs a cycle per taken branch during SCROLL.
*@samepage COPYCOL COPYEND
COPYCOL     LDA   (BASL),Y
            STA   (BAS2L),Y
            DEY
            BPL   COPYCOL
COPYEND     RTS

*@unit
* COUT1: the default output hook.  Saves Y in YSAV1 ($35).  Preserves X,
* Y; A too, except that $A0-$FF come back masked by INVFLG, as they went
* to the screen ($C1 under INVERSE returns $01).  monitor.cout1.print.001
* answers 2, 3.  N and Z come from Y (it is reloaded last), C as the
* character's path left it: clear for a printed one or a return, set for
* the bell (monitor.prhex.entry.001, .prntyx, .crout1, .bell, .prerr).
* COUTZ ($FDF6) is the same without the mask: A goes to the screen and
* comes back as given (basic.corpus.019 answer 6; David's Midnight Magic).
* RD80VID is read first, as the reference reads it in every call
* (monitor.prhex.entry.001, .bell.entry.001; open.differences.003 answer
* 3).  On the 80-column display the character goes to the firmware's
* output in the internal ROM (OUTF, io.s), unmasked, and comes back as
* given.  On the 40-column one the store reads nothing more (PUTRAW), so
* a character costs one read of $C01F, as measured.  COUTZ is the same
* with C clear: no mask.
COUTZ       CLC
            DB    $24               ; (skips the SEC: BIT $38, zero page)
COUT1_I     SEC
            STY   YSAV1
            PHX
            BIT   RD80VID           ; (keeps C)
            BMI   COUTW
            BCC   COUTP
            CMP   #$A0
            BCC   COUTP
            AND   INVFLG            ; never $80-$9F after the mask
COUTP       PHA
            JSR   STOADV
COUTX       PLA
            PLX
            LDY   YSAV1
            RTS
COUTW       PHA
            TAY                     ; (HCALLX takes A)
            LDX   #$0A              ; OUTF (io.s)
            JSR   HCALLX
            BRA   COUTX

*@unit
* ADVANCE ($FBF4): cursor right, to the next line at the window's edge:
* A = the new CH, N and C from comparing it with WNDWDTH; X and Y kept
* (basic.corpus.035 answer 3).  Nine bytes, so that its RTS is $FBFC,
* which returns at once (basic.corpus.006 answer 2), and STOADV follows on
* $FBFD.  The unit starts at $FBF1 with the way to NEWLINE.
ADVNL       JMP   NEWLINE           ; $FBF1
ADVANCE     INC   CH
            LDA   CH
            CMP   WNDWDTH
            BCS   ADVNL
ADVRTS      RTS                     ; $FBFC
* STOADV ($FBFD): one character to the 40-column window: A at the cursor
* exactly as given, then advance; $80-$9F are controls, with Y = the
* character.  Clobbers A, X, Y.  $00-$7F are stored as they are, screen
* codes; COUT1 applies INVFLG to $A0-$FF first (monitor.cout1.print.001
* answers 2, 3).  After PUTRAW, A = the new CH and Y = the old one, N set,
* Z and C clear (ADVANCE's compare), or VTAB's return after a wrap
* (basic.corpus.014 answer 4).  Up to BACKSP's $FC10.  The store is the
* 40-column display's alone: COUT1 sends the 80-column display's to the
* firmware, having read RD80VID already.
STOADV      TAY
            BPL   PUTRAW            ; low screen codes
            CMP   #$A0
            BCC   STOCTL            ; only $80-$9F
* PUTRAW: screen code A at the cursor, then advance.
PUTRAW      LDY   CH
            STA   (BASL),Y
            BRA   ADVANCE
STOCTL      JMP   PUTCTRL

*@unit
PUTCTRL                             ; STOADV passes only $80-$9F here
            CMP   #CHR_CR
            BEQ   NEWLINE
            CMP   #CHR_LF
            BEQ   LINEFEED
            CMP   #CHR_BELL
            BEQ   :bell
            CMP   #CHR_BS
            BNE   PUTRTS            ; (C is the same from either compare)
            JMP   BACKSP            ; ($FC10)
:bell       JMP   BELL1             ; ($FBDD: COUT1's bell has BELL1's wait
*                                     before the tone, 116055 cycles in
*                                     all: monitor.cout1.print.001 answer 2)

* NEWLINE: column 0 of the next line, scrolling at the window bottom.
NEWLINE     STZ   CH
* LINEFEED: next line, same column.  LFCHK ($FC68's target): CV kept if
* above WNDBTM, else one less and the window scrolled; then VTAB
* (basic.corpus.035 answer 3: Summer and Winter Games call $FC68).
LINEFEED    INC   CV
LFCHK       LDA   CV
            CMP   WNDBTM
            BCC   LFVTAB
            DEC   CV
* SCRLVT (also text80.s's ctrl-W): C comes back set after a scroll, as
* COUT1 returns it (basic.corpus.019 answer 6).
SCRLVT      JSR   SCROLL
            JSR   VTAB_I
            SEC
PUTRTS      RTS
LFVTAB      JMP   VTAB_I

* (UPLINE and BACKSP, the cursor up and left, are at $FC1A and $FC10.)

*@unit
* BELL1's tone: about a tenth of a second of 1 kHz: BELLTONE for 192.
* Preserves X; returns Y = 0, Z and C set (WAIT's carry), A the last
* speaker read (monitor.bell1.entry.001).  Placed at $FBE2, so BELL1's own
* five bytes at $FBDD (src/entries/BELL1.s: the wait before the tone) fall
* into it, and BELLTONE is at $FBE4 (CALL -1052): Y toggles of the speaker
* 546 cycles apart (256 for Y = 0), returning N and V clear too
* (basic.corpus.025 answer 5).
BELL1_I     LDY   #$C0
BELLTONE    LDA   #$0C              ; WAIT: 535 cycles with its JSR
            JSR   WAIT
            LDA   SPKR
            DEY
            BNE   BELLTONE
            RTS

*@unit
* ESCKEY: RDCHAR's escape key and its action; C=1 if escape
* mode continues.  RDCHAR, not the input hook, runs escape mode
* (text80.esc.end.001 answer 1).  The internal 80-column firmware reads and
* acts on the key when it read the ESC: b3 of $04FB, which its input sets
* and its output clears, so the input hook may point into RAM or a DOS
* (text80.esc.hooked.001 answers 1-3, 5).  With b7 set too (the firmware
* off: $FF at reset), only while the 80-column display is on (answer 4).
ESCKEY      LDA   #$08
            BIT   M80
            BEQ   ESCSTD
            BPL   :fw
            BIT   RD80VID
            BPL   ESCSTD
:fw         BIT   RDC3ROM
            BMI   ESCSTD
            JMP   ESC3              ; (which may come back to ESCSTD)
ESCSTD      JSR   RDKEY
            TAY                     ; (XESCAPE takes a-z as A-Z)
            LDX   #$04              ; XESCAPE (text80.s)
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
