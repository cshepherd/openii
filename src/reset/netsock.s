*==============================================================================
* netsock.s -- the network boot's chip access, boot0 copy and tables, in the
* internal $C400 ROM; netboot.s, in $C100, is the rest and says where the
* facts are from.  X is the card's index (netboot.s) and is kept.
* Original OpenII code.
*==============================================================================

NMR         EQU   $BFF5             ; + slot x 16 + $8F = $C0x4: the chip's mode
NARH        EQU   $BFF6             ;   $C0x5: its address, high
NARL        EQU   $BFF7             ;   $C0x6: low
NDR         EQU   $BFF8             ;   $C0x7: the data there; steps the address

* NSOCK: address socket 0's register A ($04xx).  A := 4.
NSOCK       STA   NARL,X
            LDA   #$04
            STA   NARH,X
            RTS

* NGETPTR, NPUTPTR: NPTR from, to socket 0's 16-bit register A.
NGETPTR     JSR   NSOCK
            LDA   NDR,X
            STA   NPTR+1
            LDA   NDR,X
            STA   NPTR
            RTS
NPUTPTR     JSR   NSOCK
            LDA   NPTR+1
            STA   NDR,X
            LDA   NPTR
            STA   NDR,X
            RTS

* NBUF: address the byte at NPTR in the 2 KB buffer at A x 256, and step
* NPTR.  Each byte is addressed anew, so a datagram that wraps round the end
* of the buffer needs no care.
NBUF        EOR   NPTR+1            ; A's top five bits, NPTR's low eleven
            AND   #$F8
            EOR   NPTR+1
            STA   NARH,X
            LDA   NPTR
            STA   NARL,X
            INC   NPTR
            BNE   :done
            INC   NPTR+1
:done       RTS

* NGET: the next received byte.  Y kept.
NGET        LDA   #$60
            JSR   NBUF
            LDA   NDR,X
            RTS

* NDONE: what is before NPTR has been read; its room is the chip's again.
NDONE       LDA   #$28              ; S0_RX_RD
            JSR   NPUTPTR
            LDY   #$40              ; RECV
* NCMD: command Y to socket 0.
NCMD        LDA   #$01
            JSR   NSOCK
            TYA
            STA   NDR,X
            RTS

* NLOAD: boot0 to $0800-$0BFF; NETBOOT's successful end.
NLOAD       LDY   #$00
            STY   LOC0
            LDA   #$08
            STA   LOC1
:byte       JSR   NGET
            STA   (LOC0),Y
            INY
            BNE   :byte
            INC   LOC1
            LDA   LOC1
            CMP   #$0C
            BNE   :byte
            JSR   NDONE
            TXA                     ; slot x 16, and C set
            SEC
            SBC   #$8F
            TAX
            RTS

* The request: its 12 letters (bit 7 clear), then the protocol's version.
NREQ        ASC   'OPENII-BOOT0'
            DB    $01
NREQEND

* NTAB: what the chip is given after its reset.  The destination is set
* after OPEN, as hdtelnet does.  Port 6503, ours and the server's, is $1967.
NTAB        DB    18,$00,$01        ; gateway, mask, our hardware address, our IP
            DB    0,0,0,0,0,0,0,0
NMAC        DB    $02,$4F,$49,$49,$00,$01 ; $02: locally administered
            DB    0,0,0,0
            DB    2,$00,$1A,$55,$55 ; 2 KB of buffer each way for each socket
            DB    2,$04,$04,$19,$67 ; socket 0: our port
            DB    2,$04,$00,$02,$01 ;   UDP; OPEN
            DB    12,$04,$06        ;   to everyone, at that port
            DB    $FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$19,$67
            DB    0
