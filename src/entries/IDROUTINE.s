* IDROUTINE ($FE1F): 8-bit Apple II ROMs return here at once, carry
* untouched, so a caller that sets carry learns it is not on a 16-bit machine
* (Apple II Miscellaneous Technical Note #7).
            RTS
