*==============================================================================
* hclr.s -- the hi-res table HCTAB (HCOLOR='s and $F6F0's), in $F800-$FFF9
* for BASIC's room.  (HMTAB, HPOSN's, is in hgrcore.s; HPENXY, once here, is in hires.s, which alone calls it; HCOLADJ is in hgrcore.s; ZFAC0
* sits on its entry $F000 in math.s; the page fill is HFILLC in
* hgrcore.s.)  Original OpenII code.
*==============================================================================

*@unit
* HCTAB: HCOLOR= 0-7's bytes, the pattern for an even byte column
* ($F6F0 and HCOLOR= read it: basic.hires.f6f0.001).
HCTAB       DB    $00,$2A,$55,$7F,$80,$AA,$D5,$FF
