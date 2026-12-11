# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.hires.f53a.001

$F53A draws a hi-res line (owner). Its interface is not in any source OpenII may use, so this contract asks for it: which registers and zero-page locations give the end point, where the line starts, which colour it uses, and what it leaves behind. OpenII's HPLOT TO draws through the same rule (basic.hires.001 answer 1, basic.hires.pen.001 answer 4); once the interface is known $F53A can enter it. Here $F53A is only called, with A = $64, X = $00, Y = $32, and must return; question 1 asks for the calls that show the interface.

- Source: owner 2026-12-10: $F53A is the hi-res line-drawing entry (no public document found; OA2FS dc4a7e4 does not list it); LAB: the reference measurement below
- Setup: call `BAS_F53A` with {"a": "64", "text_window": true, "x": "00", "y": "32"}
- Questions:
  1. The interface: which registers and/or zero-page locations hold the end point's x (0-279, two bytes) and y (0-191) when $F53A is called? Please establish it with calls whose result shows it (e.g. after HGR, HCOLOR=3, HPLOT 10,10 from BASIC, then $F53A from a machine-language stub with chosen A, X, Y), and give a few (inputs -> first and last dot drawn) cases, including x above 255.
  2. Where does the line start: the plotting position ($26-$27, $E5, $30, basic.hires.pen.001) or $E0-$E2? Is the start dot drawn? After DRAW 1 AT 140,100 (the shape ends at 140,102, basic.hires.pen.001), where does a $F53A call start?
  3. Is every dot the same as HPLOT TO to the same end point from the same start (basic.hires.001's rule, wrapping as in basic.hires.pen.001 answer 4)?
  4. Which colour: HCOLOR's byte in $E4, the last dot's colour, or something else? Does it XOR, count collisions ($EA), or use ROT/SCALE?
  5. On return: A, X, Y, P, and the bytes $E0-$E2, $26-$27, $E5, $30 and $1C. Which other zero-page and page-3 locations does it write? Cycles for a short line (e.g. 10 dots) and how they grow.
  6. Out of range end points (x 280 or more, y 192 or more): ?ILLEGAL QUANTITY, clipping, wrapping, or something else? Does it return normally?
  7. The corpus: how many programs (BASIC or machine code) call $F53A (or CALL 62778 / -2758), and with which registers set just before, as far as a static search shows?
