# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.011

basic.corpus.010 answer 1 gives $EBF2 (FAC to a 32-bit integer) -70000 -> $FF $FE $EE $8F (-70001) and -2.5 -> -3, but not the value of FACX $AC on entry. OpenII's conversion takes $AC into the negation: with $AC = $00 it gives -70000 for an exact -70000, and with $AC nonzero -70001. Also not given: X on return for FAC 0. This contract's runnable entry is $FBFC, answered in basic.corpus.006 answer 2: it needs no new measurement.

- Source: basic.corpus.010 answer 1 (reference-measured, owner-reviewed 2026-12-12), compared with OpenII.
- Setup: call `MON_FBFC` with {"a": "12", "x": "34", "y": "56"}
- Questions:
  1. $EBF2 with the FAC exactly -70000 (exponent $91, mantissa $88 $B8 $00 $00, FACSGN $FF): $9E-$A1 and $AC on return, once with $AC = $00 on entry and once with $AC = $80. Also -1.0 and -256.0 with $AC = $00. And what $AC held on entry in basic.corpus.010's -70000 and -2.5 measurements, if recorded.
  2. $EBF2 with FAC 0 (exponent $00): X, Y and $AC on return, entered with X $34 and $AC $55.
  3. By the project owner's standing decision (as for basic.corpus.001-010) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
