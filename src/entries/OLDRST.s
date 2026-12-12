* OLDRST ($FF59): normal video, text window (cursor at the bottom), default
* hooks, a bell, then the Monitor, whose carriage return comes before the
* prompt (monitor.oldrst.entry.001).  Inline: 9 of the 16 bytes before MON.
            JSR   INITIO
OLDBELL     JSR   BELL_I            ; (also reset.s's)
            JMP   MON_I
