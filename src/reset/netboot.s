*==============================================================================
* netboot.s -- boot over the network from an Uthernet II, or another card
* with a WIZnet W5100 behind the same four addresses, in the internal $C100
* ROM.  Reached only from the slot scan (reset.s) through HCALLX (CXTAB $1C).
* The tables, the chip access and the copy to $0800 are in netsock.s, the
* sending in netsend.s.  The protocol, for whoever writes the server or the
* boot0, is in docs/netboot.md.
*
* How to find the chip and work its UDP socket comes from the owner's
* hdtelnet (docs/sources.md, HDT); this is new code.  The chip does IP, UDP
* and the checksums; the firmware gives it a datagram's contents.
*
* Nothing is written outside the card's own I/O until a W5100 has answered,
* so a machine without one boots as it would with no probe.
*
* X indexes the card's registers throughout: slot x 16 + $8F, against bases
* in page $BF, so that every access crosses a page.  An indexed store may
* read its target first; at the data port that would step the chip's address
* by one.  With a page crossed, that stray read does not reach the card.
*==============================================================================

NPTR        EQU   BAS2L             ; a socket pointer, as the chip counts (low, high)
NTRIES      EQU   H2                ; requests left
NPOLLS      EQU   V2                ; looks at the socket left for this one

* NETBOOT: the slot in $01 ($Cn).  C clear: no such card, or no answer, and
* the scan goes on.  C set: boot0 is at $0800-$0BFF, X = slot x 16, and the
* sender's address and port are at $3C-$41 as they came.
NETBOOT     LDA   LOC1
            CMP   #$C8              ; the scan also comes down from $FF, through
            BCS   :none             ;   pages that are no slot's (reset.slotboot.003)
            ASL                     ; $Cn: $n0, and C clear
            ASL
            ASL
            ASL
            ADC   #$8F
            TAX
            LDA   #$80              ; reset: the mode register then reads 0
            STA   NMR,X
            LDA   NMR,X
            BNE   :none
            LDA   #$03              ; indirect, stepping the address: kept
            STA   NMR,X
            CMP   NMR,X
            BNE   :none
            LDY   #$00              ; NTAB: runs of count, address, bytes
:run        LDA   NTAB,Y
            BEQ   :check
            STA   A1L
            LDA   NTAB+1,Y
            STA   NARH,X
            LDA   NTAB+2,Y
            STA   NARL,X
            INY
            INY
            INY
:byte       LDA   NTAB,Y
            STA   NDR,X
            INY
            DEC   A1L
            BNE   :byte
            BRA   :run
:none       CLC
            RTS
* A card that only keeps what its mode register is given is not a W5100:
* the hardware address must read back too.
:check      STZ   NARH,X
            LDA   #$09
            STA   NARL,X
            LDY   #$00
:mac        LDA   NDR,X
            CMP   NMAC,Y
            BNE   :none
            INY
            CPY   #6
            BNE   :mac

            LDA   #8                ; requests, about a second apart
            STA   NTRIES
:send       JSR   NSEND
            LDA   #64               ; looks, 16 ms apart
            STA   NPOLLS
:poll       LDA   #$4E
            JSR   WAIT
            LDA   #$26              ; bytes waiting (S0_RX_RSR)
            JSR   NSOCK
            LDA   NDR,X
            ORA   NDR,X
            BNE   :got
:next       DEC   NPOLLS
            BNE   :poll
            DEC   NTRIES
            BNE   :send
            BRA   :none

* A datagram: the chip's header (address, port, length) into A1-A4, high
* bytes first, so the length is in A4L, A4H.  boot0 is the one of exactly
* 1024 bytes; any other is stepped over.
:got        LDA   #$28              ; S0_RX_RD
            JSR   NGETPTR
            LDY   #$00
:hdr        JSR   NGET
            STA   A1L,Y
            INY
            CPY   #8
            BNE   :hdr
            LDA   A4L
            CMP   #$04
            BNE   :skip
            LDA   A4H
            BNE   :skip
            JMP   NLOAD
:skip       CLC
            LDA   NPTR
            ADC   A4H
            STA   NPTR
            LDA   NPTR+1
            ADC   A4L
            STA   NPTR+1
            JSR   NDONE
            BRA   :next             ; WAIT first: RECV must take effect
