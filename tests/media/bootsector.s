*==============================================================================
* bootsector.s -- the OpenII test disk's boot sector (original code).
*
* The documented 16-sector boot convention: the controller card's ROM reads
* track 0 sector 0 to $0800 and jumps to $0801 with X = slot * 16; byte $0800
* is the number of sectors to read.  This sector reads no more: it reports the
* slot through the ROM's own COUT/PRHEX and enters the Monitor, so a screen
* shows that the card booted it and that the ROM's entries work afterwards.
* ABI names come from abi/entries.json (EQUs generated in front of this file).
*==============================================================================
            ORG   $0800
            DB    $01               ; sectors to load: this one
BOOT        TXA
            PHA
            JSR   CROUT
            LDY   #0
:msg        LDA   MSG,Y
            BEQ   :slot
            JSR   COUT
            INY
            BNE   :msg
:slot       PLA
            LSR
            LSR
            LSR
            LSR
            JSR   PRHEX
            JMP   MON
MSG         ASC   "OPENII TEST DISK BOOTED FROM SLOT "
            DB    0
