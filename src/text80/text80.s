*==============================================================================
* text80.s -- the 80-column firmware's behaviour (work package C).
*
* Original OpenII code, written to the Apple IIe Technical Reference Manual
* (1987) ch. 3: activation, the control characters of Table 3-3b, the escape
* codes of Table 3-6, and the Pascal 1.1 entries (Tables 3-9, 3-10, 6-7).
* These routines run with the motherboard ROM readable: every way in passes
* through WRAP80 (c8.s), which switches the ROM in around the call.  None of
* them may call COUT or RDKEY (they ARE those hooks while active).
*
* State lives in slot 3's screen holes (defs.s, M80 and below).  What the
* manual leaves open (e.g. what a width change does to the screen: the text
* stays) is in the contracts tests/contracts/text80.*.
*==============================================================================

F_IN        EQU   1
F_ESC       EQU   2                 ; RDCHAR's escape key (ESC3)
F_KEYIN     EQU   3                 ; the Monitor's key wait on the 80-column
*                                     display (KEYWIDE, io.s)
F_INIT      EQU   4                 ; below it: the three that wait for a key
F_PINIT     EQU   $85               ;   (WRAP80 leaves CH alone for those)
F_PWRITE    EQU   $86               ; (Pascal's read and status are not
*                                     WRAP80's: c3page.s)

F80TAB      DA    IN80,ESCK80,KIN80,INIT80,PINIT80,PWRITE80

* ACT80: firmware on, hooks to BASICIN/BASICOUT, 80 columns.
ACT80       LDA   #$01              ; active, MouseText off: $01 (text80.holes.001)
            STA   M80
            LDA   #<BASICOUT
            STA   CSWL
            LDA   #<BASICIN
            STA   KSWL
            LDA   #>BASICOUT        ; (both in the $C3 page)
            STA   CSWH
            STA   KSWH
            ERR   {BASICOUT/$0100}-{BASICIN/$0100}
* SET80: the 80-column display, a full window, cleared.
SET80       STA   SETALTCHAR
            JSR   ON80
            JMP   HOME_I
* XINP, XOUT (HCALLX $2C, $2A): every $FE8B and $FE95 comes here (PORTY,
* io.s), Y = the slot, and the hook is set as the Monitor's code sets it
* (OUTPZ, OUTSET: src/entries/OUTPORT.s; the caller came through the ROM,
* so it is readable).  Slot 0 with the firmware on is the firmware's:
* - PR#0 leaves the firmware first: 40 columns, $04FB $FF and COUT1 before
*   the statement ends (text80.window.002 answers 1 to 3); the input hook
*   follows at the next key (IN80).  Not measured: the cursor when PR#0
*   comes in the middle of a line in 80 columns; OpenII keeps it where it
*   is, as every width change does.
* - IN#0 points the input hook at the firmware's input, $C305, and nothing
*   else changes (text80.window.002 answer 3, text80.quit.001 answer 4).
* "On" is b7 and b6 of $04FB both clear, OpenII's reading of four values:
* $01 and $09 are on, $00 is taken as on, $FF and $57 are not
* (text80.quit.001 answer 4; which bit of $57 counts was not measured).
* C is kept but by PR#0's leaving (no compare on the other ways).
XINP        LDX   #KSWL
            DB    $2C               ; BIT $36A2 (RAM): steps over the LDX
XOUT        LDX   #CSWL
            TYA
            BNE   :std
            BIT   M80
            BMI   :std
            BVS   :std
            TXA                     ; which hook: CSWL $36 has bit 1, KSWL
            AND   #$02              ;   $38 not
            BNE   :quit
            LDY   #<BASICIN
            LDA   #>BASICIN
            JMP   OUTSET
:quit       JSR   CURCOL            ; in 80 columns the column is $057B and
            STA   CH                ;   CH was left 0: the cursor stays put
            JSR   HOLES             ; $057B and $05FB take the cursor (seen
            LDA   #$FF              ;   when $04FB was poked to $00 and the
            JSR   QUITD             ;   firmware never started: text80.quit.001
            LDX   #CSWL             ;   answer 4b)
            LDA   #$00              ; A: the slot
:std        LDY   XLOW-CSWL,X       ; COUT1 or KEYIN's low byte
            STA   A2L
            JMP   OUTPZ
XLOW        DB    <COUT1,0,<KEYIN   ; (by CSWL, -, KSWL)
            ERR   KSWL-CSWL-2
* QUITD: the display's part of leaving the firmware: $04FB with b7 set (A),
* the primary character set, then SET40's 40 columns, text and cursor
* kept (auxiliary memory is left as it was).  With 80STORE off there are
* 40 columns already and nothing is converted: the window stays as it is
* (text80.quit.001 answer 4: the firmware never started, $04FB poked to
* $00, PR#0 leaves a POKEd window alone; after ESC 4 the window is the full
* one already).
QUITD       STA   M80
            STA   CLRALTCHAR
            BIT   RD80STORE
            BPL   SETRTS
* SET40: 40 columns with the firmware still active.  Not a clear: each
* row keeps its first 40 characters and the cursor its row; ALTCHAR stays
* (text80.width.001 answer 1).  The cursor keeps its column too
* (text80.esc.hooked.001 answer 2, text80.width.002 answer 4 and note);
* past the 40-column edge it goes to column 0 (OpenII's: not measured).
* Columns are copied from the right: main byte y, written at step y, held
* column 2y+1, which no later (smaller) column needs.
SET40       LDA   #40
            JSR   WIN               ; the full window first: the cells are
            LDX   #23               ;   the screen's columns, not a window's
:row        TXA
            JSR   BASCALC
            LDY   #39
:cell       JSR   LOADCELL          ; leaves PAGE2 off: the store is main
            STA   (BASL),Y
            DEY
            BPL   :cell
            DEX
            BPL   :row
            STA   CLR80COL
            STA   CLR80STORE
            LDA   CH
            CMP   #40
            BCC   SETVT
            STZ   CH
SETVT       JMP   VTAB_I
* SET80R: ctrl-R and ESC 8: from 40 columns back to 80 with the text kept.
* Each row's 40 characters go to columns 0-39 (even columns auxiliary, odd
* main) and columns 40-79 are blanked with $A0; the window is the full 80
* whatever it was; the cursor keeps its row and column.  In 80 columns
* already it changes nothing (text80.width.002 answers 1-5).  Columns are
* copied from the left: main byte y is read at step y, and the stores so
* far reached main bytes 0 to (y-1)/2 only.
SET80R      BIT   RD80VID
            BMI   WINX
            JSR   ON80
            LDX   #23
:row        TXA
            JSR   BASCALC
            LDY   #0
:cell       LDA   (BASL),Y          ; main: STORECELL leaves PAGE2 off
            CPY   #40
            BCC   :put
            LDA   #CHR_SPACE
:put        JSR   STORECELL
            INY
            CPY   #80
            BCC   :cell
            DEX
            BPL   :row
            BRA   SETVT
* ON80: the 80-column display and its full window.
ON80        STA   SET80STORE
            STA   SET80COL
            LDA   #80
* WIN: a full window A columns wide.
WIN         STA   WNDWDTH
            STZ   WNDLFT
            STZ   WNDTOP
            LDA   #24
            STA   WNDBTM
WINX
SETRTS      RTS

* QUIT80: firmware off: the display's part (QUITD), then both hooks to
* COUT1 and KEYIN.  $04FB: $F7 after ctrl-U, $FF after ESC ctrl-Q
* (text80.holes.001 answer 1, text80.holes.002 answer 2).  The text is
* kept, as after PR#0; what the reference's screen holds after these two is
* asked in text80.quit.001.
ESCQ80      LDA   #$FF
            DB    $2C               ; BIT abs: steps over the LDA
QUIT80      LDA   #$F7
            JSR   QUITD
            JSR   SETVK             ; SETVID, SETKBD (reset.s); $04FB has b7
*                                     set by now: OUTPORT does not come back
            LDA   #CHR_CANCEL       ; ESC ctrl-Q: RDCHAR hands ctrl-X to its
            RTS                     ;   caller (io.s); nothing to ctrl-U

* ---- output (BASICOUT) -------------------------------------------------------

* FOUT80: $C307's output, WRAP80's work for OUT80 without its general
* dispatch (an 80-column character cost 430 cycles against the reference's
* 274, basic.disks.timing.001 answer 3).  The same steps in the same order:
* MSLOT, the ROM in, A to $067B, the column in (SYNCIN), OUT80, the column
* out (SYNCOUT), the language card back; returns A with N and Z from it, C
* and V as OUT80 left them, X and Y kept.  The caller's A is on the stack.
FOUT80      PHX
            PHY
            TAX                     ; the caller's A (ROMIN keeps X; Y stays
            JSR   ROMIN             ;   the caller's: ctrl-] stores it at $2A,
*                                     CLREOL).  MSLOT, and the ROM in
            PHA                     ; stack: LC code, Y, X, A
            STX   R80A
            LDA   CH                ; SYNCIN
            CMP   CHSEEN
            BNE   :col
            LDA   COL80
:col        CMP   WNDWDTH
            BCC   :colok
            LDA   #$00
:colok      STA   CH
            LDA   #$08              ; OUT80: b3 of $04FB off
            TRB   M80
            TXA                     ; (X: no control's input)
            JSR   OUT80A
            PHP                     ; the call's C and V
            JSR   HOLES             ; the column and row out (io.s)
            BIT   RD80VID
            BPL   :keep
            STZ   CH
:keep       LDA   CH
            STA   CHSEEN
            PLP
            PLA                     ; the LC code
            JSR   ROMOUT            ; (keeps C and V)
            PLY
            PLX
            PLA                     ; the caller's A: N and Z from it
            RTS

* INIT80: the $C300 entry (PR#3 / IN#3, or a program's JSR $C300).  Turns the
* firmware on, then does what the call was for: input if KSW pointed at
* $C300, output of A otherwise (into OUT80 with A already stacked).
INIT80      PHA
            LDA   KSWH
            EOR   #$C3
            ORA   KSWL              ; 0: KSW was $C300
            PHA
            JSR   ACT80
            PLA
            BNE   OUT80S
            PLA                     ; IN80 uses A (40 columns) and Y, the
*                                     column: 0 after ACT80's clear, which
*                                     returns Y = 0 (HOME, text40.s)

* IN80: a key, with a steady cursor: the cell's character in inverse (an
* inverse '+' in escape mode), and the escape codes of Table 3-6 acted on.
* Returns the key with bit 7 set.  Stirs RNDL/RNDH while waiting, like KEYIN.
IN80        BIT   M80               ; the firmware off (b7 of $04FB set: PR#0
            BPL   :on               ;   was given, or a program came here):
            LDX   #<KEYIN           ;   the Monitor's input from the next key
            STX   KSWL              ;   on (text80.window.002 answer 1,
            LDX   #>KEYIN           ;   text80.esc.hooked.001 answer 4); this
            STX   KSWH              ;   key is still read here (Y: the column),
*                                       and WRAP80 sends no column or row out
:on         BIT   RD80VID           ; 40 columns: RDKEY's flashing cursor
            BMI   IN80K             ;   is in the cell at CH, which need not
            PHY                     ;   be the firmware's column; A is its
            LDY   CH                ;   character
            STA   (BASL),Y
            PLY
* The cursor is the cell's own character in inverse, like KIN80's: $20 over
* a space and $1D over a ']' (text80.column.001 answer 1).  b3 of $04FB is
* set and left: $09 at a prompt (text80.holes.002 answer 2), $FF stays $FF
* (text80.basicin.entry.001 answer 3).  The next output clears it (OUT80S,
* FOUT80).  Until then it tells RDCHAR that the firmware read the key,
* whatever the input hook points at (ESCKEY, text40.s).
IN80K       LDA   #$08
            TSB   M80
            JSR   KIN80             ; ESC too: escape mode is RDCHAR's
            SEC                     ;   (text80.esc.end.001 answer 1); C set
            RTS                     ;   (text80.basicin.entry.001 answer 2)

* OUT80S: the A on the stack through the firmware.  Returns it unchanged.
* BASIC output clears b3 of $04FB first: $FF (reset, ESC ctrl-Q) becomes
* $F7, an active $01 stays (text80.basicout.entry.001 answer 3).
OUT80S      LDA   #$08
            TRB   M80
            PLA
            PHA
            JSR   OUT80A
            PLA
            RTS

OUT80A      ORA   #$80
            CMP   #CHR_SPACE
            BCS   PRINT80
            LDX   #C80COUNT-1
:find       CMP   C80CHARS,X
            BEQ   :hit
            DEX
            BPL   :find
:none       RTS                     ; not a control the firmware knows
:hit        TXA                     ; the return (entry 0) and the last
            BEQ   C80A              ;   three act even when ESC ctrl-D has
            CPX   #C80COUNT-3       ;   turned controls off
            BCS   C80A
            LDA   #$20
            BIT   M80
            SEC                     ; (the callers keep A; C stays 1)
            BNE   :none
C80GO       TXA
C80A        ASL
            TAX
            JMP   (C80TAB,X)

* PRINT80: A (bit 7 set) as the firmware shows characters: bit 7 set for
* normal, clear for inverse (the alternate set: INVFLG's bit 7 alone counts).
* Inverse upper case shows as MouseText only after ctrl-[ (Table 3-3b).
* Also Pascal's write (PWRITE1).
PRINT80     BIT   INVFLG
            BMI   :put
            AND   #$7F
            CMP   #$40
            BCC   :put
            CMP   #$60
            BCS   :put
            PHA
            LDA   M80
            LSR
            PLA
            BCC   :put              ; MouseText on (bit 0 clear): keep $40-$5F
            AND   #$3F
:put        JMP   PUTRAW

* PWRITE1: one character of Pascal's write (PWRITE80, below).
PWRITE1     ORA   #$80
            TAY
            SEC
            SBC   #$A0              ; X: a GOTOXY coordinate (biased by 32)
            TAX
            LDA   M80
            AND   #$48              ; b3 x pending, b6 y pending
            BEQ   :normal
            AND   #$08
            BEQ   :gety
            STX   GOTOX
            LDA   M80
            EOR   #$48              ; x done, y next
            STA   M80
:done       RTS
:gety       LDA   #$48
            TRB   M80
            CPX   #24
            BCS   :done
            STX   CV
            LDA   GOTOX
            CMP   WNDWDTH
            BCS   :done
            STA   CH
            JMP   VTAB_I
:normal     TYA
            CMP   #CHR_SPACE
            BCS   PRINT80           ; PUTRAW: at the right edge: column 0 of the next
*                                     line, scrolling at the bottom (the lab's
*                                     "wrap and scroll" at row 23, column 79:
*                                     basic.corpus.014 answer 7)
:ctrl       LDX   #P80TOP           ; C80CHARS (above)
:find       CMP   C80CHARS,X
            BEQ   C80GO
            DEX
            CPX   #P80LOW
            BCS   :find
            RTS

* The controls of both rule sets, one table.  BASIC output searches entries
* 19 down to 0; Pascal's PWRITE P80TOP down to P80LOW, so it meets its own
* entries first (its CR, and ctrl-V/W the other way round) and never the
* BASIC-only ones.  Index 0 stays $8D: an unknown control's C is from the
* compare with it.  The escape codes' actions follow (E80MAP names them
* all by their entry here); no character reaches those three.
C80CHARS    DB    $8D                                 ; 0: BASIC's return
            DB    $91,$92,$95                         ; 1-3: BASIC only
            DB    $96,$97                             ; 4-5: BASIC's
            DB    $98,$9B                             ; 6-7: both (basic.corpus.015 answer 3)
            DB    $8B,$8C,$8E,$8F,$99,$9A,$9D,$9C,$9F ; 8-16: both (15-18: the
*                                                     moves, as ESC80 takes them)
            DB    $8A,$88,$87                         ; 17-19: both; act even when off
            DB    $85,$86,$8D,$96,$97,$9E             ; 20-25: Pascal's
C80COUNT    EQU   20
P80TOP      EQU   25
P80LOW      EQU   6
C80TAB      DA    CR80
            DA    SET40,SET80R,QUIT80
            DA    SCROLLDN,SCRLVT
            DA    MTOFF80,MTON80
            DA    CLREOP_I,HOME_I,NORM80,INV80,HOMECUR,CLRROW0,CLREOL,ADVANCE,UPLINE
            DA    LINEFEED,BACKSP,BELL1           ; (the bell as COUT1's: OpenII's
*                                                     own, not measured here)
            DA    PCURSHOW,PCURHIDE,PCR,SCRLVT,SCROLLDN,PGOTO
            DA    ESCQ80,CTLOFF80,CTLON80             ; 26-28: escape codes only

* CR80: return; a ctrl-S waiting at the keyboard stops output until the next
* key (Table 3-3b).  A ctrl-C that ends the stop stays for the program.
CR80        LDA   #$0D              ; marks a return (text80.holes.002
            STA   CRMARK            ;   answer 1)
            LDA   KBD
            CMP   #$93
            BNE   :cr
            BIT   KBDSTRB
:wait       LDA   KBD
            BPL   :wait
            CMP   #$83
            BEQ   :cr
            BIT   KBDSTRB
:cr         JMP   NEWLINE

* (scrolling and clearing a row: SCROLLDN, SCRLVT, CLRROW0 in text40.s;
* the M80 bits: M80SET, M80CLR below)

* HOMECUR: the firmware's ctrl-Y, the cursor to the window's top left.
HOMECUR     STZ   CH
            LDA   WNDTOP
            JMP   TABV

* ---- input (BASICIN) ---------------------------------------------------------


* GETPLUS: escape mode's key (ESCK80): an inverse '+' in the cursor's cell.
* GETWAIT: show cursor code A in the cursor's cell, column Y (as WRAP80
* gives it; the cell's own character is on the stack), wait for a key,
* restore the cell.  CH is not touched while it waits: 0 at a prompt on the
* 80-column display (text80.window.002 answer 3, text80.esc.hooked.001
* answer 2), and whatever it was on a 40-column one, where the cursor is in
* COL80's cell all the same (text80.column.001 answers 1, 2).  Afterwards
* CH is the column, as inside every other call, for the escape actions and
* for the column out (WRAP80 puts CH back where the measurements ask).
GETPLUS     JSR   LOADCELL
            PHA                     ; the cell
            LDA   #$2B
GETWAIT     JSR   STORECELL         ; the code into the cell, steady
            PHY
:wait       JSR   KEYPOLL           ; the Monitor's wait (io.s): C=1 a key
            BCC   :wait
            PLY
            STY   CH
            JMP   KEYGOT            ; the cell back, the key (io.s)

* KIN80: the Monitor's key input (KEYIN, $FD1B) on the 80-column display,
* where its own cursor would be in the wrong cell (text80.quit.001 answer
* 6): the cursor's cell ($057B, after a CH the Monitor's escape moves
* changed: WRAP80) shows in its inverse form, steady; CH is as it was while
* it waits and 0 after the key.  $04FB is not touched: b3 stays clear and
* escape mode stays the Monitor's own (text80.esc.hooked.001 answer 3).
* (The inverse form is PCTOG's; the measured cells held a space and a
* backslash, $20 and $1C.)
KIN80       JSR   LOADCELL
            PHA                     ; the cell
            JSR   PCINV             ; its inverse form
            BRA   GETWAIT

* One table and one search serve both escape modes.
* XESCAPE (HCALLX $04): the Monitor's own, for ESCKEY (text40.s) when the
* firmware did not read the key: act on the code in Y.  The firmware's own
* codes and the arrow keys are no codes there: the search starts below the
* arrows, and Y = $F7 stands for $04FB, bit 7 set (its own codes do
* nothing) and bit 3 clear (ESC ctrl-Q neither: ESCK80's alone).  The
* actions are the display's, in $F800-$FFFF.
XESCAPE     TYA
            LDY   #$F7              ; (b7 set, b3 clear: not ESCK80's)
            LDX   #E80STD-1
            BRA   ESCUP
* ESCK80: one key of the firmware's escape mode, for RDCHAR (through ESC3):
* the '+' cursor, the key, its action.  Y = $04FB, b3 set by the key wait
* that read the ESC (IN80K: ESCKEY comes here only with b3 set): with b7 set
* (the firmware off, or Pascal's) its own codes do nothing
* (text80.esc.hooked.001 answer 4), but for ESC ctrl-Q, which clears b3
* ($FF becomes $F7, $89 $81) and leaves a backslash in the cursor's cell,
* the cursor where it was and the line as it was (text80.quit.001 answer 5).
* X on return is for WRAP80's column out: the code's place in E80CHARS when
* ESC 4, ESC 8 or ESC ctrl-Q was acted on, 1 for ESC 8 with b7 set too (CH
* 1 all the same: text80.esc.hooked.001 answer 4), 3 or more otherwise.
ESCK80      JSR   GETPLUS
            LDY   M80
* ESC80: act on escape code A (a-z as A-Z).  C=1 if escape mode continues.
ESC80       LDX   #E80COUNT-1
ESCUP       JSR   UPCASE
ESCFIND     CMP   E80CHARS,X
            BEQ   :hit
:next       DEX
            BPL   ESCFIND
:none       TXA                     ; any other key ends escape mode, and is
            CLC                     ;   not handed back: A = ctrl-X is ESC
            RTS                     ;   ctrl-Q's alone (RDCHAR, io.s)
:hit        CPX   #E80OWN           ; one of the firmware's own: not with
            BCS   :act              ;   Y's b7 set
            TYA
            BPL   :act
            CPX   #1                ; ESC 4: nothing, and X $FF for WRAP80
            BCC   :next             ;   (the search ends: X was 0)
            CPX   #2                ; ESC ctrl-Q (ESC 8: X stays 1)
            BNE   :none
            AND   #$08
            BEQ   :none             ; (the Monitor's escape: XESCAPE's Y)
            TRB   M80               ; b3 clear: $FF becomes $F7
            LDA   #$DC              ; the backslash
            LDY   CH
            JSR   STORECELL
            BRA   :next             ; escape mode ends, X $FF as for ESC 4:
*                                     the search runs out (the backslash is
*                                     not the code at 1 or 0)
:act        PHX
            LDA   E80MAP,X          ; 0-7: its action, an entry of C80TAB
            CPX   #8
            BCC   :go
            TXA                     ; 8-19, the moves: entry 15 + X mod 4
            AND   #$03
            ADC   #14               ; (C set)
:go         TAX
            JSR   C80GO
            PLX
            CPX   #E80STAY          ; C=1: a cursor move, escape mode stays
            RTS

* Order matters.  0-4 are the firmware's own (below E80OWN; the column out
* knows ESC 4, ESC 8 and ESC ctrl-Q as 0 to 2, WRAP80, and ESC80 knows each
* of the three by its place); entries before
* E80STAY end escape mode and the moves from E80STAY on keep it; the
* arrows, last, are the firmware's only (the Monitor's search starts at
* E80STD-1).
E80CHARS    DB    $B4,$B8,$91,$84,$85     ; 4 8 ctrl-Q ctrl-D ctrl-E
            ASC   "@EF"
            ASC   "ADCB"                  ; right, up, down, left, once
            ASC   "KIMJ"                  ; the same, staying
            DB    $95,$8B,$8A,$88         ; the arrows, the same order
E80COUNT    EQU   20
E80STD      EQU   16
E80OWN      EQU   5
E80STAY     EQU   12
E80MAP      DB    1,2,26,27,28            ; SET40 SET80R ESCQ80 CTLOFF80 CTLON80
            DB    9,14,8                  ; HOME_I CLREOL CLREOP_I
*                                     (the moves: ADVANCE UPLINE LINEFEED
*                                     BACKSP, entries 15-18, by ESC80)
            ERR   E80COUNT-20
            ERR   E80STAY-12

* ---- Pascal 1.1 entries (Tables 3-9, 3-10, 6-7) --------------------------------
* In: A.  Out: A, X = error code (0), C for PSTATUS.

* PINIT: firmware on (hooks untouched), 80x24, cleared, cursor shown.
* Leaves $04FB $81, $077B $00, $07FB $04 (text80.holes.002 answer 1).
PINIT80     LDA   #$91              ; Pascal, the cursor off (not on the
            STA   M80               ;   screen): the write of $05 below
            TSB   INVFLG            ; bit 7 set first: SET80 clears with $A0
*                                     (text80.clear.inverse.002 answer 3)
            STZ   CRMARK
            LDA   #$04
            STA   GOTOX
            JSR   SET80
            LDA   #$05              ; shows it and leaves $81, $32 $FF; A
            BRA   PWRITE80          ;   $00, X $00, C and Z set, V clear

* PREAD (from PREAD3 in the $C3 page, not through WRAP80): a key, bit 7
* clear, X $00; N and Z from the key; V, C and Y as the caller had them
* (basic.corpus.014 answer 7).  The strobe is cleared by a write: a BIT
* would change V.  (Pascal's status is whole in the $C3 page: PSTAT3.)
PREAD80     LDX   #0
:wait       LDA   KBD
            BPL   :wait
            STA   KBDSTRB
            AND   #$7F
            RTS

* PWRITE: A through the Pascal screen rules; normal or inverse is bit 2 of
* $04FB, never $32's own value.  Init and write return A $00,
* X $00, C and Z set, V clear (basic.corpus.014 answer 7; WRAP80 takes N
* and Z from A).
PWRITE80    TAX                     ; (PCURTOG keeps X)
            LDY   #$FF              ; $32 := $FF, or $7F while bit 2 of
            LDA   #$04              ;   $04FB (inverse) is set, every call
            BIT   M80               ;   (basic.corpus.015 answers 1, 3)
            BEQ   :inv
            LDY   #$7F
:inv        STY   INVFLG
            JSR   PCURTOG           ; the cursor off the screen
            TXA
            JSR   PWRITE1
            JSR   PCURTOG           ; and back, unless now turned off
PDONE       LDA   #0
            TAX
            SEC
            CLV                     ; not left to the soft-switch BITs: their
            RTS                     ;   bit 6 is the keyboard latch's


PCR         STZ   CH
            RTS
* M80's bits on (M80SET) and off (M80CLR); BRA keeps the flags.
* NORM80, INV80: ctrl-N and ctrl-O ($0E and $0F): INVFLG's bit 7, and bit
* 2 of M80, which the Pascal write's state is (basic.corpus.015 answer 3).
NORM80      LDA   #$80
            TSB   INVFLG
            LDA   #$04
            BRA   M80CLR
INV80       LDA   #$80
            TRB   INVFLG
            LDA   #$04
            DB    $2C               ; BIT abs, here and below: steps over the
MTOFF80     LDA   #$01              ;   next LDA (BIT $01A9, $20A9, $08A9,
            DB    $2C               ;   $10A9: RAM)
CTLOFF80    LDA   #$20              ; b5: $29 at a prompt after ESC ctrl-D
            DB    $2C               ;   (text80.esc.hooked.001 answer 6)
PGOTO       LDA   #$08
            DB    $2C
PCURHIDE    LDA   #$10              ; b4 (basic.corpus.015 answer 3)
M80SET      TSB   M80
            RTS
MTON80      LDA   #$01
            DB    $2C
CTLON80     LDA   #$20
            DB    $2C
PCURSHOW    LDA   #$10
M80CLR      TRB   M80
PCNONE      RTS

* PCURTOG: the Pascal cursor, on the screen between writes exactly while
* b4 of $04FB is clear ($06 sets it, $05 clears it: basic.corpus.015
* answer 3; no other bit records it).  Write toggles it off before its work
* and on after: the cell between normal and inverse (PCTOG), so nothing
* needs saving.  With $06 or $05 in between, b4 has changed and the second
* toggle is skipped or made alone, as the screen needs.
PCURTOG     LDA   #$10
            BIT   M80
            BNE   PCNONE

* PCTOG: the cell at CH between its normal and inverse forms, an exchange
* that undoes itself: $20-$3F/$A0-$BF and $60-$7F/$E0-$FF by bit 7,
* $00-$1F/$C0-$DF and $40-$5F/$80-$9F by bits 7 and 6.
PCTOG       LDY   CH
            JSR   LOADCELL
PCINV       BIT   #$20              ; (KIN80: A, and the cell in column Y)
            BNE   :b7
            EOR   #$40
:b7         EOR   #$80
            JMP   STORECELL
