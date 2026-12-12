# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.002

With $DD7B implemented as basic.corpus.001 measured it, the SSI titles AIRCOMBT, ALT2 and ANTIETA2 get past their first evaluation (the literal HELLO copied below their MEMSIZ, as the reference does) and then call $DD6C from RAM, at $B7EB, directly after their JSR $DD7B at $B7E8. The lab logged only the addresses basic.corpus.001 listed, so whether the reference titles enter $DD6C is not known. In the same frame OpenII then sees a jump from $0090 to $FAFF, which may only be the result of running on into whatever OpenII had at $DD6C; it is listed so the lab can say whether the reference titles enter it at all. $DD6C is a stub (BAS_DD6C) as this contract's runnable entry. This setup: CALL 56684 typed at the prompt, TXTPTR on the end of that line, as basic.corpus.001's setup.

- Source: CORPUS: tools/corpus.py run --entries (2026-12-12), after basic.corpus.001's $DD7B, $D64B, $DEBE, $DEC0 and $E752 were implemented. Follow-up questions on $E752 from implementing basic.corpus.001 answer 1.
- Setup: BASIC cold start, then type:
  - `CALL 56684`
- Questions:
  1. $DD6C, as the SSI titles (AIRCOMBT, ALT2, ANTIETA2) call it at boot directly after $DD7B: do the reference titles enter it? If so, what it does there, as for basic.corpus.001 answer 1: what it reads on entry (registers, flags, zero page, TXTPTR and the current character), what it returns or changes, whether it reports an error, and whether it returns to the caller. State it as an interface.
  2. Is $DD6C a routine's own start or a point within one, related to $DD67 or $DD7B? Answer only as far as the interface needs, as basic.corpus.001 answer 2 did.
  3. With CALL 56684 typed at the prompt (this contract's setup): the outcome, as basic.corpus.001's reference notes give it for CALL 56699.
  4. Do the reference SSI titles transfer control from RAM to $FAFF at boot (on OpenII, from $0090)? If so, what the reference does there as they use it. If they never do, say so: OpenII then treats it as a consequence of $DD6C.
  5. $E752 (basic.corpus.001 answer 1) with values the answer did not give: FAC = -1.7, -0.5, -65535.5, -65536 and -70000. For each, LINNUM, A, Y, X and the carry, or the error. (OpenII's conversion and a simpler one agree on every value answer 1 gave and differ on these.)
  6. By the project owner's standing decision (as for basic.corpus.001) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
