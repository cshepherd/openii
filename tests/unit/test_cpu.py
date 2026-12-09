"""The 65C02 core: the behaviours OpenII firmware leans on, and agreement
with the independent opcode table.  The full conformance run is
tools/cpu_conformance.py (Klaus Dormann's suites, ~40 s)."""

import unittest

from harness import opcodes
from harness.cpu65c02 import (CPU, FLAG_C, FLAG_D, FLAG_I, FLAG_N, FLAG_V, FLAG_Z,
                              UndefinedOpcode, instruction_sizes, legal_opcodes)


class Flat:
    def __init__(self):
        self.m = bytearray(0x10000)

    def read(self, a):
        return self.m[a]

    def write(self, a, v):
        self.m[a] = v


def cpu_with(code: list[int], at: int = 0x0300):
    bus = Flat()
    bus.m[at:at + len(code)] = bytes(code)
    c = CPU(bus)
    c.pc = at
    return c, bus


class TestTables(unittest.TestCase):
    def test_core_and_table_agree_on_opcodes(self):
        self.assertEqual(set(legal_opcodes()), set(opcodes.OPCODES))

    def test_core_and_table_agree_on_lengths(self):
        sizes = instruction_sizes()
        for op in opcodes.OPCODES:
            want = 2 if op == 0x00 else opcodes.length(op)
            self.assertEqual(sizes[op], want, f"${op:02X} {opcodes.OPCODES[op]}")

    def test_no_rockwell_or_wdc_only_opcodes(self):
        for op in (0x07, 0x0F, 0x87, 0x8F, 0xCB, 0xDB):
            self.assertNotIn(op, legal_opcodes())

    def test_undefined_opcode_is_an_error_by_default(self):
        c, _ = cpu_with([0x02, 0x00])
        with self.assertRaises(UndefinedOpcode):
            c.step()
        self.assertEqual(c.pc, 0x0300, "PC stays on the faulting opcode")

    def test_undefined_opcode_widths_when_lenient(self):
        for op, size in ((0x02, 2), (0x5C, 3), (0x03, 1), (0xDC, 3)):
            c, _ = cpu_with([op, 0, 0])
            c.strict = False
            c.step()
            self.assertEqual(c.pc, 0x0300 + size, f"${op:02X}")


class TestCMOSBehaviour(unittest.TestCase):
    def test_jmp_indirect_has_no_page_wrap_bug(self):
        c, bus = cpu_with([0x6C, 0xFF, 0x10])
        bus.m[0x10FF] = 0x34
        bus.m[0x1100] = 0x12
        bus.m[0x1000] = 0x99
        c.step()
        self.assertEqual(c.pc, 0x1234)

    def test_brk_clears_decimal_and_pushes_b(self):
        c, bus = cpu_with([0xF8, 0x00, 0xEA])
        bus.m[0xFFFE:0x10000] = bytes([0x00, 0x20])
        c.step()
        c.step()
        self.assertEqual(c.pc, 0x2000)
        self.assertFalse(c.p & FLAG_D)
        self.assertTrue(c.p & FLAG_I)
        self.assertEqual(bus.m[0x1FF], 0x03)          # PCH
        self.assertEqual(bus.m[0x1FE], 0x03)          # PCL: BRK+2
        self.assertTrue(bus.m[0x1FD] & 0x10)          # B set in the pushed P

    def test_bit_immediate_touches_only_z(self):
        c, _ = cpu_with([0xA9, 0x01, 0x89, 0xC0])
        c.p |= FLAG_N | FLAG_V
        c.step()
        c.step()
        self.assertTrue(c.p & FLAG_Z)
        self.assertTrue(c.p & FLAG_V)

    def test_decimal_adc_sets_nz_from_result(self):
        c, _ = cpu_with([0xF8, 0x18, 0xA9, 0x99, 0x69, 0x01])
        for _ in range(4):
            c.step()
        self.assertEqual(c.a, 0x00)
        self.assertTrue(c.p & FLAG_C)
        self.assertTrue(c.p & FLAG_Z, "65C02 Z reflects the decimal result")

    def test_decimal_costs_one_cycle(self):
        c, _ = cpu_with([0x69, 0x01, 0xF8, 0x69, 0x01])
        self.assertEqual(c.step(), 2)
        c.step()
        self.assertEqual(c.step(), 3)

    def test_decimal_sbc(self):
        c, _ = cpu_with([0xF8, 0x38, 0xA9, 0x10, 0xE9, 0x01])
        for _ in range(4):
            c.step()
        self.assertEqual(c.a, 0x09)
        self.assertTrue(c.p & FLAG_C)

    def test_stz_tsb_trb_bra_phx(self):
        c, bus = cpu_with([0xA9, 0x0F, 0x85, 0x10, 0x64, 0x10, 0x04, 0x10,
                           0xA9, 0x03, 0x14, 0x10, 0xA2, 0x55, 0xDA, 0x80, 0xFE])
        c.sp = 0xFF
        for _ in range(4):
            c.step()
        self.assertEqual(bus.m[0x10], 0x0F)       # STZ then TSB #$0F
        self.assertTrue(c.p & FLAG_Z)             # TSB tested $00 & $0F
        c.step()
        c.step()
        self.assertEqual(bus.m[0x10], 0x0C)       # TRB #$03
        c.step()
        c.step()
        self.assertEqual(bus.m[0x1FF], 0x55)      # PHX
        pc = c.pc
        c.step()
        self.assertEqual(c.pc, pc)                # BRA *

    def test_zp_indirect(self):
        c, bus = cpu_with([0xB2, 0x20])
        bus.m[0x20:0x22] = bytes([0x00, 0x40])
        bus.m[0x4000] = 0x80
        c.step()
        self.assertEqual(c.a, 0x80)
        self.assertTrue(c.p & FLAG_N)

    def test_jsr_rts_and_cycles(self):
        c, bus = cpu_with([0x20, 0x00, 0x40, 0xEA])
        bus.m[0x4000] = 0x60
        c.sp = 0xFF
        self.assertEqual(c.step(), 6)
        self.assertEqual(c.pc, 0x4000)
        self.assertEqual(c.step(), 6)
        self.assertEqual(c.pc, 0x0303)
        self.assertEqual(c.sp, 0xFF)

    def test_branch_page_cross_penalty(self):
        c, _ = cpu_with([0xD0, 0x10], at=0x02F0)    # BNE to $0302: crosses
        c.p &= ~FLAG_Z
        self.assertEqual(c.step(), 4)

    def test_absx_read_page_cross_penalty(self):
        c, _ = cpu_with([0xBD, 0xFF, 0x20])
        c.x = 1
        self.assertEqual(c.step(), 5)

    def test_compare_sets_carry(self):
        c, _ = cpu_with([0xA9, 0x10, 0xC9, 0x10])
        c.step()
        c.step()
        self.assertTrue(c.p & FLAG_C and c.p & FLAG_Z)


if __name__ == "__main__":
    unittest.main()
