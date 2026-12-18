*==============================================================================
* c3page.s -- the internal slot-3 page, $C317-$C3FF (the fixed bytes below
* $C317 are ABI entries: src/entries/C3INIT.s .. PASCALID.s).
*
* Fetching from $C3xx (internal) switches the motherboard's $C800 ROM in, so
* every way in lands here first, then continues in c8.s.  Original code.
*==============================================================================

* C3MAIN: $C300 arrives with V=1 (initialise), $C305 with C=1 (input), $C307
* with C=0 (output).
C3MAIN      PHA
            BVS   :init
            BCS   :in
            JMP   FOUT80            ; output: its own path (text80.s)
:in         LDA   #F_IN
            DB    $2C               ; (skips the LDA: BIT $02A9, RAM; input
:init       LDA   #F_INIT           ;   ends with V clear)
C3WRAP      JMP   WRAP80

* Pascal 1.1 entries: $C300 + the offsets at $C30D-$C310, and ESC3: RDCHAR's
* escape key while the firmware has the keyboard.  The function code goes
* through X, which none of them keeps: a Pascal call returns its own X, and
* RDCHAR saves its X around ESCKEY.  Each $2C steps over the next LDX (BIT
* of a RAM address: $85A2 to $87A2, $02A2).
PINIT3      LDX   #F_PINIT
            DB    $2C
PREAD3      LDX   #F_PREAD
            DB    $2C
PWRITE3     LDX   #F_PWRITE
            DB    $2C
PSTAT3      LDX   #F_PSTATUS
            DB    $2C
ESC3        LDX   #F_ESC
            PHA
            TXA
            BRA   C3WRAP

* HOMECUR: the firmware's ctrl-Y, the cursor to the window's top left
* (C80TAB, text80.s; here for the room).
HOMECUR     STZ   CH
            LDA   WNDTOP
            JMP   TABV

* IRQ3: the CPU's IRQ/BRK vector.  The enhanced IIe's vector points into the
* $C3 page (TRM87 p.156) because programs copy $FFFE into language-card RAM
* (p.151): the handler must live where that RAM never reaches.
IRQ3        JMP   IRQ80

* IRQRET3: where the user's handler's RTI comes back to.  Here, not in the
* $C800 space, because the user's handler may have released $C800.
IRQRET3     JMP   IRQEXIT

* NMI3: the CPU's NMI vector, through page 3 (same reasoning as IRQ3).
NMI3        JMP   NMIJMP

* C3SLOTIO: slot ROMs in ($C006), executed from the $C3 page so that the
* RTS, fetched here, keeps the internal $C800 ROM switched in.
C3SLOTIO    STA   SETSLOTCX
            RTS
