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
        # not measured (monitor.lores.002 question 1): OpenII plots the one
        # block and returns, Y as given, and writes nothing else
        m = text_machine(fill=0xA0)
        m.poke(H2, [0x0A])
        m.poke(COLOR, [0xDD])
        before = bytearray(m.peek(0x0400, 0x400))
        r = m.call("HLINE", a=0x05, y=0x0C, x=0x5A, max_cycles=2_000)
        self.assertEqual(r.outcome, RETURNED)
        before[0x050C - 0x0400] = 0xD0
        self.assertEqual(bytes(m.peek(0x0400, 0x400)), bytes(before))
        self.assertEqual((r.x, r.y, r.p & 0x01), (0x5A, 0x0C, 0x01))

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
        self.call("SETCOL", a=6)
        self.m.poke(V2, [3])
        r = self.call("VLINE", a=9, y=2)
        self.assertEqual([block(self.m, 2, rw) for rw in (8, 9, 10)], [0, 6, 0])
        self.assertEqual((r.a, r.p & 0x03), (9, 0x01))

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
