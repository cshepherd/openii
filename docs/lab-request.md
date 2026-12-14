# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.021

Whether $DF5D and $DF60 write $AC. Only registers, flags and zero-page bytes are asked for: no ROM code and no ROM bytes. The local run is the first case of question 1 and only checks that it returns.

- Source: OpenII's implementation of $DF5D and $DF60 on 2026-12-13 (basic.corpus.018 answer 7, basic.corpus.020 answer 5). Both answers say that nothing else in zero page changed in the cases tried, and neither says what $AC, the FAC's rounding byte, held beforehand. OpenII serves both addresses with its conversion from a byte to a number, which clears $AC as its other conversions from an integer do; tests/firmware/test_corpus_entries.py allows that one byte and says it is not measured.
- Setup: call `BAS_DF60` with {"a": "05", "mem": {"009D": "83E000000000", "00AC": "80"}, "x": "08", "y": "03"}
- Questions:
  1. $DF60 entered as in the setup: the FAC $9D-$A2 = 7 ($83 $E0 $00 $00 $00 $00) and $AC = $80, A $05, X $08, Y $03. What does $AC hold on return, and does any zero-page byte other than $9D-$A2 and $11 differ? The same with $AC = $FF and with $AC = $01, and the same three cases for $DF5D.
  2. After each case of question 1, the value as BASIC stores it: with a variable's address in X (low) and Y (high), a call of $EB2B (basic.corpus.004 answer 3: the FAC to memory, rounded by $AC) gives which five bytes? This shows whether a rounding byte left over from an earlier calculation can reach the stored number.
