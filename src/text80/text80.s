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
* State lives in slot 3's screen holes (defs.s, M80 and below).  Choices the
* manual leaves open (e.g. what a width change does to the screen: here it
* clears) carry pending contracts in tests/contracts/text80.*.
*==============================================================================

F_OUT       EQU   0
F_IN        EQU   1
F_INIT      EQU   2
F_PINIT     EQU   $83
F_PREAD     EQU   $84
F_PWRITE    EQU   $85
F_PSTATUS   EQU   $86
F_ESC       EQU   7                 ; RDCHAR's escape key (ESC3)

F80TAB      DA    OUT80,IN80,INIT80,PINIT80,PREAD80,PWRITE80,PSTAT80,ESCK80

* INIT80: the $C300 entry (PR#3 / IN#3, or a program's JSR $C300).  Turns the
* firmware on, then does what the call was for: input if KSW pointed at
* $C300, output of A otherwise.
INIT80      PHA
            LDA   KSWH
            CMP   #$C3
            BNE   :out
            LDA   KSWL
            BNE   :out
            JSR   ACT80
            PLA
            JMP   IN80
:out        JSR   ACT80
            PLA
            JMP   OUT80

* ACT80: firmware on, hooks to BASICIN/BASICOUT, 80 columns.
ACT80       LDA   #$01              ; active, MouseText off: $01 (text80.holes.001)
            STA   M80
            LDA   #<BASICOUT
            STA   CSWL
            LDA   #>BASICOUT
            STA   CSWH
            LDA   #<BASICIN
            STA   KSWL
            LDA   #>BASICIN
            STA   KSWH
* SET80: the 80-column display, a full window, cleared.
SET80       STA   SET80STORE
            STA   SETALTCHAR
            STA   SET80COL
            LDA   #80
            BRA   SETWIN
* SET40: 40 columns with the firmware still active.  Not a clear: each
* row keeps its first 40 characters, the cursor keeps its row and goes to
* column 0; ALTCHAR stays (text80.width.001 answers 1, 2).  Columns are
* copied from the right: main byte y, written at step y, held column 2y+1,
* which no later (smaller) column needs.
SET40       LDX   #23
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
            LDA   #40
            STA   WNDWDTH
            STZ   WNDLFT
            STZ   WNDTOP
            LDA   #24
            STA   WNDBTM
            STZ   CH
            STZ   COL80
            JMP   VTAB_I
SETWIN      STA   WNDWDTH
            STZ   WNDLFT
            STZ   WNDTOP
            LDA   #24
            STA   WNDBTM
            JMP   HOME_I

* QUIT80: firmware off: 40 columns, primary character set, hooks to COUT1
* and KEYIN.  $04FB: $F7 after ctrl-U, $FF after ESC ctrl-Q
* (text80.holes.001 answer 1, text80.holes.002 answer 2).
ESCQ80      LDA   #$FF
            BRA   QUITM
QUIT80      LDA   #$F7
QUITM       STA   M80
            STA   CLR80COL
            STA   CLRALTCHAR
            STA   CLR80STORE
            JSR   SETVID
            JSR   SETKBD_I
            LDA   #40
            BRA   SETWIN

* ---- output (BASICOUT) -------------------------------------------------------

* FOUT80: $C307's output, WRAP80's work for OUT80 without its general
* dispatch (an 80-column character cost 430 cycles against the reference's
* 274, basic.disks.timing.001 answer 3).  The same steps in the same order:
* MSLOT, the ROM in, A to $067B, the column in (SYNCIN), OUT80, the column
* out (SYNCOUT), the language card back; returns A with N and Z from it, C
* and V as OUT80 left them, X and Y kept.  The caller's A is on the stack.
FOUT80      PHX
            PHY
            LDX   #$C3
            STX   MSLOT
            JSR   ROMIN
            PHA                     ; stack: LC code, Y, X, A
            TSX
            LDA   $0104,X           ; the caller's A
            STA   R80A
            LDA   CH                ; SYNCIN
            CMP   CHSEEN
            BNE   :col
            LDA   COL80
:col        CMP   WNDWDTH
            BCC   :colok
            LDA   #$00
:colok      STA   CH
            LDA   M80               ; OUT80
            AND   #$F7
            STA   M80
            LDA   $0104,X
            LDX   #F_OUT*2          ; X as WRAP80 leaves it for the call
            JSR   OUT80A
            PHP                     ; the call's C and V
            LDA   CH                ; SYNCOUT
            STA   COL80
            BIT   RD80VID
            BPL   :keep
            LDA   #$00
            STA   CH
:keep       STA   CHSEEN
            LDA   CV
            STA   ROW80
            PLP
            PLA                     ; the LC code
            PHP
            JSR   ROMOUT
            PLP
            PLY
            PLX
            PLA                     ; the caller's A: N and Z from it
            RTS

* OUT80: A through the firmware.  Returns A unchanged.
* BASIC output clears b3 of $04FB first: $FF (reset, ESC ctrl-Q) becomes
* $F7, an active $01 stays (text80.basicout.entry.001 answer 3).
OUT80       PHA
            LDA   M80
            AND   #$F7
            STA   M80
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
            RTS                     ; not a control the firmware knows
:hit        CPX   #4                ; the first four act even when
            BCC   :go               ;   ESC ctrl-D has turned controls off
            PHA
            LDA   M80
            AND   #$02
            BEQ   :on
            PLA
            RTS
:on         PLA
:go         TXA
            ASL
            TAX
            JMP   (C80TAB,X)

* PRINT80: A (bit 7 set) as the firmware shows characters: bit 7 set for
* normal, clear for inverse (the alternate set: INVFLG's bit 7 alone counts).
* Inverse upper case shows as MouseText only after ctrl-[ (Table 3-3b).
PRINT80     JSR   SCRCODE
            JMP   PUTRAW

SCRCODE     BIT   INVFLG
            BMI   :done
            AND   #$7F
            CMP   #$40
            BCC   :done
            CMP   #$60
            BCS   :done
            PHA
            LDA   M80
            LSR
            PLA
            BCC   :done             ; MouseText on (bit 0 clear): keep $40-$5F
            AND   #$3F
:done       RTS

C80CHARS    DB    $8D,$8A,$88,$87
            DB    $8B,$8C,$8E,$8F,$91,$92,$95,$96,$97,$98,$99,$9A,$9B,$9C,$9D,$9F
C80COUNT    EQU   20
C80TAB      DA    CR80,LINEFEED,BACKSP,BELL1_I
            DA    CLREOP_I,HOME_I,NORM80,INV80,SET40,SET80,QUIT80,SCRDN80
            DA    SCRUP80,MTOFF80,HOMECUR,CLRLINE,MTON80,ADVANCE,CLREOL,UPLINE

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

NORM80      LDA   INVFLG
            ORA   #$80
            STA   INVFLG
            RTS
INV80       LDA   INVFLG
            AND   #$7F
            STA   INVFLG
            RTS
MTOFF80     LDA   M80
            ORA   #$01
            STA   M80
            RTS
MTON80      LDA   M80
            AND   #$FE
            STA   M80
            RTS
SCRDN80     JSR   SCROLLDN
            JMP   VTAB_I
SCRUP80     JSR   SCROLL
            JMP   VTAB_I
HOMECUR     STZ   CH
            LDA   WNDTOP
            STA   CV
            JMP   VTAB_I
CLRLINE     LDY   #0
            JMP   CLEOLZ_I

* ---- input (BASICIN) ---------------------------------------------------------

* IN80: a key, with a steady inverse-space cursor (an inverse '+' in escape
* mode) and the escape codes of Table 3-6 acted on.  Returns the key with bit
* 7 set.  Stirs RNDL/RNDH while waiting, like KEYIN.
IN80        BIT   RD80VID           ; 40 columns: RDKEY's flashing cursor
            BMI   IN80K             ;   is in the cell; A is its character
            LDY   CH
            JSR   STORECELL
IN80K       LDA   #$20              ; inverse space
            JSR   GETKEY80          ; ESC too: escape mode is RDCHAR's
            SEC                     ;   (text80.esc.end.001 answer 1); C set
            RTS                     ;   (text80.basicin.entry.001 answer 2)

* ESCK80: one key of escape mode, for RDCHAR (through ESC3): the '+'
* cursor, the key, its action.  C=1 if escape mode continues.
ESCK80      LDA   #$2B              ; inverse '+'
            JSR   GETKEY80
            JSR   UPCASE
            JMP   ESC80

* GETKEY80: show cursor code A at CH, wait for a key, restore the cell.
GETKEY80    TAX                     ; the cursor code
            LDY   CH
            JSR   LOADCELL
            PHA                     ; the cell
            TXA
            JSR   STORECELL
            LDA   M80               ; b3 while waiting ($09 at a prompt,
            PHA                     ;   text80.holes.002 answer 2), then
            ORA   #$08              ;   the value from before: $FF stays $FF
            STA   M80               ;   (text80.basicin.entry.001 answer 3)
:wait       INC   RNDL
            BNE   :poll
            INC   RNDH
:poll       LDA   KBD
            BPL   :wait
            PLA
            STA   M80
            PLA
            LDY   CH
            JSR   STORECELL
            LDA   KBD
            BIT   KBDSTRB
            RTS

* ESC80: act on escape code A.  C=1 if escape mode continues.
ESC80       LDX   #E80COUNT-1
:find       CMP   E80CHARS,X
            BEQ   :hit
            DEX
            BPL   :find
            CLC                     ; any other key ends escape mode
            RTS
:hit        PHX
            TXA
            ASL
            TAX
            JSR   :go
            PLX
            CPX   #E80STAY          ; C=1: a cursor move, escape mode stays
            RTS
:go         JMP   (E80TAB,X)

* Order matters: entries before E80STAY end escape mode; the cursor moves
* from E80STAY on keep it.
E80CHARS    ASC   "@ABCDEF"
            DB    $B4,$B8,$91,$84,$85     ; 4 8 ctrl-Q ctrl-D ctrl-E
            ASC   "IJKM"
            DB    $8B,$88,$95,$8A         ; up, left, right, down arrows
E80COUNT    EQU   20
E80STAY     EQU   12
E80TAB      DA    HOME_I,ADVANCE,BACKSP,LINEFEED,UPLINE,CLREOL,CLREOP_I
            DA    SET40,SET80,ESCQ80,CTLOFF80,CTLON80
            DA    UPLINE,BACKSP,ADVANCE,LINEFEED
            DA    UPLINE,BACKSP,ADVANCE,LINEFEED

CTLOFF80    LDA   M80
            ORA   #$02
            STA   M80
            RTS
CTLON80     LDA   M80
            AND   #$FD
            STA   M80
            RTS

* ---- Pascal 1.1 entries (Tables 3-9, 3-10, 6-7) --------------------------------
* In: A.  Out: A, X = error code (0), C for PSTATUS.

* PINIT: firmware on (hooks untouched), 80x24, cleared, cursor shown.
* Leaves $04FB $81, $077B $00, $07FB $04 (text80.holes.002 answer 1).
PINIT80     LDA   #$A1              ; Pascal, cursor not yet shown: PCURON
            STA   M80               ;   below draws it and leaves $81
            STZ   CRMARK
            LDA   #$04
            STA   GOTOX
            JSR   SET80
            JSR   PCURON
            LDX   #0
            RTS

* PREAD: a key, bit 7 clear.
PREAD80     LDA   KBD
            BPL   PREAD80
            BIT   KBDSTRB
            AND   #$7F
            LDX   #0
            RTS

* PSTATUS: A=0 "ready for output?" (always), A=1 "input waiting?".
PSTAT80     LDX   #0
            CMP   #0
            BEQ   :yes
            CMP   #1
            BNE   :bad
            BIT   KBD
            BMI   :yes
            CLC
            RTS
:yes        SEC
            RTS
:bad        LDX   #3
            RTS

* PWRITE: A through the Pascal screen rules.
PWRITE80    PHA
            JSR   PCUROFF
            PLA
            PHA
            JSR   PWRITE1
            JSR   PCURON
            PLA
            LDX   #0
            RTS

PWRITE1     ORA   #$80
            TAY
            LDA   M80
            AND   #$18
            BEQ   :normal
            AND   #$08
            BEQ   :gety
            TYA                     ; GOTOXY column (biased by 32)
            SEC
            SBC   #$A0
            STA   GOTOX
            LDA   M80
            EOR   #$18              ; x done, y next
            STA   M80
            RTS
:gety       LDA   M80
            AND   #$E7
            STA   M80
            TYA
            SEC
            SBC   #$A0
            CMP   #24
            BCS   :done
            STA   CV
            LDA   GOTOX
            CMP   WNDWDTH
            BCS   :done
            STA   CH
            JMP   VTAB_I
:done       RTS
:normal     TYA
            CMP   #CHR_SPACE
            BCC   :ctrl
            JSR   SCRCODE
            LDY   CH
            JSR   STORECELL
            INC   CH                ; at the right edge: column 0, same line
            LDA   CH
            CMP   WNDWDTH
            BCC   :done
            STZ   CH
            RTS
:ctrl       LDX   #P80COUNT-1
:find       CMP   P80CHARS,X
            BEQ   :hit
            DEX
            BPL   :find
            RTS
:hit        TXA
            ASL
            TAX
            JMP   (P80TAB,X)

P80CHARS    DB    $85,$86,$87,$88,$8A,$8B,$8C,$8D,$8E,$8F
            DB    $96,$97,$99,$9A,$9C,$9D,$9E,$9F
P80COUNT    EQU   18
P80TAB      DA    PCURSHOW,PCURHIDE,BELL1_I,BACKSP,LINEFEED,CLREOP_I,HOME_I,PCR,NORM80,INV80
            DA    SCRUP80,SCRDN80,HOMECUR,CLRLINE,ADVANCE,CLREOL,PGOTO,UPLINE

PCR         STZ   CH
            RTS
PGOTO       LDA   M80
            ORA   #$08
            STA   M80
            RTS
PCURSHOW    LDA   M80
            AND   #$FB
            STA   M80
            RTS
PCURHIDE    LDA   M80
            ORA   #$04
            STA   M80
            RTS

* PCURON / PCUROFF: the Pascal cursor, shown between writes unless ctrl-F
* turned it off: the cell toggled between normal and inverse (PCTOG), so
* nothing needs saving.  b5 of $04FB is set while it is not on the screen.
PCURON      LDA   M80
            AND   #$24
            CMP   #$20
            BNE   :done             ; off (b2), or already shown (b5 clear)
            JSR   PCTOG
            LDA   M80
            AND   #$DF
            STA   M80
:done       RTS

PCUROFF     LDA   M80
            AND   #$20
            BNE   :done
            JSR   PCTOG
            LDA   M80
            ORA   #$20
            STA   M80
:done       RTS

* PCTOG: the cell at CH between its normal and inverse forms, an exchange
* that undoes itself: $20-$3F/$A0-$BF and $60-$7F/$E0-$FF by bit 7,
* $00-$1F/$C0-$DF and $40-$5F/$80-$9F by bits 7 and 6.
PCTOG       LDY   CH
            JSR   LOADCELL
            BIT   #$20
            BNE   :b7
            EOR   #$40
:b7         EOR   #$80
            JMP   STORECELL
