*==============================================================================
* zp.s -- BASIC's zero-page and page-1 locations.
*
* Ported from Microsoft BASIC for 6502 v1.1 (Copyright (c) Microsoft Corp.,
* MIT: third_party/BASIC-M6502/LICENSE); see `tools/msport.py --diff`.
*
* Layout: the Applesoft BASIC Programming Reference Manual, Appendix L
* ("APPLESOFT Zero Page Usage", pp.140-141) documents these locations: $0-$5
* the restart jumps, $A-$C the USR jump, $D-$17 counters and flags, $50-$61
* general pointers, $62-$66 the multiply/divide result, $67-$84 the named
* program pointers (TXTTAB $67 .. VARPNT $83), $9D-$A3 the FAC, $A5-$AB the
* ARG, $AF-$B0 the end-of-program pointer, $B1-$C8 CHRGET with its text
* pointer at $B8, $C9-$CD the random number.  Microsoft's REALIO=4 layout
* gives exactly these once its three terminal bytes (TRMPOS, LINWID, NCMWID:
* Apple's Monitor keeps the cursor and width) are dropped and the end of
* program pointer added before CHRGET.  Where the manual names only a range
* the individual assignment is the source's (contract basic.zp.001).
*
* "bytes N" in a comment declares N bytes to the build's zero-page check.
*==============================================================================
REALIO      EQU   $04    ; 5=STM
INTPRC      EQU   $01    ; INTEGER ARRAYS.
ADDPRC      EQU   $01    ; FOR ADDITIONAL PRECISION.
LNGERR      EQU   $01    ; LONG ERROR MESSAGES.
TIME        EQU   $00    ; CAPABILITY TO SET AND READ A CLK.
EXTIO       EQU   $00    ; EXTERNAL I/O.
DISKO       EQU   $00    ; SAVE AND LOAD COMMANDS
ROMSW       EQU   $01    ; TELLS IF THIS IS ON ROM.
CLMWID      EQU   $0E
LONGI       EQU   $01    ; LONG INITIALIZATION SWITCH.
CQINLN      EQU   $FD67
CQPRMP      EQU   $33
CQINCH      EQU   $FD0C
CQCOUT      EQU   $FECD
CQCSIN      EQU   $FEFD
BUF         EQU   $0200
OUTCH       EQU   $FDED
CZGETL      EQU   $FD0C
NUMLEV      EQU   $17    ; NUMBER OF STACK LEVELS RESERVED
STRSIZ      EQU   $03    ; # OF LOCS PER STRING DESCRIPTOR.
NUMTMP      EQU   $03    ; NUMBER OF STRING TEMPORARIES.
CONTW       EQU   $0F    ; CHARACTER TO SUPPRESS OUTPUT.
START       EQU   $00    ; INITIALIZE - SETUP CERTAIN LOCATIONS  bytes 3
RDYJSR      EQU   $03    ; CHANGED TO "JMP STROUT" BY "INIT"  bytes 3
ADRAYI      EQU   $06    ; STORE HERE THE ADDR OF THE  bytes 2
ADRGAY      EQU   $08    ; STORE HERE THE ADDR OF THE  bytes 2
USRPOK      EQU   $0A    ; SET UP ORIG BY INIT.  bytes 3
CHARAC      EQU   $0D    ; A DELIMITING CHARACTER.
INTEGR      EQU   CHARAC ; A ONE-BYTE INTEGER FROM "QINT".
ENDCHR      EQU   $0E    ; THE OTHER DELIMITING CHARACTER.
COUNT       EQU   $0F    ; A GENERAL COUNTER.
DIMFLG      EQU   $10    ; IN GETTING A POINTER TO A VARIABLE
KIMY        EQU   DIMFLG ; PLACE TO PRESERVE Y DURING OUT.
VALTYP      EQU   $11    ; THE TYPE INDICATOR.
INTFLG      EQU   $12    ; TELLS IF INTEGER.
DORES       EQU   $13    ; WHETHER CAN OR CAN'T CRUNCH RES'D WORDS.
GARBFL      EQU   DORES  ; WHETHER TO DO GARBAGE COLLECTION.
SUBFLG      EQU   $14    ; FLAG WHETHER SUB'D VARIABLE ALLOWED.
INPFLG      EQU   $15    ; FLAGS WHETHER WE ARE DOING "INPUT"
TANSGN      EQU   $16    ; USED IN DETERMINING SIGN OF TANGENT.
LINNUM      EQU   $50    ; LOCATION TO STORE LINE NUMBER BEFORE BUF  bytes 2
TEMPPT      EQU   $52    ; POINTER AT FIRST FREE TEMP DESCRIPTOR.
LASTPT      EQU   $53    ; POINTER TO LAST-USED STRING TEMPORARY.
TEMPST      EQU   $55    ; STORAGE FOR NUMTMP TEMP DESCRIPTORS.  bytes 9
INDEX1      EQU   $5E    ; INDEXES.
INDEX       EQU   INDEX1
INDEX2      EQU   $60
RESHO       EQU   $62    ; RESULT OF MULTIPLIER AND DIVIDER.  bytes 5
RESMOH      EQU   $63    ; ONE MORE BYTE.
RESMO       EQU   $64
RESLO       EQU   $65
ADDEND      EQU   RESMO  ; TEMPORARY USED BY "UMULT".
TXTTAB      EQU   $67    ; POINTER TO BEGINNING OF TEXT.
VARTAB      EQU   $69    ; POINTER TO START OF SIMPLE
ARYTAB      EQU   $6B    ; POINTER TO BEGINNING OF ARRAY
STREND      EQU   $6D    ; END OF STORAGE IN USE.
FRETOP      EQU   $6F    ; TOP OF STRING FREE SPACE.
FRESPC      EQU   $71    ; POINTER TO NEW STRING.
MEMSIZ      EQU   $73    ; HIGHEST LOCATION IN MEMORY.
CURLIN      EQU   $75    ; CURRENT LINE #.
OLDLIN      EQU   $77    ; OLD LINE NUMBER (SETUP BY ^C,"STOP"
POKER       EQU   LINNUM ; SET UP LOCATION USED BY POKE.
OLDTXT      EQU   $79    ; OLD TEXT POINTER.
DATLIN      EQU   $7B    ; DATA LINE # -- REMEMBER FOR ERRORS.
DATPTR      EQU   $7D    ; POINTER TO DATA. INITIALIZED TO POINT
INPPTR      EQU   $7F    ; THIS REMEMBERS WHERE INPUT IS COMING FROM.
VARNAM      EQU   $81    ; VARIABLE'S NAME IS STORED HERE.
VARPNT      EQU   $83    ; POINTER TO VARIABLE IN MEMORY.
FDECPT      EQU   VARPNT ; POINTER INTO POWER OF TENS OF "FOUT".
FORPNT      EQU   $85    ; A VARIABLE'S POINTER FOR "FOR" LOOPS
LSTPNT      EQU   FORPNT ; PNTR TO LIST STRING.
ANDMSK      EQU   FORPNT ; THE MASK USED BY WAIT FOR ANDING.
EORMSK      EQU   {FORPNT+$01} ; THE MASK FOR EORING IN WAIT.
OPPTR       EQU   $87    ; POINTER TO CURRENT OP'S ENTRY IN "OPTAB".
VARTXT      EQU   OPPTR  ; POINTER INTO LIST OF VARIABLES.
OPMASK      EQU   $89    ; MASK CREATED BY CURRENT OPERATOR.
DOMASK      EQU   TANSGN ; MASK IN USE BY RELATION OPERATIONS.
DEFPNT      EQU   $8A    ; POINTER USED IN FUNCTION DEFINITION.
GRBPNT      EQU   DEFPNT ; ANOTHER USED IN GARBAGE COLLECTION.
DSCPNT      EQU   $8C    ; POINTER TO A STRING DESCRIPTOR.  bytes 3
FOUR6       EQU   $8F    ; VARIABLE CONSTANT USED BY GARB COLLECT.
JMPER       EQU   $90    ; bytes 3
SIZE        EQU   {JMPER+$01}
OLDOV       EQU   {JMPER+$02} ; THE OLD OVERFLOW.
TEMPF3      EQU   DEFPNT ; A THIRD FAC TEMPORARY (4 BYTES).
TEMPF1      EQU   $93
HIGHDS      EQU   $94    ; DESINATION OF HIGHEST ELEMENT IN BLT.
HIGHTR      EQU   $96    ; SOURCE OF HIGHEST ELEMENT TO MOVE.
TEMPF2      EQU   $98
LOWDS       EQU   $99    ; LOCATION OF LAST BYTE TRANSFERRED INTO.
LOWTR       EQU   $9B    ; LAST THING TO MOVE IN BLT.
ARYPNT      EQU   HIGHDS ; A POINTER USED IN ARRAY BUILDING.
GRBTOP      EQU   LOWTR  ; A POINTER USED IN GARBAGE COLLECTION.
DECCNT      EQU   LOWDS  ; NUMBER OF PLACES BEFORE DECIMAL POINT.
TENEXP      EQU   {LOWDS+$01} ; HAS A DPT BEEN INPUT?
DPTFLG      EQU   LOWTR  ; BASE TEN EXPONENT.
EXPSGN      EQU   {LOWTR+$01} ; SIGN OF BASE TEN EXPONENT.
FAC         EQU   $9D    ; bytes 7
FACEXP      EQU   $9D
FACHO       EQU   $9E    ; MOST SIGNIFICANT BYTE OF MANTISSA.
FACMOH      EQU   $9F    ; ONE MORE.
FACMO       EQU   $A0    ; MIDDLE ORDER OF MANTISSA.
FACLO       EQU   $A1    ; LEAST SIG BYTE OF MANTISSA.
FACSGN      EQU   $A2    ; SIGN OF FAC (0 OR -1) WHEN UNPACKED.
SGNFLG      EQU   $A3    ; SIGN OF FAC IS PRESERVED BERE BY "FIN".
DEGREE      EQU   SGNFLG ; A COUNT USED BY POLYNOMIALS.
DSCTMP      EQU   FAC    ; THIS IS WHERE TEMP DESCS ARE BUILT.
INDICE      EQU   FACMO  ; INDICE IS SET UP HERE BY "QINT".
BITS        EQU   $A4    ; SOMETHING FOR "SHIFTR" TO USE.
ARGEXP      EQU   $A5    ; bytes 6
ARGHO       EQU   $A6
ARGMOH      EQU   $A7
ARGMO       EQU   $A8
ARGLO       EQU   $A9
ARGSGN      EQU   $AA
ARISGN      EQU   $AB    ; A SIGN REFLECTING THE RESULT.
FACOV       EQU   $AC    ; OVERFLOW BYTE OF THE FAC.
STRNG1      EQU   ARISGN ; POINTER TO A STRING OR DESCRIPTOR.
FBUFPT      EQU   $AD    ; POINTER INTO FBUFFR USED BY FOUT.
BUFPTR      EQU   FBUFPT ; POINTER TO BUF USED BY "CRUNCH".
STRNG2      EQU   FBUFPT ; POINTER TO STRING OR DESC.
POLYPT      EQU   FBUFPT ; POINTER INTO POLYNOMIAL COEFFICIENTS.
CURTOL      EQU   FBUFPT ; ABSOLUTE LINEAR INDEX IS FORMED HERE.
CHRGET      EQU   $B1    ; INCREMENT THE WHOLE TXTPTR.  bytes 24
CHRGOT      EQU   $B7    ; A LOAD WITH AN EXT ADDR.
TXTPTR      EQU   {CHRGOT+$01}
QNUM        EQU   $BE    ; IS IT A ":"?
CHRRTS      EQU   $C8    ; RETURN TO CALLER.
RNDX        EQU   $C9    ; LOADED OR FROM ROM.  bytes 5
LOFBUF      EQU   $FF    ; THE LOW FAC BUFFER. COPYABLE.
FBUFFR      EQU   $0100  ; BUFFER FOR "FOUT".

* ---- Applesoft additions (Appendix L ranges; individual bytes: contract
* basic.zp.001) ---------------------------------------------------------------
PRGEND      EQU   $AF    ; end of program; LOMEM: does not change it (App. L)
RUNFLG      EQU   $D6    ; LOAD's tape's third byte; bit 7: run-only, every line typed runs the program (basic.tape.001 answer 2)  bytes 1
ERRFLG      EQU   $D8    ; bit 7: ONERR active (manual p.135: POKE 216,0)
ERRLIN      EQU   $DA    ; line of the last error (p.135: PEEK(218)+PEEK(219)*256)
ERRPOS      EQU   $DC    ; text pointer at the last error, for RESUME
ERRNUM      EQU   $DE    ; code of the last error (p.136: PEEK(222))  bytes 1
ERRSTK      EQU   $DF    ; stack pointer when the error happened  bytes 1
SPEEDZ      EQU   $F1    ; SPEED= value, complemented (App. L $F0-$F3 flags)  bytes 1
TRCFLG      EQU   $F2    ; bit 7: TRACE on  bytes 1
FLSHMK      EQU   $F3    ; FLASH's $40, else 0 (basic.dos.003 answer 2)  bytes 1
ONERRP      EQU   $F4    ; ONERR GOTO n: n's first digit (App. L $F4-$F8; basic.onerr.001)  bytes 2
ONERRL      EQU   $F6    ; the ONERR statement's line (basic.onerr.001)  bytes 2
STMSTK      EQU   $F8    ; S before each statement, program or direct (basic.trace.002 answer 3)  bytes 1

* ---- high-resolution graphics (App. L p.141; single bytes in its "general
* use" and "flags" ranges: contract basic.hires.001) -------------------------
* The position bytes are where $F411 leaves them on the reference, since
* programs call it and then plot through them (basic.disks.001 answer 4).
HBASL       EQU   $26    ; row base pointer (GBASL, shared with lo-res)  bytes 2
HBASH       EQU   $27
HMASK       EQU   $30    ; the dot's bit, plus bit 7 (shared with lo-res COLOR)  bytes 1
HCOLB       EQU   $E5    ; the dot's byte column, 0-39  bytes 1
HCLP        EQU   $1A    ; $F3F2's page pointer; its high byte ends at the page's end (basic.corpus.001 answer 1; $1A: basic.corpus.004)  bytes 2
HTMP        EQU   $1C    ; the colour pattern for that column  bytes 1
HLASTC      EQU   $D0    ; colour byte of the last dot plotted (HPLOT TO, AS p.89; App. L $D0-$D5 hi-res scratch)  bytes 1
HDIR        EQU   $D1    ; $F49C/$F4B3: bit 2 plot first, bits 0-1 + HDIRA the move (basic.corpus.035 answer 4)  bytes 1
HDIRA       EQU   $D3    ; $F49C/$F4B3: added to HDIR's direction, modulo 4 (basic.corpus.035 answer 4)  bytes 1
HGRX        EQU   $E0    ; pen X, 0-279 (App. L $E0-$E2)  bytes 2
HGRY        EQU   $E2    ; pen Y, 0-191  bytes 1
HGRHC       EQU   $E4    ; HCOLOR='s colour byte (App. L $E4)  bytes 1
HPAG        EQU   $E6    ; page being drawn: $20 (HGR) or $40 (HGR2)  bytes 1
HSCALE      EQU   $E7    ; SCALE=  bytes 1
HSHAPE      EQU   $E8    ; shape table address (AS p.96)  bytes 2
HCOLL       EQU   $EA    ; collision counter (App. L $EA)  bytes 1
HROT        EQU   $F9    ; ROT= (basic.hires.001 answer 2)  bytes 1
* Statement-time working storage: FAC and ARG are free once a statement's
* numbers are parsed.
HFP         EQU   FAC    ; HGR/fill: page pointer, 16-bit (keeps $26-$27, the plotting position)
LSX         EQU   FAC    ; line: X step ($FF = left)
LSY         EQU   {FAC+$01}  ; line: Y step ($FF = up)
LERR        EQU   {FAC+$02}  ; line: error term, 16-bit signed
LCNT        EQU   {FAC+$04}  ; line: steps left, 16-bit
LX2         EQU   ARGEXP ; line: end X, 16-bit
LY2         EQU   {ARGEXP+$02}  ; line: end Y
LABX        EQU   {ARGEXP+$03}  ; line: |dX|, 16-bit
LABY        EQU   {ARGEXP+$05}  ; line: |dY|
SPTR        EQU   HCLP   ; shape: pointer to the current byte, 16-bit ($1A-$1B, as $F730 leaves it: basic.corpus.014 answer 1)
SBYTE       EQU   {ARGEXP+$02}  ; shape: what is left of the current byte
DSEC        EQU   {ARGEXP+$03}  ; shape: the current section
DCNT        EQU   {ARGEXP+$04}  ; shape: SCALE repeats left
DQ          EQU   {ARGEXP+$05}  ; shape: quarter turns (ROT / 16)
DMODE       EQU   {FAC+$02}  ; shape: bit 7 = XDRAW (LSX/LSY are shared)
DF          EQU   {FAC+$03}  ; shape: the fractions, clockwise (sine) then the quarter turn's (cosine)
DM          EQU   {FAC+$05}  ; shape: the steps: the sine, then the cosine less 1
