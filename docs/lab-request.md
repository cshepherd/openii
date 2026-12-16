# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## text80.clear.inverse.002

Which blank the 80-column clears write when INVFLG is none of $FF, $3F, $7F. text80.clear.inverse.001 measured those three: $A0 under $FF, $20 under $3F and $7F, in both banks. OpenII now writes $A0 AND INVFLG, so INVFLG $00 gives $00 (an inverse '@'). The lab's survey found two Pascal disks whose 80-column screen fills with '@' on OpenII, where the reference and OpenII 1.0.2 show spaces. Here, after PR#3, INVFLG $00 (POKE 50,0) and HOME; the assert is OpenII's $00 in main memory's row 0 at $0410-$0411 (columns 33 and 35).

- Source: LAB: text80.clear.inverse.001 answers 1-5 (reference-measured, owner-reviewed); lab survey report 2026-12-16 (UCSD Pascal 1.2_3, Profile1); owner request 2026-12-16
- Setup: BASIC cold start, then type:
  - `PR#3`
  - `POKE 50,0`
  - `HOME`
- Questions:
  1. After the setup (PR#3, POKE 50,0, HOME typed at the BASIC prompt): the bytes at $0410-$0411 (row 0) and $0628-$0629 (row 12, columns 0-3) in main memory and in auxiliary memory.
  2. In 80 columns (after PR#3), with INVFLG $00, $80, $40, $C0 and $BF in turn, and the row preset with letters in normal video: the blank each of text80.clear.inverse.001's cases (a)-(f) writes, in main and auxiliary memory. Does the blank follow any rule you can state from these and the three values already measured?
  3. UCSD Pascal 1.2_3 and Profile1: each disk's sha256; the ROM entry (address) through which the screen is cleared before the 'Insert boot disk with SYSTEM.PASCAL' message, with the registers on entry; and INVFLG ($32) at that call.
