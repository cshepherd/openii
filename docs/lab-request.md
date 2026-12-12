# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.006

With $EB2B and $E7BE implemented, ComputerCrosswords-Dell gets further on OpenII and enters, from RAM, $E199 (a jump), $E9E3, $EB53, $EED0, $F724 and $F72A (calls); GEMSTON1 calls $FBFC. None has been asked. As in basic.corpus.005, this asks for the whole path, so the next round does not uncover one address at a time. This contract's runnable entry is $E7BE (answered in basic.corpus.004 answer 3), so no stub is needed: with the FAC zero and 1.0 packed at $1000, it adds them.

- Source: CORPUS: tools/corpus.py run --entries (2026-12-12), after basic.corpus.004's $EB2B and $E7BE were implemented.
- Setup: call `BAS_E7BE` with {"a": "00", "mem": {"009D": "00", "1000": "81", "1001": "00", "1002": "00", "1003": "00", "1004": "00"}, "y": "10"}
- Questions:
  1. For ComputerCrosswords-Dell (run with keys, as in basic.corpus.001 answer 4): every transfer of control from RAM into $D000-$FFFF from boot until it is waiting in its puzzle, in order of first use, with the address, call or jump, and how many times. For each address not already answered in basic.corpus.001-005 ($E199, $E9E3, $EB53, $EED0, $F724, $F72A are entered on OpenII), the interface as basic.corpus.001 answer 1 states the others: what it reads, what it returns or changes, whether it reports an error, and where control goes after it.
  2. GEMSTON1 calls $FBFC from RAM on OpenII: what the reference does there as it uses it, stated as an interface in the same way.
  3. With this contract's setup ($E7BE with the FAC zero and 1.0 packed at $1000, A $00, Y $10): the FAC $9D-$A2 on return, and A, X, Y.
  4. By the project owner's standing decision (as for basic.corpus.001-005) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
