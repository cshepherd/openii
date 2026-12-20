* OLDRST ($FF59): normal video, text window (cursor at the bottom), default
* hooks, a bell, then the Monitor, whose carriage return comes before the
* prompt (monitor.oldrst.entry.001).  Inline: 5 of the 12 bytes before
* $FF65, whose bell and fall into MON are this entry's too.
            JSR   RSTIO             ; (reset.s)
            BRA   OLDBELL           ; ($FF66)
