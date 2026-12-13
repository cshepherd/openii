# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.008

Addresses in $D000-$FFFF that corpus titles enter from RAM and that no contract has asked about. Some come from the reference's paths in basic.corpus.007; the rest come from OpenII runs. Also the state at three answered entries where OpenII's titles part from the reference. On OpenII, AnAppleADay1 and MindProberA (and PEARL1, mindprober2) each enter $E6FE, $E752 and $E2F2 once, then stop with '?OUT OF MEMORY ERROR IN 0'. On the reference they go on to $E77E and beyond. Left out: $E646 and $E764, which BASIC reaches through its own jump at $90. This contract's runnable entry is $FBFC, answered in basic.corpus.006 answer 2: it needs no new measurement.

- Source: CORPUS: basic.corpus.007 answers 2 and 3 (the reference's paths), and tools/corpus.py run --entries on OpenII 54e4821 (2026-12-12).
- Setup: call `MON_FBFC` with {"a": "12", "x": "34", "y": "56"}
- Questions:
  1. $F1D8, $F259, $F7EA, $DB57, $D553, $D52C, $EB82, $DA65, $F277 and $EC4A, as basic.corpus.007 answers 2 and 3 list them in the titles' paths: what the reference does at each, stated as an interface in the way of basic.corpus.001 answer 1. That is, what it reads, what it returns or changes, whether it can report an error, and where control goes after it. Also say which titles enter each, called or jumped to, and with what registers at the first entry.
  2. $F818 (GEMSTON1 and Space Shuttle), $F831 (CompleteGraphicsSystemLargeTypeSets and ...SmallTypeSets) and $FC20 (Microbe), which those titles enter on OpenII: the same, and what each title's screen shows at 15 seconds on the reference.
  3. For AnAppleADay1 and MindProberA, at the entry to and at the return from the first $E2F2, the first $E752 and the first $E77E (each jumped to with a return address on the stack): A, X, Y, P, S, the FAC $9D-$A2, LINNUM $50-$51, TXTPTR $B8-$B9, MEMSIZ $73-$74, FRETOP $6F-$70 and STREND $6D-$6E, the two bytes on top of the stack, and which ROM address the title enters next.
  4. By the project owner's standing decision (as for basic.corpus.001-007) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
