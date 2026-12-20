*==============================================================================
* c8.s -- the motherboard's $C800-$CFFE code: the 80-column firmware's call
* wrapper, the interrupt and BRK handler, AUXMOVE and XFER.
*
* Original OpenII code, written to the Apple IIe Technical Reference Manual
* (1987): interrupts ch. 6 (Tables 6-8, 6-9, 6-10, pp. 147-156), AUXMOVE and
* XFER ch. 4 (Tables 4-8 to 4-10).  Reached only through the $C3 page, which
* switches this ROM in.  Nothing here may depend on $D000-$FFFF being ROM.
*==============================================================================

* WRAP80: run 80-column firmware function A (F_* in text80.s) with the ROM
* readable.  The caller's A is on the stack.  BASIC functions return A and
* keep X and Y; Pascal functions (bit 7 of the code) return A, X and C.
* The column is synced around the call (below; Pascal calls leave $047B
* alone).  A BASIC call's A goes to $067B; no call writes $06FB
* (text80.holes.002 answer 1).  The results travel back on the stack.
WRAP80      PHA                     ; the function code
            PHX
            PHY
            TSX
            LDY   $0104,X           ; the caller's A (ROMIN keeps Y)
            ASL                     ; C: Pascal (kept to the BCS below:
            TAX                     ;   ROMIN keeps C)
            JSR   ROMIN             ; MSLOT, and the ROM in
            PHA                     ; stack: A, code, X, Y, language-card code,
            LDA   CH                ;   CH as it came
            PHA
            PHY
            BCS   :pin              ; the column in (below)
            STY   R80A
            CPX   #F_ESC*2          ; escape mode does not look at CH
            BEQ   :pin
            LDA   CH
            CMP   CHSEEN
            BNE   :col
:pin        LDA   COL80             ; Pascal: the column is COL80's
:col        CMP   WNDWDTH
            BCC   :set
            LDA   #$00
:set        TAY                     ; Y: the column, for the key waits
            BIT   RD80VID           ; (40 columns: COL80 waits for the column
            BPL   :ch               ;   out; $057B 0 beside CH 1 at the prompt
            STA   COL80             ;   after PR#0: text80.window.002 answer 1)
:ch         CPX   #F_INIT*2         ; a key wait: CH stays as it is while
            BCC   :wait             ;   it waits (GETWAIT)
            STA   CH
:wait       PLA
            JSR   :call
            PHP                     ; stack: X', A', P', CH as it came,
            PHA                     ;   language-card code, Y, X, code, A
            PHX
            TXA                     ; X'
            TSX                     ; (X is pulled below)
            LDY   $0108,X           ; the function code (C: still the call's)
            DEY
            BNE   :sync
            BIT   M80               ; F_IN with the firmware off (b7 of $04FB):
            BMI   :old              ;   no column or row out: $047B, $057B,
*                                       $05FB and CH are as they came
*                                       (text80.basicin.entry.001 answer 3)
:sync       PHY
            JSR   HOLES             ; the column and row out (keeps A, X, C)
            PLY                     ; (Z: F_IN)
            BEQ   :key
            DEY
            BNE   :std
            BCS   :old              ; F_ESC.  A move: escape mode stays on
            CMP   #2                ; ESC 4, ESC 8 (X' 0, 1): CH is the
            BCC   :back             ;   column, CHSEEN is left
            BEQ   :std              ; ESC ctrl-Q, acted on: a key goes back
            LDA   $0104,X           ; any other end of escape mode: CHSEEN
            STA   CHSEEN            ;   takes the CH that came
:old        LDA   $0104,X           ; CH as it came
            STA   CH
            BRA   :back
:key        LDA   $0102,X           ; the key.  ESC: escape mode follows
            CMP   #CHR_ESC
            BEQ   :old
:std        BIT   RD80VID
            BPL   :keep             ; 40 columns: CH keeps the column
            STZ   CH
:keep       TYA                     ; (the code less 2)
            BMI   :pout
            LDA   CH                ; BASIC: CHSEEN
            STA   CHSEEN
            BRA   :back
:pout       LDA   $0101,X           ; Pascal: X' replaces the caller's X
            STA   $0107,X
:back       LDA   $0102,X           ; A' replaces the caller's A
            STA   $0109,X
            PLX
            PLA
            PLP                     ; the call's C
            PLA                     ; (CH as it came)
            PLA                     ; the language-card code (keeps C)
            JSR   ROMOUT            ; (keeps C)
            PLY
            PLX
            PLA                     ; the function code
            DEC                     ; (C stays the call's)
            BEQ   :in
            PLA                     ; A': N and Z from it, C the call's
            RTS                     ;   (text80.c3init.entry.001, .basicout)
:in         PLA                     ; input returns Y = CH: N and Z from Y,
            LDY   CH                ;   V clear, C set
            CLV                     ;   (text80.basicin.entry.001 answer 2)
            RTS
            ERR   F_IN-1            ; (the DEC above, and the DEYs: F_ESC 2;
            ERR   F_ESC-2           ;   the code less 2 is negative for
:call       JMP   (F80TAB-2,X)      ;   Pascal's two only)

* The column in and out: the firmware's column lives in COL80 ($057B), the
* row in CV with a copy in ROW80; on the 80-column display CH is left 0.  A
* CH that differs from CHSEEN, the value the firmware last left there (HTAB,
* POKE 36), moves the cursor to it; otherwise COL80 holds (text80.cursor.001
* answer 5).  A column at or past the window's width is column 0 of the same
* row (text80.cursor.002 answer 4).  Inside the call CH is the column, once
* the key is in for a call that waits for one; Pascal calls take COL80 and
* leave CHSEEN alone.
* The key waits (text80.column.001 answers 1 and 2; text80.esc.hooked.001
* answers 2 and 4): CH is not written while a key is waited for, on either
* display.  Escape mode moves COL80 only: CH comes back as it came, so on a
* 40-column display (ESC 4, or the 80-column display switched off from
* outside) CH and COL80 part until the next character is printed, which
* goes to COL80's column.  CHSEEN is left alone through escape mode; at its
* end it takes CH, so that the CH left behind does not count as moved
* (OpenII's way to the measured cells: $047B after the key that ends escape
* mode was not measured).  ESC 4 acted on, and ESC 8 acted on or not, leave
* CH the column and CHSEEN as it was (CH 1, $047B 0 at the prompt after ESC
* 4; ESC80 gives X' 0 or 1 for those and no other).  ESC ctrl-Q acted on
* (X' 2) hands a key back, and ends as every other key but ESC ends the
* wait, which is as output ends ($047B 1 after it: text80.quit.001 answer 1):
* CH 0 on the 80-column display, the column on a 40-column one, CHSEEN the
* same.

* ROMIN: MSLOT := $C3, this space's owner, for interrupts and for cards
* (TRM87 p.134); then, for a BASIC call (C clear), nothing more when
* $F800-$FFFF as it reads now is OpenII's, the ROM or a copy of it in the
* card (reset.f8only.001): two of its bytes are compared, the operands of
* the reset's two LDX #s (reset.s RSTSIG1, RSTSIG2; a change there only
* makes this switch, as before).  The reference leaves the card alone
* (open.differences.003 answer 4; text80.lcstate.001: write-protection
* kept), and neither $C011 nor $C012 is read then.  Else, if language-card
* RAM is being read, read the ROM instead (same bank).  Returns A = 0
* nothing changed, 16 bank 1 RAM was read, 8 bank 2: MSTATE's bits for
* them times four, ROMOUT's index.  Keeps C (WRAP80 relies on it), X and
* Y.
ROMIN       LDA   #$C3
            STA   MSLOT
            BCS   :sw               ; Pascal's: by the switches alone
            LDA   RSTSIG1+1         ; (EOR: C stays)
            EOR   #$30
            BNE   :sw
            LDA   RSTSIG2+1
            EOR   #$32
            BEQ   :none
:sw         LDA   #0
            BIT   RDLCRAM
            BPL   :none
            BIT   RDLCBNK2
            BPL   :b1
            BIT   LCROMBK2
            LDA   #8
:none       RTS
:b1         BIT   LCROMBK1
            LDA   #16
            RTS

* ROMOUT: undo ROMIN (A = its code: 0, 8 bank 2, 16 bank 1; the two
* switches are 8 apart).  The write-enable state cannot be read back; RAM
* is restored readable AND writable.  Contract text80.lcstate.  Clobbers
* A and X, N and Z; keeps Y (RESTATE relies on it), C and V (WRAP80 and
* FOUT80: the reads are LDAs, not BITs).
ROMOUT      TAX
            BEQ   :none
            LDA   LCRAMWBK2-8,X     ; twice: RAM read and write-enabled
            LDA   LCRAMWBK2-8,X
:none       RTS
            ERR   LCRAMWBK1-LCRAMWBK2-8

* ---- interrupts ---------------------------------------------------------------
* Frame on the interrupted stack after IRQ80's pushes (S = frame base):
*   $0101 Y, $0102 X, $0103 A, $0104 P, $0105 PCL, $0106 PCH.

IRQ80       PHA
            PHX
            PHY
* MSTATE (inline): A <- the memory state, encoded as TRM87 Table 6-10.
MSTATE      LDA   RDALTZP           ; bit 7 (the rest of the byte is the
            AND   #$80              ;   keyboard's)
            BIT   RD80STORE
            BPL   :n6
            BIT   RDPAGE2
            BPL   :n6
            ORA   #$40
:n6         BIT   RDRAMRD
            BPL   :n5
            ORA   #$20
:n5         BIT   RDRAMWRT
            BPL   :n4
            ORA   #$10
:n4         BIT   RDLCRAM
            BPL   :n0
            ORA   #$0C              ; RAM read, and bank 1
            BIT   RDLCBNK2
            BPL   :n0
            EOR   #$06              ; bank 2: bit 1 in place of bit 2
:n0         BIT   RDCXROM
            BPL   :done
            INC                     ; bit 0, clear until here
:done       TAY                     ; Y = memory state
            TSX
            LDA   $0104,X
            AND   #$10
            CMP   #$10              ; C: a BRK (kept to the BCS below)
            TYA
            BPL   STDSTATE
            TXA                     ; auxiliary stack in use: its pointer to
            STA   $0101             ;   aux $0101, the main one from aux $0100
            LDX   $0100             ;   (TRM87 pp.152-153)
            STA   SETSTDZP
            TXS
            TAX                     ; X = the frame base still (for BRK80)
* STDSTATE (inline, for the IRQ and the BRK alike): the standard state for
* a handler (TRM87 pp.152-153): text page 1, main RAM read and write, ROM
* at $D000-$FFFF, slot ROMs in.  Y = memory state; only what it says is on
* is switched.  Keeps X, Y and C (the BRK's: BIT # sets Z alone).
STDSTATE    TYA
            BIT   #$40
            BEQ   :p
            STA   LOWSCR
:p          STA   RDMAINRAM
            STA   WRMAINRAM
            BIT   #$08              ; language-card RAM read: ROM read with
            BEQ   :lc               ;   bank 2 selected, whichever bank it
            BIT   LCROMBK2          ;   was (reset.brk.state.001 answer 4;
:lc         BIT   #$01              ;   RESTATE puts the bank back)
            BEQ   :done
            BIT   RDC3ROM           ; only with the internal $C3 page, which
            BMI   :done             ;   keeps this code mapped
            JSR   C3SLOTIO
:done       BCS   BRK80
            PHY                     ; IRQ: the state, on the main stack
            LDA   #>IRQRET3         ; a frame for the user's RTI
            PHA
            LDA   #<IRQRET3
            PHA
            PHP
            JMP   (IRQLOC)

* IRQEXIT: from IRQRET3.  Restore the memory state and return.
IRQEXIT     PLY
* RESTATE (inline): undo STDSTATE (Y = memory state), all but the zero
* page/stack.
RESTATE     TYA
            LSR
            BCC   :lc
            STA   SETINTCX
:lc         TYA                     ; the language card's bank, as ROMOUT
            AND   #$06              ;   takes it
            ASL
            ASL
            JSR   ROMOUT
            TYA
            ASL
            ASL                     ; C: bit 6, then 5, then 4
            BCC   :r
            STA   HISCR
:r          ASL
            BCC   :w
            STA   RDAUXRAM
:w          ASL
            BCC   :done
            STA   WRAUXRAM
:done       TYA
            BPL   :out
            TSX                     ; back to the auxiliary stack
            STA   SETALTZP
            STX   $0100
            LDX   $0101
            TXS
:out        PLY
            PLX
            PLA
            RTI

* BRK80: X = frame base, Y = memory state, the main stack in use, the
* standard state (IRQ80).  Save the break where the manual says (Table
* 6-9), then report a BRK in ROM or go through BRKV ($3F0).
BRK80       STY   MEMST
            INX                     ; the frame's first byte, while copying
            STX   SAVES
            LDY   #5
:copy       TYA                     ; the frame's byte Y + 1
            CLC
            ADC   SAVES
            TAX
            BIT   MEMST             ; page 1 byte X of the interrupted
            BPL   :std              ;   stack's bank (MEMST bit 7)
            STA   SETALTZP
:std        LDA   $0100,X
            STA   SETSTDZP          ; (again, when it was the main one)
            LDX   KDEST80,Y
            STA   PCL,X
            DEY
            BPL   :copy
            INC   SAVES             ; S after the BRK's three pushes, less one
            LDA   PCL               ; PCL/PCH keep the stacked PC, the BRK's
            CMP   #2                ;   address + 2 (reset.brk.save.001
            LDA   PCH               ;   answers 1, 2); A := the BRK's page
            SBC   #0
            CMP   #$C1
            BCC   :user
            CMP   #$D0
            BCC   :rom
            LDA   MEMST             ; $D000 and up: ROM unless language-card
            AND   #$08              ;   RAM was being read
            BNE   :user
:rom        JMP   ROMBRK
:user       LDA   MEMST
            BMI   :regs             ; the frame is on the auxiliary stack
            PLA
            PLA
            PLA
:regs       LDA   SAVEA
            LDX   SAVEX
            LDY   SAVEY
            JMP   (BRKV)

KDEST80     DB    SAVEY-PCL,SAVEX-PCL,SAVEA-PCL,SAVEP-PCL,0,1

* ---- auxiliary memory (TRM87 ch. 4) -------------------------------------------

* AUXMOVE ($C311): copy A1..A2 inclusive to A4.  C=1 main to auxiliary, C=0
* auxiliary to main.  Keeps A, X, Y.  Not for page 0, page 1 or $D000-$FFFF
* (Table 4-9).  Leaves main RAM read and write selected.
AUXMOVE_I   PHA
            BCC   :tomain
            STA   RDMAINRAM
            STA   WRAUXRAM
            BRA   :copy
:tomain     STA   RDAUXRAM
            STA   WRMAINRAM
:copy       LDA   (A1L)
            STA   (A4L)
            INC   A4L
            BNE   :next
            INC   A4H
:next       LDA   A1L
            CMP   A2L
            LDA   A1H
            SBC   A2H
            INC   A1L
            BNE   :test
            INC   A1H
:test       BCC   :copy
            STA   RDMAINRAM
            STA   WRMAINRAM
            PLA
            RTS

* XFER ($C314, by JMP): continue at the address in $03ED/$03EE.  C=1 run in
* auxiliary RAM, C=0 in main; V=1 auxiliary zero page and stack, V=0 main.
* Keeps A, X, Y.  The caller keeps the two stack pointers at aux $0100/$0101
* (TRM87 p.93); XFER does not swap them.  The address is read before the RAM
* switches change, so it is the caller's copy.
XFER_I
            BVC   :mainzp
            STA   SETALTZP
            BRA   :frame
:mainzp     STA   SETSTDZP
:frame      PHA                     ; an RTI frame on the new stack:
            PHA                     ;   address high, low, P; A on top
            BIT   #$00              ; Z set, N C V kept (text80.xfer.entry.001)
            PHP
            PHA
            PHX
            TSX
            LDA   XFERADH
            STA   $0105,X
            LDA   XFERADL
            STA   $0104,X
            PLX
            BCC   :main
            STA   RDAUXRAM
            STA   WRAUXRAM
            BRA   :go
:main       STA   RDMAINRAM
            STA   WRMAINRAM
:go         PLA
            RTI
