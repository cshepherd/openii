# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## text80.clear.inverse.001

Which blank the clears write in 80 columns after INVERSE or FLASH. In 40 columns the reference clears with $A0 whatever INVFLG is ($FC9C, $FC42: monitor.clreol.entry.001, monitor.clreop.cursor.001). In 80 columns, after INVERSE, GETLN's Return cleared the rest of its row to $20 (monitor.getln.pick.001 answer 5), and GETLN returned Y $28, P $B4 where the 40-column window gives Y = WNDWDTH, P $34 (monitor.getln.edit.001 answer 3). OpenII clears with $A0 in every case, through one routine for all the clears, and returns Y = WNDWDTH from it. Here, after PR#3 and INVERSE, HOME clears the screen; the assert is OpenII's $A0 in main memory's row 0 at $0410-$0411 (columns 33 and 35).

- Source: LAB: monitor.getln.pick.001 answer 5, monitor.getln.edit.001 answer 3(d), monitor.clreol.entry.001 answer 1, monitor.clreop.cursor.001 answer 1 (reference-measured, owner-reviewed); owner request 2026-12-16
- Setup: BASIC cold start, then type:
  - `PR#3`
  - `INVERSE`
  - `HOME`
- Questions:
  1. After the setup (PR#3, INVERSE, HOME typed at the BASIC prompt): the bytes at $0410-$0411 (row 0) and $0628-$0629 (row 12, columns 0-3) in main memory and in auxiliary memory: $A0, $20 or something else?
  2. In 80 columns (after PR#3), with INVFLG $3F (INVERSE) and again with INVFLG $7F (FLASH), and the row preset with letters in normal video: the blank each of these writes, in main and auxiliary memory: (a) $FC9C (CLREOL) called directly from column 10; (b) $FC42 (CLREOP) from column 10 of row 5; (c) $FC58 (HOME); (d) Ctrl-] (clear to end of line), Ctrl-K (clear to end of screen) and Ctrl-L (clear the window) printed through COUT; (e) a line feed at the bottom row, which scrolls: the new bottom row; (f) GETLN's Return with characters right of the cursor (as monitor.getln.pick.001 answer 5, now with FLASH as well).
  3. In 80 columns with INVFLG $FF (NORMAL): the same cases (a)-(f): is the blank always $A0 in both banks?
  4. $FC9C called directly in 80 columns (after PR#3, INVFLG $FF), from column 10 of row 5 with WNDWDTH $50: A, X, Y and P on return (X $5A, Y $A5 on entry). Does Y come back $28 with N set, as after GETLN (monitor.getln.edit.001 answer 3(d)), or the window's width, or something else? The same with INVFLG $3F.
  5. In 40 columns (no PR#3, the 80-column display off) with INVFLG $3F: do Ctrl-] Ctrl-K Ctrl-L (if they act at all there), a scrolling line feed, and GETLN's Return clear with $A0, as $FC9C and $FC42 do?
