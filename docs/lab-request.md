# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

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
