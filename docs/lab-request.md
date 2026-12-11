# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## monitor.fd75.getln.001

$FD75 reads a line into the input buffer from a given index. On the reference (owner's description), with X = the buffer index it reads keys through the input hook, echoes them and stores them at $0200 + X until Return; it returns with $8D stored, A = $8D and X pointing at the Return: X = 2 for "AB" started at 0, X = 5 for "AB" started at 3. No prompt is printed. Integer BASIC under DOS 3.3 calls it (reset.f8only.001 answer 7). Here X = 0 and the keys are A, B, Return.

- Source: owner 2026-12-10 (no public document found); LAB: reset.f8only.001 answer 7 (Integer BASIC calls $FD75); the reference measurement below
- Setup: call `MON_FD75` with {"keys": "AB\r", "text_window": true, "x": "00", "y": "00"}
- Questions:
  1. After the setup: A, X, Y and P on return, the bytes at $0200-$0202 (including bit 7), what is echoed on screen and where the cursor ends.
  2. The same with X = 3 at entry and $0200-$0202 preset to $11 $22 $33: X on return, the bytes at $0200-$0205, and whether $0200-$0202 are left alone.
  3. Is the input hook used for each key (KSW at $38-$39), and is each key echoed through the output hook (CSW)? Is anything printed before the first key (a prompt, a carriage return)?
  4. Editing keys: does left arrow (ctrl-H) rub out (and what happens at the starting index, or at index 0), does ctrl-X cancel the line (what is printed, and does it restart at the original X or at 0), and does right arrow (ctrl-U) take the character under the cursor? Do escape sequences work while it reads?
  5. Lower-case keys: stored as typed or in capitals? Control characters: stored, and echoed or not?
  6. Line length: what happens as X passes $F8 and wraps past $FF (bell, cancel, or wrap to $0200)?
  7. Zero-page and page-3 locations written (besides the stack), and whether $33 (the prompt) is read or used.
  8. Is $FD75 entered by Integer BASIC with X other than 0 in practice (from reset.f8only.001's INT run: the X values at its 4 calls)?
