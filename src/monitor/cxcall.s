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
            DA    NETBOOT               ; $1C: a slot's network card (netboot.s; reset.s)
            DA    SRCHC                 ; $1E: the Monitor's S (search.s)
            DA    MINIC                 ; $20: a line of the Monitor's '!' (miniasm.s)
            DA    MGETNUM0              ; $22: hex digits into A2, $0000 first (monc3.s; GETHEX)
