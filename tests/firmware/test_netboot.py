"""The network boot (src/reset/netboot.s, docs/netboot.md) against the
simulator's W5100 (harness/w5100.py), and what became of the cassette."""

import random
import unittest

from harness.machine import (DEFAULT_ROM, STOPPED_AT, TIMEOUT, TRAP_UNSUPPORTED,
                             WAITING_FOR_KEY, Machine)
from harness.w5100 import ADDR_HI, ADDR_LO, DATA, MODE, OPEN, SEND, W5100
from tests.firmware.test_firmware import boot_card, booted

BOOT0 = random.Random(0x6503).randbytes(1024)
SECOND = 1_020_484
NO_SERVER = 12 * SECOND


def serve(card, _datagram):
    card.deliver(BOOT0)


def net_machine(slot=3, **kw) -> tuple[Machine, W5100]:
    m = Machine()
    card = W5100(**kw)
    card.cycle_source = lambda: m.cpu.cycles
    m.bus.slot_io[slot] = card
    return m, card


class Latch:
    """A card whose $C0x4 keeps what is written, less bit 7; not a W5100."""
    def __init__(self):
        self.v = 0

    def read(self, reg):
        return self.v if reg == MODE else None

    def write(self, reg, v):
        if reg == MODE:
            self.v = v & 0x7F


class TestNetboot(unittest.TestCase):
    def assert_boot0(self, m, r, slot, sp=0xFD):
        self.assertEqual((r.outcome, r.pc), (STOPPED_AT, 0x0800), r.detail)
        self.assertEqual(m.peek(0x0800, 1024), BOOT0)
        self.assertEqual((r.x, r.sp, m.peek(0x07F8)[0]), (slot << 4, sp, 0xC0 | slot))
        self.assertFalse(m.bus.sw.intcxrom, "the slots' ROMs are back")

    def test_boots_from_every_slot(self):
        for slot in range(1, 8):
            with self.subTest(slot=slot):
                m, card = net_machine(slot, on_send=serve)
                r = m.boot(max_cycles=NO_SERVER, stop_at={0x0800})
                self.assert_boot0(m, r, slot)
                self.assertEqual(len(card.sent), 1)
                # the sender, as the chip gives it: address, port, length
                self.assertEqual(m.peek(0x3C, 8), bytes([192, 168, 1, 9, 0x19, 0x67, 0x04, 0x00]))

    def test_only_boot0s_page_range_is_loaded(self):
        m, _ = net_machine(on_send=serve)
        before = m.peek(0x07FF) + m.peek(0x0C00)
        m.boot(max_cycles=NO_SERVER, stop_at={0x0800})
        self.assertEqual(m.peek(0x07FF) + m.peek(0x0C00), before)

    def test_the_request(self):
        m, card = net_machine(on_send=serve)
        m.boot(max_cycles=NO_SERVER, stop_at={0x0800})
        d = card.sent[0]
        self.assertEqual(d.payload, b"OPENII-BOOT0\x01")
        self.assertEqual((d.dst_mac, d.dst_ip, d.dst_port), (b"\xFF" * 6, b"\xFF" * 4, 6503))
        self.assertEqual((d.src_mac, d.src_ip, d.src_port), (b"\x02OII\x00\x01", bytes(4), 6503))

    def test_no_server_asks_eight_times_then_goes_on(self):
        m, card = net_machine()
        r = m.boot(max_cycles=NO_SERVER, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertEqual(m.screen()[2][0], "]", "BASIC, as with no card")
        self.assertEqual(len(card.sent), 8)
        gaps = [b.cycle - a.cycle for a, b in zip(card.sent, card.sent[1:])]
        self.assertTrue(all(0.95 * SECOND < g < 1.15 * SECOND for g in gaps), gaps)

    def test_a_late_server_is_heard(self):
        m, card = net_machine(on_send=lambda c, d: len(c.sent) == 5 and c.deliver(BOOT0))
        self.assert_boot0(m, m.boot(max_cycles=NO_SERVER, stop_at={0x0800}), 3)

    def test_other_datagrams_are_stepped_over(self):
        # another machine's request, sizes next to boot0's, an empty one, and
        # 1024 + 256: none is run; boot0 behind them is
        for junk in ([b"OPENII-BOOT0\x01"], [bytes(1023)], [bytes(1025)], [b""], [bytes(1280)], [bytes(4)],
                     [b"OPENII-BOOT0\x01", bytes(300), b"x"]):
            with self.subTest(junk=[len(j) for j in junk]):
                def send(c, d, junk=junk):
                    if len(c.sent) == 1:
                        for j in junk:
                            self.assertTrue(c.deliver(j))
                    if len(c.sent) == 2:
                        self.assertTrue(c.deliver(BOOT0), "the junk's room was given back")
                m, card = net_machine(on_send=send)
                self.assert_boot0(m, m.boot(max_cycles=NO_SERVER, stop_at={0x0800}), 3)

    def test_a_flood_does_not_hold_the_boot_up(self):
        def flood(c, d):
            while c.deliver(bytes(8)):
                pass
        m, card = net_machine(on_send=flood)
        r = m.boot(max_cycles=NO_SERVER, stop_when_waiting=True)
        self.assertEqual((r.outcome, len(card.sent)), (WAITING_FOR_KEY, 8))

    def test_buffers_may_wrap_anywhere(self):
        for p in (0x07FF, 0x0400, 0x07F9, 0x0555, 0xFFF8, 0xFE00):
            with self.subTest(pointer=f"{p:04X}"):
                m, card = net_machine(pointer0=p, on_send=serve)
                self.assert_boot0(m, m.boot(max_cycles=NO_SERVER, stop_at={0x0800}), 3)
                self.assertEqual(card.sent[0].payload, b"OPENII-BOOT0\x01")

    def test_the_socket_is_left_drained(self):
        m, card = net_machine(on_send=serve)
        m.boot(max_cycles=NO_SERVER, stop_at={0x0800})
        self.assertEqual(card.rx_rd, card.rx_wr)
        self.assertTrue(card.open)


class TestSlotOrder(unittest.TestCase):
    def slots_touched(self, m) -> set[int]:
        return {(e.addr >> 4 & 0xF) - 8 for e in m.bus.events if 0xC090 <= e.addr <= 0xC0FF}

    def test_a_bootable_card_above_boots_first_and_is_not_probed(self):
        m, card = net_machine(3, on_send=serve)
        m.bus.slot_rom[6] = boot_card()
        r = m.boot(max_cycles=NO_SERVER, stop_at={0x0800, 0xC600})
        self.assertEqual((r.pc, r.a, r.x, r.y, r.sp, r.p & 0xC3), (0xC600, 0x20, 0x00, 0xFF, 0xFD, 0x81))
        self.assertEqual((card.resets, self.slots_touched(m)), (0, {7}), "only the empty slot 7 was asked")

    def test_a_network_card_above_is_asked_first(self):
        m, _ = net_machine(7, on_send=serve)
        m.bus.slot_rom[6] = boot_card()
        self.assertEqual(m.boot(max_cycles=NO_SERVER, stop_at={0x0800, 0xC600}).pc, 0x0800)

    def test_with_no_answer_the_disk_below_boots_as_ever(self):
        m, card = net_machine(7)
        m.bus.slot_rom[6] = boot_card()
        r = m.boot(max_cycles=NO_SERVER, stop_at={0x0800, 0xC600})
        self.assertEqual((r.pc, r.a, r.x, r.y, r.sp, r.p & 0xC3), (0xC600, 0x20, 0x00, 0xFF, 0xFD, 0x81))
        self.assertEqual((len(card.sent), m.peek(0x00, 2)), (8, b"\x00\xC6"))

    def test_a_disk_card_that_gives_up_leads_to_the_network(self):
        m, _ = net_machine(3, on_send=serve)
        m.bus.slot_rom[7] = boot_card(give_up=True)
        self.assertEqual(m.boot(max_cycles=NO_SERVER, stop_at={0x0800}).pc, 0x0800)

    def test_a_warm_reset_does_not_ask(self):
        m, card = net_machine()
        m.boot(max_cycles=NO_SERVER, stop_when_waiting=True)
        resets = card.resets
        self.assertEqual(m.boot(stop_when_waiting=True).outcome, WAITING_FOR_KEY)
        self.assertEqual(card.resets, resets)

    def test_ctrl_reset_during_the_wait_goes_to_basic(self):
        m, card = net_machine()
        self.assertEqual(m.boot(max_cycles=3 * SECOND).outcome, TIMEOUT)
        n = len(card.sent)
        self.assertIn(n, (3, 4), "in the middle of asking")
        self.assertEqual(m.boot(max_cycles=SECOND, stop_when_waiting=True).outcome, WAITING_FOR_KEY)
        self.assertEqual((m.screen(hide_cursor=True)[23].rstrip(), len(card.sent)), ("]", n))

    def test_a_card_that_only_keeps_its_mode_is_not_taken(self):
        m = Machine()
        m.bus.slot_io[4] = Latch()
        r = m.boot(max_cycles=SECOND, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, "and costs no wait")

    def test_empty_slots_get_mode_writes_only(self):
        m = Machine()
        m.boot(stop_when_waiting=True)
        w = [(e.addr & 0xF, e.value) for e in m.bus.events if 0xC090 <= e.addr <= 0xC0FF and e.kind == "w"]
        self.assertEqual({a for a, _ in w}, {MODE})
        self.assertLessEqual({v for _, v in w}, {0x80, 0x03})

    def test_every_access_crosses_a_page(self):
        """The card is reached through abs,X from bases in page $BF, so an
        indexed store's early read of its target misses the card."""
        bases = set()
        for slot in (1, 7):
            m, card = net_machine(slot, on_send=serve)

            def watched(fn, m=m):
                def access(*a):
                    bases.add(m.bus.peek(m.cpu.pc - 1))     # the operand's high byte
                    return fn(*a)
                return access
            card.read, card.write = watched(card.read), watched(card.write)
            self.assertEqual(m.boot(max_cycles=NO_SERVER, stop_at={0x0800}).pc, 0x0800)
        self.assertEqual(bases, {0xBF})


class TestModel(unittest.TestCase):
    """The card model refuses what would hide a fault in the firmware."""
    def card(self):
        c = W5100()
        c.write(MODE, 3)
        return c

    def put(self, c, addr, *data):
        c.write(ADDR_HI, addr >> 8)
        c.write(ADDR_LO, addr & 0xFF)
        for b in data:
            c.write(DATA, b)

    def test_a_closed_socket_and_tcp_are_refused(self):
        c = self.card()
        with self.assertRaises(AssertionError):
            self.put(c, 0x0401, SEND)
        with self.assertRaises(AssertionError):
            self.put(c, 0x0400, 0x01, OPEN)
        self.assertFalse(c.deliver(BOOT0))

    def test_plain_send_sends_nothing_and_ports_count(self):
        c = self.card()
        self.put(c, 0x001A, 0x55, 0x55)
        self.put(c, 0x0404, 0x19, 0x67)
        self.put(c, 0x0400, 0x02, OPEN)
        self.put(c, 0x0424, 0x00, 0x05)
        self.put(c, 0x0401, SEND)
        self.assertEqual(c.sent, [])
        self.assertFalse(c.deliver(b"x", to_port=6502))
        self.assertTrue(c.deliver(b"x"))

    def test_the_address_steps_past_the_buffers_end(self):
        c = self.card()
        self.put(c, 0x67FF, 0xAA, 0xBB)
        self.assertEqual((c.mem[0x67FF], c.mem[0x6800], c.mem[0x6000]), (0xAA, 0xBB, 0))

    def test_a_firmware_that_takes_any_length_is_caught(self):
        # NOP out the length's two branches (BNE :skip): junk is then run
        rom = bytearray(DEFAULT_ROM.read_bytes())
        at = rom.index(bytes([0xA5, 0x42, 0xC9, 0x04, 0xD0]), 0x100, 0x300)
        rom[at + 4:at + 6] = b"\xEA\xEA"
        rom[at + 8:at + 10] = b"\xEA\xEA"
        m = Machine(rom=bytes(rom))
        m.bus.slot_io[3] = W5100(on_send=lambda c, d: c.deliver(bytes(300)))
        with self.assertRaisesRegex(AssertionError, "past what was received"):
            m.boot(max_cycles=SECOND, stop_at={0x0800})


class TestNoCassette(unittest.TestCase):
    """The cassette is gone on this branch, and says so (spec 6.E)."""
    def test_read_and_write_are_reported(self):
        for name in ("READ", "WRITE"):
            self.assertEqual(Machine().call(name).outcome, TRAP_UNSUPPORTED, name)

    def test_basics_tape_statements_are_syntax_errors(self):
        for text in ("SAVE", "LOAD", "STORE A", "RECALL A", "SHLOAD"):
            m = booted()
            m.bus.type_keys(text.encode() + b"\r")
            self.assertEqual(m.run(5_000_000, stop_when_waiting=True).outcome, WAITING_FOR_KEY, text)
            self.assertIn("?SYNTAX ERROR", [ln.rstrip() for ln in m.screen()], text)

    def test_a_program_that_names_them_still_lists(self):
        m = booted()
        m.bus.type_keys(b"10 SAVE : LOAD : STORE A\rLIST\r")
        m.run(5_000_000, stop_when_waiting=True)
        self.assertTrue(any("SAVE" in ln and "LOAD" in ln and "STORE" in ln for ln in m.screen()[4:]), m.screen())

    def test_the_monitors_w_and_r_do_nothing(self):
        for text in (b"300.303W", b"300.303R"):
            m = booted()
            m.bus.type_keys(b"CALL -151\r")
            m.run(5_000_000, stop_when_waiting=True)
            m.poke(0x0300, [1, 2, 3, 4])
            since = m.cpu.cycles
            m.bus.type_keys(text + b"\r")
            self.assertEqual(m.run(5_000_000, stop_when_waiting=True).outcome, WAITING_FOR_KEY)
            self.assertEqual(m.peek(0x0300, 4), bytes([1, 2, 3, 4]))
            ev = [e.addr for e in m.bus.events if e.cycle >= since]
            self.assertFalse([a for a in ev if 0xC020 <= a <= 0xC02F or a == 0xC060])
            self.assertTrue([a for a in ev if 0xC030 <= a <= 0xC03F], "the bell")


if __name__ == "__main__":
    unittest.main()
