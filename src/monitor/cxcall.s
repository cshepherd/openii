*==============================================================================
* cxcall.s -- HCALLX's dispatch, in the internal $C400 ROM (visible with
* INTCXROM on, as HCALLX leaves it).  Original OpenII code.
*==============================================================================

* CXGO: to routine X through CXTAB (the RTS returns to HCALLX).
CXGO        JMP   (CXTAB,X)
CXTAB       DA    XREGCMD               ; $00: the Monitor's ctrl-E (monmsg.s)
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
            DA    XPRREGS               ; $16: PRREGS
            DA    XBANNER               ; $18: $FB60's banner
            DA    CXITEM                ; $1A: the Monitor's next command
            DA    CASSW                 ; $1C: WRITE (cassette.s)
            DA    CASSR                 ; $1E: READ (cassette.s)
            DA    SRCHC                 ; $20: the Monitor's S (search.s)
            DA    TAPEC                 ; $22: BASIC's tape statements (tape.s)
            DA    MINIC                 ; $24: a line of the Monitor's '!' (miniasm.s)
            DA    MGETNUM0              ; $26: hex digits into A2, $0000 first (monc3.s; GETHEX)
            DA    HCOLADJL              ; $28: HPUT's colour for its column (hgrcore.s)
            DA    XOUT                  ; $2A: $FE95's hook; PR#0 leaves the 80-column firmware (text80.s)
            DA    XINP                  ; $2C: $FE8B's hook; IN#0 keeps the firmware's input (text80.s)
