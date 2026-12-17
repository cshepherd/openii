# OpenII lab request: reference measurements wanted

2 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## text80.esc.hooked.001

Escape mode with the 80-column firmware on while the input and output hooks point into RAM, as they do under a DOS. The report: after PR#3, ESC does not show the '+' cursor, ESC J and ESC K do not move the cursor, and ESC 4 and ESC ctrl-Q do nothing; ESC @ works. At a bare prompt (hooks $C307/$C305) OpenII does all of these. It fails as reported once the hooks pass through RAM: OpenII's RDCHAR takes the firmware to have the keyboard only when KSW is exactly $C305, and otherwise runs the 40-column escape mode. Here $0300 is JMP $C305 and $0303 is JMP $C307, the hooks are pointed at them after PR#3, and ESC 4 then Return is typed at the prompt. The assert is OpenII's result now: still 80 columns wide ($21 = $50), with the hooks as set.

- Source: GitHub issue 3 (a user's report on OpenII 1.0.1, 2026-12-16), reproduced on commit 3d80079; TRM87 Table 3-6; LAB: text80.esc.end.001 answer 1; the owner asked for the issue to be checked, 2026-12-17
- Setup: BASIC cold start, then type:
  - `POKE 768,76: POKE 769,5: POKE 770,195: POKE 771,76: POKE 772,7: POKE 773,195`
  - `PR#3`
  - `POKE 54,3: POKE 55,3: POKE 56,0: POKE 57,3`
  - `4`
- Questions:
  1. After the setup's first three lines (firmware on in 80 columns, $36-$39 = 03 03 00 03, $0300 JMP $C305, $0303 JMP $C307): press ESC at the prompt. Which cursor shows (the value of the screen cell under the cursor while it waits), and is it the same as with the hooks left at $C307/$C305?
  2. In that state, for each of ESC J, ESC K, ESC I, ESC M, ESC A, ESC B, ESC C, ESC D, ESC E, ESC F, ESC @, ESC 4, ESC 8 and ESC ctrl-Q (then a space if escape mode is still on): CH, $057B and CV afterwards, WNDWDTH, 80COL, $04FB and $36-$39, and whether each is the same as with the hooks at $C307/$C305. For this contract's fourth line (ESC 4, Return): $20-$23, 80COL, 80STORE and $04FB at the next prompt.
  3. Which hook decides: the same keys with only the input hook in RAM ($38-$39 = 00 03, $36-$37 = 07 C3), with only the output hook in RAM ($36-$37 = 03 03, $38-$39 = 05 C3), and with the input hook at the Monitor's keyboard input (POKE 56,27: POKE 57,253) while output stays with the firmware.
  4. From outside, what else changes the result with the hooks in RAM as in the setup: $04FB poked to $FF, $F7, $00 or $81 just before the ESC, or the 80-column display switched off (POKE 49164,0)?
  5. Under DOS 3.3 and under ProDOS with BASIC.SYSTEM (booted from disk, then PR#3 at the ']' prompt): $36-$39 at that prompt, the cursor after ESC, and whether ESC J, ESC K, ESC 4, ESC 8 and ESC ctrl-Q act as at a bare prompt.
  6. The report's two open points, at a bare prompt after PR#3: do ESC ctrl-D and ESC ctrl-E change how later control characters sent to the output are treated (for example PRINT CHR$(12) clearing the screen or not), and does ESC TAB do anything?

## text80.width.002

The change from 40 to 80 columns with text on the screen. text80.width.001 measured the other direction: ctrl-Q keeps each row's first 40 characters, the cursor's row, and column 0. The report: PRINT CHR$(18) after PRINT CHR$(17) changes to 80 columns and clears the screen, and should not clear. OpenII clears and homes on ctrl-R and on ESC 8. Here, after PR#3, a 62-character line is printed, then CHR$(17), then CHR$(18). The assert is OpenII's result now: 80 columns wide and the prompt on row 2 of a cleared screen (CV $02).

- Source: GitHub issue 3 (a user's report on OpenII 1.0.1, 2026-12-16), reproduced on commit 3d80079; TRM87 Table 3-3b; LAB: text80.width.001 answers 1 and 2; the owner asked for the issue to be checked, 2026-12-17
- Setup: BASIC cold start, then type:
  - `PR#3`
  - `PRINT "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"`
  - `PRINT CHR$(17)`
  - `PRINT CHR$(18)`
- Questions:
  1. After the setup: is the screen cleared by CHR$(18)? If not, what each row shows in 80 columns afterwards (is each row's 40-column text in columns 0-39, in order?), with main and auxiliary memory of the row that held the 62-character line, and whether the 22 characters CHR$(17) dropped from view come back.
  2. The cursor and the window after CHR$(18): CV, CH, $057B and $05FB read on the same line (PRINT CHR$(18);: POKE ...) and at the next prompt; $20-$23; 80COL, 80STORE and ALTCHARSET; $04FB.
  3. CHR$(18) when the display is already 80 columns wide, and CHR$(17) when it is already 40: does either change the screen, the cursor or the window?
  4. ESC 8 and ESC 4 typed at the prompt: the same as CHR$(18) and CHR$(17) for the screen, the cursor and the window, or how they differ.
  5. CHR$(18) with the window changed while in 40 columns (POKE 32,5: POKE 33,20 before it): $20-$23 afterwards.
