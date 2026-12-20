*==============================================================================
* hclr.s -- the hi-res tables HMTAB (HPOSN's, in the internal ROM) and
* HCTAB (HCOLOR='s and $F6F0's), in $F800-$FFF9 because HPOSN, in the
* internal ROM, may not read $D000-$F7FF (reset.f8only.001).  (HPENXY, once
* here, is in hires.s, which alone calls it; HCOLADJ is in hgrcore.s; ZFAC0
* sits on its entry $F000 in math.s; the page fill is HFILLC in
* hgrcore.s.)  Original OpenII code.
*==============================================================================

*@unit
* HMTAB: HPOSN's dot masks.
HMTAB       DB    $81,$82,$84,$88,$90,$A0,$C0   ; bit 7 too, as $F411 leaves $30

*@unit
* HCTAB: HCOLOR= 0-7's bytes, the pattern for an even byte column
* ($F6F0 and HCOLOR= read it: basic.hires.f6f0.001).
HCTAB       DB    $00,$2A,$55,$7F,$80,$AA,$D5,$FF
