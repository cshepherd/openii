*==============================================================================
* monmsg.s -- the Monitor's messages, register line and $FB60 banner, in the
* internal $C400 ROM (moved from moncx.s to make room in $C800 for the
* 80-column firmware).  Reached only through HCALLX (CXTAB $14, $16, $18),
* which switches the whole internal $C100-$CFFF ROM in.  Original OpenII code.
*==============================================================================

* (XPUTMSG, which prints these, is in moncx.s: the $C800 space had the room.)

* The Monitor's I, N and ctrl-E, from CXCMD (monc3.s), in the internal ROM
* for pack 0's room; each returns A = M_NONE.  XREGCMD: a fresh line, the
* registers shown, A3 := SAVEA to open them.
XINVCMD     LDY   #$3F              ; SETINV's work: INVFLG, Y
            DB    $2C               ; (skips the LDY: BIT $FFA0, ROM)
XNORMCMD    LDY   #$FF              ; SETNORM's
            STY   INVFLG
            BRA   XNONE
XREGCMD     JSR   XNEWOUT           ; through XCOUT: a card's hook needs the
*                                     slot ROMs in (pack 0's NEWOUT would
*                                     call it with this ROM in)
* XREGS (CXTAB $16, the BRK report's): the registers shown and A3 := SAVEA
* ($40-$41 $45 $00 after $FA59: monitor.brkdef.entry.001 answer 3).
XREGS       JSR   XPRREGS
            LDA   #<SAVEA
            STA   A3L
            STZ   A3H
XNONE       LDA   #M_NONE
            RTS

* XPRREGS: "A=.. X=.. Y=.. P=.. S=.." from the register save area.
XPRREGS     LDX   #0
:reg        LDA   REGNAMES,X
            JSR   XCOUT
            LDA   #"="
            JSR   XCOUT
            LDA   SAVEA,X
            JSR   XHEX
            CPX   #4
            BEQ   :done
            LDA   #CHR_SPACE
            JSR   XCOUT
            INX
            BRA   :reg
:done       RTS
REGNAMES    ASC   "AXYPS"

* XBANNER ($FB60's body, BANNER_I in text40.s): clear the window, then the
* banner on screen row 0, centred, stored straight into main screen memory
* in normal characters (not through COUT, INVFLG ignored).
BANLEN      EQU   MSG_UNSUP-MSG_BANNER
XBANNER     JSR   HOME_I
            LDX   #BANLEN-1
:put        LDA   MSG_BANNER,X      ; (bit 7 is set in the text: ASC "...")
            STA   {$0400+{40-BANLEN}/2},X
            DEX
            BPL   :put
            RTS

* SUFS: the operand suffixes (OPSUF in distab.s), first among the messages
* so that an OPSUF offset is XPUTMSG's too (L, disasm.s); the mini-assembler
* reads them up to the 0 (miniasm.s).
MSGS
SUFS
SX          ASC   ",X"
S0          DB    0
SXP         ASC   ",X)"
            DB    0
SPY         ASC   "),Y"
            DB    0
SP          EQU   SXP+2             ; ")": the tails of the others
SY          EQU   SPY+1             ; ",Y"
MSG_BANNER  ASC   "OPENII ROM 1.0"    ; XBANNER uses BANLEN, no terminator
MSG_UNSUP   ASC   "OPENII: UNSUPPORTED ROM ENTRY $"
            DB    0
MSG_ERR     ASC   "ERR"
            DB    0
MSG_CARET   ASC   "^"               ; the mini-assembler's refusal (miniasm.s)
            DB    CHR_BELL,0

