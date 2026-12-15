# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.dos.007

$D820, the statement entry BASIC.SYSTEM jumps to (basic.dos.002 answer 3, basic.trace.002 answer 2), entered with Z set. basic.dos.002 answer 3 measured Z set with a keyword token at TXTPTR (?SYNTAX ERROR IN 20). basic.corpus.028 answer 2 shows that under BASIC.SYSTEM a program line ending in ':' (10 PRINT "A":) runs on the reference, and that on OpenII the error comes with TXTPTR on that line's end-of-line byte, after the '#' of the empty statement. On OpenII's image at this contract's commit, $D820 entered with Z set goes on as BASIC's statement loop does from TXTPTR: the next statement after a ':', the next line after a line's end byte, ?SYNTAX ERROR at anything else; modem_util (development partition) then runs past its line 30 under its own BASIC.SYSTEM. The setup is the cold start of reset.cold.prompt.001, as a harmless check. Only interfaces are asked for: no ROM code, no ROM bytes, no instruction addresses inside an entry, no traces and no BASIC.SYSTEM code.

- Source: basic.corpus.028 answer 2 and basic.dos.002 answer 3 (reference-measured, owner-reviewed); OpenII's facts from its own image.
- Setup: power on
- Questions:
  1. Without a disk, a program of three lines: 10 PRINT "A" / 20 PRINT "B":PRINT "C": / 30 PRINT "D". $D820 entered by a jump (as BASIC.SYSTEM enters it; S as you choose, given) with CURLIN 20, C set and Z set: (a) TXTPTR on line 20's end-of-line byte, A = $00; (b) TXTPTR on line 20's first ':', A = $3A; (c) TXTPTR on line 20's last ':', A = $3A. For each: what is printed, whether an error is raised (which), where BASIC goes on, and CURLIN when line 30 runs. And the same three with Z clear (C set, N clear).
  2. Under BASIC.SYSTEM (any version you have; name it), the program 10 PRINT "A": / 20 PRINT "B", run: at the jump to $D820 for the empty statement after line 10's ':' (if there is one), A, P and TXTPTR (and the byte there) on entry. If BASIC.SYSTEM does not enter $D820 for that statement, where BASIC goes on instead (as an address BASIC.SYSTEM jumps to, if it is a ROM address).
