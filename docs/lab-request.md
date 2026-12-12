# OpenII lab request: reference measurements wanted

2 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.005

With $D66C implemented, the SSI titles get one step further and, on OpenII, jump from RAM (at $B449) to $D566, then end at BASIC's prompt on a blank screen instead of their menus (basic.corpus.003 answer 5). Each contract so far has uncovered the next address, because the lab logs only the addresses a contract lists. This one asks for the whole path instead. $D566 is a stub (BAS_D566) as this contract's runnable entry. This setup: CALL 54630 typed at the prompt; its outcome on the reference is asked.

- Source: CORPUS: tools/corpus.py run --seconds 60 --entries (2026-12-12), after basic.corpus.003's $D66C was implemented.
- Setup: BASIC cold start, then type:
  - `CALL 54630`
- Questions:
  1. $D566, as the SSI titles (ALT2, TIGERS on OpenII; the others of basic.corpus.003 answer 5 likely too) jump to it from RAM after $D66C: what the reference does there as they use it, as basic.corpus.001 answer 1 states the others (what it reads, what it returns or changes, whether it reports an error, where control goes after it). State it as an interface.
  2. For ALT2 and TIGERS, every transfer of control from RAM into $D000-$FFFF from boot until the first menu (basic.corpus.003 answer 5), in order of first use, with the address, call or jump, and how many times. For each address not already answered in basic.corpus.001-004, the interface as in question 1. (OpenII's documented entries are listed in abi/entries.json; the corpus run on OpenII sees $FE89, $FE93, $FB2F, $FCA8, $E000, $E003, $D64B, $DD7B, $DD6C, $D4F2, $D66C, $D566.)
  3. With CALL 54630 typed at the prompt (this contract's setup): the outcome and the rows printed.
  4. By the project owner's standing decision (as for basic.corpus.001-004) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.

## basic.corpus.006

With $EB2B and $E7BE implemented, ComputerCrosswords-Dell gets further on OpenII and enters, from RAM, $E199 (a jump), $E9E3, $EB53, $EED0, $F724 and $F72A (calls); GEMSTON1 calls $FBFC. None has been asked. As in basic.corpus.005, this asks for the whole path, so the next round does not uncover one address at a time. This contract's runnable entry is $E7BE (answered in basic.corpus.004 answer 3), so no stub is needed: with the FAC zero and 1.0 packed at $1000, it adds them.

- Source: CORPUS: tools/corpus.py run --entries (2026-12-12), after basic.corpus.004's $EB2B and $E7BE were implemented.
- Setup: call `BAS_E7BE` with {"a": "00", "mem": {"009D": "00", "1000": "81", "1001": "00", "1002": "00", "1003": "00", "1004": "00"}, "y": "10"}
- Questions:
  1. For ComputerCrosswords-Dell (run with keys, as in basic.corpus.001 answer 4): every transfer of control from RAM into $D000-$FFFF from boot until it is waiting in its puzzle, in order of first use, with the address, call or jump, and how many times. For each address not already answered in basic.corpus.001-005 ($E199, $E9E3, $EB53, $EED0, $F724, $F72A are entered on OpenII), the interface as basic.corpus.001 answer 1 states the others: what it reads, what it returns or changes, whether it reports an error, and where control goes after it.
  2. GEMSTON1 calls $FBFC from RAM on OpenII: what the reference does there as it uses it, stated as an interface in the same way.
  3. With this contract's setup ($E7BE with the FAC zero and 1.0 packed at $1000, A $00, Y $10): the FAC $9D-$A2 on return, and A, X, Y.
  4. By the project owner's standing decision (as for basic.corpus.001-005) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
