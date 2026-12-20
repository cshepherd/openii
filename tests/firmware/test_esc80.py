"""Escape mode with the 80-column firmware on, wherever the hooks point
(text80.esc.hooked.001), the change from 40 columns back to 80
(text80.width.002), and leaving the firmware: with PR#0 (text80.window.002
answers 1 to 3), ESC ctrl-Q and ctrl-U (text80.quit.001), and the column
when the firmware is on and the display is not 80 columns, or the firmware
was never started and $04FB says it was (text80.column.001).  The first two
were measured on the reference for GitHub issue 3: with a DOS loaded, or
the hooks pointing at jumps in RAM, escape mode did nothing and CHR$(18)
cleared the screen.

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


def main_cell(m, col: int) -> int:
    """Main memory's cell in column col of the cursor's row: a 40-column display's."""
    return m.bus.main[row_base(m.peek(CV)[0]) + col]


def column_bytes(m) -> tuple[int, int, int]:
    """CH, $057B, $047B."""
    return m.peek(CH)[0], m.peek(COL80)[0], m.peek(0x047B)[0]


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
                self.assertEqual((at(s.m), s.m.peek(M80)[0]), ((x + dx, y + dy), 0x09), key)
                if key != b"J":             # (J: over the ']', TestOpeniisOwn)
                    self.assertEqual(under(s.m), INVERSE_SPACE, key)

    def test_a_b_c_d_move_once(self):
        for _, start in self.each():
            for key, (dx, dy) in {b"A": (1, 0), b"B": (-1, 0), b"C": (0, 1), b"D": (0, -1)}.items():
                s = start()
                x, y = at(s.m)
                press(s, ESC + key)
                self.assertEqual(at(s.m), (x + dx, y + dy), key)
                if key != b"B":             # (B: over the ']', TestOpeniisOwn)
                    self.assertEqual(under(s.m), INVERSE_SPACE, key)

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

    def test_ch_reads_0_while_it_waits_but_after_esc_8(self):
        # answer 2: "from the prompt at CH 0, $057B 1"; the moves change
        # $057B and CH stays 0; ESC 8 leaves CH 1 and $057B 1
        for _, start in self.each():
            s = start()
            self.assertEqual((s.m.peek(CH)[0], at(s.m)[0]), (0, 1))
            press(s, ESC)
            self.assertEqual((s.m.peek(CH)[0], at(s.m)[0]), (0, 1))
            for key, x in ((b"J", 0), (b"K", 2), (b"I", 1), (b"M", 1), (b"A", 2), (b"B", 0), (b"C", 1), (b"D", 1),
                           (b"E", 1), (b"F", 1), (b"@", 0), (b"K ", 2)):
                s = press(start(), ESC + key)
                self.assertEqual((s.m.peek(CH)[0], at(s.m)[0]), (0, x), key)
            s = press(start(), ESC + b"8")
            self.assertEqual((s.m.peek(CH)[0], at(s.m)[0]), (1, 1))
            press(s, b"X")                      # and the next character goes where the cursor is
            self.assertEqual((rows(s.m, True)[at(s.m)[1]], s.m.peek(CH)[0], at(s.m)[0]), ("]X", 0, 2))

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
    output left with the firmware, escape mode is the Monitor's own.  (Its
    cursor, and $057B after each key, are in TestTheMonitorsKeyInputIn80Columns.)"""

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


class TestTheMonitorsKeyInputIn80Columns(unittest.TestCase):
    """text80.quit.001 answer 6: the Monitor's keyboard input ($FD1B) as the
    input hook with 80 columns on.  Its cursor is in the 80-column cursor's
    cell, steady; escape mode is the Monitor's own, whose moves go by CH,
    which reads 0 after every key: left goes to column 79 of the row above,
    right to column 1."""

    def start(self) -> Session:
        s = wide(MONITOR_INPUT)
        self.assertEqual((s.m.peek(CH)[0], at(s.m), s.m.peek(M80)[0], hooks(s.m)[4:]), (0, (1, 3), 0x01, "1bfd"))
        return s

    def test_the_cursor_is_in_the_80_column_cell_and_steady(self):
        s = self.start()
        self.assertEqual(s.m.bus.main[0x0580], INVERSE_SPACE)        # row 3, column 1
        text = bytes(s.m.bus.main[0x0400:0x0800]), bytes(s.m.bus.aux[0x0400:0x0800])
        for _ in range(40):                                          # two seconds
            s.m.run(50_000, stop_when_waiting=False)
            self.assertEqual((bytes(s.m.bus.main[0x0400:0x0800]), bytes(s.m.bus.aux[0x0400:0x0800])), text)
        self.assertEqual(text[1][0x0580 - 0x0400], 0xDD)             # column 0, the prompt, untouched

    def test_ch_057b_and_cv_after_each_key(self):
        for key, want in {b"I": (0, 1, 2), b"J": (0x4F, 0x4F, 2), b"K": (1, 1, 3), b"M": (0, 1, 4),
                          b"A": (1, 1, 3), b"B": (0x4F, 0x4F, 2), b"C": (0, 1, 4), b"D": (0, 1, 2),
                          b"E": (0, 1, 3), b"F": (0, 1, 3), b"@": (0, 0, 0)}.items():
            s = press(self.start(), ESC + key)
            self.assertEqual((s.m.peek(CH)[0],) + at(s.m), want, key)
            self.assertEqual((under(s.m), s.m.peek(M80)[0]), (INVERSE_SPACE, 0x01), key)
            self.assertNotIn(0xFF, cells(s.m, True), key)            # no 40-column cursor anywhere

    def test_the_cursors_cell_moves_with_them(self):
        for key in (b"J", b"B"):
            s = press(self.start(), ESC + key)
            self.assertEqual((s.m.bus.main[0x0527], s.m.bus.main[0x0580]), (INVERSE_SPACE, 0xA0), key)   # row 2, column 79
        s = press(self.start(), ESC + b"@")
        self.assertEqual(s.m.bus.aux[0x0400], INVERSE_SPACE)                                            # row 0, column 0
        self.assertEqual(set(cells(s.m, True)[1:]), {0xA0})

    def test_a_key_after_esc_j_is_not_entered(self):
        s = press(self.start(), ESC + b"JX")
        self.assertNotIn(0xD8, cells(s.m, True))
        self.assertEqual(((s.m.peek(CH)[0],) + at(s.m), s.m.bus.main[0x0527]), ((0, 0x4F, 2), INVERSE_SPACE))

    def test_esc_shows_no_plus(self):
        s = press(self.start(), ESC)
        self.assertEqual((under(s.m), s.m.peek(M80)[0]), (INVERSE_SPACE, 0x01))


class TestEscEAndEscF(unittest.TestCase):
    """The manual's two clears (TRM87, the escape codes): ESC E from the
    cursor to the end of its line, ESC F from the cursor to the end of the
    window.  The Monitor's own escape mode in 40 columns and the firmware's
    in 80: one table serves both."""

    TEXT = 'PRINT "ABCDEF": PRINT "GHIJKL"'

    def over_the_b(self, start):
        s = start()
        wide_ = display(s.m)[0] == 0x50
        up = s.m.peek(CV)[0] - rows(s.m, wide_).index("ABCDEF")
        press(s, ESC + b"I" * up)                 # I stays in escape mode: column 1 of that row
        return s, wide_, s.m.peek(CV)[0]

    def test_e_clears_the_line_and_f_the_rows_below_too(self):
        for name, start in (("40 columns", lambda: prompt(self.TEXT)), ("80 columns", lambda: wide(self.TEXT))):
            with self.subTest(name):
                s, w, y = self.over_the_b(start)
                press(s, b"E")
                r = rows(s.m, w)
                self.assertEqual((r[y][:1], "B" in r[y], r[y + 1], [x for x in r[y + 2:] if x.strip()]),
                                 ("A", False, "GHIJKL", ["]"]))
                s, w, y = self.over_the_b(start)
                press(s, b"F")
                r = rows(s.m, w)
                self.assertEqual((r[y][:1], "B" in r[y], [x for x in r[y + 1:] if x.strip()]), ("A", False, []))


class TestEscCtrlQWithBit7Set(unittest.TestCase):
    """text80.quit.001 answer 5: $04FB poked to $FF (or $F7) with 80 columns
    on.  The next prompt reads $FF and the input hook is the Monitor's; the
    firmware's escape mode still answers, and of its own codes only ESC
    ctrl-Q does anything: $04FB becomes $F7 and a backslash is left in the
    cursor's cell.  After that escape mode is the Monitor's own."""

    def each(self):
        for poke in (255, 247):
            with self.subTest(poke=poke):
                yield lambda poke=poke: wide(f"POKE 1275,{poke}")

    def test_04fb_stays_ff_after_every_other_key(self):
        for start in self.each():
            s = start()
            y = s.m.peek(CV)[0]
            self.assertEqual((s.m.peek(M80)[0], hooks(s.m), s.m.peek(CH)[0], at(s.m)), (0xFF, "07c31bfd", 0, (1, y)))
            for key, ch, x in ((b"4", 0, 1), (b"8", 1, 1), (b"A", 0, 2), (b"E", 0, 1), (b"\x04", 0, 1),
                               (b"J ", 0, 0), (b"X", 0, 1)):
                s = press(start(), ESC + key)
                self.assertEqual((s.m.peek(M80)[0], display(s.m), s.m.peek(CH)[0], at(s.m)),
                                 (0xFF, (0x50, True, True), ch, (x, y)), key)

    def test_esc_ctrl_q_leaves_f7_and_a_backslash_under_the_cursor(self):
        for start in self.each():
            s = start()
            y, was = s.m.peek(CV)[0], hooks(s.m)
            cell = row_base(y)                                        # column 1 of the prompt row: main memory
            press(s, ESC + b"\x11")
            self.assertEqual((s.m.peek(M80)[0], display(s.m), hooks(s.m)), (0xF7, (0x50, True, True), was))
            self.assertEqual((s.m.peek(CH)[0], at(s.m)), (0, (1, y)))
            self.assertEqual((s.m.bus.aux[cell], s.m.bus.main[cell]), (0xDD, 0x1C))   # ']', an inverse backslash
            for _ in range(40):                                       # it does not change while waiting
                s.m.run(50_000, stop_when_waiting=False)
                self.assertEqual(s.m.bus.main[cell], 0x1C)

    def test_then_escape_mode_is_the_monitors(self):
        for start in self.each():
            s = start()
            y = s.m.peek(CV)[0]
            cell = row_base(y)
            press(s, ESC + b"\x11")
            press(s, ESC)                                             # no '+': the same cell keeps $1C
            self.assertNotIn(PLUS, cells(s.m, True))
            self.assertEqual((s.m.bus.main[cell], s.m.peek(M80)[0]), (0x1C, 0xF7))
            press(s, b"J")                                            # CH and $057B to $4F on the row above
            self.assertEqual(((s.m.peek(CH)[0],) + at(s.m), s.m.peek(M80)[0]), ((0x4F, 0x4F, y - 1), 0xF7))
            self.assertEqual((s.m.bus.main[row_base(y - 1) + 39], s.m.bus.main[cell]), (INVERSE_SPACE, BACKSLASH))
            press(s, b" ")
            self.assertEqual((s.m.peek(M80)[0], s.m.bus.main[cell]), (0xF7, BACKSLASH))

    def test_poked_to_81(self):
        # text80.esc.hooked.001 answer 4: $89 at the prompt, $81 after ESC ctrl-Q
        s = wide("POKE 1275,129")
        self.assertEqual(s.m.peek(M80)[0], 0x89)
        press(s, ESC + b"\x11")
        self.assertEqual((s.m.peek(M80)[0], display(s.m)), (0x81, (0x50, True, True)))


class TestTheModeByteFromOutside(unittest.TestCase):
    """Answer 4: what $04FB and the 80-column switch change.  (The input
    hook's way back to the Monitor's is in TestPr0LeavesTheFirmware; ESC
    ctrl-Q with bit 7 set is in TestEscCtrlQWithBit7Set.)"""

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


class TestTheColumnOnA40ColumnDisplay(unittest.TestCase):
    """text80.column.001 answers 1 and 2: the firmware on and the display at
    40 columns, switched off from outside (POKE 49164,0: WNDWDTH stays $50
    and 80STORE on) or by the firmware's own ESC 4.  Escape moves change
    $057B and leave CH and $047B; the '+', the cursor and the next character
    go to $057B's column, in main memory; CH follows afterwards."""

    STARTS = (
        # how, the prompt's row, $047B at that prompt
        ("POKE 49164,0", lambda: wide("POKE 49164,0"), 3, 1),
        ("ESC 4", lambda: press(wide(), ESC + b"4"), 1, 0),
    )

    def test_the_prompt(self):
        for how, start, row, seen in self.STARTS:
            with self.subTest(display=how):
                s = start()
                self.assertEqual((s.m.peek(CV)[0], column_bytes(s.m), s.m.peek(M80)[0], s.m.bus.sw.col80),
                                 (row, (1, 1, seen), 0x09, False))
                self.assertEqual(main_cell(s.m, 1), INVERSE_SPACE)
        s = wide("POKE 49164,0")                 # answer 1: the ']' in main memory, auxiliary memory blank
        self.assertEqual((main_cell(s.m, 0), bytes(s.m.bus.aux[row_base(3):row_base(3) + 40])), (0xDD, b"\xa0" * 40))

    def test_esc_j_then_a_character(self):
        for how, start, _, seen in self.STARTS:
            with self.subTest(display=how):
                s = press(start(), ESC + b"J")
                self.assertEqual((column_bytes(s.m), main_cell(s.m, 0)), ((1, 0, seen), PLUS))
                press(s, b" ")                   # escape mode ends: the cursor is the ']' in inverse
                self.assertEqual((s.m.peek(CH)[0], s.m.peek(COL80)[0], main_cell(s.m, 0)), (1, 0, 0x1D))
                press(s, b"X")                   # the X takes the ']''s cell; the cursor is at column 1
                self.assertEqual((column_bytes(s.m), main_cell(s.m, 0), main_cell(s.m, 1)),
                                 ((1, 1, 1), 0xD8, INVERSE_SPACE))

    def test_esc_k_then_a_character(self):
        for how, start, _, seen in self.STARTS:
            with self.subTest(display=how):
                s = press(start(), ESC + b"K")
                self.assertEqual((column_bytes(s.m), main_cell(s.m, 2)), ((1, 2, seen), PLUS))
                press(s, b" ")
                self.assertEqual((s.m.peek(CH)[0], s.m.peek(COL80)[0], main_cell(s.m, 2)), (1, 2, INVERSE_SPACE))
                press(s, b"X")
                self.assertEqual((column_bytes(s.m), main_cell(s.m, 2), main_cell(s.m, 3)),
                                 ((3, 3, 3), 0xD8, INVERSE_SPACE))

    def test_typing_with_no_escape(self):
        # answer 1: A to column 1, B to column 2, the three bytes alike after each
        s = press(wide("POKE 49164,0"), b"A")
        self.assertEqual((main_cell(s.m, 1), column_bytes(s.m)), (0xC1, (2, 2, 2)))
        press(s, b"B")
        self.assertEqual((main_cell(s.m, 2), column_bytes(s.m)), (0xC2, (3, 3, 3)))

    def test_auxiliary_memory_and_04fb_stay(self):
        # answer 1: auxiliary memory of the row stays blank throughout, $04FB $09
        s = wide("POKE 49164,0")
        for keys in (ESC + b"J", b" ", b"X", ESC + b"K", b" ", b"X", b"AB"):
            press(s, keys)
            self.assertEqual((bytes(s.m.bus.aux[row_base(3):row_base(3) + 40]), s.m.peek(M80)[0]),
                             (b"\xa0" * 40, 0x09), keys)

    def test_the_contracts_lines(self):
        # ESC J, Return (the Return ends escape mode and is not entered)
        s = press(wide("POKE 49164,0"), ESC + b"J\r")
        self.assertEqual((s.m.peek(CH)[0], s.m.peek(COL80)[0], s.m.peek(M80)[0], main_cell(s.m, 0)),
                         (1, 0, 0x09, 0x1D))


class TestTheHolesWhileTheMonitorWaits(unittest.TestCase):
    """text80.column.001 answer 3: the firmware never started (40 columns
    from a cold start, the Monitor's hooks) and $04FB poked.  For some values
    the Monitor's key wait writes the cursor's column and row to $057B and
    $05FB; the output never does, and $047B is never written."""

    WRITTEN = (0x00, 0x01, 0x08, 0x09, 0x20)
    NOT_WRITTEN = (0x02, 0x04, 0x10, 0x3F, 0x40, 0x7F, 0x80, 0xF7, 0xFE, 0xFF)
    LINE = 'PRINT "AB";: POKE 768,PEEK(1403): POKE 769,PEEK(1531): POKE 770,PEEK(1147): POKE 771,PEEK(36)'

    def setUp(self):
        self.cold = holes(prompt().m)            # $047B, $04FB, $057B, $05FB after a cold start
        self.assertEqual(self.cold[1], 0xFF)

    def test_written_while_the_prompt_waits(self):
        # (a), (e): CH 1, CV 4, $057B 1, $05FB 4, the Monitor's hooks; $047B as it was
        for v in self.WRITTEN:
            s = prompt(f"POKE 1275,{v}")
            self.assertEqual(((s.m.peek(CH)[0], s.m.peek(CV)[0]), holes(s.m), hooks(s.m)),
                             ((1, 4), (self.cold[0], v, 1, 4), monitors_hooks(s.m)), v)

    def test_not_written_for_the_other_values(self):
        # (e): a plain cold start ($04FB $FF): not at the prompt, not after A,
        # and $057B is still as it was after ESC K (CH 2)
        s = prompt("A=1")
        self.assertEqual(holes(s.m), self.cold)
        press(s, b"A")
        self.assertEqual((s.m.peek(CH)[0], holes(s.m)), (2, self.cold))
        s = press(prompt("A=1"), ESC + b"K")
        self.assertEqual((s.m.peek(CH)[0], holes(s.m)), (2, self.cold))
        # and ten values poked
        for v in self.NOT_WRITTEN:
            s = prompt(f"POKE 1275,{v}")
            self.assertEqual(holes(s.m), (self.cold[0], v) + self.cold[2:], v)
            press(s, b"A")
            self.assertEqual((s.m.peek(CH)[0], holes(s.m)), (2, (self.cold[0], v) + self.cold[2:]), v)

    def test_the_cursor_is_the_monitors(self):
        # (a): row 4, column 1 alternates between $FF and the space under it; (d): no '+' after ESC
        s = prompt("POKE 1275,0")
        for keys in (b"", ESC):
            press(s, keys)
            seen = set()
            for _ in range(60):
                s.m.run(50_000, stop_when_waiting=False)
                seen.add(s.m.bus.main[row_base(4) + 1])
            self.assertEqual((seen, s.m.peek(M80)[0]), ({0xFF, 0xA0}, 0x00), keys)
        press(s, b"K")                           # (d): then K: CH 2 and $057B 2
        self.assertEqual((s.m.peek(CH)[0], s.m.peek(COL80)[0]), (2, 2))

    def test_the_output_does_not_write_them(self):
        # (b): inside the line they still hold where the cursor was when
        # Return was typed (column 14, row 6); CH is 2 after AB; 1 and 8 at
        # the next prompt
        for v in (0, 1, 8):
            s = prompt(f"POKE 1275,{v}", self.LINE)
            self.assertEqual(tuple(s.m.peek(0x0300, 4)), (0x0E, 0x06, self.cold[0], 0x02), v)
            self.assertEqual(((s.m.peek(CH)[0], s.m.peek(CV)[0]), holes(s.m)[2:]), ((1, 8), (1, 8)), v)

    def test_after_a_key(self):
        # (c): A typed at the prompt: CH 2, $057B 2, $05FB 4, $047B as it was
        for v in (0, 1, 8):
            s = press(prompt(f"POKE 1275,{v}"), b"A")
            self.assertEqual((s.m.peek(CH)[0], holes(s.m)), (2, (self.cold[0], v, 2, 4)), v)

    def test_esc_at_the_monitor_is_the_monitors_with_04fb_poked(self):
        # open.differences.003 answer 2: at the Monitor's prompt after
        # 4FB:08, 4FB:09 or 4FB:3F (prompt on row 6, CH 1): ESC shows no '+'
        # and changes nothing; K moves the cursor to column 2 and stays;
        # $057B follows with $08 and $09 and is left with $3F; a space
        # changes nothing; $04FB stays as poked throughout
        for v in (0x08, 0x09, 0x3F):
            with self.subTest(v=hex(v)):
                s = prompt("CALL -151", f"4FB:{v:X}")
                cv = s.m.peek(CV)[0]
                col80 = 1 if v != 0x3F else holes(s.m)[2]
                self.assertEqual((s.m.peek(CH)[0], holes(s.m)[1:3]), (1, (v, col80)))
                press(s, ESC)
                seen = set()
                for _ in range(60):
                    s.m.run(50_000, stop_when_waiting=False)
                    seen.add(s.m.bus.main[row_base(cv) + 1])
                self.assertEqual(seen, {0xFF, 0xA0}, "the Monitor's cursor, no '+'")
                self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0], s.m.peek(M80)[0]), (1, cv, v))
                press(s, b"K")
                self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0], holes(s.m)[1:3]),
                                 (2, cv, (v, 2 if v != 0x3F else col80)))
                press(s, b" ")
                self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0], s.m.peek(M80)[0]), (2, cv, v))

    @openii_only("which bits of $04FB stop the two writes (7, 6, 4, 2, 1) is OpenII's reading of the fifteen "
                 "values measured (text80.column.001 answer 3)")
    def test_other_values_by_the_five_bits(self):
        for v, written in ((0x21, True), (0x28, True), (0x29, True), (0x06, False), (0x12, False), (0x50, False)):
            got = holes(prompt(f"POKE 1275,{v}").m)[2:]
            self.assertEqual(got, (1, 4) if written else self.cold[2:], v)


class TestCout1UnderTheFirmware(unittest.TestCase):
    """open.differences.003 answer 3: $FDF0 called from a program with the
    firmware on (PR#3; HOME:VTAB 6, then HTAB 11 or 80), A = $C1 and then
    $8D: the text-page writes in order, and the soft switches of the
    character's call."""

    PROGRAM = 0x0800
    MAIN, AUX = "main", "aux"

    def run_calls(self, htab: int) -> list[list[tuple]]:
        """For each call, in order: its writes to $0400-$07FF as ("W",
        address, memory, value) and its accesses to $C000-$C0FF as ("r" or
        "w", address)."""
        s = wide()
        m = s.m
        chars = (0xC1, 0x8D)
        code = []
        for c in chars:
            code += [0xA9, c, 0x20, 0xF0, 0xFD]          # LDA #c, JSR $FDF0
        m.poke(self.PROGRAM, code + [0x60])
        calls: list[list[tuple]] = []
        on = [False]
        bus = m.bus
        read, write = bus.read, bus.write

        def logged_read(addr):
            if on[0] and 0xC000 <= addr < 0xC100:
                calls[-1].append(("r", addr))
            return read(addr)

        def logged_write(addr, v):
            bank = bus._ram_bank(addr, True) if 0x0400 <= addr < 0x0800 else None
            if on[0] and 0xC000 <= addr < 0xC100:
                calls[-1].append(("w", addr))
            write(addr, v)
            if on[0] and bank is not None:
                calls[-1].append(("W", addr, self.AUX if bank is bus.aux else self.MAIN, v))
        bus.read, bus.write = logged_read, logged_write

        def start(mm, c):
            calls.append([])
            on[0] = True

        def end(mm, c):
            on[0] = False
        for i in range(len(chars)):
            m.hook(self.PROGRAM + 2 + 5 * i, start)
        m.hook(self.PROGRAM + 5 * len(chars), end)
        try:
            s.type(f"HOME:VTAB 6:HTAB {htab}:CALL {self.PROGRAM}")
        finally:
            bus.read, bus.write = read, write
        self.assertEqual(len(calls), len(chars))
        return calls

    @staticmethod
    def writes(log: list[tuple]) -> list[tuple]:
        return [e[1:] for e in log if e[0] == "W"]

    def test_writes_at_column_10(self):
        a, cr = self.run_calls(11)
        M, X = self.MAIN, self.AUX
        self.assertEqual(self.writes(a), [(0x067B, M, 0xC1), (0x05FB, M, 0x05), (0x057B, M, 0x0A),
                                          (0x0685, X, 0xC1), (0x057B, M, 0x0B), (0x04FB, M, 0x01),
                                          (0x047B, M, 0x00)])
        self.assertEqual(self.writes(cr), [(0x067B, M, 0x8D), (0x05FB, M, 0x05), (0x077B, M, 0x0D),
                                           (0x057B, M, 0x00), (0x05FB, M, 0x06), (0x04FB, M, 0x01),
                                           (0x047B, M, 0x00)])

    def test_writes_at_column_79(self):
        a, cr = self.run_calls(80)
        M = self.MAIN
        self.assertEqual(self.writes(a), [(0x067B, M, 0xC1), (0x05FB, M, 0x05), (0x057B, M, 0x4F),
                                          (0x06A7, M, 0xC1), (0x057B, M, 0x50), (0x057B, M, 0x00),
                                          (0x05FB, M, 0x06), (0x04FB, M, 0x01), (0x047B, M, 0x00)])
        self.assertEqual(self.writes(cr), [(0x067B, M, 0x8D), (0x05FB, M, 0x06), (0x077B, M, 0x0D),
                                           (0x057B, M, 0x00), (0x05FB, M, 0x07), (0x04FB, M, 0x01),
                                           (0x047B, M, 0x00)])

    def test_the_switches_of_a_character(self):
        # the switches in order, the cell's write between $C055 and $C054
        a, _ = self.run_calls(11)
        got = [e if e[0] != "W" else "cell" for e in a if e[0] != "W" or e[1] == 0x0685]
        self.assertEqual(got, [("r", 0xC01F), ("r", 0xC015), ("w", 0xC007), ("r", 0xC01F), ("w", 0xC001),
                               ("r", 0xC055), "cell", ("r", 0xC054), ("r", 0xC01F), ("w", 0xC006)])

    def test_a_return_reads_the_keyboard_once_before_077b(self):
        _, cr = self.run_calls(11)
        keys = [i for i, e in enumerate(cr) if e[:2] == ("r", 0xC000)]
        mark = [i for i, e in enumerate(cr) if e[0] == "W" and e[1] == 0x077B]
        self.assertEqual(len(keys), 1, cr)
        self.assertEqual(len(mark), 1, cr)
        self.assertLess(keys[0], mark[0])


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


# on the same line, after the statement: WNDWDTH, $04FB, $C01F (80COL in bit 7) and $36-$39
INSIDE = (": POKE 768,PEEK(33): POKE 769,PEEK(1275): POKE 770,PEEK(49183): POKE 771,PEEK(54): "
          "POKE 772,PEEK(55): POKE 773,PEEK(56): POKE 774,PEEK(57)")


def inside(m) -> tuple[int, int, bool, str]:
    b = m.peek(0x0300, 7)
    return b[0], b[1], bool(b[2] & 0x80), b[3:].hex()


def holes(m) -> tuple[int, int, int, int]:
    """$047B, $04FB, $057B, $05FB."""
    return tuple(m.peek(a)[0] for a in (0x047B, M80, COL80, ROW80))


def switches(m) -> tuple[bool, bool, bool]:
    return m.bus.sw.col80, m.bus.sw.store80, m.bus.sw.altchar


class TestPr0LeavesTheFirmware(unittest.TestCase):
    """text80.window.002 answers 1 to 3 and text80.quit.001 answer 4: PR#0
    after PR#3.  (IN#0 alone, and PR#0 with the firmware never started, are
    the two classes below.)"""

    def test_inside_the_line_and_at_the_next_prompt(self):
        # answer 1: 40 columns, $04FB $FF and COUT1 before the statement
        # ends; the input hook follows at the next key
        s = prompt("PR#3", "PR#0" + INSIDE)
        self.assertEqual(inside(s.m), (0x28, 0xFF, False, "f0fd05c3"))
        self.assertEqual(s.m.peek(WINDOW, 6).hex(), "002800180104")
        self.assertEqual((s.m.peek(0x28, 2).hex(), hooks(s.m)), ("0006", monitors_hooks(s.m)))
        self.assertEqual((holes(s.m), switches(s.m)), ((0x00, 0xFF, 0x00, 0x03), (False, False, False)))

    def test_the_rows_are_cut_at_40_columns(self):
        # answer 2: main memory rewritten, auxiliary memory left; the prompt
        # two rows below the PR#0 line, the cursor in column 1
        s = prompt("PR#3", f'PRINT "{LONG}"')
        aux = bytes(s.m.bus.aux[0x0400:0x0800])
        s.type("PR#0")
        self.assertEqual(rows(s.m, False)[:8],
                         ["", f']PRINT "{LONG}"'[:40], LONG[:40], "", "]PR#0", "", "]", ""])
        self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0]), (1, 6))
        kept = [r for r in range(24) if r != 4]           # row 4 took the typed PR#0, in 80 columns
        for r in kept:
            b = row_base(r)
            self.assertEqual(bytes(s.m.bus.aux[b:b + 40]), aux[b - 0x0400:b - 0x0400 + 40], r)

    def test_in0_after_it_on_the_same_line(self):
        # answer 3
        s = prompt("PR#3", "PR#0: IN#0" + INSIDE)
        self.assertEqual(inside(s.m), (0x28, 0xFF, False, "f0fd1bfd"))
        self.assertEqual((s.m.peek(WINDOW, 6).hex(), hooks(s.m)), ("002800180104", monitors_hooks(s.m)))
        self.assertEqual((holes(s.m), switches(s.m)), ((0x00, 0xFF, 0x00, 0x03), (False, False, False)))

    def test_from_40_columns_with_the_firmware_on(self):
        # answer 3: PR#3, ESC 4, then PR#0
        s = press(prompt("PR#3"), ESC + b"4")
        self.assertEqual((s.m.peek(WINDOW, 4).hex(), switches(s.m), hooks(s.m), s.m.peek(M80)[0]),
                         ("00280018", (False, False, True), "07c305c3", 0x09))
        s.type("PR#0" + INSIDE)
        self.assertEqual(inside(s.m), (0x28, 0xFF, False, "f0fd05c3"))
        self.assertEqual((s.m.peek(WINDOW, 6).hex(), s.m.peek(0x28, 2).hex(), hooks(s.m)),
                         ("002800180106", "0007", monitors_hooks(s.m)))
        self.assertEqual((holes(s.m), switches(s.m)), ((0x00, 0xFF, 0x00, 0x05), (False, False, False)))

    def test_with_the_hooks_in_ram(self):
        # text80.quit.001 answer 4(a): the same; inside the line the input
        # hook is still the one in RAM, at the next prompt the Monitor's
        read = (": POKE 800,PEEK(33): POKE 801,PEEK(1275): POKE 802,PEEK(49183): POKE 803,PEEK(54): "
                "POKE 804,PEEK(55): POKE 805,PEEK(56): POKE 806,PEEK(57)")           # clear of the jumps at $0300
        for name in ("both in RAM", "input in RAM"):
            s = wide(*HOOKS[name], "PR#0" + read)
            b = s.m.peek(800, 7)
            self.assertEqual((b[0], b[1], b[2] & 0x80, b[3:].hex()), (0x28, 0xFF, 0, "f0fd0003"), name)
            self.assertEqual((s.m.peek(WINDOW, 4).hex(), hooks(s.m), s.m.peek(M80)[0], switches(s.m)),
                             ("00280018", monitors_hooks(s.m), 0xFF, (False, False, False)), name)

    def test_the_monitors_0_ctrl_p_is_pr0(self):
        # text80.quit.001 answer 4(d)
        s = prompt("PR#3", f'PRINT "{LONG}"', "CALL -151")
        press(s, b"0\x10\r")
        self.assertEqual((s.m.peek(WINDOW, 4).hex(), hooks(s.m), s.m.peek(M80)[0], switches(s.m), rows(s.m, False)[2]),
                         ("00280018", monitors_hooks(s.m), 0xFF, (False, False, False), LONG[:40]))

    def test_the_input_hook_goes_back_at_the_next_key(self):
        # text80.esc.hooked.001 answer 4: $04FB poked $FF, $F7 or $81: at the
        # next prompt $38-$39 are 1B FD and the output hook is kept
        for poke in (255, 247, 129):
            s = prompt("PR#3", f"POKE 1275,{poke}")
            self.assertEqual(hooks(s.m), "07c3" + monitors_hooks(s.m)[4:], poke)
        s = prompt("PR#3", "POKE 1275,0")
        self.assertEqual(hooks(s.m), "07c305c3")


class TestIn0KeepsTheFirmwaresInput(unittest.TestCase):
    """text80.window.002 answer 3 and text80.quit.001 answer 4(c), (d): with
    the firmware on, IN#0 and the Monitor's 0 ctrl-K point the input hook at
    the firmware's input, $C305, and change nothing else."""

    def test_in0_alone(self):
        s = prompt("PR#3", "IN#0" + INSIDE)
        self.assertEqual(inside(s.m), (0x50, 0x01, True, "07c305c3"))
        self.assertEqual((s.m.peek(WINDOW, 4).hex(), s.m.peek(CH)[0], s.m.peek(CV)[0], s.m.peek(0x28, 2).hex(), hooks(s.m)),
                         ("00500018", 0, 4, "0006", "07c305c3"))
        self.assertEqual((holes(s.m), switches(s.m)), ((0x00, 0x09, 0x01, 0x04), (True, True, True)))
        r = rows(prompt("PR#3", "IN#0").m, True)        # the screen stays as it was, in 80 columns
        self.assertEqual(r[r.index("]IN#0"):][:3], ["]IN#0", "", "]"])

    def test_with_the_input_hook_in_ram(self):
        # answer 4(c): back at the firmware inside the line and at the next prompt
        read = (": POKE 800,PEEK(33): POKE 801,PEEK(1275): POKE 802,PEEK(49183): POKE 803,PEEK(54): "
                "POKE 804,PEEK(55): POKE 805,PEEK(56): POKE 806,PEEK(57)")           # clear of the jumps at $0300
        for name in ("input in RAM", "both in RAM"):
            s = wide(*HOOKS[name], "IN#0" + read)
            b = s.m.peek(800, 7)
            self.assertEqual((b[0], b[1], b[2] & 0x80, b[5:].hex()), (0x50, 0x01, 0x80, "05c3"), name)
            self.assertEqual((display(s.m), s.m.peek(M80)[0], hooks(s.m)[4:]), ((0x50, True, True), 0x09, "05c3"), name)

    def test_the_monitors_0_ctrl_k_changes_nothing(self):
        # answer 4(d)
        s = prompt("PR#3", f'PRINT "{LONG}"', "CALL -151")
        press(s, b"0\x0b\r")
        self.assertEqual((display(s.m), hooks(s.m), s.m.peek(M80)[0], rows(s.m, True)[2]),
                         ((0x50, True, True), "07c305c3", 0x09, LONG))

    def test_in0_after_the_firmware_is_left_is_the_monitors(self):
        # answer 4(a) and text80.window.002 answer 3: $04FB $FF or $F7
        for leave in ("PR#0", "PRINT CHR$(21);"):
            s = prompt("PR#3", leave, "IN#0")
            self.assertEqual((hooks(s.m), display(s.m)[0]), (monitors_hooks(s.m), 0x28), leave)


class TestPr0WithTheFirmwareNeverStarted(unittest.TestCase):
    """text80.quit.001 answer 4(b): 40 columns from a cold start, a window
    POKEd (05 14 00 18), then PR#0.  It leaves the window, the hooks, the
    switches and the screen whatever $04FB holds; $04FB itself stays at $FF
    and at $57, and $00 becomes $FF.  With $00, $057B and $05FB hold the
    cursor: 1 and the prompt's row before (the Monitor's key wait writes
    them, TestTheHolesWhileTheMonitorWaits), 0 and the next row once the
    PR#0 has run."""

    def run_pr0(self, poke):
        lines = ["POKE 32,5: POKE 33,20"] + ([f"POKE 1275,{poke}"] if poke is not None else [])
        s = prompt(*lines)
        was = holes(s.m), rows(s.m, False)[:s.m.peek(CV)[0]]
        s.type("PR#0")
        self.assertEqual((s.m.peek(WINDOW, 4).hex(), hooks(s.m), switches(s.m)),
                         ("05140018", monitors_hooks(s.m), (False, False, False)), poke)
        self.assertEqual(rows(s.m, False)[:len(was[1])], was[1], poke)
        return was[0], holes(s.m)

    def test_after_a_cold_start(self):
        was, now = self.run_pr0(None)
        self.assertEqual((was[1], now), (0xFF, was))

    def test_04fb_57_stays(self):
        was, now = self.run_pr0(0x57)
        self.assertEqual((was[1], now), (0x57, was))

    def test_04fb_00_becomes_ff(self):
        was, now = self.run_pr0(0)
        self.assertEqual((was[1], now[1]), (0x00, 0xFF))

    def test_04fb_00_the_two_holes(self):
        # $057B 1 and $05FB the prompt's row; then PR#0 leaves 0 and the row
        # the cursor is on when it runs, one below.  $047B is not written.
        s = prompt("POKE 32,5: POKE 33,20", "POKE 1275,0")
        row, was = s.m.peek(CV)[0], holes(s.m)
        self.assertEqual(was[1:], (0x00, 1, row))
        s.type("PR#0")
        self.assertEqual(holes(s.m), (was[0], 0xFF, 0, row + 1))


MAIN, AUX = slice(0x0400, 0x0800), slice(0x0400, 0x0800)
BACKSLASH = 0xDC


class TestEscCtrlQAndCtrlU(unittest.TestCase):
    """text80.quit.001 answers 1 to 3: both keep each row's first 40
    characters and leave auxiliary memory alone; ESC ctrl-Q also cancels the
    line (a backslash at the cursor, the prompt again on the next row)."""

    def long_line(self, *more):
        s = prompt("PR#3", f'PRINT "{LONG}"', *more)
        return s, bytes(s.m.bus.aux[AUX])

    def test_esc_ctrl_q_after_a_long_line(self):
        # answer 1: the prompt was on row 4
        s, aux = self.long_line()
        press(s, ESC + b"\x11")
        r = rows(s.m, False)
        self.assertEqual(r[:5], ["", f']PRINT "{LONG}"'[:40], LONG[:40], "", "]\\"])
        self.assertEqual((r[5][:1], r[6:]), ("]", [""] * 18))
        self.assertEqual(bytes(s.m.bus.aux[AUX]), aux, "auxiliary memory is unchanged on every row")
        self.assertEqual((s.m.peek(WINDOW, 6).hex(), s.m.peek(0x28, 2).hex(), s.m.peek(0x32)[0]),
                         ("002800180105", "8006", 0xFF))
        self.assertEqual((holes(s.m), switches(s.m), hooks(s.m)),
                         ((0x01, 0xFF, 0x01, 0x04), (False, False, False), monitors_hooks(s.m)))

    def test_the_new_prompt_is_the_monitors(self):
        # answer 1: the cell at row 5, column 1 flashes between $FF and $A0; X
        # lands there; X and Return is a syntax error (the line was cancelled)
        s, _ = self.long_line()
        press(s, ESC + b"\x11")
        seen = set()
        for _ in range(60):
            s.m.run(50_000, stop_when_waiting=False)
            seen.add(s.m.bus.main[row_base(5) + 1])
        self.assertEqual(seen, {0xFF, 0xA0})
        press(s, b"X")
        self.assertEqual((s.m.bus.main[row_base(5) + 1], s.m.peek(CH)[0]), (0xD8, 2))
        press(s, b"\r")
        self.assertIn("?SYNTAX ERROR", rows(s.m, False))

    def test_esc_ctrl_q_then_return(self):
        # the contract's own lines: CV 7, CH 1
        s, _ = self.long_line()
        press(s, ESC + b"\x11\r")
        self.assertEqual((s.m.peek(WINDOW, 6).hex(), hooks(s.m), s.m.peek(M80)[0]),
                         ("002800180107", monitors_hooks(s.m), 0xFF))

    def test_esc_ctrl_q_on_the_bottom_row(self):
        # answer 1: the backslash on row 23, then the 40-column screen scrolls
        # and the prompt is on row 23; auxiliary memory keeps its rows
        s = prompt("PR#3", f'PRINT "{LONG}"', "VTAB 23")
        self.assertEqual((at(s.m), under(s.m)), ((1, 23), INVERSE_SPACE))
        aux = bytes(s.m.bus.aux[AUX])
        was = rows(s.m, True)
        self.assertEqual(was[2:5], [LONG, "", "]VTAB 23"])
        press(s, ESC + b"\x11")
        r = rows(s.m, False)
        self.assertEqual((r[:22], r[22], r[23][:1]), ([w[:40] for w in was[1:23]], "]\\", "]"))
        self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0]), (1, 23))
        self.assertEqual(bytes(s.m.bus.aux[AUX]), aux)

    def test_ctrl_u_keeps_the_screen_and_prints_nothing(self):
        # answer 2
        s, aux = self.long_line("PRINT CHR$(21)")
        r = rows(s.m, False)
        self.assertEqual(r[:7], ["", f']PRINT "{LONG}"'[:40], LONG[:40], "", "]PRINT CHR$(21)", "", ""])
        self.assertEqual((r[7][:1], r[8:]), ("]", [""] * 16))
        for row in (r for r in range(24) if r != 4):        # row 4 took the typed line, in 80 columns
            b = row_base(row)
            self.assertEqual(bytes(s.m.bus.aux[b:b + 40]), aux[b - 0x0400:b - 0x0400 + 40], row)
        self.assertEqual((s.m.peek(WINDOW, 6).hex(), s.m.peek(0x28, 2).hex()), ("002800180107", "8007"))
        self.assertEqual((holes(s.m), switches(s.m), hooks(s.m)),
                         ((0x00, 0xF7, 0x00, 0x05), (False, False, False), monitors_hooks(s.m)))

    def test_ctrl_u_inside_the_line(self):
        # answer 2: both hooks are changed inside the line, unlike after PR#0
        s = prompt("PR#3", "PRINT CHR$(21)" + INSIDE + ": POKE 775,PEEK(36)")
        self.assertEqual(inside(s.m), (0x28, 0xF7, False, monitors_hooks(s.m)))
        self.assertEqual(s.m.peek(0x0307)[0], 0)

    def test_ctrl_u_keeps_the_column(self):
        # answer 2: CH reads 3 on the same line; XYZ stays in columns 0 to 2
        # of main memory and the row's 80-column even cells (X, Z) in
        # auxiliary memory; $057B and $047B read 3 at the next prompt
        s = prompt("PR#3", 'PRINT "XYZ";CHR$(21);: POKE 768,PEEK(36): POKE 769,PEEK(37)')
        ch, cv = s.m.peek(0x0300, 2)
        self.assertEqual(ch, 3)
        b = row_base(cv)
        self.assertEqual((bytes(s.m.bus.main[b:b + 4]), bytes(s.m.bus.aux[b:b + 3])),
                         (b"\xd8\xd9\xda\xa0", b"\xd8\xda\xa0"))
        self.assertEqual((s.m.peek(COL80)[0], s.m.peek(0x047B)[0], s.m.peek(M80)[0]), (3, 3, 0xF7))

    def test_from_40_columns_with_the_firmware_on(self):
        # answer 3: after ESC 4 the screen is unchanged; ALTCHARSET goes off
        s, _ = self.long_line()
        press(s, ESC + b"4")
        self.assertTrue(s.m.bus.sw.altchar)
        press(s, ESC + b"\x11")
        r = rows(s.m, False)
        self.assertEqual((r[1:5], r[5][:1]), ([f']PRINT "{LONG}"'[:40], LONG[:40], "", "]\\"], "]"))
        self.assertEqual((s.m.peek(WINDOW, 6).hex(), s.m.peek(M80)[0], hooks(s.m), switches(s.m)),
                         ("002800180105", 0xFF, monitors_hooks(s.m), (False, False, False)))
        s, _ = self.long_line()
        press(s, ESC + b"4\r")
        s.type("PRINT CHR$(21)")
        self.assertEqual((rows(s.m, False)[2], s.m.peek(WINDOW, 6).hex(), s.m.peek(M80)[0]),
                         (LONG[:40], "002800180109", 0xF7))

    def test_from_a_window(self):
        # answer 3: the window POKEd to 10, 30, 2, 20: the prompt on row 6 at
        # screen column 10.  The full window comes back; every row shows its
        # first 40 characters, in the window or not; the backslash goes to
        # screen column 1 of row 6 and the prompt to row 7, column 0
        window = "POKE 32,10: POKE 33,30: POKE 34,2: POKE 35,20"
        s, _ = self.long_line(window)
        self.assertEqual((s.m.peek(WINDOW, 4).hex(), s.m.peek(CV)[0], rows(s.m, True)[6]), ("0a1e0214", 6, " " * 10 + "]"))
        press(s, ESC + b"\x11")
        r = rows(s.m, False)
        self.assertEqual((r[2], r[6], r[7][:1]), (LONG[:40], " \\" + " " * 8 + "]", "]"))
        self.assertEqual(s.m.peek(WINDOW, 6).hex(), "002800180107")
        s, _ = self.long_line(window, "PRINT CHR$(21)")
        self.assertEqual((rows(s.m, False)[2], s.m.peek(WINDOW, 6).hex()), (LONG[:40], "002800180109"))


class TestOpeniisOwn(unittest.TestCase):
    @openii_only("an unknown key after ESC is consumed even when it is ctrl-X: only ESC ctrl-Q hands ctrl-X back (measured for other keys, text80.esc.end.001)")
    def test_esc_ctrl_x_does_not_cancel_the_line(self):
        s = prompt("PR#3")
        was = at(s.m), rows(s.m, True)
        press(s, ESC + b"\x18")
        self.assertEqual((at(s.m), rows(s.m, True)), was)
        press(s, b"X")
        self.assertEqual(at(s.m), (2, was[0][1]))

    @openii_only("PR#0 in the middle of a line in 80 columns keeps the cursor where it is: not measured")
    def test_pr0_in_the_middle_of_a_line(self):
        s = prompt("PR#3", 'PRINT "ABC";: PR#0: PRINT "D"')
        self.assertIn("ABCD", rows(s.m, False))
        s = prompt("PR#3", f'PRINT "{LONG}";: PR#0: PRINT "D"')     # past the 40-column edge: column 0
        y = rows(s.m, False).index("D" + LONG[1:40])
        self.assertGreater(y, 0)

    @openii_only("only slot 0 is the firmware's: PR#1 and IN#1 with the firmware on are not measured")
    def test_what_does_not_leave_it(self):
        s = prompt("PR#3")
        self.assertEqual(s.m.call("OUTPORT", a=1, trampoline=0x0310).outcome, "RETURNED")
        self.assertEqual((display(s.m), s.m.peek(M80)[0] & 0x80, hooks(s.m)), ((0x50, True, True), 0, "00c105c3"))
        s = prompt("PR#3")
        self.assertEqual(s.m.call("MON_FE8B", a=1, trampoline=0x0310).outcome, "RETURNED")
        self.assertEqual((display(s.m), s.m.peek(M80)[0] & 0x80, hooks(s.m)), ((0x50, True, True), 0, "07c300c1"))

    @openii_only("which values of $04FB count as the firmware on is OpenII's reading: bits 7 and 6 clear. "
                 "IN#0 with $04FB poked is not measured, nor a quit from 40 columns with a window POKEd")
    def test_the_firmware_on_is_bits_7_and_6_clear(self):
        for poke, hook in ((0x00, "05c3"), (0x57, None), (0x40, None), (0x80, None), (0x3F, "05c3")):
            s = prompt("POKE 32,5: POKE 33,20", f"POKE 1275,{poke}: IN#0: POKE 768,PEEK(56): POKE 769,PEEK(57)")
            self.assertEqual(s.m.peek(0x0300, 2).hex(), hook or monitors_hooks(s.m)[4:], poke)
            self.assertEqual(s.m.peek(WINDOW, 4).hex(), "05140018", poke)
        for poke, after in ((0x40, 0x40), (0x80, 0x80), (0x3F, 0xFF)):
            s = prompt("POKE 32,5: POKE 33,20", f"POKE 1275,{poke}: PR#0: POKE 768,PEEK(1275)")
            self.assertEqual((s.m.peek(0x0300)[0], s.m.peek(WINDOW, 4).hex()), (after, "05140018"), poke)
        s = press(prompt("PR#3"), ESC + b"4")               # 40 columns, the firmware on, 80STORE off
        s.type("POKE 32,5: POKE 33,20")
        s.type("PR#0")
        self.assertEqual((s.m.peek(WINDOW, 4).hex(), s.m.peek(M80)[0], hooks(s.m)), ("05140018", 0xFF, monitors_hooks(s.m)))

    @openii_only("the firmware's cursor does not flash while it waits: sampled over two seconds")
    def test_the_waiting_cursor_is_steady(self):
        s = prompt("PR#3")
        seen = set()
        for _ in range(40):
            s.m.run(50_000, stop_when_waiting=False)
            seen.add(under(s.m))
        self.assertEqual(seen, {INVERSE_SPACE})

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

    @openii_only("$047B after the firmware's ESC 8 stays as it was, as it does after ESC 4 (text80.column.001 "
                 "answer 2): only CH and $057B were measured after ESC 8")
    def test_047b_after_esc_8(self):
        s = press(wide(), ESC + b"8")
        self.assertEqual((s.m.peek(CH)[0], s.m.peek(0x047B)[0], at(s.m)[0]), (1, 0, 1))
        press(s, b"X")                           # and the X goes to column 1 all the same
        self.assertEqual((s.m.bus.main[row_base(s.m.peek(CV)[0])], at(s.m)[0]), (0xD8, 2))

    @openii_only("the firmware's cursor over a character in 80 columns is the character in inverse: measured on a "
                 "40-column display (text80.column.001 answer 1) and, in 80 columns, over a space only")
    def test_the_cursor_over_a_character_in_80_columns(self):
        for keys in (ESC + b"J ", ESC + b"B"):
            self.assertEqual(under(press(wide(), keys).m), 0x1D, keys)

    @openii_only("$047B takes CH at the key that ends escape mode, so that the CH left behind is not taken for a "
                 "move: $047B was measured inside escape mode and after the next character, not between")
    def test_047b_after_the_key_that_ends_escape_mode(self):
        s = press(wide(), ESC + b"4")
        self.assertEqual(column_bytes(press(s, ESC + b"J").m), (1, 0, 0))
        self.assertEqual(column_bytes(press(s, b" ").m), (1, 0, 1))

    @openii_only("a second escape sequence before anything is printed starts from $057B, and CH still stays: "
                 "one sequence was measured")
    def test_two_escape_sequences_on_a_40_column_display(self):
        s = press(wide("POKE 49164,0"), ESC + b"J " + ESC + b"KK")
        self.assertEqual((column_bytes(s.m), main_cell(s.m, 2)), ((1, 2, 1), PLUS))
        press(s, b" X")
        self.assertEqual((main_cell(s.m, 2), column_bytes(s.m)), (0xD8, (3, 3, 3)))

    @openii_only("HTAB before a key is read with the firmware at 40 columns: the cursor waits at HTAB's column "
                 "and the next character goes there (not measured)")
    def test_htab_before_get_on_a_40_column_display(self):
        s = press(wide(), ESC + b"4")
        s.type('10 HTAB 10: GET A$: PRINT "X";: GET A$')        # (GET is no direct command)
        s.type("RUN")
        self.assertEqual((s.m.peek(CH)[0], main_cell(s.m, 9)), (9, INVERSE_SPACE))
        press(s, b"Q")
        self.assertEqual((main_cell(s.m, 9), main_cell(s.m, 10), s.m.peek(CH)[0]), (0xD8, INVERSE_SPACE, 10))

    @openii_only("the Monitor's cursor in 80 columns is the cell's inverse form whatever it holds: "
                 "measured over a space and a backslash only (text80.quit.001 answers 5, 6)")
    def test_the_monitors_80_column_cursor_over_a_letter(self):
        for typed, cursor in ((b"A", 0x01), (b"b", 0x62), (b"5", 0x35)):
            s = press(wide(MONITOR_INPUT), typed + ESC + b"K")          # right from CH 0: over column 1
            self.assertEqual(((s.m.peek(CH)[0],) + at(s.m), s.m.bus.main[0x0580]), ((1, 1, 3), cursor), typed)
            press(s, b"C")                                              # down a row: the character comes back
            self.assertEqual((at(s.m), s.m.bus.main[0x0580]), ((1, 4), typed[0] | 0x80), typed)

    @openii_only("with a card's ROM switched in at $C300 the Monitor's key input keeps its own cursor in 80 columns: "
                 "the firmware is not reachable there, and nothing is measured")
    def test_keyin_with_a_slot_3_cards_rom_in(self):
        s = wide()
        s.m.bus.sw.slotc3rom = True
        s.m.bus.type_keys(b"Q")
        r = s.m.call("KEYIN", a=0xA0, trampoline=0x0310, max_cycles=2_000_000)
        self.assertEqual((r.outcome, r.a, s.m.bus.sw.slotc3rom), ("RETURNED", 0xD1, True))

    @openii_only("ESC ctrl-Q is no code of the Monitor's own escape mode, in 40 columns or with its key input in 80: not measured")
    def test_esc_ctrl_q_is_the_firmwares_only(self):
        s = prompt()                                 # 40 columns, the firmware never on
        was = s.m.peek(CH)[0], s.m.peek(CV)[0], s.m.peek(M80)[0], hooks(s.m), cells(s.m, False).count(BACKSLASH)
        press(s, ESC + b"\x11")
        self.assertEqual((s.m.peek(CH)[0], s.m.peek(CV)[0], s.m.peek(M80)[0], hooks(s.m), cells(s.m, False).count(BACKSLASH)), was)
        s = wide(MONITOR_INPUT)                      # 80 columns, $04FB $01, the Monitor's key input
        was = cells(s.m, True), s.m.peek(M80)[0], at(s.m), display(s.m), hooks(s.m)
        press(s, ESC + b"\x11")
        self.assertEqual((cells(s.m, True), s.m.peek(M80)[0], at(s.m), display(s.m), hooks(s.m)), was)
        s = press(wide("POKE 1275,255"), ESC + b"\x11")   # $F7 now, the Monitor's escape mode: a second one
        was = cells(s.m, True), s.m.peek(M80)[0], at(s.m), display(s.m), hooks(s.m)
        press(s, ESC + b"\x11")
        self.assertEqual((cells(s.m, True), s.m.peek(M80)[0], at(s.m), display(s.m), hooks(s.m)), was)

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
