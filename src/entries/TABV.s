* TABV ($FB5B): A -> CV, then VTAB_I (text40.s): BASL/BASH for that row.
* Preserves X, Y.  Inline, so that its five bytes before $FB60 are code,
* not a JMP and two bytes unused.  Original OpenII code.
            STA   CV
            JMP   VTAB_I
