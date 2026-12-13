# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.010

On OpenII, after basic.corpus.009, MatheMagic calls $DEE9 once from RAM ($0DC1 on OpenII) and shows garbled text at 15 seconds. f15se jumps 15 times each to $DA6B (from $0D62) and $EBF2 (from $10C5), then stops at a BRK at $0302. Neither address is in the lab's earlier lists. This contract's runnable entry is $FBFC, answered in basic.corpus.006 answer 2: it needs no new measurement.

- Source: CORPUS: tools/corpus.py run --entries on OpenII (2026-12-12, after basic.corpus.009).
- Setup: call `MON_FBFC` with {"a": "12", "x": "34", "y": "56"}
- Questions:
  1. $DEE9, $DA6B and $EBF2: for each, what the reference does there, stated as an interface in the way of basic.corpus.001 answer 1. That is, what it reads (registers, TXTPTR, FAC, other zero page), what it returns or changes, the flags it leaves, errors it reports and where control goes after it. Give examples with chosen inputs, and the state at the titles' first entry and return.
  2. On the reference: does MatheMagic enter $DEE9, and f15se $DA6B and $EBF2, how many times in 60 seconds, and from where?
  3. MatheMagic's screen on the reference at 15 and 60 seconds, and f15se's at 30 seconds if it differs from basic.corpus.009 answer 3.
  4. By the project owner's standing decision (as for basic.corpus.001-009) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
