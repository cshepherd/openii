# OpenII lab request: reference measurements wanted

2 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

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
