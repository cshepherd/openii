*==============================================================================
* const.s -- small BASIC constants kept in $F800-$FFF9, in holes too small
* for the Monitor's routines; BASIC's own area had no hole left for them.
* Data only: the Monitor uses none of it.
*==============================================================================

*@unit
* INPRT's text (math.s).
INTXT       DB    $20,$49,$4E,$20        ; " IN "
            DB    $00
