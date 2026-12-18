# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.disks.003

Before release 1.0.4 (owner, 2026-12-18): the 46-disk set of basic.disks.001 and basic.disks.002, run on the candidate at commit 99ca238 against the reference, as basic.disks.002 answer 2 did at 676dd9e. Since then the candidate has changed in ONERR, the flags of VTAB, TABV, HOME, CLREOP, SETWND, INIT and SETTXT, GETLN's flags, the reset's bell and timing, the Monitor's command dispatch, the BRK report and the layout of $F800-$FFFF and BASIC. The setup is the cold start of reset.cold.prompt.001, as a harmless check. Only screens, outcomes, soft switch states and ROM entry addresses are asked for: no ROM code, ROM bytes or traces.

- Source: owner request 2026-12-18 (a comparison with the reference before tagging 1.0.4); method of basic.disks.002 answer 2. Running the candidate (dist/openii-iie-enhanced.rom at 99ca238, sha256 cd315537f993a615...) is part of this contract.
- Setup: power on
- Questions:
  1. The 46-disk set on the candidate at 99ca238 (dist/openii-iie-enhanced.rom, sha256 beginning cd315537f993a615; please check it before every run) against the reference, as in basic.disks.002 answer 2: how many give exactly the reference's capture at 25 s, and how many differ only in the flashing cursor's phase? For each other disk: what differs (screen rows, 40/80 columns, TEXT, HIRES, PAGE2, MIXED), from which sample on, and the first ROM entry it makes whose behaviour differs from the reference's, with the registers at the call.
  2. Any disk that matched at 676dd9e (basic.disks.002 answer 2) and differs now: name it first, with the same details.
  3. Disks that reach a BASIC prompt or the Monitor: does a Ctrl-Reset there give the same screen on both machines (the screen moved up a row, the prompt on row 23)?
