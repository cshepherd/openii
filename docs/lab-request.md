# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## monitor.getln.edit.001

Does the reference's GETLN family share $FD75's line editing? monitor.fd75.getln.001 measured $FD75: control characters stored and echoed through the output hook; left arrow allowed below the starting index, and at index 0 it echoes $88 then prints Return and the prompt with no backslash; ctrl-X echoes $98, then backslash, Return and the prompt, restarting at index 0; right arrow stores the screen character with bit 7 clear; a bell after each character stored at $F8 or above; the 256th character cancels the line; return with A = $8D, X at the Return, Y = $28 and P with N, Z and C clear (40-column window). OpenII's GETLN1 does not echo controls, prints a backslash on left arrow at 0, rings from $F0, and returns Y and P otherwise. Here GETLN1 ($FD6F) reads A, ctrl-A, B, ctrl-G, Return into the buffer from index 0.

- Source: LAB: monitor.fd75.getln.001 answers 1-7 (reference-measured, owner-reviewed 2026-12-10); TRM87 p.56 (GETLN); owner request 2026-12-10
- Setup: call `GETLN1` with {"keys": "A\u0001B\u0007\r", "text_window": true}
- Questions:
  1. After the setup: A, X, Y and P on return, $0200-$0204, and which characters went to the output hook (CSW), in order.
  2. For GETLN ($FD6A, with the prompt $33 = '>') and GETLN1 ($FD6F), each from index 0: does each behave as $FD75 did in monitor.fd75.getln.001 answers 4-6, item by item (left arrow below the start and at index 0, ctrl-X, right arrow's stored byte, escape moves, the bell from $F8, Return at $FF, the 256th character)? Report only the items that differ, and how.
  3. Y and P on return from $FD75, GETLN and GETLN1 after 'AB' Return: (a) in the 40-column window as set up; (b) with WNDWDTH = 20 ($21); (c) with the line ending at a different column, 'ABCDEFG' Return; (d) in 80 columns (after PR#3). Is Y always the window width, or something else?
  4. When Return ends the line with characters already on the row to the right of the cursor (e.g. the row preset to 'XXXXXXXXXX', the cursor at column 0, 'AB' Return), are those characters cleared or left?
  5. Is $2A or $35 written by GETLN/GETLN1 as by $FD75 (monitor.fd75.getln.001 answer 7), and with what values after the setup?
