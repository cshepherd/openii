# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.tape.002

STORE and RECALL naming an array that has not been dimensioned. basic.tape.001 measured only existing arrays. OpenII now reports ?OUT OF MEMORY ERROR before the tape, makes no variable and no array, and calls neither WRITE nor READ: a placeholder, not a measurement. The lab can trace calls to WRITE ($FECD) and READ ($FEFD) and the zero page; no code needs reading. Here: STORE of a name with no array.

- Source: owner request 2026-12-12 (what STORE and RECALL do with an array that does not exist); follows basic.tape.001, whose answers 5 and 6 measured STORE and RECALL of arrays that do
- Setup: BASIC cold start, then type:
  - `DIM A(3)`
  - `STORE Z`
- Questions:
  1. STORE Z after DIM A(3), with no Z array: the screen and the characters through the output hook (an error and its text, a bell, nothing); every call to WRITE ($FECD) with A, X, Y, P, A1 ($3C-$3D), A2 ($3E-$3F) and the bytes in A1..A2, or none; VARTAB, ARYTAB and STREND ($69-$6E) before and after (does Z become a simple variable, or a new array, and of what size); $DE after, and with ONERR GOTO in effect (10 ONERR GOTO 100 / 20 DIM A(3) / 30 STORE Z / 100 PRINT PEEK (222)) where it goes.
  2. STORE Z when Z is only a simple variable (Z = 5, no DIM Z): the same list as question 1.
  3. RECALL Z with no Z array, with the recording of basic.tape.001 answer 5's STORE A playing (recorded and played as there): the same list, with every call to READ ($FEFD) in place of WRITE; and if an array is made, its dimensions and what it holds afterwards (PRINT Z(0);Z(3)).
  4. STORE Z% and RECALL Z$ with no such arrays (an integer and a string name): only what differs from questions 1 and 3.
  5. Measured from a BASIC cold start (power-on with no bootable card, reset.cold.prompt.001 answer 1), each line typed at the prompt; say which cassette image was used for question 3.
