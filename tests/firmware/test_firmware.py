"""Property tests of OpenII firmware in the fast tier.

These check behaviour stated in public documentation, independent of any
reference ROM (spec section 8: "add property tests independent of original
firmware").  They do NOT establish compatibility: register/flag contracts
measured against the reference live in tests/contracts and are judged by
tools/contracts.py.

Needs dist/ (run tools/build.py first; tools/gate.sh does).
"""

import json
import unittest

from harness.conformance import openii_only
from harness.machine import (DEFAULT_SYMS, HOOK_STOP, REPO, RETURNED,
                             TRAP_UNSUPPORTED, WAITING_FOR_KEY, Machine, image_bytes)
from harness.machine import fill_trap_addr as machine_fill_trap_addr

WNDLFT, WNDWDTH, WNDTOP, WNDBTM, CH, CV, BASL, BASH = 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x28, 0x29
INVFLG, PROMPT, CSWL, KSWL, RNDL = 0x32, 0x33, 0x36, 0x38, 0x4E


def row_base(row: int) -> int:
    return 0x0400 + (row & 7) * 0x80 + (row >> 3) * 0x28


def is_screen_hole(addr: int) -> bool:
    return 0x0400 <= addr < 0x0800 and (addr & 0x7F) >= 0x78


def text_machine(left=0, width=40, top=0, bottom=24, ch=0, cv=0, fill=0xA0) -> Machine:
    m = Machine()
    m.poke(WNDLFT, [left, width, top, bottom, ch, cv])
    m.poke(INVFLG, 0xFF)
    cout1, keyin = m.syms["COUT1"], m.syms["KEYIN"]
    m.poke(CSWL, [cout1 & 0xFF, cout1 >> 8, keyin & 0xFF, keyin >> 8])
    for r in range(24):
        b = row_base(r)
        m.poke(b, [fill] * 40)
    assert m.call("VTAB").outcome == RETURNED
    return m


def booted() -> Machine:
    m = Machine()
    r = m.boot(stop_when_waiting=True)
    assert r.outcome == WAITING_FOR_KEY, (r.outcome, r.detail)
    return m


_banner: list[str] = []


def banner() -> str:
    """Row 0 after a cold start, read from the image under test.  Each work
    prints its own name there, never the reference's text
    (monitor.fb60.banner.001); OpenII's is pinned in
    TestReset.test_the_banner_is_openiis."""
    if not _banner:
        _banner.append(booted().screen()[0].strip())
    assert _banner[0], "no banner on row 0 after a cold start"
    return _banner[0]


class TestReset(unittest.TestCase):
    @openii_only("OpenII's own name; another work prints its own")
    def test_the_banner_is_openiis(self):
        self.assertEqual(banner(), "OPENII ROM 1.0")

    def test_cold_boot_reaches_prompt_with_banner(self):
        m = booted()
        screen = m.screen()
        self.assertTrue(screen[0].strip(), "a banner on row 0")            # drawn as $FB60 draws it
        # no bootable card: BASIC's prompt on row 2 (reset.cold.prompt.001 answer 1)
        self.assertEqual((screen[1].strip(), screen[2][0], m.peek(0x25)[0]), ("", "]", 2))

    def test_cold_boot_leaves_valid_reset_vector_and_hooks(self):
        m = booted()
        soft = m.peek(0x03F2, 3)
        self.assertEqual(soft[2], soft[1] ^ 0xA5, "power-up byte validates SOFTEV")
        self.assertEqual(m.peek(CSWL, 2), bytes([m.syms["COUT1"] & 0xFF, m.syms["COUT1"] >> 8]))
        self.assertEqual(m.peek(KSWL, 2), bytes([m.syms["KEYIN"] & 0xFF, m.syms["KEYIN"] >> 8]))

    def test_warm_reset_jumps_through_valid_softev(self):
        m = booted()
        m.poke(0x03F2, [0x00, 0x09, 0x09 ^ 0xA5])
        m.hook(0x0900, lambda mm, c: "stop")
        m.poke(0x0400, 0xC1)                       # screen content to survive
        r = m.boot(max_cycles=200_000)
        self.assertEqual(r.outcome, HOOK_STOP)
        self.assertEqual(m.peek(0x0400), b"\xC1", "warm reset does not clear the screen")

    def test_warm_reset_sounds_bell1_before_the_jump(self):
        # open.differences.002 answer 1: with SOFTEV in RAM, 192 toggles of
        # $C030 546 apart, the first 12,581 cycles after the reset (BELL1's
        # silence first), all before the routine is entered at 116,924;
        # the screen not moved.  Here within a few hundred cycles of those
        m = booted()
        m.poke(0x03F2, [0x00, 0x09, 0x09 ^ 0xA5])
        m.hook(0x0900, lambda mm, c: "stop")
        m.poke(0x0400, 0xC1)
        m.bus.events.clear()
        t0 = m.cpu.cycles
        self.assertEqual(m.boot(max_cycles=200_000).outcome, HOOK_STOP)
        tone = [e.cycle - t0 for e in m.bus.events if e.addr == 0xC030]
        self.assertEqual(len(tone), 192)
        self.assertEqual({b - a for a, b in zip(tone, tone[1:])}, {546})
        self.assertLess(abs(tone[0] - 12_581), 400, tone[0])
        self.assertLess(abs(m.cpu.cycles - t0 - 116_924), 400, m.cpu.cycles - t0)
        self.assertEqual(m.peek(0x0400), b"\xC1")

    def test_ctrl_reset_after_the_no_card_start_goes_to_basic(self):  # reset.warm.basic.001
        m = booted()
        self.assertEqual(m.peek(0x03F2, 3), bytes([0x03, 0xE0, 0xE0 ^ 0xA5]), "BASIC's warm start, valid")

        def typed(text):
            m.bus.type_keys(text.encode() + b"\r")
            self.assertEqual(m.run(30_000_000, stop_when_waiting=True).outcome, WAITING_FOR_KEY)

        def ctrl_reset():
            self.assertEqual(m.boot(stop_when_waiting=True).outcome, WAITING_FOR_KEY)
            return [ln.rstrip() for ln in m.screen(hide_cursor=True)], m.peek(0x25)[0]

        typed("10 PRINT 1")
        typed("POKE -16301,0")                         # MIXED on (answer 6: kept)
        rows, cv = ctrl_reset()
        self.assertEqual((rows[23], cv, m.bus.sw.mixed, m.bus.sw.text), ("]", 23, True, True))
        typed("LIST")                                  # answer 3: line 10 kept
        self.assertIn(" 10  PRINT 1", [ln.rstrip() for ln in m.screen()])
        typed("CALL -151")                             # answer 4: from the Monitor too
        rows, cv = ctrl_reset()
        self.assertEqual((rows[23], cv), ("]", 23))

    def test_invalid_power_up_byte_cold_starts(self):
        m = booted()
        m.poke(0x03F2, [0x00, 0x09, 0x00])
        m.hook(0x0900, lambda mm, c: "stop")
        r = m.boot(stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertEqual(m.screen()[0].strip(), banner())

    def test_open_apple_forces_cold_start(self):
        m = booted()
        m.poke(0x03F2, [0x00, 0x09, 0x09 ^ 0xA5])
        m.hook(0x0900, lambda mm, c: "stop")
        m.bus.buttons[0] = True
        r = m.boot(stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)

    def test_reset_sets_display_switches(self):
        # The memory switches are reset by hardware (IIe.reset); the display
        # switches are the firmware's job.
        m = Machine()
        sw = m.bus.sw
        sw.col80 = sw.altchar = sw.page2 = sw.mixed = True
        sw.text = False
        m.boot(stop_when_waiting=True)
        self.assertFalse(sw.col80 or sw.altchar or sw.page2)
        self.assertTrue(sw.text)
        self.assertTrue(sw.mixed, "MIXED is left alone (reset.warm.basic.001 answer 6)")

    # open.differences.001 answer 1 (.002 answer 1): every I/O access of a
    # Ctrl-Reset other than the tone's $C030, in order, up to the jump
    # through SOFTEV; .003 answer 5: the same list whatever the switches
    # were, since the hardware's reset has put them back already.
    RESET_IO = [("r", 0xC056), ("r", 0xC054), ("r", 0xC051),
                ("r", 0xC015), ("w", 0xC007), ("r", 0xC01F), ("w", 0xC006),
                ("r", 0xC015), ("w", 0xC007), ("w", 0xC006),
                ("r", 0xC015), ("w", 0xC007), ("w", 0xC006),
                ("r", 0xC058), ("r", 0xC05A),
                ("r", 0xC015), ("w", 0xC007), ("r", 0xC05D), ("r", 0xC05F),
                ("r", 0xC062), ("r", 0xC061), ("w", 0xC00B), ("w", 0xC006),
                ("w", 0xC007), ("r", 0xC01C), ("r", 0xC018), ("w", 0xC001),
                ("w", 0xC055), ("w", 0xC054), ("w", 0xC000), ("w", 0xC00A),
                ("w", 0xC006), ("r", 0xCFFF), ("r", 0xC010), ("r", 0xC01F)]

    def reset_io(self, m, setup=lambda m: None):
        """Ctrl-Reset at BASIC's prompt with SOFTEV at $0380: the I/O up to
        $0380, the tone's apart, and the tone's count."""
        m.poke(0x03F2, [0x80, 0x03, 0x03 ^ 0xA5])
        m.hook(0x0380, lambda mm, c: "stop")
        setup(m)
        seen, touch = [], m.bus._cx_touch

        def cfff(addr):
            if addr == 0xCFFF:
                seen.append((m.cpu.cycles, "r", addr))
            touch(addr)
        m.bus._cx_touch = cfff
        m.bus.events.clear()
        self.assertEqual(m.boot(max_cycles=200_000).outcome, HOOK_STOP)
        m.bus._cx_touch = touch
        seen += [(e.cycle, e.kind, e.addr) for e in m.bus.events if e.addr != 0xC030]
        tone = sum(e.addr == 0xC030 for e in m.bus.events)
        return [(k, a) for _, k, a in sorted(seen, key=lambda t: t[0])], tone

    def test_ctrl_reset_makes_the_measured_io_whatever_the_switches(self):
        sw_keys = ("altchar", "col80", "store80", "page2", "ramrd", "ramwrt", "altzp",
                   "lc_read_ram", "lc_bank2", "lc_write")

        def lc_bank1_ram_write(m):
            m.bus.read(0xC08B)
            m.bus.read(0xC08B)
        setups = {"usual": lambda m: None,
                  "ALTCHAR": lambda m: m.bus.write(0xC00F, 0),
                  "80VID": lambda m: m.bus.write(0xC00D, 0),
                  "80STORE": lambda m: m.bus.write(0xC001, 0),
                  "PAGE2": lambda m: m.bus.read(0xC055),
                  "card bank 1": lc_bank1_ram_write}
        for name, setup in setups.items():
            with self.subTest(name):
                m = booted()
                io, tone = self.reset_io(m, setup)
                self.assertEqual(io, self.RESET_IO)
                self.assertEqual(tone, 192)
                sw = m.bus.sw
                self.assertEqual({k: getattr(sw, k) for k in sw_keys},
                                 {**dict.fromkeys(sw_keys, False), "lc_bank2": True, "lc_write": True})

    def test_ctrl_reset_writes_05fb_by_04fb(self):
        # open.differences.007 answer 3: written ($17, CV's new row) when
        # $04FB has none of bits 1, 2, 4, 6, 7 set; else left
        written = (0x00, 0x01, 0x08, 0x09, 0x20, 0x21, 0x28, 0x29)
        left = (0x02, 0x03, 0x04, 0x0A, 0x0C, 0x10, 0x18, 0x22, 0x24, 0x30, 0x3F, 0x40, 0x60, 0x7F,
                0x80, 0xA0, 0xBF, 0xC0, 0xFE, 0xFF)
        for v in written + left:
            with self.subTest(m80=hex(v)):
                m = booted()
                m.poke(0x04FB, v)
                m.poke(0x05FB, 0x05)
                self.assertEqual(m.boot(stop_when_waiting=True).outcome, WAITING_FOR_KEY)
                self.assertEqual((m.peek(0x05FB)[0], m.peek(0x04FB)[0], m.peek(CV)[0]),
                                 (0x17 if v in written else 0x05, 0xFF, 0x17))

    def test_ctrl_reset_writes_aux_0400_twice_under_page2(self):
        # open.differences.004 answer 4: between the $C055 and the $C054,
        # 26 cycles apart, two writes to auxiliary $0400: a test value 8
        # cycles after the $C055 (the value is withheld), then the old byte
        # back at 16; auxiliary $0400-$07FF ends unchanged.
        for old in (0x00, 0xA0):
            with self.subTest(old=old):
                m = booted()
                m.bus.aux[0x0400:0x0800] = bytes([old]) * 0x400
                before = bytes(m.bus.aux[0x0400:0x0800])
                log, write = [], m.bus.write

                def logged(addr, v):
                    if addr < 0xC000 and m.bus._ram_bank(addr, True) is m.bus.aux:
                        log.append((m.bus.cycle_source(), addr, v))
                    write(addr, v)
                m.bus.write = logged
                m.poke(0x03F2, [0x80, 0x03, 0x03 ^ 0xA5])
                m.hook(0x0380, lambda mm, c: "stop")
                m.bus.events.clear()
                self.assertEqual(m.boot(max_cycles=200_000).outcome, HOOK_STOP)
                m.bus.write = write
                io = [(e.cycle, e.addr) for e in m.bus.events if e.kind == "w"]
                t55 = next(c for c, a in io if a == 0xC055)
                t54 = next(c for c, a in io if a == 0xC054)
                self.assertEqual(t54 - t55, 26)
                self.assertEqual([(c - t55, a) for c, a, _ in log], [(8, 0x0400), (16, 0x0400)])
                self.assertEqual(log[1][2], old)
                self.assertEqual(bytes(m.bus.aux[0x0400:0x0800]), before)

    def test_open_apple_is_read_before_the_tone_and_starts_cold(self):
        # .001 answer 1: both buttons are read before the tone and nothing
        # after it
        m = booted()
        m.bus.buttons[0] = True
        m.poke(0x03F2, [0x80, 0x03, 0x03 ^ 0xA5])
        m.hook(0x0380, lambda mm, c: "stop")
        m.bus.events.clear()
        self.assertEqual(m.boot(stop_when_waiting=True).outcome, WAITING_FOR_KEY)
        ev = m.bus.events
        last_tone = max(e.cycle for e in ev if e.addr == 0xC030)
        self.assertEqual([e.addr for e in ev if e.addr in (0xC061, 0xC062)][:2], [0xC062, 0xC061])
        self.assertTrue(all(e.cycle < last_tone for e in ev if e.addr in (0xC061, 0xC062)))

    def test_reset_with_language_card_ram_mapped_still_uses_rom(self):
        m = Machine()
        m.bus.read(0xC083)
        m.bus.read(0xC083)
        for a in range(0xD000, 0x10000):
            m.bus.write(a, 0x00)                  # BRK everywhere in LC RAM
        r = m.boot(stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)

    def test_boots_a_slot_with_the_boot_signature(self):
        m = Machine()
        card = bytearray([0xEA] * 256)
        card[1], card[3], card[5] = 0x20, 0x00, 0x03
        m.bus.slot_rom[6] = bytes(card)
        r = m.boot(stop_at={0xC600})
        self.assertEqual(r.pc, 0xC600)

    def test_slot_rom_finds_its_slot_in_00_01_and_07f8(self):
        # reset.slotboot.001 answer 2: $00-$01 = $Cn00, $07F8 = $Cn, X = 0
        m = Machine()
        card = bytearray([0xEA] * 256)
        card[1], card[3], card[5] = 0x20, 0x00, 0x03
        m.bus.slot_rom[6] = bytes(card)
        r = m.boot(stop_at={0xC600})
        self.assertEqual(r.pc, 0xC600)
        self.assertEqual((m.peek(0x00, 2), m.peek(0x07F8)[0]), (b"\x00\xC6", 0xC6))
        cpu = m.cpu
        self.assertEqual((cpu.a, cpu.x, cpu.y, cpu.p & 0xC3), (0x20, 0x00, 0xFF, 0x81), "N and C set, Z clear")

    def test_each_signature_byte_counts(self):
        for off in (1, 3, 5):
            m = Machine()
            card = bytearray([0xEA] * 256)
            card[1], card[3], card[5] = 0x20, 0x00, 0x03
            card[off] ^= 0x01
            m.bus.slot_rom[6] = bytes(card)
            r = m.boot(stop_at={0xC600}, stop_when_waiting=True)
            self.assertEqual(r.outcome, WAITING_FOR_KEY, off)

    def test_scans_from_slot_7_down(self):
        m = Machine()
        card = bytearray([0xEA] * 256)
        card[1], card[3], card[5] = 0x20, 0x00, 0x03
        m.bus.slot_rom[5] = bytes(card)
        m.bus.slot_rom[7] = bytes(card)
        r = m.boot(stop_at={0xC500, 0xC700})
        self.assertEqual(r.pc, 0xC700)



def boot_card(give_up: bool = False) -> bytes:
    """A slot ROM with the boot signature at offsets 1, 3, 5, as code: LDX #$20,
    LDY #$00, LDX #$03; then, for a card that finds no media, LDA #$C5 and
    JMP $FABA (as MAME's cffa2 and hsscsi do, reset.slotboot.003 answer 2)."""
    card = bytearray([0xEA] * 256)
    card[0:6] = bytes([0xA2, 0x20, 0xA0, 0x00, 0xA2, 0x03])
    if give_up:
        card[6:11] = bytes([0xA9, 0xC5, 0x4C, 0xBA, 0xFA])
    return bytes(card)


class TestSlotScanGoesOn(unittest.TestCase):
    """reset.slotboot.003: $FABA, where a slot ROM that cannot boot sends the
    scan on to the next slot down."""

    def test_a_card_that_gives_up_in_slot_7_boots_slot_6(self):
        m = Machine()
        m.bus.slot_rom[7] = boot_card(give_up=True)
        m.bus.slot_rom[6] = boot_card()
        r = m.boot(stop_at={0xFABA})
        self.assertEqual(r.pc, 0xFABA, r.detail)
        sp = m.cpu.sp
        r = m.run(200_000, stop_at={0xC600})
        self.assertEqual(r.pc, 0xC600, r.detail)
        cpu = m.cpu
        self.assertEqual((cpu.a, cpu.x, cpu.y, cpu.sp), (0x20, 0x03, 0xFF, sp), "A $20, X kept, Y $FF, S kept")
        self.assertEqual(cpu.p & 0xC3, 0x81, "N and C set, Z clear")
        self.assertEqual((m.peek(0x00, 2), m.peek(0x07F8)[0]), (b"\x00\xC6", 0xC6))

    def scan(self, lo: int, hi: int, mslot: int = 0xC7, a=0x00, x=0x33, y=0x00, cursor_row=None):
        """From the BASIC prompt, cards (no media) in slots 4 and 6: $FABA
        entered with $00-$01 = lo, hi; where it goes, and the machine."""
        m = Machine()
        self.assertEqual(m.boot(stop_when_waiting=True).outcome, WAITING_FOR_KEY)
        m.bus.slot_rom[4] = boot_card()
        m.bus.slot_rom[6] = boot_card()
        self.empty_vartab = m.peek(0x69, 2)            # VARTAB with no program
        m.poke(0x69, [0x00, 0x09])                     # as if a program were there
        if cursor_row is not None:                     # column 0 of that row
            base = 0x0400 + (cursor_row & 7) * 0x80 + (cursor_row >> 3) * 0x28
            m.poke(0x24, [0x00, cursor_row])
            m.poke(0x28, [base & 0xFF, base >> 8])
        m.poke(0x00, [lo, hi])
        m.poke(0x07F8, [mslot])
        before = m.peek(0x0000, 0x0800)
        m.bus.events.clear()
        r = m.call("MON_FABA", a=a, x=x, y=y, sp=0xF0, stop_at={0xC400, 0xC600}, stop_when_waiting=True)
        return m, r, before

    def test_the_page_below_01_and_down(self):
        for hi, want in ((0xC7, 0xC600), (0xC6, 0xC400), (0xC5, 0xC400), (0xC8, 0xC600), (0xD0, 0xC600),
                         (0x00, 0xC600)):
            with self.subTest(hi=hex(hi)):
                m, r, before = self.scan(0x00, hi)
                self.assertEqual(r.pc, want, r.detail)
                slot = want >> 8
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x20, 0x33, 0xFF), "A $20, X kept, Y $FF")
                self.assertEqual((m.peek(0x00, 2), m.peek(0x07F8)[0]), (bytes([0x00, slot]), slot))
                after = m.peek(0x0000, 0x0800)
                changed = [a for a in range(0x0800) if before[a] != after[a] and not 0x0100 <= a <= 0x01FF]
                self.assertEqual(changed, [0x0001, 0x07F8], "only $01 and $07F8 outside the stack")

    def test_registers_and_07f8_do_not_choose(self):
        for a, x, y, mslot in ((0x00, 0x00, 0x00, 0xC7), (0xFF, 0xFF, 0xFF, 0xC3), (0x5A, 0x70, 0x05, 0x00)):
            with self.subTest(a=a, x=x, y=y, mslot=mslot):
                m, r, _ = self.scan(0x00, 0xC7, mslot=mslot, a=a, x=x, y=y)
                self.assertEqual((r.pc, m.cpu.x), (0xC600, x))

    def test_no_slot_left_is_basic_cold_start(self):
        # As the lab's stub ran, from a typed CALL: the cursor at the start of
        # the row after it (row 3 here).  Two blank rows, then the prompt; the
        # screen kept, no banner printed (reset.slotboot.003 answer 3).
        for lo, hi in ((0x00, 0xC4), (0x00, 0xC2), (0x00, 0xC1), (0x55, 0xC7), (0x01, 0xC7)):
            with self.subTest(lo=hex(lo), hi=hex(hi)):
                m, r, _ = self.scan(lo, hi, cursor_row=3)
                self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
                rows = [ln.rstrip(" \x7f") for ln in m.screen()]
                self.assertEqual(rows[0].strip(), banner(), "the screen kept")
                self.assertEqual((rows[3], rows[4], rows[5], m.peek(0x25)[0]), ("", "", "]", 5))
                self.assertEqual(sum(r.count(banner()) for r in rows), 1, "no banner printed")
                self.assertEqual(m.peek(0x69, 2), self.empty_vartab, "a cold start: the program is gone")
                io_read = {e.addr for e in m.bus.events if e.kind == "r"}
                self.assertFalse(io_read & {0xC001, 0xC003, 0xC005}, "page $C0 is not tested: slot 1 is the last")


def fill_trap_addr(m: Machine) -> int:
    """An address in an unused stretch of the image: it traps as a stub does.
    From the build's records, so only inside @openii_only tests."""
    return machine_fill_trap_addr(image_bytes(), m.unused)


class TestUnsupportedIsLoud(unittest.TestCase):
    @openii_only("the build's list of stub entries")
    def test_every_stub_entry_traps(self):
        # None are left (READ and WRITE were the last, monitor.cassette.001);
        # this guards any added later.  The fill tests below cover the trap.
        stubs = json.loads(DEFAULT_SYMS.read_text())["stubs"]
        for name in stubs:
            r = Machine().call(name)
            self.assertEqual(r.outcome, TRAP_UNSUPPORTED, name)
            self.assertIn(name, r.detail)

    @openii_only("the build's record of its unused bytes")
    def test_fill_traps(self):
        # Any unused stretch of the image, by the build's record of them.
        m = Machine()
        r = m.call(fill_trap_addr(m))
        self.assertEqual(r.outcome, TRAP_UNSUPPORTED)

    @openii_only("OpenII's own report of an unsupported entry (spec 6.E), at an address from the build's records")
    def test_firmware_reports_unsupported_entry_on_screen(self):
        m = booted()
        addr = fill_trap_addr(m)
        m.cpu.pc = addr
        r = m.run(500_000, trap_rom_brk=False, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertTrue(any(f"UNSUPPORTED ROM ENTRY ${addr:04X}" in ln for ln in m.screen()), m.screen())
        # the cursor was after BASIC's prompt: the report starts a row of its own
        self.assertTrue(any(ln.startswith("OPENII: UNSUPPORTED ROM ENTRY") for ln in m.screen()), m.screen())

    def test_user_brk_goes_through_brkv(self):
        m = booted()
        m.poke(0x0900, [0x00, 0x00])
        m.poke(0x03F0, [0x00, 0x0A])
        m.hook(0x0A00, lambda mm, c: "stop")
        m.cpu.pc = 0x0900
        r = m.run(100_000)
        self.assertEqual(r.outcome, HOOK_STOP)
        self.assertEqual(m.peek(0x3A, 2), b"\x02\x09", "BRK + 2 in PCL/PCH ($3A)")


class TestCOUT(unittest.TestCase):
    def test_cout_dispatches_through_csw(self):
        # The spec's example contract, monitor.cout.dispatch.001, as a property.
        m = text_machine()
        m.poke(CSWL, [0x00, 0x09])
        m.hook(0x0900, lambda mm, c: "rts")
        r = m.call("COUT", a=0xC1)
        self.assertEqual(r.outcome, RETURNED)
        calls = r.hook_calls[0x0900]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].a, 0xC1)
        self.assertEqual(r.sp, 0xFF)

    def test_cout1_returns_a_printable_masked_by_invflg(self):    # basic.dos.005 answer 2
        for inv, a, cell, back in ((0x3F, 0xC1, 0x01, 0x01), (0x7F, 0xC1, 0x41, 0x41),
                                   (0xFF, 0xC1, 0xC1, 0xC1), (0x3F, 0xE1, 0x21, 0x21),
                                   (0x3F, 0x41, 0x41, 0x41), (0xFF, 0x41, 0x41, 0x41),
                                   (0x3F, 0x8D, None, 0x8D)):   # monitor.cout1.print.001 answer 3
            with self.subTest(inv=inv, a=a):
                m = text_machine()
                m.poke(INVFLG, inv)
                r = m.call("COUT1", a=a, x=0x12, y=0x34)
                self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, back, 0x12, 0x34))
                if cell is not None:
                    self.assertEqual(m.peek(row_base(0))[0], cell)

    def test_cout1_stores_00_7f_as_screen_codes_and_saves_y(self):  # monitor.cout1.print.001 answer 2
        for a in (0x41, 0x61, 0x20, 0x7F, 0x01, 0x07, 0x08, 0x0A, 0x0D, 0x1F):
            with self.subTest(a=a):
                m = text_machine(ch=5, cv=0)
                r = m.call("COUT1", a=a, x=0x5A, y=0xA5)
                self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, a, 0x5A, 0xA5))
                self.assertEqual((m.peek(row_base(0) + 5)[0], m.peek(CH)[0], m.peek(0x35)[0]), (a, 6, 0xA5))
        for a in (0x81, 0x9F):
            with self.subTest(a=a):
                m = text_machine(ch=5, cv=0, fill=0xAE)
                r = m.call("COUT1", a=a, y=0x77)
                self.assertEqual((m.peek(row_base(0) + 5)[0], m.peek(CH)[0], m.peek(0x35)[0]), (0xAE, 5, 0x77))

    def test_cout1_every_cell_of_the_screen(self):
        m = text_machine()
        m.bus.writes = {}
        for row in range(24):
            for col in range(40):
                m.poke(CH, col)
                m.poke(CV, row)
                m.call("VTAB")
                ch = 0xC1 + (row + col) % 26
                r = m.call("COUT1", a=ch, x=0x5A, y=0xA5)
                self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, ch, 0x5A, 0xA5))
                if not (row == 23 and col == 39):
                    self.assertEqual(m.peek(row_base(row) + col), bytes([ch]), (row, col))
        self.assertFalse([a for a in m.bus.writes if is_screen_hole(a & 0xFFFF)], "screen hole written")

    def test_cout1_applies_invflg(self):
        m = text_machine()
        m.poke(INVFLG, 0x3F)
        m.call("COUT1", a=0xC1)
        self.assertEqual(m.peek(row_base(0)), b"\x01")

    def test_cout1_wraps_at_window_width(self):
        m = text_machine(left=5, width=10, top=2, bottom=6, cv=2)
        for i in range(11):
            m.call("COUT1", a=0xB0 + i % 10)
        self.assertEqual(m.peek(row_base(2) + 5, 10), bytes(0xB0 + i for i in range(10)))
        self.assertEqual(m.peek(row_base(3) + 5), b"\xB0")
        self.assertEqual(m.peek(CH, 2), bytes([1, 3]))

    def test_scroll_stays_inside_the_window(self):
        m = text_machine(left=5, width=10, top=2, bottom=6, cv=2, fill=0xAE)  # '.'
        m.call("HOME")
        m.bus.writes = {}
        for line in range(6):
            for c in "ABC":
                m.call("COUT1", a=ord(c) | 0x80)
            m.call("COUT1", a=0x8D)
        for a in m.bus.writes:
            addr = a & 0xFFFF
            if 0x0400 <= addr < 0x0800:
                off = addr - 0x0400
                row = next(r for r in range(24) if row_base(r) <= addr < row_base(r) + 40)
                col = addr - row_base(row)
                self.assertTrue(2 <= row < 6 and 5 <= col < 15, f"wrote row {row} col {col} ({off:#x})")
        lines = m.screen()
        self.assertEqual(lines[0], "." * 40)
        self.assertEqual(lines[2][5:15], "ABC       ")
        self.assertEqual(lines[5][5:15], "          ")
        self.assertEqual(m.peek(CV), bytes([5]))

    def test_backspace_and_control_codes(self):
        m = text_machine(ch=3, cv=4)
        m.call("COUT1", a=0x88)
        self.assertEqual(m.peek(CH), b"\x02")
        m.poke(CH, 0)
        m.call("COUT1", a=0x88)
        self.assertEqual(m.peek(CH, 2), bytes([39, 3]), "column 0 backs to the previous line's end")
        before = bytes(m.bus.main[0x0400:0x0800])
        m.call("COUT1", a=0x81)                    # ctrl-A: ignored
        self.assertEqual(bytes(m.bus.main[0x0400:0x0800]), before)

    def test_bell_toggles_the_speaker(self):
        # the bell through COUT1 is BELL1's: its wait, then 192 speaker
        # accesses 546 cycles apart; 116055 cycles for COUT1 with $87
        # (monitor.cout1.print.001 answer 2) and 116066 for $FF3A
        # (monitor.bell.entry.001 answer 6).  The totals are within 25 cycles
        # here, not equal.
        for entry, a, measured in (("COUT1", 0x87, 116055), ("BELL", 0x00, 116066)):
            m = text_machine()
            m.bus.events.clear()
            c0 = m.cpu.cycles
            r = m.call(entry, a=a, max_cycles=2_000_000)
            self.assertEqual(r.outcome, RETURNED)
            at = [e.cycle - c0 for e in m.bus.events if e.addr == 0xC030]
            self.assertEqual((len(at), {b - a for a, b in zip(at, at[1:])}), (192, {546}), entry)
            self.assertGreater(at[0], 11664, f"{entry}: BELL1's wait comes before the tone")
            self.assertLess(abs(r.cycles - measured), 25, (entry, r.cycles))


class TestScreenRoutines(unittest.TestCase):
    def test_vtab_every_row(self):
        for left in (0, 7):
            m = text_machine(left=left)
            for row in range(24):
                r = m.call("TABV", a=row, x=0x11, y=0x22)
                self.assertEqual((r.x, r.y), (0x11, 0x22))
                base = m.peek(BASL)[0] | (m.peek(BASH)[0] << 8)
                self.assertEqual(base, row_base(row) + left, f"row {row} left {left}")

    def test_home_clears_only_the_window(self):
        m = text_machine(left=4, width=20, top=3, bottom=10, ch=9, cv=8, fill=0xAE)
        r = m.call("HOME")
        self.assertEqual(r.outcome, RETURNED)
        lines = m.screen()
        for row in range(24):
            inside = 3 <= row < 10
            want = "." * 4 + (" " if inside else ".") * 20 + "." * 16
            self.assertEqual(lines[row], want, row)
        self.assertEqual(m.peek(CH, 2), bytes([0, 3]))
        self.assertEqual(m.peek(BASL)[0] | m.peek(BASH)[0] << 8, row_base(3) + 4)


class TestHex(unittest.TestCase):
    def capture(self, m):
        out = []
        m.poke(CSWL, [0x00, 0x09])
        m.hook(0x0900, lambda mm, c: (out.append(c.a), "rts")[1])
        return out

    def test_prbyte_all_values(self):
        m = text_machine()
        out = self.capture(m)
        for v in range(256):
            out.clear()
            r = m.call("PRBYTE", a=v, x=0x33, y=0x44)
            self.assertEqual((r.outcome, r.x, r.y), (RETURNED, 0x33, 0x44))
            self.assertEqual(bytes(out), bytes(c | 0x80 for c in f"{v:02X}".encode()), v)

    def test_prhex_uses_low_nibble(self):
        m = text_machine()
        out = self.capture(m)
        for v in range(256):
            out.clear()
            m.call("PRHEX", a=v)
            self.assertEqual(out, [ord(f"{v & 15:X}") | 0x80])

    def test_crout(self):
        m = text_machine()
        out = self.capture(m)
        m.call("CROUT")
        self.assertEqual(out, [0x8D])


class TestWait(unittest.TestCase):
    def test_public_delay_formula(self):
        m = Machine()
        for a in (1, 2, 3, 7, 16, 64, 128, 255):
            r = m.call("WAIT", a=a, max_cycles=1_000_000)
            self.assertEqual(r.outcome, RETURNED)
            want = (26 + 27 * a + 5 * a * a) // 2
            self.assertEqual(r.cycles, want, f"A={a}")
            self.assertEqual(r.a, 0)


class TestKeyboard(unittest.TestCase):
    def test_keyin_returns_key_clears_strobe_restores_cell(self):
        m = text_machine(ch=5, cv=2, fill=0xAE)
        m.bus.type_keys("Q")
        r = m.call("RDKEY", x=0x77)
        self.assertEqual((r.outcome, r.a, r.x), (RETURNED, 0xD1, 0x77))
        self.assertFalse(m.bus.kbd_strobe)
        self.assertEqual(m.peek(row_base(2) + 5), b"\xAE")

    def test_rdkey_shows_the_cursor_and_enters_the_hook_with_a_and_ch(self):
        # monitor.rdkey.dispatch.001: the cell in its flashing form, A = the
        # original character, Y = CH, X kept; the hook puts the cell back.
        m = text_machine(ch=7, cv=2, fill=0xDA)
        seen = {}

        def hook(mm, c):
            seen.update(a=c.a, x=c.x, y=c.y, cell=mm.peek(row_base(2) + 7)[0])
            mm.cpu.a = 0xD1
            return "rts"
        m.poke(KSWL, [0x00, 0x09])
        m.hook(0x0900, hook)
        r = m.call("RDKEY", x=0x77, y=0x22)
        self.assertEqual(seen, {"a": 0xDA, "x": 0x77, "y": 7, "cell": 0x5A})
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0xD1, 0x77, 7))
        self.assertEqual(m.peek(row_base(2) + 7)[0], 0x5A)               # left flashing

    def test_fd10_is_the_hook_alone(self):                         # monitor.fd10.dispatch.001
        m = text_machine(ch=7, cv=2, fill=0xDA)
        seen = {}
        m.poke(KSWL, [0x00, 0x09])
        m.hook(0x0900, lambda mm, c: seen.update(a=c.a, y=c.y) or "rts")
        r = m.call("MON_FD10", a=0x12, x=0x77, y=0x22)
        self.assertEqual(seen, {"a": 0x12, "y": 0x22})
        self.assertEqual((r.outcome, r.x, r.y), (RETURNED, 0x77, 0x22))
        self.assertEqual(m.peek(row_base(2) + 7)[0], 0xDA)               # no cursor

    def test_keyin_cursor_alternates_ff_and_a(self):               # monitor.keyin.key.001 answers 2, 3
        # $FF at once, A after about a quarter second (the reference: 14-15
        # frames, ~250,000 cycles), $FF again after another.
        for cycles, want in ((100_000, 0xFF), (350_000, 0x41), (600_000, 0xFF)):
            with self.subTest(cycles=cycles):
                m = text_machine(ch=5, cv=2, fill=0xDA)
                m.poke(RNDL, [0, 0])
                r = m.call("KEYIN", a=0x41, max_cycles=cycles)
                self.assertNotEqual(r.outcome, RETURNED)
                self.assertEqual(m.peek(row_base(2) + 5)[0], want)

    def test_keyin_leaves_a_in_the_cell_and_returns_y_ch(self):   # monitor.keyin.key.001 answers 1, 2
        for a in (0x41, 0x00, 0xDA):
            with self.subTest(a=a):
                m = text_machine(ch=7, cv=2, fill=0xDA)
                m.bus.type_keys("Q")
                r = m.call("KEYIN", a=a, x=0x77, y=0x34)
                self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0xD1, 0x77, 7))
                self.assertEqual(m.peek(row_base(2) + 7)[0], a)

    def test_rdchar_shifts_07f8_before_the_hook_and_rdkey_does_not(self):
        # open.differences.007 answer 1 (a)-(c)
        for entry, want in (("RDCHAR", [0x60, 0x30, 0x18]), ("RDKEY", [0xC1, 0xC1, 0xC1])):
            with self.subTest(entry=entry):
                m = text_machine()
                m.poke(0x07F8, 0xC1)
                seen, got = [], []
                m.poke(KSWL, [0x00, 0x09])
                m.hook(0x0900, lambda mm, c: (seen.append(mm.peek(0x07F8)[0]),
                                              setattr(mm.cpu, "a", 0xC1), "rts")[2])
                for _ in range(3):
                    self.assertEqual(m.call(entry).outcome, RETURNED)
                    got.append(m.peek(0x07F8)[0])
                self.assertEqual((seen, got), (want, want))

    def test_the_prompt_has_shifted_07f8_while_it_waits(self):
        # open.differences.006 answer 1: $C1 before the cold start's prompt,
        # $60 at it
        m = booted()
        self.assertEqual(m.peek(0x07F8)[0], 0x60)

    def test_getln_shifts_07f8_once_per_key(self):                 # text40.scroll.wide.001 answer 1
        for keys, start, want in ((b"\r", 0x80, 0x40), (b"A\r", 0x80, 0x20), (b"AB\r", 0x80, 0x10),
                                  (b"ABC\r", 0x80, 0x08), (b"A\r", 0xFF, 0x3F)):
            with self.subTest(keys=keys, start=start):
                m = text_machine()
                m.poke(0x07F8, start)
                m.bus.type_keys(keys)
                r = m.call("GETLN1", max_cycles=5_000_000)
                self.assertEqual((r.outcome, m.peek(0x07F8)[0]), (RETURNED, want))

    def test_keyin_stirs_the_random_seed_while_waiting(self):
        m = text_machine()
        m.poke(RNDL, [0, 0])
        r = m.call("KEYIN", max_cycles=20_000)
        self.assertNotEqual(r.outcome, RETURNED)
        self.assertNotEqual(m.peek(RNDL, 2), b"\x00\x00")

    def test_rdkey_goes_through_ksw(self):
        m = text_machine()
        m.poke(KSWL, [0x00, 0x09])
        m.hook(0x0900, lambda mm, c: (setattr(mm.cpu, "a", 0xC8), "rts")[1])
        r = m.call("RDKEY")
        self.assertEqual((r.outcome, r.a), (RETURNED, 0xC8))

    def test_getln_editing(self):
        m = text_machine()
        m.poke(PROMPT, 0xBE)                          # '>'
        m.bus.type_keys(b"ABC\x08D\r")
        r = m.call("GETLN", max_cycles=500_000)
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual(r.x, 3)
        self.assertEqual(m.peek(0x0200, 4), b"\xC1\xC2\xC4\x8D")
        self.assertTrue(m.screen()[0].startswith(">ABD"), m.screen()[0])

    def test_getln_cancel(self):
        m = text_machine()
        m.poke(PROMPT, 0xBE)
        m.bus.type_keys(b"XYZ\x18OK\r")
        r = m.call("GETLN", max_cycles=500_000)
        self.assertEqual((r.outcome, r.x), (RETURNED, 2))
        self.assertEqual(m.peek(0x0200, 3), b"\xCF\xCB\x8D")
        self.assertTrue(m.screen()[0].startswith(">XYZ\\"), m.screen()[0])


class TestHooks(unittest.TestCase):
    def test_setvid_setkbd(self):
        m = Machine()
        m.poke(CSWL, [0, 0, 0, 0])
        m.call("SETVID")
        m.call("SETKBD")
        c, k = m.syms["COUT1"], m.syms["KEYIN"]
        self.assertEqual(m.peek(CSWL, 4), bytes([c & 0xFF, c >> 8, k & 0xFF, k >> 8]))

    def test_iorts_returns(self):
        r = Machine().call("IORTS")
        self.assertEqual((r.outcome, r.cycles), (RETURNED, 12))


class TestStackBalance(unittest.TestCase):
    """Every implemented returning entry leaves SP where the JSR found it."""

    def test_returning_entries(self):
        entries = json.loads((REPO / "abi/entries.json").read_text())["entries"]
        for e in entries:
            if e["kind"] != "call" or e["impl"] not in ("jump", "inline"):
                continue
            if e["name"] == "BAS_D665":    # resets the stack by design (basic.dos.001)
                continue
            if e["name"] in ("BAS_D64B", "BAS_D66C", "BAS_D683"):  # return with S $F8 by design (basic.
                continue                   #   corpus.001 answer 1, .003 answer 1, .020 answer 1; test_corpus_entries)
            if e["name"] in ("BAS_DD7B", "BAS_DEBE", "BAS_DEC0",  # CHRGET, or BASIC's
                             "BAS_DD6C", "BAS_DD67", "BAS_E105",
                             "BAS_E5FD", "BAS_E484",   # (and BASIC's tables)  #   error handler:
                             "BAS_DFE3", "BAS_DAD7", "BAS_F730", "BAS_E6F8",
                             "BAS_DD6A", "BAS_DEB8", "BAS_E6F5",   # TestCorpus027 checks their S,
                             "BAS_DEBB"):                          #   TestCorpus035 $DEBB's
                continue                   #   need a cold start; test_corpus_entries checks their S
            if e["name"] in ("BAS_D3C3", "BAS_D39A"):  # block copies through $94-$97 (and
                continue                   #   $9B-$9C): with any pointers they overwrite RAM
                                           #   (test_corpus_entries)
            if e["name"] in ("BAS_E6FB", "BAS_E6FE"):  # end in CHRGOT, BASIC's zero-page code: need a
                continue                   #   cold start (test_make402s_percentage_... covers it)
            if e["name"] == "BAS_EC4A":    # the number reader calls CHRGET: needs a cold
                continue                   #   start (TestNumberReader checks its S)
            if e["name"] in ("READ", "WRITE"):  # no return without a signal; 10.7M cycles:
                continue                   #   test_cassette checks both
            if "basic.corpus.036" in e["source"]:   # need BASIC's state or a line of keys
                continue                   #   (TestCorpus036 checks their S)
            if e["name"] == "BAS_E74C":    # a comma, then GETBYT: CHRGET again
                continue                   #   (TestCorpus018 checks its S)
            if e["name"] == "BAS_F6B9":    # two expressions through CHRGET
                continue                   #   (TestCorpus031 checks its S)
            if e["name"] in ("BAS_DEB2", "BAS_E74F"):  # an expression through CHRGET
                continue                   #   (TestCorpus032 checks their S)
            m = text_machine()
            m.bus.type_keys("\r")
            m.poke(0x3C, [0x00, 0x10, 0x0F, 0x10, 0, 0, 0x00, 0x20])   # A1 A2 A3 A4 for MOVE/VERIFY
            m.poke(0x9D, [0x81, 0, 0, 0, 0, 0])                       # FAC = 1, for USR_AYINT
            m.poke(0xAC, [0])
            m.poke(0xE6, 0x20)                                        # hi-res page for BAS_F3F6
            if e["name"] == "BAS_F53A":    # a plotting position at 0,0 on the page: from
                m.poke(0xE0, [0, 0, 0])    #   the cold-start one the line runs 5.35M
                m.poke(0x26, [0x00, 0x20]) #   cycles (basic.hires.f53a.001 notes); its
                m.poke(0xE5, [0x00])       #   length comes from $E0-$E2 (answer 2)
                m.poke(0x30, [0x81])
            if e["name"] == "BAS_F1D8":    # CALL's transfer goes to the FAC's address:
                m.poke(0x9D, [0x8E, 0xC0, 0, 0, 0, 0])   #   12288, an RTS there
                m.poke(0x3000, [0x60])
            if e["name"] == "BAS_D995":    # the statement's end is looked for from
                m.poke(0xB8, [0x00, 0x30]) #   TXTPTR: the end of a line there
                m.poke(0x3000, [0x00])
            if e["name"] == "BAS_D898":    # CONT's end: OLDTEXT's high byte $00 is
                m.poke(0x79, [0x01, 0x08]) #   ?CAN'T CONTINUE (basic.corpus.018 answer 7)
            if e["name"] in ("BAS_F605", "BAS_F661"):   # the shape at $1A-$1B: one
                m.poke(0x1A, [0x00, 0x30])              #   move at SCALE 1 (its first
                m.poke(0x3000, [0x00, 0x00])            #   byte is drawn whatever it is)
                m.poke(0xE7, [0x01])
            x = 3 if e["name"] == "BAS_F259" else 0   # VTAB's end: X 0 is ?ILLEGAL QUANTITY
            y = 0
            if e["name"] in ("BAS_F601", "BAS_F65D"):  # the shape at X, Y: the same
                y = 0x30
                m.poke(0x3000, [0x00, 0x00])
                m.poke(0xE7, [0x01])
            p = 0x25 if e["name"] == "MON_FE98" else 0x24   # with C clear OpenII traps
            r = m.call(e["name"], a=0x05, x=x, y=y, p=p, sp=0xF0,   #   (test_corpus_entries)
                       max_cycles=2_000_000)
            self.assertEqual(r.outcome, RETURNED, e["name"])
            self.assertEqual(r.sp, 0xF0, e["name"])


if __name__ == "__main__":
    unittest.main()


def prodos_signature_sum(data: bytes) -> int:
    """The acceptance rule the owner gives for ProDOS 1.1.1's read of
    $FB09-$FB10 (abi/entries.json SIG_FB09): each byte with bit 5 masked is
    added, then the 9-bit result rotated left into 8 bits."""
    assert len(data) == 8
    acc = 0
    for b in data:
        v = acc + (b & 0xDF)
        acc = ((v << 1) | (v >> 8)) & 0xFF
    return acc


class TestDiskEntries(unittest.TestCase):
    # basic.disks.001: entries programs on the archive's disks call.
    def test_setpwrc(self):                                         # answer 1
        m = text_machine()
        m.poke(0x03F3, 0xE0)
        r = m.call("SETPWRC", x=0x12, y=0x34)
        self.assertEqual((r.outcome, r.a, r.x, r.y, m.peek(0x03F4)[0]), (RETURNED, 0x45, 0x12, 0x34, 0x45))
        self.assertEqual(r.p & 0x82, 0x00)
        m.poke(0x03F3, 0xA5)
        self.assertEqual(m.call("SETPWRC").p & 0x02, 0x02, "Z from A")

    def test_outport(self):                                         # answer 4
        m = text_machine()
        r = m.call("OUTPORT", a=0x03, x=0x77, y=0x77)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0xC3, 0x36, 0x00))
        self.assertEqual((m.peek(CSWL, 2), m.peek(0x3E)[0]), (bytes([0x00, 0xC3]), 0x03))
        r = m.call("OUTPORT", a=0x00)
        self.assertEqual((r.a, r.y, m.peek(CSWL, 2)), (0xFD, 0xF0, bytes([0xF0, 0xFD])))

    # $F88E decodes as the 6502 did (monitor.f88e.insds.001): the measured
    # opcodes of basic.disks.001 answer 4, and BRK and 65C02 additions as one byte.
    ADDED_65C02 = {0x1A, 0x3A, 0x5A, 0xDA, 0x7A, 0xFA, 0x64, 0x74, 0x9C, 0x9E, 0x80, 0x89, 0x34, 0x3C,
                   0x04, 0x0C, 0x14, 0x1C, 0x7C, 0x12, 0x32, 0x52, 0x72, 0x92, 0xB2, 0xD2, 0xF2}
    MODE_CODE = {"imp": 0x00, "acc": 0x00, "imm": 0x21, "zp": 0x81, "zpx": 0x91, "zpy": 0x85, "abs": 0x82,
                 "absx": 0x92, "absy": 0x86, "izx": 0x59, "izy": 0x4D, "ind": 0x4A, "rel": 0x9D}

    def test_f88e_measured_opcodes(self):
        for op, n, mode, op2a in ((0xD8, 0, 0x00, 0xD8), (0xA9, 1, 0x21, 0xA9), (0x20, 2, 0x82, 0x20),
                                  (0xAD, 2, 0x82, 0xAD), (0x02, 0, 0x00, 0x80), (0x00, 0, 0x00, 0x00),
                                  (0xB2, 0, 0x00, 0x80), (0x9C, 0, 0x00, 0x80)):
            with self.subTest(op=op):
                m = text_machine()
                r = m.call("MON_F88E", a=op, y=0x34)
                self.assertEqual((r.outcome, r.y), (RETURNED, 0x00))
                self.assertEqual((m.peek(0x2F)[0], m.peek(0x2E)[0], m.peek(0x2A)[0]), (n, mode, op2a))

    def test_f88e_all_256_and_intcxrom_kept(self):
        from harness.opcodes import MODE_LEN, OPCODES
        m = text_machine()
        for op in range(256):
            m.call("MON_F88E", a=op)
            defined = op in OPCODES and op not in self.ADDED_65C02
            mode = "imp" if op == 0 else OPCODES[op][1] if defined else None
            code = self.MODE_CODE[mode] if defined else 0
            self.assertEqual(m.peek(0x2A, 1)[0], op if defined else 0x80, f"${op:02X}")
            self.assertEqual(m.peek(0x2E, 2), bytes([code, code & 3]), f"${op:02X}")
            if defined and op:
                self.assertEqual(code & 3, MODE_LEN[mode], f"${op:02X}")
            self.assertFalse(m.bus.sw.intcxrom)
        self.assertEqual(sum(op in OPCODES and op not in self.ADDED_65C02 for op in range(256)), 151)

    def test_fb60_clears_the_window_and_shows_the_banner(self):
        # monitor.fb60.banner.001 answers 1-3: the window only, row 0 always,
        # normal characters, cursor at the window's top left
        m = text_machine(left=5, width=20, top=3, bottom=15)
        m.poke(0x0400 + 0x28 * 2, b"\xC1" * 40)         # row 16 (outside the window)
        m.poke(0x32, 0x3F)
        r = m.call("MON_FB60", a=0x55, x=0x66, y=0x77)
        self.assertEqual((r.outcome, r.a, r.x, r.y, r.p & 0x83), (RETURNED, 0xC1, 0x66, 0x00, 0x02))
        row0 = m.screen()[0]
        text = row0.strip()
        self.assertEqual(text, banner(), row0)
        self.assertEqual(row0.index(text), (40 - len(text)) // 2, "centred")
        self.assertTrue(all(b & 0x80 for b in m.peek(0x0400 + row0.index(text), len(text))), "normal characters")
        self.assertEqual(m.peek(0x0400 + 0x28 * 2, 40), b"\xC1" * 40, "outside the window kept")
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], m.peek(0x28, 2)), (0, 3, bytes([0x85, 0x05])))
        self.assertEqual(m.peek(0x20, 4), bytes([5, 20, 3, 15]))

    def test_setvid_is_outport_0(self):
        # monitor.setvid.entry.001: X = $36, Y/A = COUT1, $3E := 0, Z set
        m = text_machine()
        m.poke(CSWL, [0x00, 0xC3])
        m.poke(0x3E, 0x49)
        r = m.call("SETVID", x=0x12, y=0x34)
        self.assertEqual((r.outcome, r.x, r.y, r.a, m.peek(CSWL, 2)), (RETURNED, 0x36, 0xF0, 0xFD, bytes([0xF0, 0xFD])))
        self.assertEqual((m.peek(0x3E)[0], r.p & 0x83), (0, 0x02))


class TestProdosSignature(unittest.TestCase):
    def test_fb09_holds_a_signature_meeting_the_rule(self):
        rom = image_bytes()
        self.assertEqual(prodos_signature_sum(rom[0xFB09 - 0xC000:0xFB11 - 0xC000]), 0x75)

    @openii_only("OpenII's own eight characters; another work writes its own that meet the rule")
    def test_fb09_holds_openiis_signature(self):
        rom = image_bytes()
        self.assertEqual(bytes(c & 0x7F for c in rom[0xFB09 - 0xC000:0xFB11 - 0xC000]), b"OpenII[]")

    def test_fb12_holds_the_byte_superbase_tests(self):
        # basic.corpus.029: SuperBase ][ reads $FB12 once and goes to 80
        # columns only for $C2 (answers 1, 3); the owner let this one byte
        # cross (2026-12-14).  The signature before it is untouched.
        rom = image_bytes()
        self.assertEqual(rom[0xFB12 - 0xC000], 0xC2)
        entry = [e for e in json.loads((REPO / "abi/entries.json").read_text())["entries"] if e["addr"] == "FB12"]
        self.assertEqual([(e["bytes"], e["approved"]["by"]) for e in entry], [("C2", "project owner")])

    def test_f800_ffff_has_the_totals_neon_tests(self):
        # basic.corpus.026: neon adds up $F800-$FFFF and takes its
        # exclusive-or; the owner (2026-12-15) had the totals found on
        # OpenII's own image and set last, by three totals entries.
        rom = image_bytes()
        ts = [e for e in json.loads((REPO / "abi/entries.json").read_text())["entries"] if e["impl"] == "totals"]
        self.assertEqual(sorted(e["addr"] for e in ts), ["FB3F", "FC65", "FF39"])
        self.assertEqual({(e["totals"]["range"], e["totals"]["sum"], e["totals"]["xor"]) for e in ts},
                         {("F800-FFFF", "3E", "36")})
        s = x = 0
        for b in rom[0xF800 - 0xC000:]:
            s, x = (s + b) & 0xFF, x ^ b
        self.assertEqual((s, x), (0x3E, 0x36))

    @openii_only("OpenII's earlier characters and the rule's arithmetic: no image is read")
    def test_the_signature_before_this_one_met_the_rule_too(self):
        # 'OpenIIz_' until 2026-12-14: the bytes the lab patched into the
        # reference (basic.dos.004 answers 2 and 3).  The same sum is why
        # those answers still stand for 'OpenII[]'.
        self.assertEqual(prodos_signature_sum(bytes(c | 0x80 for c in b"OpenIIz_")), 0x75)
        self.assertNotEqual(prodos_signature_sum(bytes(c | 0x80 for c in b"OpenII[_")), 0x75)
        self.assertNotEqual(prodos_signature_sum(bytes(c | 0x80 for c in b"OpenIIz]")), 0x75)

    @openii_only("the rule's arithmetic on OpenII's characters: no image is read")
    def test_rule_fails_on_a_changed_byte_and_ignores_bit_5(self):
        sig = bytes(c | 0x80 for c in b"OpenII[]")
        for i in range(8):
            flip = lambda mask: bytes(b ^ mask if j == i else b for j, b in enumerate(sig))
            self.assertNotEqual(prodos_signature_sum(flip(0x01)), 0x75, i)
            self.assertEqual(prodos_signature_sum(flip(0x20)), 0x75, i)       # masked
