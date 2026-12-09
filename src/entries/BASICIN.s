* BASICIN ($C305): $38 here is part of the documented protocol (TRM87
* p.149: $C305 = $38, $C307 = $18).  SEC, then a BCC whose operand is
* BASICOUT's CLC: never taken, so input runs on into $C308.
            SEC
            DB    $90
