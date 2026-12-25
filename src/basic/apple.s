*==============================================================================
* apple.s -- BASIC's Applesoft statements, start-up, and the hooks that make
* the ported interpreter (basic.s, math.s) behave as the Applesoft manual
* describes.
*
* Original OpenII code (MIT).  Behaviour: the Applesoft BASIC Programming
* Reference Manual (docs/sources.md: AS), pages cited at each routine.  What
* the manual leaves open is OpenII's choice and is listed in the contracts
* basic.*.001 (tests/contracts/).
*==============================================================================

*@unit
* COLDST: BASIC_COLD ($E000).  No banner (the manual names none): the
* prompt alone.  HIMEM: is the top of main RAM (AS p.43), the program starts
* at $0801 (App. L: $67-$68).
COLDST      LDX   #$FF
            STX   {CURLIN+$01}      ; direct, for any message
            LDX   #$FB
            TXS
            LDX   #$05              ; $00-$05: the two jumps of CSTVEC
:vec        LDA   CSTVEC,X          ;   (App. L $0-$5)
            STA   START,X
            DEX
            BPL   :vec
            STA   JMPER             ; A = $4C, JMP
            STA   USRPOK            ; $0A: USR (AS p.45)
            LDA   #<BAS_E199        ; no USR routine yet: ?ILLEGAL QUANTITY,
            LDY   #>BAS_E199        ;   by $E199 (basic.start.001 answer 5)
            STA   {USRPOK+$01}
            STY   {USRPOK+$02}
            LDX   #{{RNDX+$04}-CHRGET}
:chrget     LDA   {INITAT-$01},X    ; CHRGET and the random seed into RAM
            STA   {CHRGET-$01},X
            DEX
            BNE   :chrget
            LDA   #STRSIZ
            STA   FOUR6
            STX   BITS              ; X = 0
            STX   {LASTPT+$01}
            STX   ERRFLG            ; no ONERR (AS p.81)
            STX   TRCFLG            ; NOTRACE
            STX   FLSHMK            ; no FLASH (basic.dos.003 answer 2)
            STX   RUNFLG            ; no run-only program (basic.tape.001 answer 2)
            PHX                     ; a zero at the stack's end stops FNDFOR
            INX
            STX   SPEEDZ            ; SPEED=255: 256-255 (basic.text.001)
            STX   {BUF-$03}         ; non-zero bytes before BUF (MS INIT)
            STX   {BUF-$04}
            LDY   #$C0
            STZ   MEMSIZ            ; HIMEM: $C000 (SCRTCH's CLEARC sets
            STY   {MEMSIZ+$01}      ;   FRETOP from it; STKINI, TEMPPT)
            STZ   $0800             ; the byte before the program is zero
            LDA   #$01
            LDY   #$08
            STA   TXTTAB
            STY   {TXTTAB+$01}
            JSR   SCRTCH            ; NEW
            JSR   CRDO              ; a CR, then the prompt's own CR: two
            JMP   READY
*@unit
* $00: JMP to the prompt, program kept (basic.start.001 answer 4; $3F5,
* &'s jump, is left alone: answer 3); $03: JMP to string output, by its
* entry's address (answer 4).
CSTVEC      DB    $4C
            DA    BAS_D43C
            DB    $4C
            DA    BAS_DB3A
*                                     blank rows from column 0 (basic.start.002)

*@unit
* WARMST: BASIC_WARM ($E003): the program and variables kept.  The stack
* reset is called through WARMSTK, in page $D4, for the byte at $E005
* (basic.corpus.023; see WARMSTK).
WARMST      JSR   WARMSTK
            LDX   #$FF
            STX   {CURLIN+$01}
            JMP   READY

*@unit
* TRCNUM: TRACE's line number and the space after it (BAS_D80E prints the
* "#").
TRCNUM      LDX   CURLIN
            LDA   {CURLIN+$01}
            JSR   LINPRT
            JMP   OUTSPC

*@unit
* ONERRT: carry set if an error now goes to the ONERR GOTO line: the flag
* is on (bit 7 of $D8, AS p.135), whether or not a program is running.  A
* typed line turns it off; forced on in one (POKE 216,128: X=1/0) the
* error goes to $F4-$F5 as it stands (open.differences.001 answer 7).
* Clobbers A.
* (ONERRT is in basic.s, in GOTO's unit.)

*@unit
* CTRLC: ctrl-C seen while running.  Under ONERR it is error 255 (AS p.81).
CTRLC       JSR   ONERRT
            BCC   ONERRR
            LDA   KBDSTRB
            LDX   #$FF
            BRA   ONERRH

* ONERRQ: error X (254: bad INPUT) goes to the ONERR line if one is active,
* else returns for the usual handling.
ONERRQ      JSR   ONERRT
            BCS   ONERRH
ONERRR      RTS

* ONERRH: error X under ONERR.  Records the code at $DE (AS p.81), the line
* at $DA-$DB (p.135) and the statement's start for RESUME, puts the stack
* back to the erring statement's depth, and runs the ONERR's GOTO.
ONERRH      STX   ERRNUM
            LDX   #$01              ; $DA-$DB := CURLIN, $DC-$DD := OLDTXT,
:copy       LDA   CURLIN,X          ;   then CURLIN := ONERR's own line, so
            STA   ERRLIN,X          ;   that its GOTO searches as from that
            LDA   OLDTXT,X          ;   line (open.differences.002 answer 2)
            STA   ERRPOS,X
            LDA   ONERRL,X
            STA   CURLIN,X
            DEX
            BPL   :copy
            LDX   ERRSTK
            TXS
            LDX   #TEMPST           ; string temporaries free again
            STX   TEMPPT
            STZ   SUBFLG
            LDA   ONERRP            ; ONERR's GOTO, run here (not through
            STA   TXTPTR            ; GONE: TRACE would show the erring
            LDA   {ONERRP+$01}      ; line again)
            STA   {TXTPTR+$01}
            JMP   RUNC2             ; the line number's first digit, GOTO

*@unit
* ONERR GOTO n (AS p.81): set the flag; $F4-$F5 := the address of n's first
* digit, $F6-$F7 := ONERR's own line; the rest of the line is not run
* (reference: basic.onerr.001 answer 1).
ONERRS      CMP   #GOTOTK
            BNE   SNERRA
            JSR   CHRGET            ; to n
            LDA   TXTPTR
            STA   ONERRP
            LDA   {TXTPTR+$01}
            STA   {ONERRP+$01}
            LDA   CURLIN
            STA   ONERRL
            LDA   {CURLIN+$01}
            STA   {ONERRL+$01}
            LDA   #$80
            STA   ERRFLG
            JMP   REM

* RESUME (AS p.82): the statement that erred, again.
RESUMS      LDA   ERRLIN
            STA   CURLIN
            LDA   {ERRLIN+$01}
            STA   {CURLIN+$01}
            LDA   ERRPOS
            STA   TXTPTR
            LDA   {ERRPOS+$01}
            STA   {TXTPTR+$01}
            RTS                     ; NEWSTT from there

SNERRA      JMP   SNERR

*@unit
* EMPTYN: INPUT's numeric field.  RETURN alone is not a number: "?REENTER"
* (AS p.66).  READ and GET are unchanged.  Returns as CHRGOT would.
EMPTYN      LDA   INPFLG
            BNE   :back
            JSR   CHRGOT
            BEQ   :empty
:back       JMP   CHRGOT
:empty      PLA
            PLA
            JMP   TRMNOK

*@unit
* CRIFNZ: a carriage return unless the cursor is at column 0.  Preserves
* X, Y.
CRIFNZ      JSR   CURCOL
            BEQ   :rts
            JMP   CRDO
:rts        RTS

*@unit
* SPDLY: SPEED='s delay after a character (AS p.54: 255 fastest).  $F1
* holds 256-SPEED (0 for SPEED=0, the slowest), and the delay grows as
* WAIT's does with it (reference cycle counts: basic.text.001 answer 3).
* Preserves A, X, Y; the flags as A.
SPDLY       PHA
            LDA   SPEEDZ
            JSR   WAIT
            PLA
            RTS

*@unit
* SETPGE: the end of the program ($AF-$B0, App. L) := VARTAB, after the
* program has changed.  LOMEM: moves VARTAB, never this.
SETPGE      LDA   VARTAB
            STA   PRGEND
            LDA   {VARTAB+$01}
            STA   {PRGEND+$01}
            RTS

*@unit
* LSTTOK: LIST's keyword for token A, with a space before and after it,
* operators too: "C =  + 5" (AS p.48; reference: basic.list.spacing.001).
* The keyword table is longer than 256 bytes: walked with INDEX.
LSTTOK      PHA
            LDA   #$20
            JSR   OUTDO
            LDA   #<RESLST
            STA   INDEX
            LDA   #>RESLST
            STA   {INDEX+$01}
            PLX
:find       CPX   #$80
            BEQ   :print
:skip       JSR   :next
            BPL   :skip
            DEX
            BRA   :find
:print      JSR   :next
            PHP
            AND   #$7F
            JSR   OUTDO
            PLP
            BPL   :print
            LDA   #$20
            JMP   OUTDO
:next       LDA   (INDEX)
            INC   INDEX
            BNE   :n1
            INC   {INDEX+$01}
:n1         ORA   #$00
            RTS

*@unit
* LSTWRP: LIST's own line break: past column 32 (72 with the 80-column
* display on, from COL80), a CR and column 5 set directly through CH, the
* indent never output (basic.list.spacing.001 answer 2, basic.list.wrap.001
* answer 2).  The window's width does not move it.  Preserves X, Y.
LSTWRP      JSR   CURCOL
            BIT   RD80VID
            BMI   :wide
            CMP   #33
            BRA   :test
:wide       CMP   #73
:test       BCC   :rts
            JSR   CRDO
            LDA   #$05
            STA   CH
:rts        RTS

*@unit
* SAVE, LOAD, STORE, RECALL, SHLOAD (basic.tape.001): their work is in the
* internal ROM (TAPEC, tape.s), told which by Y.  STORE and RECALL find
* their array here first.  The skips are BIT abs: $81A0, $00A0, $80A0 and
* $40A0 are all RAM.
STORST      LDY   #$01
            DB    $2C               ; SKIP2: BIT opcode skips
RECLST      LDY   #$81
            PHY
            JSR   TFIND
            PLY
            DB    $2C
SAVEST      LDY   #$00
            DB    $2C
LOADST      LDY   #$80
            DB    $2C
SHLDST      LDY   #$40
            LDX   #$22              ; TAPEC
            JMP   HCALLX

*@unit
* TFIND: the array named at TXTPTR: LOWTR at its start, ARYPNT at its first
* element.  PTRGET returns through the evaluator's tail (ISVRET), which
* makes it read the name without making a variable of it (NOTFNS).  The
* name is not checked against the tape (basic.tape.001 answer 5).  No such
* array, a simple variable of the name or not: ?OUT OF DATA (42), before
* any tape I/O, nothing made (basic.tape.002).
TFIND
            JSR   :name
            LDX   ARYTAB
            LDA   {ARYTAB+$01}
:next       STX   LOWTR
            STA   {LOWTR+$01}
            CMP   {STREND+$01}
            BNE   :test
            CPX   STREND
            BEQ   :none
:test       LDY   #1
:cmp        LDA   (LOWTR),Y
            CMP   VARNAM,Y
            BNE   :skip
            DEY
            BPL   :cmp
            LDY   #4                ; ARYPNT: past the dimensions
            LDA   (LOWTR),Y
            JMP   FMAPT1
:skip       LDY   #2                ; on to the next array
            JSR   ARYNXT
            BRA   :next
:none       LDX   #ERROD
            JMP   ERROR
:name       LDA   #>{ISVRET-$01}
            PHA
            LDA   #<{ISVRET-$01}
            PHA
            JMP   PTRGET

*@unit
* Text statements (AS pp.50-53, 84).
TEXTS       LDA   LOWSCR            ; page 1 (after HGR2)
            JSR   SETTXT            ; text, full window (AS p.84)
TABV23      LDA   #23
            JMP   TABV              ; and the cursor on the last line

*@unit
* NORMAL, INVERSE, FLASH: INVFLG $FF, $3F, $7F (basic.text.001) and $F3
* 0, 0, $40 (basic.dos.003 answer 2).
NORMS       EQU   DOSNRM            ; (the same: DOSNRM and DOSINV below)
INVS        EQU   DOSINV

*@unit
* HTAB n: column n of the logical line; past the window's width it goes on
* down (AS p.50).  0 counts as 256, as at $F7EA (basic.corpus.025 answer 2).
HTABS       JSR   GETBYT
HTABX       DEX                     ; $F7EA: X 0 counts as 256 (basic.corpus.008)
:wrap       CPX   WNDWDTH
            BCC   :set
            TXA
            SBC   WNDWDTH
            TAX
            PHX
            JSR   LF
            PLX
            BRA   :wrap
:set        STX   CH
            RTS

*@unit
* OpenII: a unit of its own (a free cut), so pack 1 packs with ZFAC0 on $F000.
* VTAB n, 1-24, absolute (AS p.50).
VTABS       JSR   GETBYT
VTABX       DEX                     ; $F259 (basic.corpus.008 answer 1)
            CPX   #24
            BCS   FCERRB
            TXA
            JMP   TABV

* SPEED= 0-255 (AS p.54).
SPEEDS      JSR   GETBYT
* SPEEDX ($F265): X = n; SPEEDZ := 256-n.  Returns X = SPEEDZ, A = 255-n,
* N and Z from X, Y, C and V kept (basic.corpus.014 answer 1).
SPEEDX      TXA
            EOR   #$FF
            TAX
            INX
            STX   SPEEDZ
            RTS

* TRACE / NOTRACE: $F2 shifted right one bit, TRACE with bit 7 then set
* ($A5 -> $D2; NOTRACE $80 -> $40), as the reference stores them; bit 7
* alone turns tracing on (basic.dos.004 answer 1).
TRACES      SEC
            ROR   TRCFLG
            RTS
NOTRCS      LSR   TRCFLG
            RTS

* PR# n and IN# n, 0-7: slot n's firmware, or (0) the screen or the
* keyboard (AS pp.71-72).
PRSLOT      LDY   #CSWL
            DB    $2C               ; BIT $38A0: steps over INSLOT's LDY
INSLOT      LDY   #KSWL
            PHY                     ; the hook
            JSR   GETBYT
            CPX   #8
            BCS   FCERRB
            TXA
            PLX
            TAY
            BNE   :slot
            CPX   #CSWL
            BNE   :keys
            JMP   SETVID
:keys       JMP   SETKBD
:slot       ORA   #$C0              ; the hook := $Cn00, nothing else
            LDY   #$00              ;   written, no switch touched
            STY   $00,X
            STA   $01,X
            RTS
*                                     written (basic.corpus.027 answer 3)

FCERRB      JMP   FCERR

*@unit
* CALL a, -65535 to 65535 (AS p.43): JSR there; its RTS goes on.
CALLS       JSR   FRMNUM
CALLX       JSR   GETADR            ; $F1D8 (basic.corpus.008 answer 1)
* CALLJ: the jump to the CALL's address.  harness/lua/probe.lua's entry
* recorder watches it (record_entries call_via), as it leaves from the ROM.
CALLJ       JMP   (POKER)

* & (AS p.122): the token's dispatch is AMPERV-1 ($3F5): see basic.s STMDSP.

*@unit
* POP (AS p.80): forget the latest GOSUB (and FORs above it).
POPS
            BNE   :rts
            LDA   #$FF
            STA   {FORPNT+$01}
            JSR   FNDFOR
            TXS
            CMP   #GOSUTK
            BEQ   :pop
            JMP   RGERR             ; RETURN's (basic.s)
:pop        PLA                     ; token, line, text pointer
            PLA
            PLA
            PLA
            PLA
:rts        RTS

*@unit
* Low-resolution graphics (AS pp.84-87) on the Monitor's routines.
* GR: 40x40 with four text lines, cleared, COLOR=0.  It starts at $F390 and
* goes on from there, in two units to fit.
GRS         LDA   LORES             ; $C056, $C053, $C050, $C053, as the
            LDA   MIXSET            ;   reference (basic.corpus.007 answer 1)
            JMP   GRS2
*@unit
GRS2        LDA   TXTCLR
            LDA   MIXSET
            JSR   CLRTOP            ; (COLOR := 0 too)
            LDA   #20
            STA   WNDTOP
            LDA   #24               ; the window's bottom too, and the cursor at
            STA   WNDBTM            ;   column 0 (basic.corpus.007 answer 1)
            STZ   CH                ; (V2 39 and $2E $F0 are CLRTOP's)
            JMP   TABV23

*@unit
COLORS      JSR   GETBYT            ; 0-255, modulo 16 (AS p.85)
            TXA
            JMP   SETCOL

*@unit
* PLOT x,y: x 0-39, y 0-47.
PLOTS       JSR   G40
            STX   H2
            JSR   CM48
            TXA
            LDY   H2
            JMP   PLOT

*@unit
* HLIN x1,x2 AT y.
HLINS       JSR   G40
            STX   V2                ; x1, for now
            JSR   CM40
            STX   H2
            LDA   #ATTK
            JSR   SYNCHR
            JSR   G48
            TXA
            LDY   V2
            JMP   HLINE

*@unit
* VLIN y1,y2 AT x.
VLINS       JSR   G48
            STX   H2                ; y1, for now
            JSR   CM48
            STX   V2
            LDA   #ATTK
            JSR   SYNCHR
            JSR   G40
            TXA
            TAY
            LDA   H2
            JMP   VLINE

*@unit
* G48 / G40: a byte below 48 / 40 into X, else ?ILLEGAL QUANTITY; CM48 /
* CM40: a comma first (COMBYT is CHKCOM then GETBYT).
CM48        JSR   CHKCOM
G48         JSR   GETBYT
            CPX   #48
            BRA   GCHK
CM40        JSR   CHKCOM
G40         JSR   GETBYT
            CPX   #40
GCHK        BCS   FCERRD
            RTS
FCERRD      JMP   FCERR

*@unit
* SCRN(x,y), 0-47 each (AS p.87).  Reached from ISFUN with the token
* current (it carries its own "(").
SCRNF       JSR   GTBYTC
            CPX   #48
            BCS   FCERRC
            STX   H2
            JSR   CM48
            JSR   CHKCLS
            TXA
            LDY   H2
            JSR   SCRN
            TAY
            JMP   SNGFLT

* PDL(n), 0-3 (AS p.90).
PDLF        JSR   CHKNUM            ; (CONINT, $E6FB, makes no type check)
            JSR   CONINT
            CPX   #4
            BCS   FCERRC
            JSR   PREAD
            JMP   SNGFLT

FCERRC      JMP   FCERR

*@unit
* HIMEM: a (AS p.43): not below the storage in use.  Strings start again
* below it.
HIMEMS      JSR   FRMNUM
            JSR   GETADR            ; A high, Y low (also in POKER)
            CPY   STREND
            SBC   {STREND+$01}
            BCC   OMERRA
            LDA   {POKER+$01}
            STY   MEMSIZ
            STA   {MEMSIZ+$01}
            STY   FRETOP
            STA   {FRETOP+$01}
            RTS

* LOMEM: a (AS pp.44-45): only up, never past HIMEM:.  Variables cleared.
LOMEMS      JSR   FRMNUM
            JSR   GETADR            ; A high, Y low (also in POKER)
            CPY   VARTAB
            SBC   {VARTAB+$01}
            BCC   OMERRA
            CPY   MEMSIZ
            LDA   {POKER+$01}
            SBC   {MEMSIZ+$01}
            BCS   OMERRA
            STY   VARTAB
            LDA   {POKER+$01}
            STA   {VARTAB+$01}
            JMP   CLEARC

OMERRA      JMP   OMERR

*@unit
* DEL a,b (AS p.49): lines a through b; both are needed.  Execution stops.
DELS        BCS   SNERRB            ; a line number first
            JSR   LINFND            ; LOWTR: the first line >= a
            LDA   LOWTR
            STA   INDEX2
            LDA   {LOWTR+$01}
            STA   {INDEX2+$01}
            JSR   CHKCOM
            BCS   SNERRB
            JSR   LINFND            ; the first line >= b
            BCC   :span
            JSR   LOWNXT            ; b itself goes too: its link
:span       LDA   LOWTR             ; nothing if the end is not past the start
            CMP   INDEX2
            LDA   {LOWTR+$01}
            SBC   {INDEX2+$01}
            BCC   :done
            LDY   #$00
:move       LDA   LOWTR             ; [LOWTR, VARTAB) down to INDEX2
            CMP   VARTAB
            LDA   {LOWTR+$01}
            SBC   {VARTAB+$01}
            BCS   :moved
            LDA   (LOWTR),Y
            STA   (INDEX2),Y
            INC   LOWTR
            BNE   :m1
            INC   {LOWTR+$01}
:m1         INC   INDEX2
            BNE   :move
            INC   {INDEX2+$01}
            BRA   :move
:moved      LDA   INDEX2
            STA   VARTAB
            LDA   {INDEX2+$01}
            STA   {VARTAB+$01}
            JSR   LNKPRG
            JSR   SETPGE
:done       JSR   RUNC
            JMP   READY

SNERRB      JMP   SNERR

*@unit
* GETADR's negative range: -65535 to -1 are 1 to 65535 (AS pp.41, 43).
N65536      DB    $91,$00,$00,$00,$00

*@unit
* The BASIC entries DOS 3.3 uses (contract basic.dos.001, reference-
* measured; the addresses are DOS's, abi/entries.json).

* ($D43C, the prompt with the program, variables and ONERR kept, is MAIN
* itself; $D665 is RUNC: basic.s.)
* DOSRUN ($D7D2): run statements from TXTPTR (TXTTAB-1: the whole program).
DOSRUN      JMP   NEWSTT

*@unit
* DOSLOD ($D4F2): after DOS loads a program (VARTAB at its end): the reset
* above, PRGEND := VARTAB, the line links rebuilt, then the prompt.  At most
* 6 bytes go on the stack between the reset and the prompt's first CR
* reaching the output hook: DOS's return address lies below.
DOSLOD      JSR   RUNC
            JSR   SETPGE
            JSR   LNKPRG
            JMP   MAIN

*@unit
* DOSERR ($D865): DOS's error X.  Under ONERR, BASIC's error X; else with
* A = 3, a stop like ctrl-C (BREAK); else nothing.
* CTCTST ($D863): the same for the character in A as a test for ctrl-C, code
* 255 (basic.corpus.036 answer 4).
CTCTST      LDX   #$FF
DOSERR      BIT   ERRFLG
            BPL   :off
            JMP   ONERRH
:off        CMP   #$03
            BNE   :rts
            PHA                     ; STOPC drops NEWSTT's return address
            PHA
            SEC                     ; print BREAK
            LDA   #$00              ; Z: no statement text follows
            JMP   STOPC
:rts        RTS

* The BASIC entries BASIC.SYSTEM uses besides those (contract basic.dos.002
* answer 3, reference-measured; MAINNC, $D43F, is the prompt without its CR).

*@unit
* DOSSTM ($D820): one statement, then on through the program as NEWSTT
* goes.  Entered as CHRGET leaves the statement's first byte: TXTPTR on it,
* A = the byte, C set, Z clear.  Z set (CHRGET's ':' or line end) goes on as
* NEWSTT does from TXTPTR (basic.dos.007 answer 1): a keyword there is
* ?SYNTAX ERROR (basic.dos.002 answer 3); BASIC.SYSTEM enters so after a
* line's last ':' (basic.dos.007 answer 2).  ONERR's stack mark is taken as GONE
* takes it; no TRACE output (basic.dos.003).
DOSSTM      PHP
            PHA
            TSX
            INX
            INX
            STX   ERRSTK            ; S on entry, as GONE leaves it
            PLA
            PLP
            BEQ   :syn
            JSR   GONE2
            JMP   NEWSTT
:syn        JMP   NEWSTT            ; (Z set: an empty statement)

*@unit
* DOSNRM ($F273): normal text: INVFLG $FF and $F3 zero; returns A = $FF,
* X = 0, Y kept.  DOSINV ($F277): inverse, the same with INVFLG $3F
* (basic.corpus.008 answer 1).  Also NORMAL's and INVERSE's statements.
DOSNRM      LDA   #$FF
            BNE   DOSTXT
DOSINV      LDA   #$3F
DOSTXT      LDX   #$00
DOSSTO      STX   FLSHMK
            STA   INVFLG
            RTS
* FLASH: INVFLG $7F (the character set's flashing half) and $F3 $40
* (basic.text.001, basic.dos.003 answer 2).
FLASHS      LDA   #$7F
            LDX   #$40
            BRA   DOSSTO
