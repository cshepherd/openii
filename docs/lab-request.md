# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.disks.004

Before release 1.0.5 (owner, 2026-12-20): the 46-disk set of basic.disks.001 to basic.disks.003, run on the candidate at commit 2be9c4d against the reference, as basic.disks.003 did at 99ca238. Since then the candidate has changed in ROT=, $F830 and $F000, the string collector's $8A, READ's $2F, the reset's I/O (no memory-switch or language-card writes), ESC at the Monitor with $04FB poked, $FDF0 under the 80-column firmware (the screen holes and switches), the 80-column firmware with the language card reading a copy of the candidate's $F800-$FFFF, and the layout of $F800-$FFFF and the internal ROM. The setup is the cold start of reset.cold.prompt.001, as a harmless check. Only screens, outcomes, soft switch states and ROM entry addresses are asked for: no ROM code, ROM bytes or traces.

- Source: owner request 2026-12-20 (a comparison with the reference before tagging 1.0.5); method of basic.disks.003 answer 1. Running the candidate (dist/openii-iie-enhanced.rom at 2be9c4d, sha256 5aba9d4b0bf69942...) is part of this contract.
- Setup: power on
- Questions:
  1. The 46-disk set on the candidate at 2be9c4d (dist/openii-iie-enhanced.rom, sha256 beginning 5aba9d4b0bf69942; please check it before every run) against the reference, as in basic.disks.003 answer 1 (boot 40 s, capture at 25 s, switches and text page sampled every 5 s): how many give exactly the reference's capture at 25 s, and how many differ only in the flashing cursor's phase? For each other disk: what differs (screen rows, 40/80 columns, TEXT, HIRES, PAGE2, MIXED), from which sample on, and the first ROM entry it makes whose behaviour differs from the reference's, with the registers at the call.
  2. Any disk that matched at 99ca238 (basic.disks.003 answer 1) and differs now, other than in the cursor's phase: name it first, with the same details.
  3. Disks that reach a BASIC prompt or the Monitor: does a Ctrl-Reset there give the same screen and switch states on both machines, as in basic.disks.003 answer 3?
