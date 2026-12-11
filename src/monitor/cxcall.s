*==============================================================================
* cxcall.s -- HCALLX's dispatch, in the internal $C800 ROM (visible with
* INTCXROM on, as HCALLX leaves it).  Original OpenII code.
*==============================================================================

* CXGO: to routine X through CXTAB (the RTS returns to HCALLX).
CXGO        JMP   (CXTAB,X)
CXTAB       DA    HCLRC
            DA    HDOTC
            DA    HLINC
            DA    HSHPC
            DA    HPOSC
            DA    HPLOTC
            DA    HFILLC
            DA    INSDSC                ; $0E: $F88E's decoder (insds.s)
            DA    LISTC                 ; $10: the Monitor's L (disasm.s)
            DA    CXCMD                 ; $12: Monitor command handlers (moncx.s)
            DA    XPUTMSG               ; $14: PUTMSG
            DA    XPRREGS               ; $16: PRREGS
            DA    XBANNER               ; $18: $FB60's banner
            DA    CXITEM                ; $1A: the Monitor's next command
            DA    XESCAPE               ; $1C: an escape key's action
            DA    HLINEC                ; $1E: $F53A's line (hgrcore.s)
            DA    CLEOWC                ; $20: CLEOLZ's 80 columns (cleowc.s)
