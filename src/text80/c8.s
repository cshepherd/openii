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
* The column is synced around the call (SYNCIN, SYNCOUT; Pascal calls leave
* $047B alone).  A BASIC call's A goes to $067B; no call writes $06FB
* (text80.holes.002 answer 1).  The results travel back on the stack.
WRAP80      PHA                     ; the function code
            PHX
            PHY
            ASL
            TAX
            LDA   #$C3              ; this space's owner, for interrupts and
            STA   MSLOT             ;   for cards (TRM87 p.134)
            JSR   ROMIN
            PHA                     ; stack: A, code, X, Y, language-card code
            PHX
            TSX
            LDA   $0105,X           ; the function code
            ASL                     ; C: Pascal
            LDA   $0106,X           ; the caller's A
            PLX
            BCS   :pin
            STA   R80A
            JSR   SYNCIN
            BRA   :go
:pin        JSR   PSYNCIN
:go         JSR   :call
            PHP                     ; stack: X', A', P', language-card code,
            PHA                     ;   Y, X, code, A
            PHX
            TSX
            LDA   $0107,X
            BMI   :pout
            JSR   SYNCOUT
            BRA   :back
:pout       JSR   PSYNCOUT
            LDA   $0101,X           ; Pascal: X' replaces the caller's X
            STA   $0106,X
:back       LDA   $0102,X           ; A' replaces the caller's A
            STA   $0108,X
            PLX
            PLA
            PLP                     ; the call's C
            PLA                     ; the language-card code (keeps C)
            PHP
            JSR   ROMOUT
            TSX                     ; stack: P, Y, X, code, A' (X is pulled below)
            LDA   $0104,X
            CMP   #F_IN
            BEQ   :in
            PLP
            PLY
            PLX
            PLA                     ; the function code
            PLA                     ; A': N and Z from it, C the call's
            RTS                     ;   (text80.c3init.entry.001, .basicout)
:in         LDA   CH                ; input returns Y = CH, N and Z from
            STA   $0102,X           ;   it, V clear, C set
            PLP                     ;   (text80.basicin.entry.001 answer 2)
            PLY
            PLX
            PLA                     ; the function code
            PLA                     ; A'
            PHY
            PLY
            CLV
            RTS
:call       JMP   (F80TAB,X)

* SYNCIN / SYNCOUT: the firmware's column lives in COL80 ($057B), the row
* in CV with a copy in ROW80; on the 80-column display CH is left 0.  A CH
* that differs from CHSEEN, the value the firmware last left there (HTAB,
* POKE 36), moves the cursor to it; otherwise COL80 holds (text80.cursor.001
* answer 5).  A column at or past the window's width is column 0 of the
* same row (text80.cursor.002 answer 4).  Inside the call CH is the column.
* Preserve A, X, Y (and P).
SYNCIN      PHA
            LDA   CH
            CMP   CHSEEN
            BNE   SYNCSET
            BRA   SYNCCOL
PSYNCIN     PHA                     ; Pascal: the column is COL80's
SYNCCOL     LDA   COL80
SYNCSET     CMP   WNDWDTH
            BCC   :set
            LDA   #$00
:set        STA   CH
            PLA
            RTS

SYNCOUT     JSR   PSYNCOUT
            PHA
            LDA   CH
            STA   CHSEEN
            PLA
            RTS

PSYNCOUT    PHP
            PHA
            LDA   CH
            STA   COL80
            BIT   RD80VID
            BPL   :keep             ; 40 columns: CH keeps the column
            STZ   CH
:keep       LDA   CV
            STA   ROW80
            PLA
            PLP
            RTS

* ROMIN: if language-card RAM is being read, read the ROM instead (same
* bank).  Returns A = 0 nothing changed, 1 bank 1 RAM was read, 2 bank 2.
ROMIN       BIT   RDLCRAM
            BPL   :none
            BIT   RDLCBNK2
            BPL   :b1
            BIT   LCROMBK2
            LDA   #2
            RTS
:b1         BIT   LCROMBK1
            LDA   #1
            RTS
:none       LDA   #0
            RTS

* ROMOUT: undo ROMIN (A = its code).  The write-enable state cannot be read
* back; RAM is restored readable AND writable.  Contract text80.lcstate.
ROMOUT      CMP   #1
            BCC   :none
            BEQ   :b1
            BIT   LCRAMWBK2
            BIT   LCRAMWBK2
            RTS
:b1         BIT   LCRAMWBK1
            BIT   LCRAMWBK1
:none       RTS

* ---- interrupts ---------------------------------------------------------------
* Frame on the interrupted stack after IRQ80's pushes (S = frame base):
*   $0101 Y, $0102 X, $0103 A, $0104 P, $0105 PCL, $0106 PCH.

IRQ80       PHA
            PHX
            PHY
            JSR   MSTATE
            TAY                     ; Y = memory state
            TSX
            LDA   $0104,X
            AND   #$10
            BNE   BRK80
            TYA                     ; IRQ
            BPL   :main
            TXA                     ; auxiliary stack in use: its pointer to
            STA   $0101             ;   aux $0101, the main one from aux $0100
            LDX   $0100             ;   (TRM87 pp.152-153)
            STA   SETSTDZP
            TXS
:main       JSR   STDSTATE
            PHY                     ; the state, on the main stack
            LDA   #>IRQRET3         ; a frame for the user's RTI
            PHA
            LDA   #<IRQRET3
            PHA
            PHP
            JMP   (IRQLOC)

* IRQEXIT: from IRQRET3.  Restore the memory state and return.
IRQEXIT     PLY
            JSR   RESTATE
            TYA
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

* BRK80: X = frame base, Y = memory state.  Save the break where the manual
* says (Table 6-9), then report a BRK in ROM or go through BRKV ($3F0).
BRK80       TYA
            BPL   :main
            TXA
            STA   $0101
            LDX   $0100
            STA   SETSTDZP
            TXS
            TAX
:main       JSR   STDSTATE
            STY   MEMST
            STX   SAVES             ; the frame base, while copying
            LDY   #5
:copy       LDA   SAVES
            CLC
            ADC   KOFF80,Y
            TAX
            JSR   AUXRD
            LDX   KDEST80,Y
            STA   PCL,X
            DEY
            BPL   :copy
            LDA   SAVES
            CLC
            ADC   #2
            STA   SAVES             ; S after the BRK's three pushes, less one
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

KOFF80      DB    1,2,3,4,5,6
KDEST80     DB    SAVEY-PCL,SAVEX-PCL,SAVEA-PCL,SAVEP-PCL,0,1

* AUXRD: A <- page 1 byte X of the interrupted stack's bank (MEMST bit 7).
AUXRD       BIT   MEMST
            BPL   :main
            STA   SETALTZP
            LDA   $0100,X
            STA   SETSTDZP
            RTS
:main       LDA   $0100,X
            RTS

* MSTATE: A <- the memory state, encoded as TRM87 Table 6-10.  Keeps X, Y.
MSTATE      LDA   #0
            BIT   RDALTZP
            BPL   :n7
            ORA   #$80
:n7         BIT   RD80STORE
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
            ORA   #$08
            BIT   RDLCBNK2
            BPL   :bank1
            ORA   #$02
            BRA   :n0
:bank1      ORA   #$04
:n0         BIT   RDCXROM
            BPL   :done
            ORA   #$01
:done       RTS

* STDSTATE: the standard state for a handler (TRM87 pp.152-153): text page
* 1, main RAM read and write, ROM at $D000-$FFFF, slot ROMs in.  Y = memory
* state; only what it says is on is switched.  Keeps X, Y.
STDSTATE    TYA
            AND   #$40
            BEQ   :p
            STA   LOWSCR
:p          STA   RDMAINRAM
            STA   WRMAINRAM
            TYA                     ; language-card RAM read: ROM read with
            AND   #$08              ;   bank 2 selected, whichever bank it
            BEQ   :lc               ;   was (reset.brk.state.001 answer 4;
            BIT   LCROMBK2          ;   RESTATE puts the bank back)
:lc         TYA
            LSR
            BCC   :done
            BIT   RDC3ROM           ; only with the internal $C3 page, which
            BMI   :done             ;   keeps this code mapped
            JMP   C3SLOTIO
:done       RTS

* RESTATE: undo STDSTATE (Y = memory state), all but the zero page/stack.
RESTATE     TYA
            LSR
            BCC   :lc
            STA   SETINTCX
:lc         TYA
            AND   #$08
            BEQ   :w
            TYA
            AND   #$02
            BEQ   :b1
            BIT   LCRAMWBK2
            BIT   LCRAMWBK2
            BRA   :w
:b1         BIT   LCRAMWBK1
            BIT   LCRAMWBK1
:w          TYA
            AND   #$10
            BEQ   :r
            STA   WRAUXRAM
:r          TYA
            AND   #$20
            BEQ   :p
            STA   RDAUXRAM
:p          TYA
            AND   #$40
            BEQ   :done
            STA   HISCR
:done       RTS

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
