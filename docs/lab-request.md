# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## monitor.getln.pick.001

What the right arrow (Ctrl-U) echoes. monitor.fd75.getln.001 answer 4 measured that it stores the character under the cursor with bit 7 clear ($46 $58 for normal-video 'FX') and 'echoes FX', but not which byte reaches the output hook nor what the screen cell holds after. OpenII echoes the stored byte, so with INVFLG $FF COUT1 puts $46 $58 on screen: flashing characters where normal ones were. A user reported this when retyping a listed BASIC line (issue #1). Here GETLN1 ($FD6F) starts at column 0 of row 0 with normal-video 'FXYZ' ($C6 $D8 $D9 $DA) on it, and reads Ctrl-U, Ctrl-U, Return. The assert states what OpenII does now, the screen cells included.

- Source: LAB: monitor.fd75.getln.001 answer 4 and monitor.getln.edit.001 answer 2 (reference-measured, owner-reviewed); GitHub issue #1 (a user's report, 2026-12-16); owner request 2026-12-16
- Setup: call `GETLN1` with {"keys": "\u0015\u0015\r", "mem": {"0400": "C6D8D9DA"}, "text_window": true}
- Questions:
  1. After the setup: A and X on return, $0200-$0202, the bytes passed to the output hook (CSW) in order, and text page 1's cells $0400-$0403 after the return.
  2. The same three keys with the row holding inverse 'FX' ($06 $18) and then flashing 'FX' ($46 $58) at columns 0-1 instead: the stored bytes, the bytes passed to the output hook, and $0400-$0401 after.
  3. The same with INVFLG ($32) = $3F (after INVERSE) and the normal-video 'FXYZ' row: the bytes passed to the output hook and $0400-$0401 after.
  4. In BASIC: after 10 PRINT 12345, LIST and two ESC D moves up to the listed row, then Ctrl-U across the whole listed line and Return. Is line 10 entered again with no error? Give the screen cells of the listed row after the Ctrl-U keys (normal, inverse or flashing), and the program's line 10 afterwards (LIST).
  5. In 80 columns (after PR#3): the setup's three keys, with 'FXYZ' as the first four characters of row 0 in normal video (the 80-column display's own cells). The bytes passed to the output hook, and how the four characters show afterwards (normal, inverse or flashing, by screen memory: main and auxiliary cells).
