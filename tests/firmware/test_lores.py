"""M4: the Monitor's low-resolution graphics and paddle routines.

Conventions: TRM87 pp.65-68 and App. B; screen layout pp.21-22 (a byte holds
two blocks, the low nibble on top).  COLOR in both nibbles and the work
pointer are OpenII's choices (contract monitor.lores.001).
"""

import unittest

from harness.machine import RETURNED, Machine

from .test_firmware import row_base, text_machine

COLOR, H2, V2 = 0x30, 0x2C, 0x2D
GBASL, GRMASK = 0x26, 0x2E


def block(m: Machine, col: int, row: int) -> int:
    b = m.peek(row_base(row // 2) + col)[0]
    return (b >> 4) if row & 1 else (b & 0x0F)


class TestLores(unittest.TestCase):
    def setUp(self):
        self.m = text_machine(fill=0x00)

    def call(self, entry, **kw):
        r = self.m.call(entry, **kw)
        self.assertEqual(r.outcome, RETURNED, (entry, r.detail))
        return r

    def test_setcol_puts_the_colour_in_both_nibbles(self):
        self.call("SETCOL", a=0x0D)
        self.assertEqual(self.m.peek(COLOR)[0], 0xDD)
        self.call("SETCOL", a=0xF7)                     # only the low nibble counts
        self.assertEqual(self.m.peek(COLOR)[0], 0x77)

    def test_nextcol_adds_three(self):
        self.call("SETCOL", a=14)
        self.call("NEXTCOL")
        self.assertEqual(self.m.peek(COLOR)[0], 0x11)

    def test_plot_sets_one_block_and_keeps_its_partner(self):
        self.call("SETCOL", a=0x8)
        self.call("PLOT", a=10, y=5, x=0x5A)            # row 10: low nibble of line 5
        self.call("SETCOL", a=0xD)
        r = self.call("PLOT", a=11, y=5, x=0x5A)
        self.assertEqual(self.m.peek(row_base(5) + 5)[0], 0xD8)   # TRM87 p.22's example
        self.assertEqual((r.x, r.y), (0x5A, 5))
        self.assertEqual(self.m.peek(row_base(5) + 4)[0], 0x00)

    def test_every_row_maps_to_its_line_and_nibble(self):
        self.call("SETCOL", a=0xF)
        for row in range(48):
            self.call("PLOT", a=row, y=row % 40)
        for row in range(48):
            self.assertEqual(block(self.m, row % 40, row), 0xF, row)

    def test_hline_covers_y_through_h2(self):
        self.call("SETCOL", a=3)
        self.m.poke(H2, [12])
        r = self.call("HLINE", a=7, y=4, x=0x77)
        self.assertEqual([block(self.m, c, 7) for c in range(3, 14)], [0] + [3] * 9 + [0])
        self.assertEqual(r.x, 0x77)

    def test_vline_covers_a_through_v2(self):
        self.call("SETCOL", a=6)
        self.m.poke(V2, [9])
        r = self.call("VLINE", a=2, y=20, x=0x11)
        self.assertEqual([block(self.m, 20, rw) for rw in range(1, 11)], [0] + [6] * 8 + [0])
        self.assertEqual((r.x, r.y), (0x11, 20))

    def test_plot_leaves_the_nibble_mask(self):
        # monitor.lores.001 answer 1: $2E := $0F for an even row, $F0 for an odd
        # one; the observed call (row 10, column 5, COLOR $DD over $F0)
        m = self.m
        m.poke(COLOR, [0xDD])
        m.poke(0x0685, [0xF0])
        r = self.call("PLOT", a=0x0A, y=0x05, x=0x5A)
        self.assertEqual((r.a, r.x, r.y, m.peek(0x0685)[0]), (0xFD, 0x5A, 0x05, 0xFD))
        self.assertEqual((m.peek(GRMASK)[0], list(m.peek(GBASL, 2))), (0x0F, [0x80, 0x06]))
        m.poke(0x0685, [0xF0])
        self.call("PLOT", a=0x0B, y=0x05)
        self.assertEqual((m.peek(GRMASK)[0], m.peek(0x0685)[0]), (0xF0, 0xD0))

    def test_hline_as_measured(self):
        # monitor.hline.entry.001: row 5, columns 2-10, COLOR $DD over $A0:
        # $D0 each; A $D0, X kept, Y $0A, Z and C set; $2E $F0, the row's
        # address in $26-$27; 468 cycles on the reference
        m = text_machine(fill=0xA0)
        m.poke(H2, [0x0A])
        m.poke(COLOR, [0xDD])
        r = m.call("HLINE", a=0x05, y=0x02, x=0x5A, p=0x24)
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual(list(m.peek(0x0501, 11)), [0xA0] + [0xD0] * 9 + [0xA0])
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0xD0, 0x5A, 0x0A, 0x03))
        self.assertEqual((m.peek(GRMASK)[0], list(m.peek(GBASL, 2))), (0xF0, [0x00, 0x05]))
        self.assertLess(abs(r.cycles - 468), 24, r.cycles)

    def test_hline_takes_the_colour_as_it_goes(self):
        # one column: a single block, and Y stays
        self.call("SETCOL", a=5)
        self.m.poke(H2, [7])
        r = self.call("HLINE", a=4, y=7)
        self.assertEqual([block(self.m, c, 4) for c in (6, 7, 8)], [0, 5, 0])
        self.assertEqual((r.y, r.p & 0x03), (7, 0x03))

    def test_hline_entered_past_h2_plots_one_block(self):
        # monitor.lores.002 answer 1: row 5, H2 $0A, COLOR $DD over $A0: one
        # cell at the row's base + Y, no column check; A the byte stored, X
        # and Y as given, C set, Z only when Y = H2, N from Y - H2; 116 cycles
        for y, p in ((0x0C, 0x35), (0x0B, 0x35), (0x30, 0x35), (0x0A, 0x37), (0x27, 0x35), (0x28, 0x35),
                     (0x90, 0xB5)):
            with self.subTest(y=y):
                m = text_machine(fill=0xA0)
                m.poke(H2, [0x0A])
                m.poke(COLOR, [0xDD])
                before = bytearray(m.peek(0x0400, 0x400))
                r = m.call("HLINE", a=0x05, y=y, x=0x5A, p=0x24, max_cycles=2_000)
                self.assertEqual(r.outcome, RETURNED)
                before[0x0100 + y] = 0xD0
                self.assertEqual(bytes(m.peek(0x0400, 0x400)), bytes(before))
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0xD0, 0x5A, y, p))
                self.assertEqual((m.peek(GRMASK)[0], list(m.peek(GBASL, 2))), (0xF0, [0x00, 0x05]))
                self.assertEqual(r.cycles, 116)
        # an odd row: V comes back clear, as PLOT leaves it
        m = text_machine(fill=0xA0)
        m.poke(H2, [0x0A])
        m.poke(COLOR, [0xDD])
        self.assertEqual(m.call("HLINE", a=0x05, y=0x0C, x=0x5A, p=0xE6).p | 0x10, 0x35)

    def test_vline_as_measured(self):
        # monitor.vline.entry.001: column 5, rows 2-10, COLOR $DD over $A0;
        # A $0A, X Y kept, Z and C set; the last PLOT's $2E and $26-$27
        m = text_machine(fill=0xA0)
        m.poke(V2, [0x0A])
        m.poke(COLOR, [0xDD])
        r = m.call("VLINE", a=0x02, y=0x05, x=0x5A, p=0x24)
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual([m.peek(a)[0] for a in (0x0405, 0x0485, 0x0505, 0x0585, 0x0605, 0x0685, 0x0705)],
                         [0xA0, 0xDD, 0xDD, 0xDD, 0xDD, 0xAD, 0xA0])
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x0A, 0x5A, 0x05, 0x03))
        self.assertEqual((m.peek(GRMASK)[0], list(m.peek(GBASL, 2))), (0x0F, [0x80, 0x06]))

    def test_vline_from_below_v2_plots_one_block(self):
        # monitor.lores.002 answer 2: column 5, COLOR $DD over $A0: a PLOT, then
        # the row against V2; A the last row, C set, Z when it is V2, N from
        # the difference.  No row check: rows 48 and 49 go to $0478's row.
        for a, v2, cell, byte, p, base, mask, cycles in (
                (0x0C, 0x0A, 0x0705, 0xAD, 0x35, [0x00, 0x07], 0x0F, 121),
                (0x0B, 0x0A, 0x0685, 0xD0, 0x35, [0x80, 0x06], 0xF0, 123),
                (0x0A, 0x0A, 0x0685, 0xAD, 0x37, [0x80, 0x06], 0x0F, 122),
                (0x2F, 0x2F, 0x07D5, 0xD0, 0x37, [0xD0, 0x07], 0xF0, 123),
                (0x30, 0x30, 0x047D, 0xFD, 0x37, [0x78, 0x04], 0x0F, 121),
                (0x8C, 0x0A, 0x0705, 0xAD, 0xB5, [0x00, 0x07], 0x0F, 121)):
            with self.subTest(a=a, v2=v2):
                m = text_machine(fill=0xA0)
                m.poke(V2, [v2])
                m.poke(COLOR, [0xDD])
                m.poke(0x047D, [0xFF])                    # a screen hole
                before = bytearray(m.peek(0x0400, 0x400))
                r = m.call("VLINE", a=a, y=0x05, x=0x5A, p=0x24, max_cycles=2_000)
                self.assertEqual(r.outcome, RETURNED)
                before[cell - 0x0400] = byte
                self.assertEqual(bytes(m.peek(0x0400, 0x400)), bytes(before))
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x5A, 0x05, p))
                self.assertEqual((m.peek(GRMASK)[0], list(m.peek(GBASL, 2))), (mask, base))
                self.assertEqual(r.cycles, cycles)

    def test_vline_past_the_last_row_is_not_checked(self):
        # monitor.lores.002 answer 2: A $2E, V2 $31: rows 46-49; 48 and 49 are
        # both nibbles of $047D.  461 cycles.  Zero page: $26, $27, $2E.
        m = text_machine(fill=0xA0)
        m.poke(V2, [0x31])
        m.poke(COLOR, [0xDD])
        before = bytearray(m.peek(0x0400, 0x400))
        zp = bytes(m.peek(0x00, 0x100))
        r = m.call("VLINE", a=0x2E, y=0x05, x=0x5A, p=0x24, max_cycles=5_000)
        self.assertEqual(r.outcome, RETURNED)
        before[0x07D5 - 0x0400] = before[0x047D - 0x0400] = 0xDD
        self.assertEqual(bytes(m.peek(0x0400, 0x400)), bytes(before))
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x31, 0x5A, 0x05, 0x37))
        self.assertEqual((m.peek(GRMASK)[0], list(m.peek(GBASL, 2))), (0xF0, [0x78, 0x04]))
        self.assertEqual(r.cycles, 461)
        self.assertEqual({i for i, (o, n) in enumerate(zip(zp, m.peek(0x00, 0x100))) if o != n} - {0x26, 0x27, 0x2E},
                         set())
        # an even row keeps V
        m.poke(V2, [0x0A])
        self.assertEqual(m.call("VLINE", a=0x0C, y=0x05, x=0x5A, p=0xE6).p | 0x10, 0x75)

    def test_plot_flags_as_measured(self):
        # monitor.lores.002 answer 3: C clear whatever it was; N and Z from the
        # byte stored, which is A; rows 10 and 11, column 5
        for row, colour, old, a, p in (
                (10, 0xDD, 0xF0, 0xFD, 0xB4), (11, 0xDD, 0xF0, 0xD0, 0xB4),
                (10, 0x00, 0x00, 0x00, 0x36), (10, 0x00, 0xF0, 0xF0, 0xB4), (10, 0x00, 0x0F, 0x00, 0x36),
                (10, 0xDD, 0x00, 0x0D, 0x34), (10, 0x77, 0x00, 0x07, 0x34),
                (11, 0x00, 0x00, 0x00, 0x36), (11, 0x00, 0xF0, 0x00, 0x36), (11, 0x00, 0x0F, 0x0F, 0x34),
                (11, 0xDD, 0x00, 0xD0, 0xB4), (11, 0x77, 0x00, 0x70, 0x34)):
            for entry_p in (0x24, 0x25):
                with self.subTest(row=row, colour=colour, old=old, p=entry_p):
                    m = self.m
                    m.poke(COLOR, [colour])
                    m.poke(0x0685, [old])
                    r = self.call("PLOT", a=row, y=0x05, x=0x5A, p=entry_p)
                    self.assertEqual((r.a, m.peek(0x0685)[0], r.x, r.y, r.p | 0x10), (a, a, 0x5A, 0x05, p))

    def test_plot_keeps_v_on_an_even_row_and_clears_it_on_an_odd_one(self):
        # monitor.lores.002 answer 3: entered with P $E7, COLOR $DD over $A0:
        # $F4 for every even row and $B4 for every odd one; zero page $26,
        # $27 and $2E only; 97, 98, 98, 99 cycles for rows 0-3, repeating
        m = text_machine(fill=0xA0)
        m.poke(COLOR, [0xDD])
        for row in range(48):
            with self.subTest(row=row):
                zp = bytes(m.peek(0x00, 0x100))
                r = m.call("PLOT", a=row, y=row % 40, x=0x5A, p=0xE7)
                self.assertEqual(r.outcome, RETURNED)
                self.assertEqual((r.a, r.p | 0x10), ((0xD0, 0xB4) if row & 1 else (0xAD, 0xF4)))
                self.assertEqual({i for i, (o, n) in enumerate(zip(zp, m.peek(0x00, 0x100))) if o != n}
                                 - {0x26, 0x27, 0x2E}, set())
                self.assertEqual(r.cycles, (97, 98, 98, 99)[row & 3])

    def test_scrn_flags_as_measured(self):
        # monitor.lores.002 answer 4: column 3, rows 4 and 5 (the two nibbles
        # of $0503).  N clear, Z for colour 0, V kept; C clear for the even
        # row and bit 3 of the screen byte for the odd one; C on entry unused.
        # $26-$27 written, $2E not; 77 and 84 cycles.
        m = self.m
        for byte, (a4, p4), (a5, p5) in ((0x5A, (0x0A, 0x34), (0x05, 0x35)), (0xF0, (0x00, 0x36), (0x0F, 0x34)),
                                         (0x0F, (0x0F, 0x34), (0x00, 0x37)), (0x00, (0x00, 0x36), (0x00, 0x36)),
                                         (0xFF, (0x0F, 0x34), (0x0F, 0x35))):
            for row, a, p, cycles in ((4, a4, p4, 77), (5, a5, p5, 84)):
                for entry_p in (0x24, 0x25, 0xE7):
                    with self.subTest(byte=byte, row=row, p=entry_p):
                        m.poke(0x0503, [byte])
                        m.poke(GBASL, [0xEE, 0xEE, ])
                        m.poke(GRMASK, [0x5C])
                        r = self.call("SCRN", a=row, y=0x03, x=0x5A, p=entry_p)
                        want = p | 0x40 if entry_p & 0x40 else p
                        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x5A, 0x03, want))
                        self.assertEqual((list(m.peek(GBASL, 2)), m.peek(GRMASK)[0], m.peek(0x0503)[0]),
                                         ([0x00, 0x05], 0x5C, byte))
                        self.assertEqual(r.cycles, cycles)

    def test_f847_is_the_row_address_for_gbasl(self):
        # basic.corpus.019 answer 1: A = a text row -> $26-$27; A = the low
        # byte, C clear; an even row: N clear, V kept, Z for a low byte of 0;
        # an odd one: N and V set.  No range check.  46 and 47 cycles.
        m = self.m
        for a, lo, hi, p24, pe7 in ((0x00, 0x00, 0x04, 0x36, 0x76), (0x01, 0x80, 0x04, 0xF4, 0xF4),
                                    (0x02, 0x00, 0x05, 0x36, 0x76), (0x07, 0x80, 0x07, 0xF4, 0xF4),
                                    (0x08, 0x28, 0x04, 0x34, 0x74), (0x17, 0xD0, 0x07, 0xF4, 0xF4),
                                    (0x18, 0x78, 0x04, 0x34, 0x74), (0x2F, 0xA8, 0x07, 0xF4, 0xF4),
                                    (0xFF, 0xF8, 0x07, 0xF4, 0xF4)):
            for entry_p, p in ((0x24, p24), (0xE7, pe7), (0x25, p24)):
                with self.subTest(a=a, p=entry_p):
                    m.poke(GBASL, [0xEE, 0xEE])
                    zp = bytes(m.peek(0x00, 0x100))
                    r = self.call("MON_F847", a=a, x=0x60, y=0xFF, p=entry_p)
                    self.assertEqual((list(m.peek(GBASL, 2)), r.a, r.x, r.y, r.p | 0x10), ([lo, hi], lo, 0x60, 0xFF, p))
                    self.assertEqual({i for i, (o, n) in enumerate(zip(zp, m.peek(0x00, 0x100))) if o != n},
                                     {0x26, 0x27})
                    self.assertEqual(r.cycles, 47 if a & 1 else 46)
        for a, same in ((0x30, 0x10), (0x80, 0x00), (0x2F, 0x0F)):
            self.call("MON_F847", a=same)
            want = list(m.peek(GBASL, 2))
            self.call("MON_F847", a=a)
            self.assertEqual(list(m.peek(GBASL, 2)), want, a)

    def test_f866_is_setcol_without_the_mask(self):
        # basic.corpus.019 answer 2: COLOR := A OR A*16, A too; N and Z from
        # it, C = bit 4 of A as given, V kept; $30 only; 29 cycles
        m = self.m
        for a, colour, p24, pe7 in ((0x00, 0x00, 0x36, 0x76), (0x05, 0x55, 0x34, 0x74), (0x0F, 0xFF, 0xB4, 0xF4),
                                    (0x50, 0x50, 0x35, 0x75), (0xA5, 0xF5, 0xB4, 0xF4), (0xFF, 0xFF, 0xB5, 0xF5),
                                    (0x08, 0x88, 0xB4, 0xF4), (0x10, 0x10, 0x35, 0x75), (0x80, 0x80, 0xB4, 0xF4),
                                    (0x09, 0x99, 0xB4, 0xF4)):
            for entry_p, p in ((0x24, p24), (0xE7, pe7)):
                with self.subTest(a=a, p=entry_p):
                    m.poke(COLOR, [0x3C])
                    zp = bytes(m.peek(0x00, 0x100))
                    r = self.call("MON_F866", a=a, x=0x60, y=0x01, p=entry_p)
                    self.assertEqual((m.peek(COLOR)[0], r.a, r.x, r.y, r.p | 0x10), (colour, colour, 0x60, 0x01, p))
                    self.assertEqual({i for i, (o, n) in enumerate(zip(zp, m.peek(0x00, 0x100))) if o != n}
                                     - {COLOR}, set())
                    self.assertEqual(r.cycles, 29)

    def test_f831_returns_at_once(self):
        # basic.corpus.008 answer 2: nothing changed
        m = self.m
        before = bytes(m.peek(0x0000, 0x100)) + bytes(m.peek(0x0400, 0x400))
        r = self.call("MON_F831", a=0x12, x=0x34, y=0x56, p=0xE5)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x30), (0x12, 0x34, 0x56, 0xF5))
        self.assertEqual(bytes(m.peek(0x0000, 0x100)) + bytes(m.peek(0x0400, 0x400)), before)

    def test_the_clears_leave_what_the_reference_leaves(self):
        # monitor.clrscr.entry.001 and monitor.clrtop.entry.001 answers 2, 3:
        # A and V2 the bottom row, COLOR 0, $2E $F0, $26-$27 the bottom
        # row's address; Y $FF, N and C set, Z clear, X kept
        for entry, bottom, base in (("CLRSCR", 0x2F, [0xD0, 0x07]), ("CLRTOP", 0x27, [0xD0, 0x05])):
            with self.subTest(entry=entry):
                m = text_machine(fill=0xA0)
                m.poke(COLOR, [0x55])
                m.poke(V2, [0xFF])
                r = m.call(entry, x=0x5A, y=0xA5, p=0x24)
                self.assertEqual(r.outcome, RETURNED)
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (bottom, 0x5A, 0xFF, 0x81))
                self.assertEqual((m.peek(V2)[0], m.peek(COLOR)[0], m.peek(GRMASK)[0]), (bottom, 0x00, 0xF0))
                self.assertEqual(list(m.peek(GBASL, 2)), base)

    def test_scrn_reads_back_and_preserves_x_y(self):
        self.call("SETCOL", a=9)
        self.call("PLOT", a=33, y=39)
        r = self.call("SCRN", a=33, y=39, x=0x42)
        self.assertEqual((r.a, r.x, r.y), (9, 0x42, 39))
        self.assertEqual(self.call("SCRN", a=32, y=39).a, 0)

    def test_clrtop_clears_40_rows_and_clrscr_48(self):
        self.m.poke(0x0400, [0xFF] * 0x400)
        self.call("CLRTOP")
        self.assertTrue(all(block(self.m, c, r) == 0 for c in range(40) for r in range(40)))
        self.assertTrue(all(block(self.m, c, r) == 0xF for c in range(40) for r in range(40, 48)))
        self.call("CLRSCR")
        self.assertTrue(all(block(self.m, c, r) == 0 for c in range(40) for r in range(48)))


class TestPaddles(unittest.TestCase):
    def test_pread_counts_while_the_timer_runs(self):
        m = Machine()
        got = []
        for n, value in enumerate((0, 100, 200, None)):
            m.bus.paddle_cycles[n] = None if value is None else value * 11 + 5
            r = m.call("PREAD", x=n)
            self.assertEqual(r.outcome, RETURNED)
            got.append(r.y)
        self.assertEqual(got[0], 0)
        self.assertAlmostEqual(got[1], 100, delta=2)
        self.assertAlmostEqual(got[2], 200, delta=2)
        self.assertEqual(got[3], 255)                   # open input: full scale


if __name__ == "__main__":
    unittest.main()
