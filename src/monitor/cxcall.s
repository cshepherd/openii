*==============================================================================
* cxcall.s -- HCALLX's dispatch, in the internal $C400 ROM (visible with
* INTCXROM on, as HCALLX leaves it).  Original OpenII code.
*==============================================================================

* CXGO: to routine X through CXTAB (the RTS returns to HCALLX).  X is never
* 0, so slot $00 is the JMP's own operand: CXTAB's address.
CXGO        DB    $7C                   ; JMP (CXTAB,X)
CXTAB       DA    CXTAB                 ; $00: none (no caller passes X = 0)
            DA    CLEOWC                ; $02: CLEOLZ's 80 columns (cleowc.s)
            DA    XESCAPE               ; $04: an escape key's action
            DA    HSHPC
            DA    HPOSC
            DA    HPLOTC
            DA    HFILLC                ; $0C: $F3F6's fill (hgrcore.s)
            DA    INSDSC                ; $0E: $F88E's decoder (insds.s)
            DA    LISTC                 ; $10: the Monitor's L (disasm.s)
            DA    CXCMD                 ; $12: Monitor command handlers (moncx.s)
            DA    XPUTMSG               ; $14: PUTMSG
            DA    XREGS                 ; $16: the BRK report's registers (monmsg.s)
            DA    XBANNER               ; $18: $FB60's banner
            DA    CXITEM                ; $1A: the Monitor's next command
            DA    CASSW                 ; $1C: WRITE (cassette.s)
            DA    SRCHC                 ; $1E: the Monitor's S (search.s)
            DA    CASSR                 ; $20: READ (cassette.s); the number is the byte
*                                         at $FF00 (READ.s), which the BRK report decodes
*                                         in monitor.brkdef.entry.001: keep it $20
            DA    TAPEC                 ; $22: BASIC's tape statements (tape.s)
            DA    MINIC                 ; $24: a line of the Monitor's '!' (miniasm.s)
            DA    MGETNUM0              ; $26: hex digits into A2, $0000 first (monc3.s; GETHEX)
            DA    HCOLADJL              ; $28: HPUT's colour for its column (hgrcore.s)
            DA    XOUT                  ; $2A: $FE95's hook; PR#0 leaves the 80-column firmware (text80.s)
            DA    XINP                  ; $2C: $FE8B's hook; IN#0 keeps the firmware's input (text80.s)
            DA    HPOSN                 ; $2E: the pen's place (hgrcore.s; HDOTB in hires.s)
            DA    XRST1                 ; $30: the reset's memory (rstcx.s)
            DA    XRST4A                ; $32: the reset's last switches (rstc1.s, rstc8.s)
            DA    OUTF                  ; $34: COUT1's with the 80-column firmware on (io.s)
