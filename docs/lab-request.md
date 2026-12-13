# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.015

On Apple Pascal, OpenII writes every character through its own Pascal write entry with bit 7 clear (the inverse form; no byte in $E0-$FF was written in 40 s), where the reference shows normal characters. OpenII's write takes normal or inverse from INVFLG ($32), which Pascal uses for its own data ($32 held $DA at 40 s in OpenII's run). basic.corpus.014 answer 7 was measured with BASIC's zero page ($32 $FF), where both ROMs store the same bytes. This contract asks what the reference's Pascal entries take their normal/inverse state from. This contract's runnable entry is $FBFC, answered in basic.corpus.006 answer 2: it needs no new measurement.

- Source: OpenII's own run of ApplePascal1.dsk.gz (image sha256 c9d19e868024b36d) with the harness's record_screen_writes (commit 3493fc4), following basic.corpus.014 answer 7 and the lab's survey (group D).
- Setup: call `MON_FBFC` with {"a": "12", "x": "34", "y": "56"}
- Questions:
  1. After the Pascal 1.1 init (called as in basic.corpus.014 answer 7), what does write store in screen memory (main or auxiliary byte, and its value) for 'o' ($6F), 'A' ($41), '1' ($31) and 'o' with bit 7 set ($EF), with $32 set to $00, $3F, $7F, $DA and $FF just before each write? Does $32 make any difference?
  2. The same, with the other zero-page bytes the Pascal entries might read set to chosen values (for example $00 through $FF, a page at a time, or the bytes Apple Pascal leaves in zero page during its run): does any zero-page byte change what write stores or where? If so, which bytes and how.
  3. Write $0E and $0F (and any other control that changes normal/inverse): what do characters written afterwards look like, and which bytes outside screen memory change when the control is written (zero page, the text-page holes $0478-$047F and so on, auxiliary memory)? Does init reset that state, and to what?
  4. Is anything else (a soft switch, the text-page holes, $C3 slot-ROM state) read by write to decide the stored byte for a printable character? A list of the reads write makes for one printable character, as addresses, is enough.
  5. By the project owner's standing decision (as for basic.corpus.001-014) these answers come from the lab's black-box runs, not from reading the titles' code, ROM listings or third-party books.
