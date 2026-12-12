# OpenII lab request: reference measurements wanted

2 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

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

## basic.corpus.004

Questions left by implementing basic.corpus.001's hi-res clears, and one address a title enters on OpenII. OpenII's $F3F2 clears the page through a pointer at $1A-$1B, so it sets $1A to $00; the answer gave $1B and $1C but not $1A. OpenII's HGR and HGR2 statements now run $F3E2 and $F3D8, so the display switches before the page clears (OpenII cleared first before); whether the reference's statements do the same was not measured. ComputerCrosswords-Dell calls $EB2B from RAM on OpenII; basic.corpus.001 answer 4 lists the addresses it enters among those asked, and $EB2B was not asked. ShiftySam jumped to $FC70 on an earlier build, and ProGolf and StoneOfSysyphus call $D3C3; neither was asked. This setup: $F3F2 called with HPAG $20 and $1A $55 (question 1).

- Source: CORPUS and implementation follow-ups (2026-12-12): implementing basic.corpus.001's $F3F2, $F3E2 and $F3D8, and the corpus run after it.
- Setup: call `BAS_F3F2` with {"mem": {"001A": "55", "00E6": "20"}}
- Questions:
  1. $F3F2 (and $F3E2, $F3D8, which end the same way): the value of $1A on return, with $1A $55 on entry. Are FAC $9D-$A2 and anything else in zero page changed, beyond $1B, $1C (and $E6 for $F3E2, $F3D8)?
  2. BASIC's HGR and HGR2 statements, typed at the prompt: the order of the soft-switch accesses relative to the clearing (OpenII: as $F3E2 and $F3D8, switches first), HPAG, and $1A, $1B, $1C after. Are they the same as calling $F3E2 and $F3D8?
  3. $EB2B and $E7BE, as ComputerCrosswords-Dell calls them from RAM on OpenII (it also jumps to $EB2B): does the reference title enter it (the lab's earlier logs covered only the addresses asked)? If so, what it does there, as basic.corpus.001 answer 1 states the others: what it reads, what it returns or changes, whether it returns.
  4. $FC70, which ShiftySam (both images in the corpus) jumped to from RAM on an earlier OpenII build, when it got as far as its COPYRIGHT screen; on the current build it stops earlier, at a BREAK in RAM at $495A. Does the reference title enter $FC70, and if so, what does the reference do there as it uses it? And what does ShiftySam show on the reference after 15 seconds?
  5. $D3C3, which ProGolf and StoneOfSysyphus call from RAM on OpenII (basic.corpus.001 answer 4 lists their $DEC0 and $E752; $D3C3 was not asked): does the reference enter it, and if so what does it do there as they use it?
  6. By the project owner's standing decision (as for basic.corpus.001-003) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
