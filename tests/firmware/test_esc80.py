"""Escape mode with the 80-column firmware on, wherever the hooks point
(text80.esc.hooked.001), and the change from 40 columns back to 80
(text80.width.002).  Both were measured on the reference for GitHub issue 3:
with a DOS loaded, or the hooks pointing at jumps in RAM, escape mode did
nothing and CHR$(18) cleared the screen.

Every line is typed at the ']' prompt after a cold start, as the lab typed
them.  Rows and columns are counted from 0.  Values the lab read "at the
prompt" are read here while the firmware waits for the next key."""

import unittest

from harness.conformance import openii_only
from harness.machine import WAITING_FOR_KEY

from .test_basic import Session
from .test_firmware import row_base

WINDOW, WNDWDTH, CH, CV, CSW = 0x20, 0x21, 0x24, 0x25, 0x36
M80, COL80, ROW80 = 0x04FB, 0x057B, 0x05FB
ESC, PLUS, INVERSE_SPACE = b"\x1b", 0x2B, 0x20

# $0300 JMP $C305 and $0303 JMP $C307: the firmware's entries, by way of RAM
# (the lab typed them as POKEs; stored directly here, which is quicker)
JUMPS = (0x0300, [0x4C, 0x05, 0xC3, 0x4C, 0x07, 0xC3])
HOOKS = {
    "the firmware's own": (),
    "both in RAM": ("POKE 54,3: POKE 55,3: POKE 56,0: POKE 57,3",),
    "input in RAM": ("POKE 56,0: POKE 57,3",),
    "output in RAM": ("POKE 54,3: POKE 55,3",),
}
MONITOR_INPUT = "POKE 56,27: POKE 57,253"       # KSW = $FD1B, the Monitor's keyboard input
LONG = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"     # 62 characters
# on the same line: CV, CH, $057B and $05FB to $0300-$0303
SAME_LINE = ": POKE 768,PEEK(37): POKE 769,PEEK(36): POKE 770,PEEK(1403): POKE 771,PEEK(1531)"


def prompt(*lines: str) -> Session:
    s = Session()
    for ln in lines:
        s.type(ln)
    return s


def wide(*lines: str) -> Session:
    """The jumps in page 3, the firmware on in 80 columns (PR#3), then the lines."""
    s = prompt()
    s.m.poke(*JUMPS)
    for ln in ("PR#3",) + lines:
        s.type(ln)
    return s


def press(s: Session, keys: bytes) -> Session:
    """The keys as they are: type_keys would make the down arrow ($0A) a Return."""
    s.m.bus.keys.extend(b | 0x80 for b in keys)
    s.m.bus.type_keys(b"")
    r = s.m.run(30_000_000, stop_when_waiting=True)
    assert r.outcome == WAITING_FOR_KEY, (keys, r.outcome, r.detail)
    return s


def under(m) -> int:
    """The screen cell under the cursor.  On the 80-column display the column
    is $057B (text80.cursor.001); otherwise the cell is main memory's, at CH."""
    cv = m.peek(CV)[0]
    if m.bus.sw.col80:
        col = m.peek(COL80)[0]
        return (m.bus.aux if col % 2 == 0 else m.bus.main)[row_base(cv) + col // 2]
    return m.bus.main[row_base(cv) + m.peek(CH)[0]]


def at(m) -> tuple[int, int]:
    """The cursor: $057B and CV."""
    return m.peek(COL80)[0], m.peek(CV)[0]


def display(m) -> tuple[int, bool, bool]:
    """WNDWDTH, 80COL, 80STORE."""
    return m.peek(WNDWDTH)[0], m.bus.sw.col80, m.bus.sw.store80


def hooks(m) -> str:
    return m.peek(CSW, 4).hex()


def monitors_hooks(m) -> str:
    """COUT1 and KEYIN, as $36-$39 hold them."""
    return bytes([m.syms["COUT1"] & 0xFF, m.syms["COUT1"] >> 8, m.syms["KEYIN"] & 0xFF, m.syms["KEYIN"] >> 8]).hex()


def rows(m, cols80: bool) -> list[str]:
    return [ln.rstrip() for ln in m.bus.text_lines(cols80=cols80)]


def cells(m, cols80: bool) -> list[int]:
    """Every visible cell (no screen holes)."""
    return [c for row in m.bus.text_cells(1, cols80) for c in row]


class TestEscapeWithTheHooksAnywhere(unittest.TestCase):
    """text80.esc.hooked.001 answers 1-3: the firmware's escape mode does not
    depend on where $36-$39 point."""

    def each(self):
        for name, lines in HOOKS.items():
            with self.subTest(hooks=name):
                yield name, lambda lines=lines: wide(*lines)

    def test_the_cursor_is_an_inverse_plus(self):
        # answer 1
        for _, start in self.each():
            s = start()
            self.assertEqual((under(s.m), s.m.peek(M80)[0]), (INVERSE_SPACE, 0x09))
            press(s, ESC)
            self.assertEqual(under(s.m), PLUS)

    def test_i_j_k_m_move_and_stay_in_escape_mode(self):
        # answer 2: from $057B 1: J 0, K 2; I a row up, M a row down
        for _, start in self.each():
            for key, (dx, dy) in {b"J": (-1, 0), b"K": (1, 0), b"I": (0, -1), b"M": (0, 1)}.items():
                s = start()
                x, y = at(s.m)
                self.assertEqual(x, 1)
                press(s, ESC + key)
                self.assertEqual((at(s.m), under(s.m)), ((x + dx, y + dy), PLUS), key)
                press(s, b" ")              # ends escape mode, and is not entered
                self.assertEqual((at(s.m), under(s.m), s.m.peek(M80)[0]), ((x + dx, y + dy), INVERSE_SPACE, 0x09), key)

    def test_a_b_c_d_move_once(self):
        for _, start in self.each():
            for key, (dx, dy) in {b"A": (1, 0), b"B": (-1, 0), b"C": (0, 1), b"D": (0, -1)}.items():
                s = start()
                x, y = at(s.m)
                press(s, ESC + key)
                self.assertEqual((at(s.m), under(s.m)), ((x + dx, y + dy), INVERSE_SPACE), key)

    def test_e_f_and_home(self):
        for _, start in self.each():
            for key in (b"E", b"F"):
                s = start()
                was = at(s.m), display(s.m)
                press(s, ESC + key)
                self.assertEqual((at(s.m), display(s.m), s.m.peek(M80)[0]), was + (0x09,), key)
            s = press(start(), ESC + b"@")
            self.assertEqual((at(s.m), rows(s.m, True)), ((0, 0), [""] * 24))

    def test_esc_8_in_80_columns_changes_nothing(self):
        for _, start in self.each():
            s = start()
            was = at(s.m), display(s.m), hooks(s.m), rows(s.m, True)
            press(s, ESC + b"8")
            self.assertEqual((at(s.m), display(s.m), hooks(s.m), rows(s.m, True)), was)
            self.assertEqual(under(s.m), INVERSE_SPACE)

    def test_esc_4_gives_40_columns_and_keeps_the_hooks(self):
        # answer 2: WNDWDTH $28, 80COL and 80STORE off, CH 1, $057B 1, the row kept
        for _, start in self.each():
            s = start()
            was = at(s.m), hooks(s.m)
            press(s, ESC + b"4")
            self.assertEqual(display(s.m), (0x28, False, False))
            self.assertEqual((at(s.m), hooks(s.m)), was)
            self.assertEqual((s.m.peek(CH)[0], s.m.peek(M80)[0]), (1, 0x09))

    def test_esc_4_then_return(self):
        # the contract's own lines, at the next prompt
        for _, start in self.each():
            s = start()
            (_, y), was = at(s.m), hooks(s.m)
            press(s, ESC + b"4\r")
            self.assertEqual(s.m.peek(WINDOW, 4).hex(), "00280018")
            self.assertEqual(display(s.m), (0x28, False, False))
            self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0], s.m.peek(M80)[0], hooks(s.m)), (1, y + 2, 0x09, was))

    def test_esc_ctrl_q_quits(self):
        # answer 2: 40 columns, the three switches off, $04FB $FF, the Monitor's hooks
        for _, start in self.each():
            s = press(start(), ESC + b"\x11")
            self.assertEqual(display(s.m) + (s.m.bus.sw.altchar,), (0x28, False, False, False))
            self.assertEqual((s.m.peek(M80)[0], hooks(s.m)), (0xFF, monitors_hooks(s.m)))

    def test_esc_tab_ends_escape_mode_and_is_not_entered(self):
        # answer 6
        for _, start in self.each():
            s = start()
            was = at(s.m), display(s.m), s.m.peek(M80)[0]
            press(s, ESC + b"\t")
            self.assertEqual((at(s.m), display(s.m), s.m.peek(M80)[0], under(s.m)), was + (INVERSE_SPACE,))
            (x, y), _ = was[0], press(s, b"X")
            self.assertEqual((rows(s.m, True)[y], at(s.m)), ("]X", (x + 1, y)))


class TestTheMonitorsInputHook(unittest.TestCase):
    """Answer 3: with the input hook at the Monitor's keyboard input and the
    output left with the firmware, escape mode is the Monitor's own.  ($057B
    after ESC J there, $4F on the reference, is not matched: it stays 1.)"""

    def start(self) -> Session:
        return wide(MONITOR_INPUT)

    def test_04fb_and_no_plus(self):
        s = self.start()
        self.assertEqual(s.m.peek(M80)[0], 0x01)
        press(s, ESC)
        self.assertEqual(s.m.peek(M80)[0], 0x01)
        self.assertNotIn(PLUS, cells(s.m, True))
        was = at(s.m), s.m.peek(CH)[0]
        press(s, b"X")                          # ends escape mode, and is not entered
        self.assertNotIn(0xD8, cells(s.m, True))
        self.assertEqual((at(s.m), s.m.peek(CH)[0]), was)

    def test_the_firmwares_keys_do_nothing(self):
        for key in (b"4", b"8", b"\x11"):
            s = self.start()
            was = at(s.m), display(s.m), s.m.bus.sw.altchar, hooks(s.m), s.m.peek(M80)[0]
            press(s, ESC + key)
            self.assertEqual((at(s.m), display(s.m), s.m.bus.sw.altchar, hooks(s.m), s.m.peek(M80)[0]), was, key)
            self.assertEqual(was[1], (0x50, True, True))

    def test_the_moves(self):
        # up and down as at a bare prompt; left from CH 0 goes to column 79 of
        # the row above; right leaves CH 1
        for key, (ch, dy) in {b"I": (0, -1), b"D": (0, -1), b"M": (0, 1), b"C": (0, 1),
                              b"J": (79, -1), b"B": (79, -1), b"K": (1, 0), b"A": (1, 0)}.items():
            s = self.start()
            y = s.m.peek(CV)[0]
            press(s, ESC + key)
            self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0]), (ch, y + dy), key)
        s = press(self.start(), ESC + b"@")           # (the Monitor's cursor is in the home cell)
        self.assertEqual((s.m.peek(CH)[0], at(s.m), rows(s.m, True)[1:]), (0, (0, 0), [""] * 23))
        self.assertEqual(set(cells(s.m, True)[1:80]), {0xA0})


class TestTheModeByteFromOutside(unittest.TestCase):
    """Answer 4: what $04FB and the 80-column switch change.  Not matched, and
    not asserted: the reference's input also sets the input hook back to the
    Monitor's when it finds bit 7 set, so there $04FB reads $F7 or $81 after
    ESC ctrl-Q."""

    def test_bit_7_set_only_the_firmwares_own_keys_stop(self):
        for poke, waiting in ((255, 0xFF), (247, 0xFF), (129, 0x89)):
            def start():
                return wide(f"POKE 1275,{poke}")
            s = start()
            self.assertEqual(s.m.peek(M80)[0], waiting, poke)
            press(s, ESC)
            self.assertEqual(under(s.m), PLUS, poke)
            for key, x in ((b"J", 0), (b"K", 2)):
                s = press(start(), ESC + key)
                self.assertEqual((s.m.peek(COL80)[0], under(s.m)), (x, PLUS), (poke, key))
            for key in (b"4", b"4\r", b"8", b"\x11"):
                s = start()
                out, x = hooks(s.m)[:4], s.m.peek(COL80)[0]
                press(s, ESC + key)
                self.assertEqual((display(s.m), s.m.bus.sw.altchar, hooks(s.m)[:4], s.m.peek(COL80)[0]),
                                 ((0x50, True, True), True, out, x), (poke, key))

    def test_zero_acts_as_usual(self):
        def start():
            return wide("POKE 1275,0")
        self.assertEqual(start().m.peek(M80)[0], 0x08)
        s = press(start(), ESC + b"4")
        self.assertEqual(display(s.m), (0x28, False, False))
        s = press(start(), ESC + b"\x11")
        self.assertEqual((display(s.m), s.m.peek(M80)[0], hooks(s.m)), ((0x28, False, False), 0xFF, monitors_hooks(s.m)))

    def test_the_80_column_display_switched_off(self):
        def start():
            return wide("POKE 49164,0")
        s = start()
        self.assertEqual((display(s.m), at(s.m)[0], s.m.peek(CH)[0], s.m.peek(M80)[0]), ((0x50, False, True), 1, 1, 0x09))
        press(s, ESC)                            # the '+' goes to main memory, at the cell CH names
        self.assertEqual(s.m.bus.main[row_base(s.m.peek(CV)[0]) + 1], PLUS)
        for key, x in ((b"J", 0), (b"K", 2)):
            self.assertEqual(press(start(), ESC + key).m.peek(COL80)[0], x, key)
        self.assertEqual(display(press(start(), ESC + b"4").m)[0], 0x28)
        self.assertEqual(display(press(start(), ESC + b"8").m)[:2], (0x50, True))
        s = press(start(), ESC + b"\x11")
        self.assertEqual((display(s.m)[0], s.m.peek(M80)[0], hooks(s.m)), (0x28, 0xFF, monitors_hooks(s.m)))


class TestControlsOffAndOn(unittest.TestCase):
    """Answer 6: ESC ctrl-D and ESC ctrl-E."""

    CLEAR = 'PRINT "AB";CHR$(12);"CD"'

    def test_ctrl_d_stops_the_clear_and_shows_in_04fb(self):
        s = press(wide(), ESC + b"\x04")
        self.assertEqual(s.m.peek(M80)[0], 0x29)
        s.type(self.CLEAR)
        y = s.m.peek(CV)[0]
        self.assertEqual(rows(s.m, True)[y - 3:y + 1], ["]" + self.CLEAR, "ABCD", "", "]"])
        self.assertEqual(s.m.peek(M80)[0], 0x29)

    def test_backspace_and_line_feed_still_act(self):
        line = 'PRINT "AB";CHR$(8);"CD";CHR$(10);"EF"'
        plain = wide(line)
        s = press(wide(), ESC + b"\x04")
        s.type(line)
        self.assertEqual(rows(s.m, True), rows(plain.m, True))
        y = s.m.peek(CV)[0]
        self.assertEqual(rows(s.m, True)[y - 3:y - 1], ["ACD", "   EF"])

    def test_ctrl_e_puts_them_back(self):
        s = press(wide(), ESC + b"\x04")
        press(s, ESC + b"\x05")
        self.assertEqual(s.m.peek(M80)[0], 0x09)
        s.type(self.CLEAR)
        self.assertEqual((rows(s.m, True)[0], s.m.peek(M80)[0]), ("CD", 0x09))
        self.assertEqual([r for r in rows(s.m, True) if r], ["CD", "]"])


class TestBackTo80Columns(unittest.TestCase):
    """text80.width.002: CHR$(18) and ESC 8 from 40 columns keep the text."""

    def narrow(self, *more: str) -> Session:
        return wide(f'PRINT "{LONG}"', "PRINT CHR$(17)", *more)

    def test_the_screen_is_kept_in_columns_0_to_39(self):
        # answer 1
        s = self.narrow()
        kept = rows(s.m, False)
        self.assertEqual(kept[2], LONG[:40])
        s.type("PRINT CHR$(18)")
        y = s.m.peek(CV)[0]
        self.assertEqual(rows(s.m, True)[:y - 3], kept[:y - 3])
        self.assertEqual(rows(s.m, True)[y - 3:y + 1], ["]PRINT CHR$(18)", "", "", "]"])
        b = row_base(2)                          # even columns auxiliary, odd main; the rest blank
        self.assertEqual(bytes(s.m.bus.aux[b:b + 40]), bytes(ord(c) | 0x80 for c in LONG[0:40:2]) + b"\xa0" * 20)
        self.assertEqual(bytes(s.m.bus.main[b:b + 40]), bytes(ord(c) | 0x80 for c in LONG[1:40:2]) + b"\xa0" * 20)
        self.assertEqual(rows(s.m, True)[2:4], [LONG[:40], ""])   # the 22 dropped characters stay dropped

    def test_the_cursor_and_the_window(self):
        # answer 2 (and the contract's own setup: CV $0A, WNDWDTH $50)
        s = self.narrow("PRINT CHR$(18);" + SAME_LINE)
        self.assertEqual(list(s.m.peek(0x0300, 4)), [10, 0, 0, 10])
        s = self.narrow('PRINT "XYZ";CHR$(18);' + SAME_LINE)
        self.assertEqual(list(s.m.peek(0x0300, 4)), [10, 0, 3, 10], "the column is kept, in $057B")
        s = self.narrow("PRINT CHR$(18)")
        self.assertEqual((at(s.m), s.m.peek(ROW80)[0], s.m.peek(WINDOW, 4).hex()), ((1, 10), 10, "00500018"))
        self.assertEqual((display(s.m), s.m.bus.sw.altchar, s.m.peek(M80)[0]), ((0x50, True, True), True, 0x09))

    def test_no_change_when_the_width_is_already_that(self):
        # answer 3: as PRINT "" in the same place, the echoed line aside
        for cols80, before, line in ((True, (), "PRINT CHR$(18)"), (False, ("PRINT CHR$(17)",), "PRINT CHR$(17)")):
            a = wide(f'PRINT "{LONG}"', *before, 'PRINT ""')
            b = wide(f'PRINT "{LONG}"', *before, line)
            y = a.m.peek(CV)[0]
            ra, rb = rows(a.m, cols80), rows(b.m, cols80)
            self.assertEqual((ra[y - 3], rb[y - 3]), (']PRINT ""', "]" + line))
            self.assertEqual(ra[:y - 3] + ra[y - 2:], rb[:y - 3] + rb[y - 2:], line)
            for m in (a.m, b.m):
                self.assertEqual(display(m)[1], cols80)
            self.assertEqual((at(a.m), display(a.m), a.m.peek(WINDOW, 4), a.m.peek(M80)[0], a.m.peek(ROW80)[0]),
                             (at(b.m), display(b.m), b.m.peek(WINDOW, 4), b.m.peek(M80)[0], b.m.peek(ROW80)[0]), line)

    def test_esc_4_and_esc_8_keep_the_screen_and_the_cursor(self):
        # answer 4
        s = wide(f'PRINT "{LONG}"')
        was = at(s.m)
        self.assertEqual(was, (1, 4))
        text = rows(s.m, True)
        press(s, ESC + b"4")
        self.assertEqual((rows(s.m, False), display(s.m)), ([r[:40] for r in text], (0x28, False, False)))
        self.assertEqual((at(s.m), s.m.peek(CH)[0]), (was, 1))
        press(s, ESC + b"8")
        self.assertEqual((rows(s.m, True), display(s.m)), ([r[:40] for r in text], (0x50, True, True)))
        self.assertEqual(at(s.m), was)
        s = self.narrow()                        # ESC 8 after PRINT CHR$(17)
        text, was = rows(s.m, False), at(s.m)
        press(s, ESC + b"8")
        self.assertEqual((rows(s.m, True), display(s.m), at(s.m)), (text, (0x50, True, True), was))
        self.assertEqual(was[0], 1)

    def test_the_full_window_whatever_it_was(self):
        # answer 5: 05 14 00 18 in 40 columns, 00 50 00 18 afterwards
        peeks = ": FOR I=0 TO 3: POKE 768+I,PEEK(32+I): NEXT"
        s = wide("PRINT CHR$(17)", "POKE 32,5: POKE 33,20" + peeks)
        self.assertEqual(s.m.peek(0x0300, 4).hex(), "05140018")
        s.type("PRINT CHR$(18);" + peeks)
        self.assertEqual(s.m.peek(0x0300, 4).hex(), "00500018")
        s = wide("PRINT CHR$(17)", "POKE 32,5: POKE 33,20: PRINT CHR$(18);" + peeks)
        self.assertEqual(s.m.peek(0x0300, 4).hex(), "00500018")


class TestTo40Columns(unittest.TestCase):
    def test_the_column_is_kept(self):
        # text80.width.002's note: PRINT "XYZ";CHR$(17); leaves CH 3 and $057B 3
        s = wide('PRINT "XYZ";CHR$(17);' + SAME_LINE)
        cv, ch, col, row = s.m.peek(0x0300, 4)
        self.assertEqual((ch, col, cv, row), (3, 3, cv, cv))
        self.assertEqual(rows(s.m, False)[cv][:3], "XYZ")

    @openii_only("past the 40-column edge the cursor goes to column 0: not measured")
    def test_a_column_past_39_becomes_0(self):
        s = wide(f'PRINT "{LONG}";CHR$(17);' + SAME_LINE)
        cv, ch, col, _ = s.m.peek(0x0300, 4)
        self.assertEqual((ch, col), (0, 0))
        self.assertEqual(rows(s.m, False)[cv], LONG[:40])

    @openii_only("with a window set in 80 columns the text is still taken by screen column: not measured")
    def test_screen_columns_whatever_the_window_was(self):
        s = wide(f'PRINT "{LONG}"')
        text = rows(s.m, True)
        y = s.m.peek(CV)[0]
        s.type("POKE 32,10: POKE 33,30: PRINT CHR$(17);")
        self.assertEqual(rows(s.m, False)[:y], [r[:40] for r in text[:y]])
        self.assertEqual(s.m.peek(WINDOW, 4).hex(), "00280018")


class TestOpeniisOwn(unittest.TestCase):
    @openii_only("back to 80 columns with a window set in 40: the text is still taken by screen column (only $20-$23 measured)")
    def test_back_to_80_takes_screen_columns_whatever_the_window_was(self):
        s = wide(f'PRINT "{LONG}"', "PRINT CHR$(17)")
        text = rows(s.m, False)
        y = s.m.peek(CV)[0]
        s.type("POKE 32,5: POKE 33,20: PRINT CHR$(18);")
        self.assertEqual(rows(s.m, True)[:y], text[:y])

    @openii_only("bit 3 of $04FB stays set from the firmware's key until its next output: how OpenII knows")
    def test_bit_3_lasts_until_the_next_output(self):
        s = wide()
        s.m.bus.type_keys(b"Q")
        r = s.m.call("RDKEY", trampoline=0x0310, max_cycles=2_000_000)
        self.assertEqual((r.a, s.m.peek(M80)[0]), (0xD1, 0x09))
        s.m.call("COUT", a=0xC1, trampoline=0x0310)
        self.assertEqual(s.m.peek(M80)[0], 0x01)

    @openii_only("the arrow keys are no escape codes for the Monitor's own escape mode: not measured")
    def test_the_arrows_are_the_firmwares_only(self):
        for key in (b"\x08", b"\x15", b"\x0a", b"\x0b"):
            s = prompt()                         # 40 columns, the firmware never on
            was = s.m.peek(CH)[0], s.m.peek(CV)[0]
            press(s, ESC + key)
            self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0]), was, key)
            s = press(wide(), ESC + key)         # the firmware's: a move, staying
            self.assertEqual(under(s.m), PLUS, key)

    @openii_only("after reset ($04FB $FF, 40 columns) escape mode is the Monitor's, its keys through the input hook")
    def test_40_columns_after_reset_is_the_monitors(self):
        s = prompt()
        self.assertEqual((s.m.peek(M80)[0], s.m.bus.sw.col80), (0xFF, False))
        press(s, ESC)
        self.assertNotIn(PLUS, cells(s.m, False))
        press(s, b"4")
        self.assertEqual(display(s.m), (0x28, False, False))


if __name__ == "__main__":
    unittest.main()
