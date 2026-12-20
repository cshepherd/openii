"""The IIe bus model.  Each behaviour here is a hypothesis written from public
documentation; NEEDS_MAME marks the ones not yet cross-checked against the
MAME tier (tests/smoke has the cross-checks that exist)."""

import unittest

from harness.iie import IIe, decode_char

ROM = bytes(range(256)) * 64   # recognisable, not a real image


class TestMemoryMap(unittest.TestCase):
    def setUp(self):
        self.m = IIe(ROM, ram_fill=0)

    def test_rom_visible_at_reset(self):
        self.assertEqual(self.m.read(0xFFFC), ROM[0x3FFC])
        self.assertEqual(self.m.read(0xD000), ROM[0x1000])

    def test_ramwrt_and_ramrd_route_to_aux(self):
        m = self.m
        m.write(0xC005, 0)       # RAMWRT aux
        m.write(0x2000, 0x42)
        self.assertEqual(m.aux[0x2000], 0x42)
        self.assertEqual(m.read(0x2000), 0x00, "reads still main")
        m.write(0xC003, 0)       # RAMRD aux
        self.assertEqual(m.read(0x2000), 0x42)

    def test_altzp_moves_zero_page_and_stack(self):
        m = self.m
        m.write(0xC009, 0)
        m.write(0x0010, 7)
        m.write(0x01FF, 8)
        self.assertEqual((m.aux[0x10], m.aux[0x1FF]), (7, 8))
        self.assertEqual((m.main[0x10], m.main[0x1FF]), (0, 0))

    def test_80store_page2_overrides_ramwrt_for_text_page(self):
        m = self.m
        m.write(0xC001, 0)       # 80STORE on
        m.read(0xC055)           # PAGE2
        m.write(0x0400, 0x11)
        self.assertEqual(m.aux[0x0400], 0x11)
        m.read(0xC054)
        m.write(0x0400, 0x22)
        self.assertEqual(m.main[0x0400], 0x22)

    def test_80store_hires_region_needs_hires(self):
        m = self.m
        m.write(0xC001, 0)
        m.read(0xC055)
        m.write(0x2000, 0x33)
        self.assertEqual(m.main[0x2000], 0x33, "HIRES off: $2000 is not switched")
        m.read(0xC057)
        m.write(0x2000, 0x44)
        self.assertEqual(m.aux[0x2000], 0x44)


class TestLanguageCard(unittest.TestCase):
    def setUp(self):
        self.m = IIe(ROM, ram_fill=0)

    def test_c083_twice_enables_ram_read_and_write(self):
        m = self.m
        m.read(0xC083)
        m.read(0xC083)
        m.write(0xD000, 0x5A)
        self.assertEqual(m.read(0xD000), 0x5A)
        self.assertTrue(m.sw.lc_bank2)

    def test_single_odd_read_does_not_enable_write(self):
        m = self.m
        m.read(0xC083)
        m.write(0xD000, 0x5A)
        self.assertNotEqual(m.read(0xD000), 0x5A)

    def test_odd_write_interrupts_the_sequence(self):  # NEEDS_MAME: spec 4 "characterize"
        m = self.m
        m.read(0xC083)
        m.write(0xC083, 0)
        m.read(0xC083)
        self.assertFalse(m.sw.lc_write)

    def test_banks_are_distinct(self):
        m = self.m
        m.read(0xC08B)
        m.read(0xC08B)           # bank 1, RAM read/write
        m.write(0xD000, 0x01)
        m.read(0xC083)
        m.read(0xC083)           # bank 2
        m.write(0xD000, 0x02)
        m.read(0xC08B)
        self.assertEqual(m.read(0xD000), 0x01)

    def test_c082_reads_rom_and_protects(self):
        m = self.m
        m.read(0xC083)
        m.read(0xC083)
        m.read(0xC082)
        self.assertEqual(m.read(0xE000), ROM[0x2000])
        self.assertFalse(m.sw.lc_write)

    def test_status_bits(self):
        m = self.m
        m.read(0xC08B)
        self.assertFalse(m.read(0xC011) & 0x80)     # bank 1
        self.assertTrue(m.read(0xC012) & 0x80)      # RAM read


class TestReset(unittest.TestCase):
    def test_reset_restores_memory_switches(self):
        # open.differences.003 answer 5: back before the vector is read
        m = IIe(ROM, ram_fill=0)
        for a in (0xC001, 0xC003, 0xC005, 0xC007, 0xC009, 0xC00B, 0xC00D, 0xC00F):
            m.write(a, 0)
        m.read(0xC08B)                            # bank 1 RAM, write-enabled
        m.read(0xC08B)
        m.read(0xC055)                            # PAGE2: the firmware's
        m.read(0xC057)                            # HIRES: the firmware's
        m.reset()
        sw = m.sw
        self.assertFalse(sw.store80 or sw.ramrd or sw.ramwrt or sw.intcxrom or sw.altzp or sw.slotc3rom)
        self.assertFalse(sw.col80 or sw.altchar)
        self.assertTrue(sw.lc_bank2 and sw.lc_write)
        self.assertFalse(sw.lc_read_ram)
        self.assertTrue(sw.page2 and sw.hires, "the other display switches are left to firmware")


class TestCxRom(unittest.TestCase):
    def setUp(self):
        self.m = IIe(ROM, ram_fill=0)

    def test_intcxrom_selects_internal(self):
        m = self.m
        m.write(0xC007, 0)
        self.assertEqual(m.read(0xC600), ROM[0x0600])

    def test_internal_c3_sets_c8_latch_and_cfff_clears_it(self):
        m = self.m
        self.assertFalse(m.sw.slotc3rom)            # power-on: internal C3
        m.read(0xC300)
        self.assertTrue(m.sw.intc8rom)
        self.assertEqual(m.read(0xC800), ROM[0x0800])
        m.read(0xCFFF)
        self.assertFalse(m.sw.intc8rom)

    def test_slot_rom_card(self):
        m = self.m
        m.slot_rom[6] = bytes([0xA6] * 256)
        self.assertEqual(m.read(0xC6FF), 0xA6)


class TestFloatingBus(unittest.TestCase):
    def test_empty_slot_space_is_not_zero(self):
        m = IIe(ROM, ram_fill=0)
        lows = {m.read(0xC0F0) for _ in range(64)}
        self.assertGreater(len(lows), 8, "floating bus must not read as constant zero")

    def test_status_low_bits_are_the_keyboard_latch(self):
        # basic.hires.switches.001 notes: $C015 read $0D after Return
        m = IIe(ROM, ram_fill=0)
        m.type_keys(b"\r")
        m.read(0xC010)
        self.assertEqual({m.read(0xC015) & 0x7F for _ in range(16)}, {0x0D})
        m.type_keys(b"A")
        self.assertEqual(m.read(0xC01A) & 0x7F, 0x41)

    def test_same_seed_same_noise(self):
        a = [IIe(ROM, seed=5).read(0xC0F0) for _ in range(1)]
        b = [IIe(ROM, seed=5).read(0xC0F0) for _ in range(1)]
        self.assertEqual(a, b)


class TestKeyboard(unittest.TestCase):
    def test_latch_strobe_and_queue(self):
        m = IIe(ROM, ram_fill=0)
        self.assertFalse(m.read(0xC000) & 0x80)
        m.type_keys("AB")
        self.assertEqual(m.read(0xC000), 0xC1)
        self.assertEqual(m.read(0xC000), 0xC1, "reading does not clear")
        m.read(0xC010)
        self.assertEqual(m.read(0xC000), 0xC2)
        m.write(0xC010, 0)
        self.assertEqual(m.read(0xC000), 0x42)

    def test_newline_is_return(self):
        m = IIe(ROM, ram_fill=0)
        m.type_keys("\n")
        self.assertEqual(m.read(0xC000), 0x8D)


class TestCassette(unittest.TestCase):
    """Cassette input and output.  NEEDS_MAME: the input's idle level and
    polarity (monitor.cassette.001 will give a recorded signal to compare)."""

    def machine(self):
        m = IIe(ROM, ram_fill=0)
        self.now = 1000
        m.cycle_source = lambda: self.now
        return m

    def test_nothing_played_reads_low(self):
        m = self.machine()
        for self.now in (0, 10**6):
            self.assertFalse(m.read(0xC060) & 0x80)

    def test_played_signal_flips_at_each_gap(self):
        m = self.machine()
        m.play_cassette([100, 250])
        seen = []
        for self.now in (1000, 1099, 1100, 1349, 1350, 10**6):
            seen.append(bool(m.read(0xC060) & 0x80))
        self.assertEqual(seen, [False, False, True, True, False, False])

    def test_starting_level(self):
        m = self.machine()
        m.play_cassette([100], level=True)
        self.assertTrue(m.read(0xC060) & 0x80)
        self.now = 1100
        self.assertFalse(m.read(0xC060) & 0x80)

    def test_output_gaps_count_every_access(self):
        m = self.machine()
        for self.now, op in ((10, "r"), (60, "w"), (75, "r")):
            m.read(0xC020) if op == "r" else m.write(0xC020, 0)
        self.now = 90
        m.read(0xC030)                      # the speaker is not the cassette
        self.assertEqual(m.cassette_out_gaps(), [50, 15])
        self.assertEqual(m.cassette_out_gaps(since=60), [15])


class TestScreenDecode(unittest.TestCase):
    def test_decode(self):
        self.assertEqual(decode_char(0xC1), "A")
        self.assertEqual(decode_char(0x81), "A")
        self.assertEqual(decode_char(0x01), "A")    # inverse
        self.assertEqual(decode_char(0x41), "A")    # flashing
        self.assertEqual(decode_char(0xE1), "a")
        self.assertEqual(decode_char(0xA0), " ")
        self.assertEqual(decode_char(0xAA), "*")


if __name__ == "__main__":
    unittest.main()
