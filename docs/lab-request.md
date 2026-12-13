# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.009

On OpenII, AnAppleADay1, PEARL1, MindProberA, DARKHORN, MatheMagic, tasc-compiler and f15se transfer control from $00C6 to $F114. The recorder takes the kind from the caller's opcode, so $00C6 holds a JMP. $00C6 is inside CHRGET ($B1-$C8). After a cold start OpenII has CHRGET's own byte there (SBC #$D0), so something the titles run puts the JMP there. On OpenII $F114 is the middle of an unrelated routine, so what follows depends on the layout. Some titles then stop with '?OUT OF MEMORY ERROR IN 0' or '?ILLEGAL QUANTITY ERROR IN 0'. basic.corpus.007 and .008 list no transfer to $F114 on the reference. f15se also jumps from RAM to $FF00. This contract's runnable entry is $FBFC, answered in basic.corpus.006 answer 2: it needs no new measurement.

- Source: CORPUS: tools/corpus.py run --entries on OpenII (2026-12-12, after basic.corpus.008).
- Setup: call `MON_FBFC` with {"a": "12", "x": "34", "y": "56"}
- Questions:
  1. $F114: what the reference does there, stated as an interface in the way of basic.corpus.001 answer 1. That is, what it reads, what it returns or changes, the flags it leaves, and where control goes after it, entered as the titles enter it, by a JMP at $00C6 with CHRGET's own state.
  2. On the reference, for the titles named above: do bytes $00C6-$00C8 change from CHRGET's own, when (seconds after boot, and after which ROM entry), and to what? Are there transfers from $00C6 (or elsewhere in $B1-$C8) into $D000-$FFFF, and how many in 60 seconds? Also say what each title's screen shows at 15 and 60 seconds if not already given in basic.corpus.007 or .008.
  3. $FF00, which f15se jumps to from RAM ($BFFD on OpenII): what the reference does there, stated in the same way, and f15se's screen at 15 and 60 seconds on the reference.
  4. By the project owner's standing decision (as for basic.corpus.001-008) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
