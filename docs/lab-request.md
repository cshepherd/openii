# OpenII lab request: reference measurements wanted

1 contracts await a reference measurement. For each, run the setup on the reference machine and report the observations as a sanitized ticket (spec section 8: masked register values, printed text, memory bytes named in the contract; never ROM bytes or traces).

## basic.corpus.017

Two interface questions from the section 1 work. Only registers, flags, zero page, memory the call changes, output and errors are asked for: no ROM code. The local run is only a stand-in: $FE7F returns.

- Source: OpenII's own run of video_vegas (image b2f9f85ad21fd170, development partition) at commit 9acf0e8 with the entry recorder: after $DAD7 it calls $E6F8, which OpenII does not serve as an entry. basic.corpus.014 answer 6 ($DFE3: every example made a new variable).
- Setup: call `MON_FE7F` with {"a": "A9", "x": "98", "y": "25"}
- Questions:
  1. $E6F8, stated as an interface in the way of basic.corpus.014 answer 1: what it reads (registers, flags, zero page, TXTPTR, the FAC), what it returns (A, X, Y and each flag) or changes, whether it can report an error and which, and where control goes after it; with examples from chosen inputs that cover the range. Video Vegas (image b2f9f85ad21fd170) calls it: from where, with what registers and current character at TXTPTR, and what it gets back.
  2. $DFE3 (basic.corpus.014 answer 6) when the variable already exists: X, Y, A and the flags on return, for a simple variable found as the first, the second and the fifth in the variable table (e.g. after A=1:B=2:C=3:D=4:E=5, calls with the current character on 'A', 'B' and 'E'), and for an integer and a string variable found again. Also ManagingForSuccessPeopleManagement2's call from $9028 (basic.corpus.016 answer 1): did the variable exist already, and what were ARYTAB $6B-$6C and VARPNT before and after?
