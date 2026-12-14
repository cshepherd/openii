"""The text window with the 80-column display on: its width after the
routines that set it, and its left edge (text80.window.001, measured on the
reference).  Rows and columns are counted from 0."""

import unittest

from harness.machine import RETURNED

from .test_basic import Session
from .test_firmware import row_base
from .test_text80 import activated, out

WNDLFT, WNDWDTH, WNDTOP, WNDBTM, CH, CV, BASL = 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x28
M80, COL80 = 0x04FB, 0x057B

# what the lab's lines read, on the same line as the call: $20-$23, CH, CV,
# $057B, BASL/BASH
PEEKS = ("FOR I=0 TO 3: POKE 768+I,PEEK(32+I): NEXT: POKE 772,PEEK(36): POKE 773,PEEK(37): "
         "POKE 774,PEEK(1403): POKE 775,PEEK(40): POKE 776,PEEK(41)")
SETTERS = (("CALL -1223", "$FB39"), ("TEXT", "TEXT"), ("CALL -1233", "$FB2F"), ("CALL -1220", "$FB3C"))


def after(line: str, *before: str, keys: bytes = b"") -> tuple[str, Session]:
    """The nine bytes PEEKS stores, after `line`, typed after the lines `before`
    (and `keys`, typed first on the line itself)."""
    s = Session()
    for ln in before:
        s.type(ln)
    s.m.bus.type_keys(keys)
    s.type(line + ": " + PEEKS)
    return s.m.peek(0x0300, 9).hex(), s


def cells(m) -> list[list[int]]:
    return m.bus.text_cells(1, True)


def find(m, text: str) -> tuple[int, int]:
    """Row and column of `text` on the 80-column screen."""
    for r, ln in enumerate(m.bus.text_lines(cols80=True)):
        if text in ln:
            return r, ln.index(text)
    raise AssertionError(f"{text!r} is not on the screen")


def lettered(left: int, width: int = 80, top: int = 0, bottom: int = 24, cv: int = 0, ch: int = 0):
    """The firmware on, every cell of both banks holding its row's letter (as
    the lab's probe filled them), and the window set."""
    m = activated()
    for r in range(24):
        b = row_base(r)
        for bank in (m.bus.main, m.bus.aux):
            bank[b:b + 40] = bytes([0xC1 + r]) * 40
    m.poke(WNDLFT, [left, width, top, bottom, ch, cv])
    m.poke(COL80, 0)
    assert m.call("VTAB", trampoline=0x0300).outcome == RETURNED
    return m


def blank(m) -> dict[int, list[int]]:
    """Row -> the columns that hold a space."""
    return {r: [c for c, v in enumerate(row) if v == 0xA0] for r, row in enumerate(cells(m)) if 0xA0 in row}


def span(a: int, b: int) -> list[int]:
    return list(range(a, b + 1))


class TestWidth(unittest.TestCase):
    """Answers 1 and 2: the routines that open the whole window take its
    width from the display, not from the window as it was."""

    def test_80_columns_after_pr3(self):
        for call, name in SETTERS:
            got, s = after(call, "PR#3")
            self.assertEqual(got, "00500018" "00" "17" "00" "d007", name)
            self.assertTrue(s.m.bus.sw.text, name)
        got, s = after("CALL -1216", "PR#3")                        # SETGR: rows 20 to 23
        self.assertEqual(got, "00501418" "00" "17" "00" "d007")
        self.assertTrue(s.m.bus.sw.mixed and not s.m.bus.sw.text)
        got, s = after("CALL -1216: TEXT", "PR#3")
        self.assertEqual(got, "00500018" "00" "17" "00" "d007")
        self.assertTrue(s.m.bus.sw.text)

    def test_40_columns_after_esc_4(self):
        for call, name in SETTERS:
            got, s = after(call, "PR#3", keys=b"\x1b4")
            self.assertFalse(s.m.bus.sw.col80, name)
            self.assertEqual(got[:8] + got[8:12] + got[14:], "00280018" "0017" "d007", name)
        got, _ = after("CALL -1216", "PR#3", keys=b"\x1b4")
        self.assertEqual(got[:8], "00281418")

    def test_the_window_as_it_was_does_not_count(self):
        for call, name in SETTERS:
            self.assertEqual(after("POKE 33,40: " + call, "PR#3")[0], "00500018" "00" "17" "00" "d007", name)
            got, _ = after("POKE 32,7: POKE 33,20: POKE 34,3: POKE 35,9: " + call, "PR#3")
            self.assertEqual(got[:8], "00500018", name)
        self.assertEqual(after("POKE 33,40: CALL -1216", "PR#3")[0][:8], "00501418")

    def test_the_display_switched_off_gives_40(self):
        for call, name in SETTERS[:3]:
            self.assertEqual(after("POKE 49164,0: " + call, "PR#3")[0][:8], "00280018", name)
        # whatever $04FB holds
        self.assertEqual(after("POKE 49164,0: POKE 1275,0: CALL -1223", "PR#3")[0][:8], "00280018")

    def test_the_display_alone_does_not_give_80(self):
        # 80 columns switched on by the program, the firmware never started:
        # $04FB holds $FF, and the width stays 40
        for call, name in SETTERS[:3]:
            got, s = after("POKE 49165,0: " + call)
            self.assertEqual((got[:8], s.m.peek(M80)[0] | 0x08), ("00280018", 0xFF), name)

    def test_04fb_counts_too(self):
        # with the display on: 80 when $04FB holds 0 (or 1, above), 40 when
        # it holds 255; the firmware hooked or never started; and $057B is
        # cleared when 80 is chosen
        for before in ((), ("PR#3",)):
            on = "" if before else "POKE 49165,0: "
            got, _ = after(on + "POKE 1275,0: POKE 1403,7: CALL -1223", *before)
            self.assertEqual((got[:8], got[12:14]), ("00500018", "00"), before)
            got, _ = after(on + "POKE 1275,255: CALL -1223", *before)
            self.assertEqual(got[:8], "00280018", before)

    def test_the_bit_openii_looks_at(self):
        # OpenII's own choice: which values of $04FB besides 0, 1 and 255
        # give 80 on the reference is not known here.  Bit 6: clear in every
        # state the firmware is on in (but between the two bytes of a
        # Pascal GOTOXY), set in both it is off in ($FF, $F7).
        for value, width in ((0x01, 80), (0x09, 80), (0x03, 80), (0x81, 80), (0x91, 80),
                             (0xFF, 40), (0xF7, 40), (0x40, 40), (0xBF, 80)):
            m = activated()
            m.poke(M80, value)
            m.poke(WNDWDTH, 13)
            self.assertEqual(m.call("SETTXT", trampoline=0x0300).outcome, RETURNED)
            self.assertEqual(m.peek(WNDWDTH)[0], width, f"${value:02X}")


class TestLeftEdge(unittest.TestCase):
    """Answers 3 to 5: the window starts at column WNDLFT itself, odd or
    even; BASL is the row's address plus half of it."""

    def test_printing_starts_at_the_left_edge(self):
        for poke, col in (("POKE 32,21", 21), ("POKE 32,20", 20), ("POKE 32,1", 1), ("POKE 32,2", 2),
                          ("POKE 32,3", 3), ("POKE 32,21: POKE 33,40", 21)):
            s = Session()
            s.type("PR#3")
            s.type(f'HOME: {poke}: PRINT: PRINT "XYZ": POKE 768,PEEK(40): POKE 769,PEEK(41)')
            self.assertEqual(find(s.m, "XYZ"), (1, col), poke)
            row = cells(s.m)[1]
            self.assertEqual(row[:col], [0xA0] * col, poke)
            # column c: byte c // 2 of the row, auxiliary memory when c is even
            bank = s.m.bus.main if col & 1 else s.m.bus.aux
            self.assertEqual(bank[row_base(1) + col // 2], 0xD8, poke)
            self.assertEqual(s.m.peek(0x0300, 2), bytes([(row_base(2) + col // 2) & 0xFF, row_base(2) >> 8]), poke)

    def test_basl_is_the_row_plus_half_the_left_edge(self):
        for left, add in ((20, 10), (21, 10), (0, 0), (1, 0), (2, 1), (3, 1)):
            m = activated()
            m.poke(WNDLFT, left)
            m.poke(CV, 5)
            self.assertEqual(m.call("VTAB").outcome, RETURNED)
            self.assertEqual(m.peek(BASL, 2), bytes([0x80 + add, 0x06]), f"VTAB, left {left}")
            m.poke(BASL, [0, 0])
            m.poke(CV, 9)
            self.assertEqual(m.call("VTABZ", a=5).outcome, RETURNED)
            self.assertEqual(m.peek(BASL, 2), bytes([0x80 + add, 0x06]), f"VTABZ, left {left}")
            self.assertEqual(m.peek(CV)[0], 9, "VTABZ leaves CV alone")
            # a carriage return through COUT from row 0
            m = activated()
            m.poke(WNDLFT, left)
            r = m.call("COUT", a=0x8D)
            self.assertEqual(r.outcome, RETURNED)
            self.assertEqual(m.peek(BASL, 2), bytes([0x80 + add, 0x04]), f"return, left {left}")
            self.assertEqual((m.peek(CH)[0], m.peek(CV)[0], m.peek(COL80)[0]), (0, 1, 0), f"return, left {left}")

    def test_basl_with_40_columns_is_the_row_plus_the_left_edge(self):
        # as before (basic.corpus.014 answer 3): the display decides
        m = activated(b"")
        out(m, b"\x11")                                             # ctrl-Q: 40 columns, the firmware on
        self.assertFalse(m.bus.sw.col80)
        m.poke(WNDLFT, 21)
        m.poke(CV, 5)
        self.assertEqual(m.call("VTAB").outcome, RETURNED)
        self.assertEqual(m.peek(BASL, 2), bytes([0x80 + 21, 0x06]))

    def test_home_clears_the_window_and_no_more(self):
        for left in (20, 21):
            m = lettered(left, width=40, top=2, bottom=10, cv=5, ch=3)
            self.assertEqual(m.call("HOME", trampoline=0x0300).outcome, RETURNED)
            self.assertEqual(blank(m), {r: span(left, left + 39) for r in range(2, 10)}, left)
            self.assertEqual((m.peek(CH)[0], m.peek(CV)[0]), (0, 2))
            self.assertEqual(m.peek(BASL, 2), bytes([0x0A, 0x05]))  # row 2 is $0500

    def test_clreol_clears_from_the_cursor_to_the_windows_end(self):
        for left in (20, 21):
            # as VTAB 6: HTAB 5 leaves it: CV 5, CH 4, $057B 0
            m = lettered(left, width=40, top=2, bottom=10, cv=5, ch=4)
            self.assertEqual(m.call("CLREOL", trampoline=0x0300).outcome, RETURNED)
            self.assertEqual(blank(m), {5: span(left + 4, left + 39)}, left)
            self.assertEqual((m.peek(CH)[0], m.peek(COL80)[0]), (4, 4), "$057B takes CH's value")

    def scrolled(self, left, width=40):
        m = lettered(left, width=width, top=2, bottom=10, cv=5)
        self.assertEqual(m.call("SCROLL", trampoline=0x0300).outcome, RETURNED)
        for r, row in enumerate(cells(m)):
            inside = row[left:left + width]
            self.assertEqual(row[:left] + row[left + width:], [0xC1 + r] * (80 - width), (left, r))
            want = 0xC1 + r + 1 if 2 <= r <= 8 else 0xA0 if r == 9 else 0xC1 + r
            self.assertEqual(inside, [want] * width, (left, r))

    def test_scroll_moves_the_window_and_no_more(self):
        self.scrolled(20)

    def test_scroll_with_an_odd_width(self):
        # not measured: the answer's rule (the window is columns WNDLFT to
        # WNDLFT + WNDWDTH - 1) for widths the lab did not scroll
        self.scrolled(20, 39)
        self.scrolled(0, 1)

    @unittest.expectedFailure
    def test_scroll_from_an_odd_left_edge(self):
        # NOT MET, for room (COPYROW, text40.s): the reference moves columns
        # 21 to 60; OpenII moves 20 to 59 and blanks the bottom row in 21 to
        # 60.  About 20 bytes of the Monitor's region, which has them only
        # in pieces.
        self.scrolled(21)

    def test_the_count_is_from_the_left_edge(self):
        s = Session()
        s.type("PR#3")
        s.type('HOME: POKE 32,21: PRINT: PRINT "AB";: POKE 768,PEEK(36): POKE 769,PEEK(1403)')
        self.assertEqual(find(s.m, "AB"), (1, 21))
        self.assertEqual(s.m.peek(0x0300, 2), bytes([0x00, 0x02]))
        # without the PRINT that moves to a new row: the row's address is
        # still the old one, and the odd edge already shifts the cell by one
        s = Session()
        s.type("PR#3")
        s.type('HOME: POKE 32,21: PRINT "AB";: POKE 768,PEEK(36): POKE 769,PEEK(1403)')
        self.assertEqual(find(s.m, "AB"), (0, 1))
        self.assertEqual(s.m.peek(0x0300, 2), bytes([0x00, 0x02]))

    def test_the_count_with_40_columns(self):
        for line, where in (('HOME: POKE 32,21: POKE 33,19: PRINT: PRINT "AB";', (1, 21)),
                            ('HOME: POKE 32,21: POKE 33,19: PRINT "AB";', (0, 0))):
            s = Session()
            s.type(line + ": POKE 768,PEEK(36)")
            scr = s.m.bus.text_lines(cols80=False)
            self.assertEqual(scr[where[0]][where[1]:where[1] + 2], "AB", line)
            self.assertEqual(s.m.peek(0x0300)[0], 2, line)

    def test_with_40_columns_the_clears_leave_the_holes_alone(self):
        # CH is the column and nothing else is: $057B belongs to the
        # 80-column firmware, which may never have been started
        from .test_firmware import text_machine
        for entry in ("CLREOL", "CLREOP", "HOME"):
            m = text_machine(ch=7, cv=3)
            m.poke(0x047B, 0x55)                         # not CH
            m.poke(0x057B, 0x66)
            m.poke(0x05FB, 0x77)                         # not CV
            self.assertEqual(m.call(entry, trampoline=0x0300).outcome, RETURNED, entry)
            self.assertEqual(tuple(m.peek(a)[0] for a in (0x047B, 0x057B, 0x05FB)), (0x55, 0x66, 0x77), entry)

    def test_ch_is_taken_up_by_the_next_character(self):
        read = ": POKE 768,PEEK(36): POKE 769,PEEK(1403)"
        for line, want, q in (("HOME: HTAB 5", (4, 0), None), ("HOME: HTAB 5: CALL -868", (4, 4), None),
                              ('HOME: HTAB 5: PRINT "Q";', (0, 5), 4), ('HOME: POKE 36,9: PRINT "Q";', (0, 10), 9)):
            s = Session()
            s.type("PR#3")
            s.type(line + read)
            self.assertEqual(tuple(s.m.peek(0x0300, 2)), want, line)
            if q is not None:
                self.assertEqual(find(s.m, "Q"), (0, q), line)


class TestPastColumn79(unittest.TestCase):
    """Answer 4: a window that ends beyond column 79 is not cut off: the
    routines go on into the memory after the row, which is the row eight
    further down, and after the last eight rows the screen holes."""

    def test_home_goes_on_into_the_rows_eight_further_down(self):
        for left in (20, 21):
            m = lettered(left, width=80, top=2, bottom=10, cv=5)
            self.assertEqual(m.call("HOME", trampoline=0x0300).outcome, RETURNED)
            want = {r: span(left, 79) for r in range(2, 10)}
            want.update({r: span(0, left - 1) for r in range(10, 18)})
            self.assertEqual(blank(m), want, left)

    def test_clreol_goes_on_into_the_row_eight_further_down(self):
        for left in (20, 21):
            m = lettered(left, width=80, top=2, bottom=10, cv=5, ch=4)
            self.assertEqual(m.call("CLREOL", trampoline=0x0300).outcome, RETURNED)
            self.assertEqual(blank(m), {5: span(left + 4, 79), 13: span(0, left - 1)}, left)

    def scrolled(self, left):
        m = lettered(left, width=80, top=2, bottom=10, cv=5)
        self.assertEqual(m.call("SCROLL", trampoline=0x0300).outcome, RETURNED)
        for r, row in enumerate(cells(m)):
            same = 0xC1 + r
            if 2 <= r <= 9:
                want = [same] * left + [0xA0 if r == 9 else same + 1] * (80 - left)
            elif 10 <= r <= 17:
                want = [0xA0 if r == 17 else same + 1] * left + [same] * (80 - left)
            else:
                want = [same] * 80
            self.assertEqual(row, want, (left, r))

    def test_scroll_moves_both_pieces(self):
        self.scrolled(20)

    @unittest.expectedFailure
    def test_scroll_past_column_79_from_an_odd_left_edge(self):
        self.scrolled(21)                                           # NOT MET: as TestLeftEdge's

    HOLES = [base + 0x78 + i for base in range(0x0400, 0x0800, 0x80) for i in range(8)]

    def full_height_home(self, left):
        m = lettered(left, width=80)
        for bank in (m.bus.main, m.bus.aux):
            for a in self.HOLES:
                bank[a] = 0x11
        m.poke(0x0800, [0x11, 0x11])
        self.assertEqual(m.call("HOME", trampoline=0x0300).outcome, RETURNED)
        return m

    def test_a_full_height_home_reaches_the_screen_holes(self):
        for left in (20, 21):
            m = self.full_height_home(left)
            # every screen hole of both banks, and the two bytes after the page
            self.assertEqual({a for a in self.HOLES if m.bus.main[a] != 0xA0} - {0x05FB}, set(), left)
            self.assertEqual({a for a in self.HOLES if m.bus.aux[a] != 0xA0}, set(), left)
            self.assertEqual(m.peek(0x0800, 2), bytes([0xA0, 0xA0]))
            self.assertEqual(m.peek(COL80)[0], 0xA0)
            # rows 8 to 23 whole, and the first 4 (or 5) columns of rows 1 to 7
            want = {r: span(left, 79) for r in range(0, 8)}
            want.update({r: span(0, 79) for r in range(8, 24)})
            for r in range(1, 8):
                want[r] = span(0, 3 + (left & 1)) + want[r]
            self.assertEqual(blank(m), want, left)

    @unittest.expectedFailure
    def test_what_that_home_leaves_in_ch_and_05fb(self):
        # NOT MET: the reference leaves CH $A0 (what the clear put in $057B)
        # and writes $05FB after the clear ($00).  OpenII's HOME sets CH 0
        # before the clear and does not write $05FB.
        m = self.full_height_home(20)
        self.assertEqual((m.peek(CH)[0], m.bus.main[0x05FB]), (0xA0, 0x00))

    def test_a_window_that_ends_at_column_79_does_none_of_it(self):
        m = lettered(21, width=59)
        before = bytes(m.bus.main[0x0478:0x0480]), bytes(m.peek(0x0800, 2))
        self.assertEqual(m.call("HOME", trampoline=0x0300).outcome, RETURNED)
        self.assertEqual(blank(m), {r: span(21, 79) for r in range(24)})
        self.assertEqual((bytes(m.bus.main[0x0478:0x0480]), bytes(m.peek(0x0800, 2))), before)


class TestRowHole(unittest.TestCase):
    """$05FB after the Monitor's routines called directly with the firmware
    on (text80.window.002 answer 6): HOME, CLREOP, CLREOL and SCROLL leave
    it equal to CV; LF, $FC22 and VTAB leave it alone."""

    LINE = ('VTAB 12: PRINT "ABC";: POKE 1531,99: {}: POKE 768,PEEK(1531): POKE 769,PEEK(1403): '
            'POKE 770,PEEK(36): POKE 771,PEEK(37)')

    def after(self, call):
        s = Session()
        s.type("PR#3")
        s.type(self.LINE.format(call))
        return tuple(s.m.peek(0x0300, 4))

    def test_the_clears_set_it(self):
        for call, want in (("CALL -936", (0, 0, 0, 0)), ("CALL -958", (11, 3, 0, 11)),
                           ("CALL -868", (11, 3, 0, 11))):
            self.assertEqual(self.after(call), want, call)

    def test_the_others_leave_it(self):
        for call, want in (("CALL -922", (99, 3, 0, 12)), ("CALL -990", (99, 3, 0, 11)),
                           ("VTAB 5", (99, 3, 0, 4))):
            self.assertEqual(self.after(call), want, call)

    @unittest.expectedFailure
    def test_scroll_sets_it(self):
        # NOT MET, for room: the 10 bytes it takes do not fit the Monitor's
        # region (its free bytes are in pieces of 1 to 4)
        self.assertEqual(self.after("CALL -912"), (11, 3, 0, 11))


class TestFewRows(unittest.TestCase):
    """A window of fewer than two rows has nothing to move: its row is
    blanked and $2A-$2B is that row's address (text80.window.002 answer 7)."""

    def scrolled(self, top, bottom):
        from .test_firmware import text_machine
        m = text_machine(top=top, bottom=bottom, cv=top)
        for r in range(24):
            m.poke(row_base(r), [0xC1 + r] * 40)
        m.poke(0x2A, [0x34, 0x12])
        self.assertEqual(m.call("SCROLL", trampoline=0x0300).outcome, RETURNED)
        return m, [bytes(m.peek(row_base(r), 40)) for r in range(24)]

    def test_one_row(self):
        m, rows = self.scrolled(23, 24)                 # answer 7: $D0 $07, row 23 blanked
        self.assertEqual(tuple(m.peek(0x2A, 2)), (0xD0, 0x07))
        self.assertEqual(rows[23], b"\xA0" * 40)
        self.assertEqual(rows[:23], [bytes([0xC1 + r]) * 40 for r in range(23)])

    def test_top_and_bottom_the_same(self):
        m, rows = self.scrolled(10, 10)                 # answer 7: row 10 blanked, $28 $05
        self.assertEqual(tuple(m.peek(0x2A, 2)), (0x28, 0x05))
        self.assertEqual(rows[10], b"\xA0" * 40)
        self.assertEqual(rows[:10] + rows[11:], [bytes([0xC1 + r]) * 40 for r in range(24) if r != 10])

    def test_two_rows_move_one_and_2a_2b_is_the_bottom_row(self):
        m, rows = self.scrolled(22, 24)
        self.assertEqual(m.peek(0x2A)[0] | m.peek(0x2B)[0] << 8, row_base(23))
        self.assertEqual(rows[22:], [bytes([0xC1 + 23]) * 40, b"\xA0" * 40])
        self.assertEqual(rows[:22], [bytes([0xC1 + r]) * 40 for r in range(22)])


class TestCost(unittest.TestCase):
    """The 40-column display pays for the test of the display switch in the
    row address: ten cycles a row.  A tripwire, not a contract: the bounds
    are this build's figures and a little."""

    def test_a_40_column_clear_and_scroll(self):
        from .test_firmware import text_machine
        m = text_machine()
        home = m.call("HOME", trampoline=0x0300).cycles
        m = text_machine(cv=23)
        scroll = m.call("COUT1", a=0x8D, trampoline=0x0300).cycles
        # 19,059 and 18,594.  With the clear's loop across a page boundary,
        # where the packer once put it, the clear takes 20,096: a branch
        # that crosses a page costs a cycle more, 960 times here.  A scroll
        # that works out two row addresses a row takes 20,641.
        self.assertLess(home, 19_300)
        self.assertLess(scroll, 18_800)


if __name__ == "__main__":
    unittest.main()
