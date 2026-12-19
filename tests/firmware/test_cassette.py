"""WRITE ($FECD) and READ ($FEFD): the cassette format and behaviour the
reference showed (monitor.cassette.001, monitor.write.entry.001,
monitor.read.entry.001), in the fast tier.

A recording is the list of gaps (cycles) between cassette-output accesses:
each access flips the output.  WRITE's own recording is replayed into READ;
the other signals are made here from the contract's description of the
format, not from any ROM.  A full WRITE takes about 5 s to simulate, so it
runs once; READ's runs replay only the end of a header, which need only
outlast READ's own tone (answer 7).
"""

import unittest

from harness.machine import RETURNED, Machine

from .test_firmware import text_machine

A1L, CASSCHK, CH = 0x3C, 0x2E, 0x24
TONE, LEAD = 652, 402
READ_TONE = 5600          # tone gaps in a READ signal: past READ's own tone
FLAG_C, FLAG_Z, FLAG_N = 0x01, 0x02, 0x80


def check_byte(data: list[int]) -> int:
    c = 0xFF
    for b in data:
        c ^= b
    return c


def signal(data: list[int], check: int | None = None, zero: int = 250, one: int = 500,
           sync: tuple[int, int] = (195, 250), tone: int = READ_TONE) -> list[int]:
    """Gaps for `data` in the measured format: tone, sync, each byte most-
    significant bit first as two equal half-waves, the check byte, a tail."""
    gaps = [TONE] * tone + list(sync)
    for b in list(data) + [check_byte(data) if check is None else check]:
        for i in range(7, -1, -1):
            h = one if (b >> i) & 1 else zero
            gaps += [h, h]
    return gaps + [TONE] * 4


def decode(gaps: list[int]) -> list[int]:
    """Bytes from data gaps (after the sync), a bit's two gaps together."""
    out = []
    for i in range(0, len(gaps) - 15, 16):
        b = 0
        for j in range(8):
            b = b << 1 | (gaps[i + 2 * j] + gaps[i + 2 * j + 1] > 750)
        out.append(b)
    return out


def setup_read(m: Machine, a1: int = 0x0300, a2: int = 0x0303) -> None:
    m.poke(0x0300, [0] * 4)
    m.poke(A1L, [a1 & 0xFF, a1 >> 8, a2 & 0xFF, a2 >> 8])


def speaker_accesses(m: Machine, since: int) -> int:
    return sum(1 for e in m.bus.events if e.addr == 0xC030 and e.cycle >= since)


class TestWrite(unittest.TestCase):
    DATA = [0x12, 0x34]            # check byte $D9 (answer 2)

    @classmethod
    def setUpClass(cls):
        m = cls.m = text_machine()
        m.poke(0x0300, cls.DATA)
        m.poke(A1L, [0x00, 0x03, 0x01, 0x03])
        m.poke(CASSCHK, 0x5C)
        cls.t0 = m.cpu.cycles
        cls.r = m.call("WRITE", a=0x00, x=0x10, y=0xA5, sp=0xF0, max_cycles=12_000_000)
        cls.regs = (m.cpu.a, m.cpu.x, m.cpu.y, m.cpu.p)
        cls.gaps = m.bus.cassette_out_gaps(since=cls.t0)

    def test_returns_like_the_reference(self):
        # A $87 (the bell), X 0, Y $2C, C set, N Z clear (monitor.write.entry.001 answer 2)
        self.assertEqual(self.r.outcome, RETURNED)
        self.assertEqual(self.r.sp, 0xF0, "the stack balanced")
        a, x, y, p = self.regs
        self.assertEqual((a, x, y), (0x87, 0x00, 0x2C))
        self.assertEqual(p & (FLAG_C | FLAG_Z | FLAG_N), FLAG_C)
        self.assertEqual(self.m.peek(A1L, 2), b"\x02\x03", "A1 ends past A2")
        self.assertEqual(self.m.peek(CASSCHK), b"\x5C", "WRITE leaves $2E alone")
        self.assertGreater(speaker_accesses(self.m, self.t0), 0, "the bell")

    def test_header_lead_tone_and_sync(self):
        g = self.gaps
        lead, tone, sync = g[:15], g[15:15 + 16128], g[15 + 16128:15 + 16130]
        self.assertTrue(all(abs(v - LEAD) <= 4 for v in lead), lead)          # X - 1 = 15
        self.assertTrue(all(abs(v - TONE) <= 4 for v in tone))
        self.assertEqual(sum(1 for v in tone if v >= 655), 63, "a longer gap each 256")
        self.assertTrue(abs(sync[0] - 195) <= 6 and abs(sync[1] - 250) <= 6, sync)

    def test_bits_msb_first_and_check_byte(self):
        data = self.gaps[15 + 16130:]
        self.assertEqual(len(data), 3 * 16, "16 gaps a byte, then nothing")
        self.assertEqual(decode(data), self.DATA + [0xD9])

    def test_half_waves_within_the_reference_reads_range(self):
        # answer 7: half-waves of 66-376 cycles read as 0, 386-1138 as 1
        data = self.gaps[15 + 16130:]
        for i in range(0, len(data), 2):
            pair = data[i:i + 2]
            ok = all(66 <= v <= 376 for v in pair) or all(386 <= v <= 1138 for v in pair)
            self.assertTrue(ok, (i, pair))

    def test_carry_set_makes_the_lead_gaps_652(self):
        # monitor.cassette.cmd.001 answer 1: with C set the X-1 gaps are 652
        m = text_machine()
        m.poke(A1L, [0x00, 0x03, 0x00, 0x03])
        t0 = m.cpu.cycles
        m.call("WRITE", x=0x05, p=0x25, max_cycles=20_000)
        g = m.bus.cassette_out_gaps(since=t0)
        self.assertGreater(len(g), 10)
        self.assertFalse(any(abs(v - LEAD) <= 4 for v in g))
        self.assertTrue(all(abs(v - TONE) <= 4 for v in g), g)

    def test_lead_count_for_x_zero_and_one(self):
        # answer 3: X = 0 gives 255 gaps of 402, X = 1 none
        for x, want in ((0x00, 255), (0x01, 0)):
            m = text_machine()
            m.poke(A1L, [0x00, 0x03, 0x00, 0x03])
            t0 = m.cpu.cycles
            m.call("WRITE", x=x, max_cycles=150_000)
            g = m.bus.cassette_out_gaps(since=t0)
            self.assertEqual(sum(1 for v in g if abs(v - LEAD) <= 4), want, x)

    def test_round_trip_into_read(self):
        m = self.m
        setup_read(m, 0x0300, 0x0301)
        m.bus.play_cassette([300] + self.gaps[-(READ_TONE + 2 + 48):] + [TONE] * 4)
        r = m.call("READ", x=0x5A, sp=0xF0, max_cycles=6_000_000)
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual(r.sp, 0xF0, "the stack balanced")
        self.assertEqual(m.peek(0x0300, 2), bytes(self.DATA))
        self.assertNotIn("ERR", m.screen(hide_cursor=True)[0], "the check agrees")
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x87, 0x00, 0x3A))
        self.assertEqual(m.cpu.p & (FLAG_C | FLAG_Z | FLAG_N), FLAG_C)
        self.assertEqual(m.peek(0x35)[0], 0x3A, "YSAV1, from the bell (answer 4: $35 $28 to $3A)")


class TestRead(unittest.TestCase):
    def read(self, gaps, a2=0x0303, cycles=6_000_000):
        m = self.m = text_machine()
        setup_read(m, 0x0300, a2)
        self.t0 = m.cpu.cycles
        m.bus.play_cassette([300] + gaps)
        return m.call("READ", x=0x5A, max_cycles=cycles)

    def test_good_signal(self):
        data = [0x00, 0x01, 0x80, 0xFF]
        r = self.read(signal(data))
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual(self.m.peek(0x0300, 4), bytes(data))
        self.assertEqual(self.m.peek(CASSCHK), b"\x81", "the check over the data")
        self.assertEqual(self.m.screen(hide_cursor=True)[0][:3], "   ")
        self.assertGreater(speaker_accesses(self.m, self.t0), 0, "the bell")

    def test_bad_check_says_err_and_keeps_the_data(self):
        # answer 5: ERR and the bell; the bytes land as read; $2E the data's check
        data = [0x00, 0x00, 0x80, 0xFF]
        r = self.read(signal(data, check=check_byte([0x00, 0x01, 0x80, 0xFF])))
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual(self.m.peek(0x0300, 4), bytes(data))
        self.assertEqual(self.m.peek(CASSCHK), b"\x80")
        self.assertEqual(self.m.screen(hide_cursor=True)[0][:3], "ERR")
        self.assertEqual(self.m.peek(CH), b"\x03")
        self.assertEqual((self.m.cpu.a, self.m.cpu.x, self.m.cpu.y), (0x87, 0x00, 0x3A))
        self.assertGreater(speaker_accesses(self.m, self.t0), 0, "the bell")

    def test_tolerates_the_half_wave_lengths_tapes_use(self):
        # within the reference's ranges (answer 7): 0 bits 120-370, 1 bits 400-1100,
        # a first sync half-wave as long as 440
        for zero, one, sync in ((120, 1100, (440, 250)), (370, 400, (40, 1300))):
            r = self.read(signal([0xA5, 0x3C], zero=zero, one=one, sync=sync), a2=0x0301)
            self.assertEqual(r.outcome, RETURNED, (zero, one))
            self.assertEqual(self.m.peek(0x0300, 2), b"\xA5\x3C", (zero, one))
            self.assertEqual(self.m.screen(hide_cursor=True)[0][:3], "   ", (zero, one))

    def test_short_recording_never_returns(self):
        # answer 6: asked for 4 bytes, 2 recorded: the check byte lands as data
        r = self.read(signal([0x00, 0x01]), cycles=5_000_000)
        self.assertNotEqual(r.outcome, RETURNED)
        self.assertEqual(self.m.peek(0x0300, 4), b"\x00\x01\xFE\x00")

    def test_waits_for_a_signal_before_its_tone(self):
        # monitor.read.entry.001 answer 1: no input, no return, no $C020 access
        # and $2F is written only from the first edge on
        m = text_machine()
        setup_read(m)
        m.poke(0x2F, [0x5C])
        t0 = m.cpu.cycles
        r = m.call("READ", x=0x5A, max_cycles=500_000)
        self.assertNotEqual(r.outcome, RETURNED)
        self.assertEqual(m.peek(0x2F)[0], 0x5C, "$2F before an edge")
        self.assertEqual(m.bus.cassette_out_gaps(since=t0), [])
        self.assertTrue(any(e.addr == 0xC060 for e in m.bus.events if e.cycle >= t0))


class TestMonitorCommands(unittest.TestCase):
    """W and R: "300.303W" writes A1..A2 through WRITE, "300.303R" reads it back
    through READ, called with X = 1 and C set (monitor.cassette.cmd.001)."""

    @classmethod
    def setUpClass(cls):
        from .test_monitor import monitor, type_line
        cls.type_line = staticmethod(type_line)
        m = cls.m = monitor()
        type_line(m, "300:00 01 80 FF")
        cls.t0 = m.cpu.cycles
        cls.r = type_line(m, "300.303W", cycles=12_000_000)
        cls.gaps = m.bus.cassette_out_gaps(since=cls.t0)
        cls.a1 = m.peek(A1L, 2)
        cls.rows = [ln.rstrip() for ln in m.screen(hide_cursor=True)]

    def test_w_writes_the_range_and_comes_back_to_the_prompt(self):
        from harness.machine import WAITING_FOR_KEY
        self.assertEqual(self.r.outcome, WAITING_FOR_KEY)
        # answer 1: X = 1 (no lead gaps) and C set (64 x 256 tone gaps)
        g = self.gaps
        self.assertFalse(any(abs(v - LEAD) <= 4 for v in g[:300]), "no 402-cycle lead")
        tone = g[:16384]
        self.assertTrue(all(abs(v - TONE) <= 4 for v in tone))
        self.assertEqual(sum(1 for v in tone if v >= 655), 64)
        self.assertTrue(abs(g[16384] - 195) <= 6, g[16384:16386])
        self.assertEqual(decode(g[16386:]), [0x00, 0x01, 0x80, 0xFF, 0x81])
        self.assertEqual(self.a1, b"\x04\x03")
        # answer 2: nothing before the tape; the prompt's own blank row
        rows = self.rows
        i = rows.index("*300.303W")
        self.assertEqual(rows[i + 1:i + 3], ["", "*"])

    def read_line(self, gaps, line="300.303R"):
        m = self.m
        m.poke(0x0300, [0] * 4)
        m.bus.play_cassette([300] + [TONE] * 300 + gaps + [TONE] * 4)
        return self.type_line(m, line, cycles=8_000_000)

    def test_r_reads_it_back(self):
        from harness.machine import WAITING_FOR_KEY
        r = self.read_line(self.gaps[-(READ_TONE + 2 + 80):])
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertEqual(self.m.peek(0x0300, 4), b"\x00\x01\x80\xFF")
        rows = [ln.rstrip() for ln in self.m.screen(hide_cursor=True)]
        i = max(k for k, r in enumerate(rows) if r == "*300.303R")
        self.assertEqual(rows[i + 1:i + 3], ["", "*"], "answer 3: no ERR")

    def test_r_says_err_on_a_bad_check(self):
        bad = signal([0x00, 0x00, 0x80, 0xFF], check=check_byte([0x00, 0x01, 0x80, 0xFF]))
        self.read_line(bad[:-4])
        self.assertEqual(self.m.peek(0x0300, 4), b"\x00\x00\x80\xFF")
        # answer 4: ERR on the row below the line, the prompt right after it
        rows = [ln.rstrip() for ln in self.m.screen(hide_cursor=True)]
        i = max(k for k, r in enumerate(rows) if r == "*300.303R")
        self.assertEqual(rows[i + 1:i + 3], ["ERR", "*"])


if __name__ == "__main__":
    unittest.main()
