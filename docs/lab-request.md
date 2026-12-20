# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## open.differences.005

A follow-up to open.differences.004 answer 5 (a bare Return after a store), asked at the owner's request of 2026-12-20: the same display after an examine and after a dot command, so that one rule can be written for all of them. The setup is the cold start of reset.cold.prompt.001, as a harmless check; the question carries its own setup. Only what is printed and RAM bytes named here are asked for. No ROM code, no ROM bytes, no instruction addresses inside the firmware, no traces.

- Source: owner request 2026-12-20; LAB: open.differences.004 answer 5, open.differences.003 answer 2, reference-measured and owner-reviewed. OpenII's facts from its own image.
- Setup: power on
- Questions:
  1. open.differences.004 answer 5: after a store, a bare Return displays from the store's address to the next multiple of eight less one, with the address only when the start is a multiple of eight (then after a blank row), and leaves A1 ($3C-$3D) one past the last byte shown and A2 ($3E-$3F) on it. OpenII, after an examine, shows the next bytes on a new line that starts with the address ('0301- 01 02 ...' after '300'). At the Monitor's prompt after the cold start, each from a fresh cold start, with $0300-$030F holding $00-$0F first (300:0 1 2 3 4 5 6 7 8 9 A B C D E F, then a bare Return to clear any pending display, noting what that Return prints): (a) 300, then a bare Return, then a second bare Return; (b) 300.302, then a bare Return; (c) 307, then a bare Return; (d) 304, then .309; (e) 300.302, then .309; (f) 300.302, then a bare Return, then .30C. For each line typed: what it prints (rows and text, and whether a blank row comes first), and $3C-$3F (A1, A2) and $40-$41 (A3) before and after it.
