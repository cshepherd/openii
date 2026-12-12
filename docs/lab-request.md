# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.003

With $DD7B, $DD6C and the rest of basic.corpus.001's SSI group implemented, 58 of the 59 SSI titles get past their string evaluation and then jump (not call) from RAM to $D66C; on OpenII they then stop at ?ILLEGAL QUANTITY ERROR, which is OpenII's own code at that address running with whatever the titles left. ANTIETA2, the 59th, now stops at FILE NOT FOUND as on the reference (basic.corpus.002 answer 4); on the way it calls $DB5A and $FBE2, which no other title enters. $D66C is a stub (BAS_D66C) as this contract's runnable entry. This setup: CALL 54892 typed at the prompt; its outcome on the reference is asked, not assumed.

- Source: CORPUS: tools/corpus.py run --entries (2026-12-12), after basic.corpus.002's $DD6C was implemented.
- Setup: BASIC cold start, then type:
  - `CALL 54892`
- Questions:
  1. $D66C, as the SSI titles jump to it at boot (on OpenII: AIRCOMBT, ALT2, ALT3, ARDENES1, BATALION, SIXGUN, TIGERS, USAAF1, WARRUSS1 and 49 more): what the reference does there as they use it. What it reads (registers, flags, zero page, TXTPTR and the current character, VALTYP, the stack), what it changes, whether it reports an error, and where control goes after it (it is entered by JMP, so: does it return to whatever is on the stack, go to BASIC's next statement, or elsewhere). State it as an interface.
  2. Is $D66C a routine's own start or a point within one, related to $D64B (basic.corpus.001 answer 1) or to anything else the earlier answers describe? Answer only as far as the interface needs.
  3. With CALL 54892 typed at the prompt (this contract's setup): the outcome and the rows printed, as basic.corpus.002 answer 3 gives them for CALL 56684.
  4. Lower priority: $DB5A and $FBE2, which ANTIETA2 calls at boot before stopping at FILE NOT FOUND: the same questions. ANTIETA2 already reaches the reference's end state on OpenII, so a short answer is enough.
  5. What the SSI titles show on the reference after $D66C, up to their first menu or the first key they wait for (basic.corpus.002 answer 4 gives ALT2's NEW GAME / SAVED GAME menu): enough to tell whether OpenII then gets there.
  6. By the project owner's standing decision (as for basic.corpus.001 and 002) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
