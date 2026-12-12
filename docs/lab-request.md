# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.007

Three things the corpus shows on OpenII that no contract covers. hackchal calls $E9E3 and $F390 from RAM, then jumps through the ctrl-Y vector ($03F8) to $FF65, where OpenII has no code. AnAppleADay1, PEARL1, MindProberA and mindprober2 now get past $E6FE (basic.corpus.001 answer 3) and, within 15 seconds, stop with '?OUT OF DATA ERROR IN 0', entering no ROM address that is not already answered. Something OpenII's BASIC does differs, and finding it needs the reference's path. DARKHORN, MatheMagic and tasc-compiler jump from RAM to $DE59 (DARKHORN and MatheMagic also to $E77E), never asked; on OpenII they trap there or end at BASIC's prompt, depending on the layout. This contract's runnable entry is $FBFC, already answered in basic.corpus.006 answer 2: it needs no new measurement.

- Source: CORPUS: tools/corpus.py run --entries (2026-12-12), after basic.corpus.005 and $E6FE were implemented.
- Setup: call `MON_FBFC` with {"a": "12", "x": "34", "y": "56"}
- Questions:
  1. $FF65 and $F390, as hackchal uses them (it calls $F390 from RAM and later jumps to $FF65 through the ctrl-Y vector at $03F8): what the reference does at each, as basic.corpus.001 answer 1 states the others (what it reads, what it returns or changes, whether it reports an error, and where control goes after it). State each as an interface.
  2. $DE59 and $E77E, as DARKHORN, MatheMagic and tasc-compiler jump to them from RAM (from $1793-$1794 and $1457-$1458 on OpenII): what the reference does at each, stated as an interface in the same way, and what each title's screen shows at 15 seconds.
  3. For AnAppleADay1, PEARL1 and MindProberA (mindprober2 too if it differs): what the screen shows at 15 and at 60 seconds, and every transfer of control from RAM into $D000-$FFFF in those 60 seconds, in order of first use, with the address, call or jump, how many times, and the registers at the first entry to $E6FE. On OpenII each enters $E6FE once and then stops with '?OUT OF DATA ERROR IN 0'.
  4. By the project owner's standing decision (as for basic.corpus.001-006) these answers come from the lab's black-box measurement, not from reading the titles' code, ROM listings or third-party books.
