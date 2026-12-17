*==============================================================================
* defs.s -- names for hardware and for the public RAM ABI.  No code.
*
* Every name here is an interface identifier taken from public documentation
* (spec sections 4 and 5).  A location OpenII uses that is NOT a documented
* public one is listed under PRIVATE SCRATCH, with the contract that permits it;
* tools/build.py refuses any other zero-page or page-3 address in code.
*==============================================================================

* ---- shared RAM ABI (spec 5) ------------------------------------------------
LOC0        EQU   $00               ; the slot boot's pointer to $Cn00 (reset.slotboot.001)
LOC1        EQU   $01
WNDLFT      EQU   $20
WNDWDTH     EQU   $21
WNDTOP      EQU   $22
WNDBTM      EQU   $23
CH          EQU   $24
CV          EQU   $25
GBASL       EQU   $26               ; lo-res row base, PLOT's input (OA2FS zero page)
GBASH       EQU   $27
BASL        EQU   $28
BASH        EQU   $29
COLOR       EQU   $30
MODE        EQU   $31               ; the Monitor's parse mode (OA2FS zero page)
INVFLG      EQU   $32
PROMPT      EQU   $33
CSWL        EQU   $36
CSWH        EQU   $37
KSWL        EQU   $38
KSWH        EQU   $39
MONIDX      EQU   $34               ; Monitor input-buffer index ("34:n" repeats a line)
INSLEN      EQU   $2F               ; $F88E leaves an instruction's length less one (basic.disks.001)
INSMODE     EQU   $2E               ; $F88E: addressing-mode code (monitor.f88e.insds.001)
CASSCHK     EQU   $2E               ; READ: the running check (monitor.cassette.001 answer 4)
GRMASK      EQU   $2E               ; GR leaves $F0 here (basic.corpus.007 answer 1)
CASSLVL     EQU   $2F               ; READ: the input as last read at an edge (the same)
INSOP       EQU   $2A               ; $F88E: the opcode, $80 if undefined (shares BAS2L's byte)
YSAV1       EQU   $35               ; COUT1 saves Y here (monitor.cout1.print.001 answer 2)
PCL         EQU   $3A               ; address of the last BRK
PCH         EQU   $3B
A1L         EQU   $3C               ; Monitor operands A1-A4
A1H         EQU   $3D
A2L         EQU   $3E
A2H         EQU   $3F
A3L         EQU   $40
A3H         EQU   $41
A4L         EQU   $42
A4H         EQU   $43
MEMST       EQU   $44               ; memory state at the last BRK (TRM87 Table 6-10)
SAVEA       EQU   $45               ; register save area: A X Y P S
SAVEX       EQU   $46
SAVEY       EQU   $47
SAVEP       EQU   $48
SAVES       EQU   $49
RNDL        EQU   $4E
RNDH        EQU   $4F
INBUF       EQU   $0200
BRKV        EQU   $03F0
SOFTEV      EQU   $03F2
PWREDUP     EQU   $03F4
NMIJMP      EQU   $03FB
XFERADL     EQU   $03ED             ; XFER's target address (TRM87 Table 4-10)
XFERADH     EQU   $03EE
USRADR      EQU   $03F8             ; ctrl-Y jump
AMPERV      EQU   $03F5             ; BASIC's & jumps here (Applesoft manual p.122)  bytes 3
IRQLOC      EQU   $03FE

* ---- private scratch (each needs a contract before release) ---------------
* $2A/$2B: second screen pointer for scrolling.  The IIe Reference Manual's
* zero-page map marks these as Monitor-used; contract text40.scroll.scratch
* is pending reference measurement.
BAS2L       EQU   $2A
BAS2H       EQU   $2B
H2          EQU   $2C               ; HLINE's rightmost column (TRM87 p.66)
V2          EQU   $2D               ; VLINE's bottom row (TRM87 p.67)

* ---- soft switches, writes (spec 4) ----------------------------------------
CLR80STORE  EQU   $C000
SET80STORE  EQU   $C001
RDMAINRAM   EQU   $C002
RDAUXRAM    EQU   $C003
WRMAINRAM   EQU   $C004
WRAUXRAM    EQU   $C005
SETSLOTCX   EQU   $C006
SETINTCX    EQU   $C007
SETSTDZP    EQU   $C008
SETALTZP    EQU   $C009
SETINTC3    EQU   $C00A
SETSLOTC3   EQU   $C00B
CLR80COL    EQU   $C00C
SET80COL    EQU   $C00D
CLRALTCHAR  EQU   $C00E
SETALTCHAR  EQU   $C00F

* ---- keyboard and status reads ---------------------------------------------
KBD         EQU   $C000
KBDSTRB     EQU   $C010
RDLCBNK2    EQU   $C011             ; status reads: bit 7 (spec 4)
RDLCRAM     EQU   $C012
RDRAMRD     EQU   $C013
RDRAMWRT    EQU   $C014
RDCXROM     EQU   $C015
RDALTZP     EQU   $C016
RDC3ROM     EQU   $C017
RD80STORE   EQU   $C018
RDPAGE2     EQU   $C01C
RD80VID     EQU   $C01F

* ---- display, speaker, annunciators, buttons -------------------------------
TAPEOUT     EQU   $C020             ; cassette output: an access flips it (TRM87 p.42)
TAPEIN      EQU   $C060             ; cassette input, bit 7
SPKR        EQU   $C030
TXTCLR      EQU   $C050
TXTSET      EQU   $C051
MIXCLR      EQU   $C052
MIXSET      EQU   $C053
LOWSCR      EQU   $C054
HISCR       EQU   $C055
LORES       EQU   $C056
HIRES       EQU   $C057
PADDL0      EQU   $C064             ; analog inputs 0-3, bit 7 (TRM87 Table 2-11)
PTRIG       EQU   $C070             ; starts the paddle timers (TRM87 p.42)
CLRAN0      EQU   $C058
CLRAN1      EQU   $C05A
CLRAN2      EQU   $C05C
CLRAN3      EQU   $C05E
SETAN2      EQU   $C05D
SETAN3      EQU   $C05F
BUTN0       EQU   $C061
BUTN1       EQU   $C062

* ---- language card ----------------------------------------------------------
LCROMWBK2   EQU   $C081             ; read ROM, write RAM (twice), bank 2
LCROMBK2    EQU   $C082             ; read ROM, write-protect RAM, bank 2
LCRAMWBK2   EQU   $C083             ; read RAM, write RAM (twice), bank 2
LCROMBK1    EQU   $C08A
LCRAMWBK1   EQU   $C08B
CLRROM      EQU   $CFFF             ; releases every card's $C800 space

* ---- slot 3's screen holes (TRM87 Table 6-3: slot 3 / auxiliary-slot card
* RAM).  What the firmware leaves in each is the reference's, because
* software reads them (text80.holes.001, text80.holes.002,
* text80.cursor.001).  $06FB is never written.
CHSEEN      EQU   $047B             ; CH as the firmware last left it (BASIC calls)
M80         EQU   $04FB             ; 80-col firmware mode; reset and ESC ctrl-Q $FF,
*                                     ctrl-U $F7, BASIC $01 ($09 while waiting for a
*                                     key), Pascal $81.  Active: b0 MouseText off,
*                                     b5 controls off ($29, text80.esc.hooked.001),
*                                     b3 the firmware read the last key: set by its
*                                     input, cleared by its output (ESCKEY); Pascal:
*                                     b2 inverse, b4 cursor off (basic.corpus.015),
*                                     b3/b6 GOTOXY x/y pending, b7 Pascal
COL80       EQU   $057B             ; the cursor's column while the firmware is on
ROW80       EQU   $05FB             ; its row (a copy of CV)
R80A        EQU   $067B             ; the A of the last BASIC call (the character)
CRMARK      EQU   $077B             ; $0D after a return through BASIC output; PINIT $00
MSLOT       EQU   $07F8             ; owner of $C800-$CFFF (TRM87 p.134)
GOTOX       EQU   $07FB             ; Pascal GOTOXY column, between its bytes; PINIT $04

* ---- character codes ---------------------------------------------------------
CHR_BELL    EQU   $87
CHR_BS      EQU   $88
CHR_LF      EQU   $8A
CHR_CR      EQU   $8D
CHR_FWD     EQU   $95               ; right arrow (ctrl-U)
CHR_CANCEL  EQU   $98               ; ctrl-X
CHR_ESC     EQU   $9B
CHR_SPACE   EQU   $A0
