# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.012

On OpenII, MatheMagic shows garbled text at 15 seconds where the reference shows its frame (basic.corpus.010 answer 3), and f15se stops at a BRK at $0302 by 15 seconds. Every ROM address the two titles enter on OpenII is now answered and matches the reference in direct tests, so the difference must lie in the order or state of the entries. These questions ask for each title's entry log on the reference, of the kind given in basic.corpus.001 answer 4 and .008 answer 3, to compare with OpenII's and find the first entry that differs. This contract's runnable entry is $FBFC, answered in basic.corpus.006 answer 2: it needs no new measurement.

- Source: CORPUS: tools/corpus.py run --entries on OpenII (2026-12-12, after basic.corpus.010 and .011).
- Setup: call `MON_FBFC` with {"a": "12", "x": "34", "y": "56"}
- Questions:
  1. MatheMagic: the sequence of transfers into $D000-$FFFF from RAM, including from CHRGET's $B1-$C8, in order, from BASIC's cold start to 15 seconds after power-on. For each: time, caller, target, A X Y P S on entry, and on return (or where control went if it did not return). For the first 300 entries also give $50-$51, $85-$86, $9D-$A2, $AC and $B8-$B9 on entry and return. Where one target repeats with the same caller more than 20 times in a row, give the first 5, the count, and the last.
  2. f15se: the same, from BASIC's cold start to 20 seconds after power-on.
  3. For both titles: the screen (text or graphics mode, page and what it shows) at 6, 9, 12 and 15 seconds, so OpenII's run can be lined up in time.
  4. By the project owner's standing decision (as for basic.corpus.001-011) these answers come from the lab's black-box measurement of ROM entries, not from instruction traces, reading the titles' code, ROM listings or third-party books.
