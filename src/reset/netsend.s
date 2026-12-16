*==============================================================================
* netsend.s -- the network boot's request (netboot.s, netsock.s), in the $C3
* page's free tail of the internal ROM.  Original OpenII code.
*==============================================================================

* NSEND: broadcast the request.  SEND_MAC goes to the hardware address set
* in NTAB; plain SEND would ask ARP for it.
NSEND       LDA   #$24              ; S0_TX_WR
            JSR   NGETPTR
            LDY   #$00
:byte       LDA   #$40
            JSR   NBUF
            LDA   NREQ,Y
            STA   NDR,X
            INY
            CPY   #NREQEND-NREQ
            BNE   :byte
            LDA   #$24
            JSR   NPUTPTR
            LDY   #$21              ; SEND_MAC
            JMP   NCMD
