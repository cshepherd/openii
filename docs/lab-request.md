# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.hires.rot.002

ROT='s fine turns at large SCALE. Every dot list in basic.hires.rot.001 (SCALE 1 to 16) is matched, but those lists leave two things open: where each move's sideways and forward steps start counting from, and the exact proportion of sideways to forward steps for each ROT. The two first differ at SCALE 64. This contract asks for one-move shapes at SCALE 64 and 255, which settle both.

- Source: LAB: basic.hires.rot.001 answers 1-5 (reference-measured, owner-reviewed); AS p.99; owner request 2026-12-19
- Setup: BASIC cold start, then type:
  - `10 HGR:HCOLOR=3`
  - `20 FOR I=0 TO 5:READ B:POKE 7676+I,B:NEXT`
  - `30 DATA 1,0,4,0,4,0`
  - `40 POKE 232,252:POKE 233,29:ROT=5:SCALE=64:DRAW 1 AT 140,100`
  - `50 PRINT PEEK(234)`
  - `RUN`
- Questions:
  1. For the setup's shape (one plotting move up, then end) at SCALE=64, AT 140,100, for every ROT from 0 to 16: every lit dot relative to 140,100, in drawing order if it can be told. A compact form that loses nothing is enough, for example the dot count of each run before a sideways step.
  2. The same at SCALE=255 for every ROT from 8 to 16, drawn from a start that keeps the move on the screen (for example AT 10,185, the dots then relative to 10,185).
  3. At SCALE=64 and 255: does a move ever light fewer dots than SCALE, or more, and for which ROT?
  4. Is the result for ROT and for 16 - ROT (ROT 1 to 15) the same line mirrored about the diagonal, at both SCALE values?
