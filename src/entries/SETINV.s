* SETINV ($FE80): inverse output, Y = $3F.  Joins SETNORM at its store.
            LDY   #$3F
            BRA   SETIFLG
