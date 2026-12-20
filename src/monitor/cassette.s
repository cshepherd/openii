*==============================================================================
* cassette.s -- the work of WRITE ($FECD) and READ ($FEFD), in the internal
* $C400 ROM, reached through HCALLX (CXTAB $1C, $20; the entries are in
* src/entries; READ's input routines are in cassin.s and cassedge.s, after
* this, all three in page $C7: see cassedge.s).  The format is the
* reference's as measured, not a manual's description (monitor.cassette.001):
* every access to TAPEOUT flips the output, so a recording is the gaps
* between accesses.
*   tone:  X-1 gaps of 402 cycles (none for X = 1, 255 for X = 0), then
*          63 x 256 of 652 (656 every 256th); READ sends 21 x 256 (answer 4).
*          With C set at entry the X-1 gaps are 652 and there is one round
*          more (monitor.cassette.cmd.001 answer 1; the Monitor's W and R)
*   sync:  195, then 250
*   data:  each byte most-significant bit first, a bit as two gaps, about
*          250 each for a 0 and 500 for a 1; then the check byte, $FF
*          exclusive-ORed with each data byte (answer 2); a closing access.
* Original OpenII code.
*==============================================================================

* CASSW: A1..A2 out, with Y = the lead count (WRITE's X) and C as at entry.  The check is kept
* in Y: the reference's WRITE writes no zero page but A1L and, through COUT1,
* YSAV1 (monitor.write.entry.001 answer 3).  Returns C clear, X = 0, Y = $2C.
*@nocross CASSW CASSEND
CASSW       LDA   #63
            JSR   CTONE
            LDY   #$FF
:byte       LDA   (A1L)
            JSR   CWBYTE
            JSR   NXTA1
            BCC   :byte
            TYA
            JSR   CWBYTE            ; the check
            BIT   TAPEOUT           ; the last gap's end
            LDY   #$2C
            CLC
            RTS

* CTONE: the tone (Y-1 gaps of 402, A x 256 of 652; with C set, 652 and
* A + 1 rounds) and the sync.
CTONE       LDX   #76               ; a lead gap: 402
            BCC   :c
            LDX   #126              ;   or 652
:c          ADC   #$00              ; a round more with C set
            PHA
            DEY
            BEQ   :tone
:lead       BIT   TAPEOUT           ; 402 (652) a pass
            TXA
            JSR   CDELAY
            DEY
            BNE   :lead
:tone       PLX                     ; Y = 0: 256 passes a round
:t          BIT   TAPEOUT           ; 652 a pass, 656 at a round's end
            LDA   #126
            JSR   CDELAY
            DEY
            BNE   :t
            DEX
            BNE   :t
            BIT   TAPEOUT           ; the sync: 195
            LDA   #36
            JSR   CDELAY
            BIT   TAPEOUT           ; then 250, ended by the first bit
            LDA   #38
* CDELAY: 5A + 11 cycles with the JSR and RTS (A from 1).  A := 0.
CDELAY      DEC
            BNE   CDELAY
            RTS

* CWBYTE: byte A out, most-significant bit first; Y := Y EOR A.  X := 0.
CWBYTE      PHA
            TSX
            TYA
            EOR   $0101,X
            TAY
            PLA
            LDX   #8
:bit        ASL
            JSR   CWBIT
            DEX
            BNE   :bit
            RTS

* CWBIT: bit C as two gaps, 250 cycles each for a 0, 500 for a 1; the
* second is shorter by the caller's time to the next bit.  Preserves A, X, Y.
CWBIT       PHA
            LDA   #45
            BCC   :go
            LDA   #95
:go         BIT   TAPEOUT
            PHA
            JSR   CDELAY
            PLA
            CLC
            SBC   #$04              ; 5 less
            BIT   TAPEOUT
            JSR   CDELAY
            PLA
            RTS

* CASSR: cassette into A1..A2, then the check byte compared, with Y = the
* lead count for READ's own tone: like the reference, it waits for a signal,
* sends a tone, then listens (monitor.cassette.001 answer 4).  The running
* check is in CASSCHK.  Returns C set on a bad check, X = 0, Y = $3A.
CASSR       JSR   CFIRST            ; something is playing
            LDA   #21
            JSR   CTONE
            JSR   CFIRST            ; on an edge
:sync       LDX   #0
            JSR   CEDGE
            CPX   #37               ; a half-wave under about 460 cycles
            BCS   :sync
            JSR   CEDGE             ; the sync's second half, any length
            LDA   #$FF
            STA   CASSCHK
:byte       JSR   CRBYTE
            STA   (A1L)             ; stored even if the check fails
            EOR   CASSCHK
            STA   CASSCHK
            JSR   NXTA1
            BCC   :byte
            JSR   CRBYTE            ; the check byte
            EOR   CASSCHK
            CMP   #$01              ; C: they differ
            LDX   #$00
            LDY   #$3A
            RTS
