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
            BCC   FOUT80            ; output: its own path (below)
            LDA   #F_IN
            DB    $2C               ; (skips the LDA: BIT $04A9, RAM; input
:init       LDA   #F_INIT           ;   ends with V clear)
C3WRAP      JMP   WRAP80

* Pascal 1.1 entries: $C300 + the offsets at $C30D-$C310, and ESC3: RDCHAR's
* escape key while the firmware has the keyboard.  Init, write and ESC3 go
* through WRAP80; the function code goes through X, which none of them
* keeps: a Pascal call returns its own X, and RDCHAR saves its X around
* ESCKEY.  Each $2C steps over the next LDX (BIT of a RAM address: $86A2,
* $02A2).
PINIT3      LDX   #F_PINIT
            DB    $2C
PWRITE3     LDX   #F_PWRITE
            DB    $2C
ESC3F       LDX   #F_ESC
            PHA
            TXA
            BRA   C3WRAP
* ESC3 (ESCKEY, text40.s): with b7 of $04FB clear, a key the Monitor's own
* input read (the hook in page $FD) did not come through the firmware,
* whose output clears b3: $04FB poked to $08, $09 or $3F with the firmware
* never started gives the Monitor's escape mode (open.differences.003
* answer 2).
ESC3        BIT   M80
            BMI   ESC3F
            LDX   KSWH
            CPX   #>KEYIN
            BNE   ESC3F
            JMP   ESCSTD

* Pascal's status and read do not go through WRAP80: they touch the keyboard
* and nothing else, and the caller's flags come back where the answer does
* not set them (basic.corpus.014 answer 7).
* PSTAT3: request A.  0, ready for output?  Always: A $00, X $00, C and Z
* set, N clear, V the caller's.  1, a key waiting?  C says; A $01, X $00;
* N, V and Z are those of BIT on the keyboard with A $01 (all three set for
* a waiting 'Z', as measured).  Any other: X $03, C clear, N and Z clear, V
* the caller's.  With the caller's JSR request 0 takes 19 cycles and request
* 1 with no key 29, the reference's figures.
PSTAT3      TAX
            BEQ   :yes
            DEX
            BNE   :bad
            BIT   KBD
            BPL   :no
:yes        SEC
            RTS
:bad        LDX   #3
:no         CLC
            RTS

* PREAD3: a key, bit 7 clear, X $00; N and Z from the key; V, C and Y as
* the caller had them (basic.corpus.014 answer 7).  The strobe is cleared
* by a write: a BIT would change V.
PREAD3      LDX   #0
:wait       LDA   KBD
            BPL   :wait
            STA   KBDSTRB
            AND   #$7F
            RTS

* FOUT80: $C307's output (C3MAIN, the caller's A on the stack): MSLOT and,
* when the card does not hold OpenII's $F800-$FFFF, the ROM in (ROMIN,
* c8.s); the character through OUTFA (io.s), as COUT1's goes with the
* firmware on; the language card back.  Returns A with N and Z from it, C
* and V as the character's action left them, X and Y kept.
FOUT80      PHX
            PHY
            TAX                     ; (ROMIN keeps X)
            JSR   ROMIN
            PHA                     ; stack: LC code, Y, X, A
            TXA
            JSR   OUTFA
            PLA                     ; the LC code
            JSR   ROMOUT            ; (keeps C and V)
            PLY
            PLX
            PLA                     ; the caller's A: N and Z from it
            RTS

* IRQ3: the CPU's IRQ/BRK vector.  The enhanced IIe's vector points into the
* $C3 page (TRM87 p.156) because programs copy $FFFE into language-card RAM
* (p.151): the handler must live where that RAM never reaches.  The frame's
* first three pushes here, then MSTATE (c8.s).
IRQ3        PHA
            PHX
            PHY
            JMP   MSTATE

* IRQRET3: where the user's handler's RTI comes back to.  Here, not in the
* $C800 space, because the user's handler may have released $C800.  The
* memory state from the main stack, then RESTATE (c8.s).
IRQRET3     PLY
            JMP   RESTATE

* NMI3: the CPU's NMI vector, through page 3 (same reasoning as IRQ3).
NMI3        JMP   NMIJMP

* C3SLOTIO: slot ROMs in ($C006), executed from the $C3 page so that the
* RTS, fetched here, keeps the internal $C800 ROM switched in.
C3SLOTIO    STA   SETSLOTCX
            RTS
