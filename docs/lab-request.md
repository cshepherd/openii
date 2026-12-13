# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.016

Where two development-partition titles leave the reference's path on OpenII. Only screens, times, RAM caller addresses, registers and entry addresses already listed in abi/entries.json or reached on both ROMs are asked for: no ROM code, no instruction addresses inside an entry, no traces. The local run is only a stand-in: $FE7F returns.

- Source: basic.timing.entries.001 answer 2 (ManagingForSuccessPeopleManagement2 stops only on the candidate; blitzkrieg spends 27,006,314 ROM cycles in 30 s on the candidate against 2,717,961 on the reference); OpenII's own runs at commit 91a3965 (both run with no trap; blitzkrieg enters $F000, which on OpenII is inside an unrelated routine, basic.corpus.014 answer 1). Owner request 2026-12-13; running the candidate (dist/openii-iie-enhanced.rom at the commit named in the request) is part of this contract.
- Setup: call `MON_FE7F` with {"a": "A9", "x": "98", "y": "25"}
- Questions:
  1. ManagingForSuccessPeopleManagement2 (image 64acdd79ff3776a0), on the reference and on the candidate, from power-on with no keys for 60 emulated seconds (and, if the title waits for a key on the reference, with the keys it needs to get past that point, named): what each ROM shows at 5, 15, 30 and 60 s (text, or which graphics page and mode), and where the candidate first differs from the reference: the time, the screen on each, and the last few RAM-to-ROM entries before that point on each ROM (entry address, the RAM address of the calling instruction, A X Y P on entry and on return). An address that only the reference reaches and that is not in abi/entries.json is reported as 'not listed', with the caller and the registers only.
  2. Blitzkrieg (image 52a1b7f97887e8ef), the same: the screens at 5, 15, 30 and 60 s on each ROM, and where the candidate first differs. Also: on the candidate, the five entries with the most ROM cycles in the first 30 s (address, calls, cycles), and for its $F000 call from $0220 (basic.corpus.014 answer 1), on each ROM, A X Y P and the FAC ($9D-$A2), ARG ($A5-$AA) and $AC on return, and what the title does next (the next three RAM-to-ROM entries, as above).
  3. For either title, if the candidate stops (BRK, a BASIC error message, or a loop that never leaves ROM or never reaches the reference's next screen): where, as above, and the message if any.
