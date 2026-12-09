"""M4: the Monitor's low-resolution graphics and paddle routines.

Conventions: TRM87 pp.65-68 and App. B; screen layout pp.21-22 (a byte holds
two blocks, the low nibble on top).  COLOR in both nibbles and the work
pointer are OpenII's choices (contract monitor.lores.001).
"""

import unittest

from harness.machine import RETURNED, Machine

from .test_firmware import row_base, text_machine

COLOR, H2, V2 = 0x30, 0x2C, 0x2D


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
