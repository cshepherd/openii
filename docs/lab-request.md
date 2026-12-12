# OpenII lab request: reference measurements wanted

3 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.tape.001

Applesoft's cassette statements: SAVE, LOAD, SHLOAD, STORE, RECALL. OpenII reports ?UNSUPPORTED ERROR for all five. The tape format and the routines that write and read it are measured (monitor.cassette.001); what BASIC puts on the tape around them is not. The lab can trace the calls to WRITE ($FECD) and READ ($FEFD) and their A1-A2 ranges; no code needs reading. Here: a one-line program saved.

- Source: owner request 2026-12-11 (add BASIC's tape statements); LAB: monitor.cassette.001 and monitor.cassette.cmd.001 (the tape format, WRITE $FECD and READ $FEFD); AS names SAVE, LOAD, SHLOAD, STORE and RECALL; their record layout here is the measurement
- Setup: BASIC cold start, then type:
  - `10 PRINT 1`
  - `SAVE`
- Questions:
  1. SAVE of the setup's program (10 PRINT 1): every call to WRITE ($FECD): A, X, Y, P (carry), A1 ($3C-$3D) and A2 ($3E-$3F) at the call, and the bytes in A1..A2 then. Where each range lies (in zero page, the program, elsewhere) and what any bytes not from the program mean (a length, a flag): give their values for this program and for a two-line program (10 PRINT 1 / 20 PRINT 2). The screen and the characters through the output hook during SAVE, and the cycles from the line's Return to the next prompt.
  2. LOAD: with the reference's recording of question 1's SAVE playing (recorded and played as in monitor.cassette.001 answer 4) and a different program in memory first (5 REM X): every call to READ ($FEFD) with A, X, Y, P, A1 and A2; the program afterwards (LIST), the bytes of $67-$70, $73-$74, $AF-$B0 and any other zero page LOAD changes (old and new), the screen, and the output-hook characters.
  3. LOAD with a bad check in the second record (one data bit changed, as in monitor.cassette.001 answer 5), and separately in the first record: what is shown (ERR, ?SYNTAX ERROR, a bell, nothing), whether LOAD returns to the prompt, and what is left in memory and the zero page of question 2. With ONERR GOTO in effect (a program 10 ONERR GOTO 100 / 20 LOAD / 100 PRINT PEEK (222)), does the error go to line 100 and with which code?
  4. SHLOAD with a recording of a small shape table (lab's choice, e.g. two shapes, as the Applesoft manual's example): every call to READ with A1-A2; where the table lands and what HIMEM ($73-$74) and the shape-table pointer ($E8-$E9) are afterwards; the screen. How the recording was made (which bytes, in which records).
  5. STORE A, for DIM A(3) with A(0..3) = 1, 2, 3, 4: every call to WRITE with A1-A2 and the bytes; then RECALL A with that recording into DIM A(3) set to zeros: every call to READ, and A(0..3) afterwards. Then RECALL into an array of another size (DIM A(5)) and into another name (DIM B(3), RECALL B): what happens (an error and its text, or a copy and how much).
  6. STORE and RECALL of a two-dimensional and an integer array (DIM C%(1,2) with values of your choice): the same lists as question 5, briefly.
  7. For each statement: is a carriage return, a bell or any text sent to the output hook before the tape, after it, or on success, apart from errors? Does CTRL-C or RESET during a SAVE or LOAD have any effect worth recording (where it lands)?
  8. Measured from a BASIC cold start (power-on with no bootable card, reset.cold.prompt.001 answer 1), each line typed at the prompt; say which cassette images were used and how they were made.

## monitor.cmd.s.001

The Monitor's S command. OpenII reports ?UNSUPPORTED MONITOR COMMAND for it and does not know what it does on the reference: these questions are the whole specification. Here the Monitor deposits three NOPs and a BRK at $0300 and types '300S'.

- Source: owner request 2026-12-11 (add the Monitor's remaining commands); the command letter S is in OpenII's command list from the manuals' command summary, its action is not taken from any document or from memory
- Setup: call `MON` with {"keys": "300:EA EA EA 00\r300S\r", "text_window": true}
- Questions:
  1. After the setup ('300S'): what S does. The screen rows from '*300S' to the next prompt, as text; every character through the output hook, in order; every byte written below $0800 (old and new values, stack page only outside the return address); any code run at $0300-$0303, and A, X, Y, P, S and $3A-$3B afterwards.
  2. S with no address ('S'), and typed again right after question 1 ('S' twice in a row): the same list. Does it continue from where the last S left off?
  3. Does S read or write any soft switch or I/O location ($C000-$C0FF) apart from the keyboard and the output it prints? Which, in order.
  4. If S takes other forms (a range 'A1.A2S', a count, or a key while it runs), what they do; and how S ends (by itself, or a key).
  5. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup; the Monitor entered at MON ($FF69) and the keys typed at its prompt.

## monitor.miniasm.001

The Monitor's '!' command, the mini-assembler. OpenII reports ?UNSUPPORTED MONITOR COMMAND. Here the Monitor types '!', then '300:LDA #01', ' STA 0400', ' BNE 0300', a line with a mnemonic that does not exist (' XYZ'), and an empty line. If the reference wants another syntax, the lab says what it accepts and runs the nearest equivalent.

- Source: owner request 2026-12-11 (add the mini-assembler); the command letter '!' is in OpenII's command list from the manuals' command summary; the mini-assembler's behaviour here is the measurement, not taken from any document or from memory
- Setup: call `MON` with {"keys": "!\r300:LDA #01\r STA 0400\r BNE 0300\r XYZ\r\r", "text_window": true}
- Questions:
  1. After the setup: the screen rows from the '!' line to the last prompt, as text, row by row (blank rows included), and every character through the output hook, in order. Which prompt character does the mini-assembler use, and where does the cursor wait at the end?
  2. The bytes stored: $0300-$0306 after the setup, and every other byte written below $0800 (old and new values, stack page only outside the return address). Is anything stored for the bad line (' XYZ')?
  3. How each accepted line is shown back: the exact text of the line(s) it prints for '300:LDA #01', ' STA 0400' and ' BNE 0300' (is it the L command's format, on the same row or a new one), and whether the typed line stays on screen.
  4. Errors: what the bad mnemonic shows (text, a bell, a marker under the line, where the cursor goes) and whether the address advances. Also, separately: an operand that does not fit the mnemonic (' LDA (00),X' is valid, try ' STA #01'), and a branch out of range (' BNE 0400' typed at $0300): the same.
  5. Operand forms: is the '$' before hex accepted or required, how many hex digits are taken, and are all of these accepted: 'LDA 01', 'LDA 0001' (which opcode: zero page or absolute), 'LDA 01,X', 'LDA (01),Y', 'LDA (01,X)', 'LDA (01)', 'JMP (0300)', 'JMP (0300,X)', 'ASL', 'ASL A', 'BBR', 'STZ 01'? For each: accepted or not, and the bytes stored.
  6. Leaving and moving: does the empty line leave the mini-assembler, or what does; does a line starting with '$' run a Monitor command (e.g. '$300L') and then return to it; does 'addr:' with no instruction just move the address?
  7. Registers and state afterwards at the Monitor prompt: $3A-$3B (the last address), $3C-$3F, $2E, $2F, $31, $33 (the prompt character), $34; and whether the Monitor's own commands work again at once ('300.306' after leaving).
  8. Measured from I's text_window setup: window 0/40/0/24, CH = CV = 0, BASL $0400, INVFLG $FF, CSW = COUT1, KSW = KEYIN, text page 1 blank, and the registers and memory in the setup; the Monitor entered at MON ($FF69) and the keys typed at its prompt.
