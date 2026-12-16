# OpenII lab request: reference measurements wanted

2 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.034

$FB93, which ZAXXON_128K_hr.dsk (development partition by tools/corpus.py's rule, title ZAXXON_128K_hr; image sha256 b0c2ff15c9bb5206) calls, and which OpenII does not list. The lab's survey of OpenII 1.0.2 (2026-12-16) says that on 1.0.2 the call reaches a BRK and the title stops in the Monitor with OPENII: UNSUPPORTED ROM ENTRY $FB93, while on 1.0 it reached the Mockingboard question as on the reference. On OpenII's own images, $FB93 is inside a packed routine in 1.0.1 and on an operand byte in 1.0.2: whatever ran there was never meant for this call, and any layout change moves it. This is the third such address after $FB51 (basic.corpus.033) and the SD040a relocator's $F88E. So, besides $FB93, a list is asked for: every address OpenII does not list that any image of the survey enters from RAM. The setup is the cold start of reset.cold.prompt.001, as a harmless check. Only interfaces and addresses are asked for: no ROM code, no ROM bytes, no instruction addresses inside an entry, no traces and no title code.

- Source: The lab's survey of OpenII 1.0.2 (survey-openii-1.0.2-2026-12-16), handed over by the owner on 2026-12-16, as a map. OpenII's facts are from its own release images (releases/v1.0.1, releases/v1.0.2) and abi/entries.json. Nothing here is taken from the report as a fact.
- Setup: power on
- Questions:
  1. $FB93, as ZAXXON_128K_hr.dsk calls it. As an interface in the way of basic.corpus.014 answer 1: what it reads (registers, flags, zero page, memory), what it returns or changes (A, X, Y, each flag, S, zero page, the screen by row and column, soft switches, the speaker), whether it returns to its caller, and cycles. Give examples that show each result. Also the title's calls: how many in its first 60 s, the RAM caller, and A X Y P S on entry and on return for the first one (and for any later one whose registers differ).
  2. Whether ZAXXON_128K_hr.dsk enters any other address in $C100-$FFFF that OpenII does not list (abi/entries.json at this contract's commit), in its first 60 s on the reference: addresses only, so that one contract covers the title.
  3. For the survey's images that run properly on the reference (1,795 on 2026-12-16), with the recorder of basic.corpus.033 answer 3 (every transfer from RAM into $C100-$FFFF; $D000-$FFFF counted as ROM only while the ROM is read there; slot ROMs left out unless the IIe's internal $C100-$CFFF ROM is selected): every address entered that is not in abi/entries.json at this contract's commit. For each address: the number of images, the number of entries, and for up to five images the sha256 prefix, file name and the RAM caller of the first entry. Leave out entries made from the ROM itself (BASIC's own dispatch, a slot ROM calling its own code) and from a copy of the ROM in language-card RAM.
  4. Whether any title runs on the reference only because an unlisted address is entered with the result it happens to give (for example, a call whose result the title ignores): name the addresses where a title calls and goes on regardless of what the routine does, if the recorder shows it (for example: no register or memory it changed is read afterwards).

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
