"""M1: the Monitor's commands and the entries added with it, in the fast tier.

Behaviour is the user-visible one the Apple IIe manuals describe (see
docs/sources.md); output layout details not stated there (e.g. VERIFY's
mismatch line) are OpenII's choices and carry pending contracts.
"""

import unittest

from harness.machine import (HOOK_STOP, RETURNED, TRAP_UNSUPPORTED,
                             WAITING_FOR_KEY, Machine)

from harness.conformance import openii_only
from .test_firmware import CH, CV, INVFLG, row_base, text_machine

SAVEA = 0x45


def monitor() -> Machine:
    """Power on (BASIC's prompt with no bootable card), then CALL -151."""
    m = Machine()
    r = m.boot(stop_when_waiting=True)
    assert r.outcome == WAITING_FOR_KEY, (r.outcome, r.detail)
    m.bus.type_keys(b"CALL -151\r")
    r = m.run(5_000_000, stop_when_waiting=True)
    assert r.outcome == WAITING_FOR_KEY, (r.outcome, r.detail)
    return m


def type_line(m: Machine, text: str | bytes, cycles: int = 3_000_000, **kw):
    data = text.encode() if isinstance(text, str) else text
    m.bus.type_keys(data + b"\r")
    r = m.run(cycles, stop_when_waiting=True, **kw)
    return r


def lines(m: Machine) -> list[str]:
    return [ln.rstrip() for ln in m.screen(hide_cursor=True)]


def after(m: Machine, command: str) -> list[str]:
    """The screen lines following the last line, above the live prompt, that
    shows `*command`."""
    ls = lines(m)
    live = m.peek(CV)[0]
    idx = max(i for i, ln in enumerate(ls[:live]) if ln == "*" + command)
    return ls[idx + 1:]


def shown(m: Machine, command: str) -> list[str]:
    """A memory display's lines: an address line starts with a carriage
    return even at the left, so a blank row follows the line typed
    (open.differences.005 answer 1)."""
    out = after(m, command)
    assert out[0] == "", out[:2]
    return out[1:]


class TestExamine(unittest.TestCase):
    def setUp(self):
        self.m = monitor()
        self.m.poke(0x0300, list(range(0x00, 0x20)))

    def test_examine_one(self):
        type_line(self.m, "305")
        self.assertEqual(shown(self.m, "305")[0], "0305- 05")

    def test_range_within_a_line(self):
        type_line(self.m, "300.307")
        self.assertEqual(shown(self.m, "300.307")[0], "0300- 00 01 02 03 04 05 06 07")

    def test_range_breaks_at_multiples_of_eight(self):
        type_line(self.m, "302.30A")
        out = shown(self.m, "302.30A")
        self.assertEqual(out[:2], ["0302- 02 03 04 05 06 07", "0308- 08 09 0A"])

    def test_return_alone_continues_to_the_next_multiple_of_eight(self):
        # open.differences.005 answer 1 (a): from A1, one past the last byte
        # shown; no address unless the first byte is at a multiple of eight
        type_line(self.m, "300")
        type_line(self.m, "")
        self.assertEqual(after(self.m, "")[0], " 01 02 03 04 05 06 07")
        type_line(self.m, "")
        self.assertEqual(shown(self.m, "")[0], "0308- 08 09 0A 0B 0C 0D 0E 0F")

    def test_dot_alone_dumps_from_the_last_opened(self):
        type_line(self.m, "304")
        type_line(self.m, ".309")
        self.assertEqual(shown(self.m, ".309")[:2], ["0305- 05 06 07", "0308- 08 09"])

    def test_second_address_below_first_shows_one_byte(self):
        type_line(self.m, "305.301")
        self.assertEqual(shown(self.m, "305.301")[0], "0305- 05")

    def test_only_the_last_four_digits_count_and_lowercase_hex(self):
        type_line(self.m, "10030a")
        self.assertEqual(shown(self.m, "10030a")[0], "030A- 0A")

    def test_several_commands_on_a_line(self):
        type_line(self.m, "301 303")
        self.assertEqual(shown(self.m, "301 303")[:2], ["0301- 01", "0303- 03"])


class TestDisplayRule(unittest.TestCase):
    """open.differences.005 answer 1 (and .004 answer 5): from a cold start,
    300:0 1 .. F and a bare Return first; then each case.  Rows after the
    line typed, and A1, A2, A3 after the last line."""

    CASES = {
        "a": (["300", "", ""], ["", "0300- 00", "*", " 01 02 03 04 05 06 07", "*", "",
                                "0308- 08 09 0A 0B 0C 0D 0E 0F", "*"], (0x0310, 0x030F, 0x0300)),
        "b": (["300.302", ""], ["", "0300- 00 01 02", "*", " 03 04 05 06 07", "*"], (0x0308, 0x0307, 0x0300)),
        "c": (["307", ""], ["", "0307- 07", "*", "", "0308- 08 09 0A 0B 0C 0D 0E 0F", "*"], (0x0310, 0x030F, 0x0307)),
        "d": (["304", ".309"], ["", "0304- 04", "*.309", "", "0305- 05 06 07", "0308- 08 09", "*"],
              (0x030A, 0x0309, 0x0304)),
        "e": (["300.302", ".309"], ["", "0300- 00 01 02", "*.309", "", "0303- 03 04 05 06 07", "0308- 08 09", "*"],
              (0x030A, 0x0309, 0x0300)),
        "f": (["300.302", "", ".30C"], ["", "0300- 00 01 02", "*", " 03 04 05 06 07", "*.30C", "",
                                        "0308- 08 09 0A 0B 0C", "*"], (0x030D, 0x030C, 0x0300)),
    }

    @staticmethod
    def regs(m):
        w = lambda a: m.peek(a)[0] | m.peek(a + 1)[0] << 8
        return w(0x3C), w(0x3E), w(0x40)

    def start(self):
        m = monitor()
        type_line(m, "300:0 1 2 3 4 5 6 7 8 9 A B C D E F")
        self.assertEqual(self.regs(m), (0x0300, 0x000F, 0x0310))
        self.assertEqual(after(m, "300:0 1 2 3 4 5 6 7 8 9 A B C D E F")[:2], ["", "*"])
        type_line(m, "")
        self.assertEqual(shown(m, "")[:2], ["0300- 00 01 02 03 04 05 06 07", "*"])
        self.assertEqual(self.regs(m), (0x0308, 0x0307, 0x0310))
        return m

    def test_the_six_cases(self):
        for name, (typed, rows, regs) in self.CASES.items():
            with self.subTest(case=name):
                m = self.start()
                for t in typed:
                    type_line(m, t)
                self.assertEqual(after(m, typed[0])[:len(rows)], rows)
                self.assertEqual(self.regs(m), regs)

    def test_a_store_then_return_shows_from_its_address(self):
        # .004 answer 5: 307:01 then a bare Return shows ' 01' alone; A1
        # $0308, A2 $0307
        m = monitor()
        type_line(m, "307:01")
        type_line(m, "")
        self.assertEqual(after(m, "")[0], " 01")
        self.assertEqual(self.regs(m)[:2], (0x0308, 0x0307))


class TestStoreMoveVerify(unittest.TestCase):
    def setUp(self):
        self.m = monitor()

    def test_deposit_and_continue(self):
        type_line(self.m, "300:A9 1 60")
        type_line(self.m, ":EA")
        self.assertEqual(self.m.peek(0x300, 4), bytes([0xA9, 0x01, 0x60, 0xEA]))

    def test_examine_then_colon_stores_at_next_changeable(self):
        type_line(self.m, "310")
        type_line(self.m, ":42 43")
        self.assertEqual(self.m.peek(0x310, 2), b"\x42\x43")

    def test_move(self):
        self.m.poke(0x300, [1, 2, 3, 4])
        type_line(self.m, "400<300.303M")
        self.assertEqual(self.m.peek(0x400, 4), bytes([1, 2, 3, 4]))

    @openii_only("after a command of the table the mode is none again: a number after it on the line is opened, "
                 "not stored (not measured)")
    def test_a_number_after_g_is_opened_not_stored(self):
        self.m.poke(0x320, [0x77])
        type_line(self.m, "300:60 300G 320")              # store an RTS, run it, then look at $0320
        self.assertEqual(shown(self.m, "300:60 300G 320")[:2], ["0320- 77", "*"])
        self.assertEqual(self.m.peek(0x300, 2)[:1], b"\x60")

    def test_move_into_its_own_source_replicates(self):
        # The documented pattern fill: dest = source + 1 copies the first byte on.
        self.m.poke(0x300, [0xAB])
        type_line(self.m, "301<300.30EM")
        self.assertEqual(self.m.peek(0x300, 16), bytes([0xAB] * 16))

    def test_verify_reports_only_mismatches(self):
        self.m.poke(0x300, [1, 2, 3, 4])
        self.m.poke(0x400, [1, 9, 3, 4])
        type_line(self.m, "400<300.303V")
        # a carriage return before each line, also at column 0
        # (monitor.verify.entry.001 answer 1)
        self.assertEqual(after(self.m, "400<300.303V")[:2], ["", "0301-02 (09)"])
        type_line(self.m, "300<300.303V")
        # identical: no output; then the prompt's own carriage return
        # (basic.hgr.cursor.001 answer 3)
        self.assertEqual(after(self.m, "300<300.303V")[:2], ["", "*"], "identical: no output")


class TestGoAndRegisters(unittest.TestCase):
    def setUp(self):
        self.m = monitor()

    def test_go_runs_and_returns(self):
        self.m.poke(SAVEA, [1, 2, 3, 4, 5])
        type_line(self.m, "300:A9 42 A2 07 8D 80 03 F8 60")          # ... SED, RTS
        type_line(self.m, "300G 380.380")
        self.assertEqual(self.m.peek(0x380), b"\x42", "it ran")
        # basic.corpus.025 answer 5: $45-$49 do not change when it returns
        self.assertEqual(self.m.peek(SAVEA, 5), bytes([1, 2, 3, 4, 5]))
        self.assertIn("0380- 42", lines(self.m), "the line goes on, in binary mode")
        self.assertFalse(self.m.cpu.p & 0x08, "D clear")
        self.assertEqual(lines(self.m)[self.m.peek(CV)[0]], "*", "back at the prompt")

    def test_g_alone_runs_from_pcl_pch(self):
        # open.differences.006 answer 3, .007 answer 2: G alone starts at
        # $3A-$3B, which a store, an examine and RETURN leave alone; G or L
        # with an address puts it there.
        type_line(self.m, "300:A9 55 8D 80 03 60")
        self.m.poke(0x3A, [0x00, 0x03])
        type_line(self.m, "310")                       # an examine: A1 $0311
        type_line(self.m, "G")
        self.assertEqual(self.m.peek(0x380), b"\x55")

    def test_g_and_l_with_an_address_set_pc_and_a1_and_clear_a2(self):
        # open.differences.007 answer 2 (a)-(c)
        w = lambda a: self.m.peek(a)[0] | self.m.peek(a + 1)[0] << 8   # noqa: E731
        regs = lambda: (w(0x3A), w(0x3C), w(0x3E))                    # noqa: E731
        self.m.poke(0x300, [0x60]); self.m.poke(0x310, [0x60])
        type_line(self.m, "300G")
        self.assertEqual(regs(), (0x0300, 0x0300, 0x0000))
        ran = []
        for a in (0x300, 0x310):
            self.m.hook(a, lambda mm, c: ran.append(c.address))
        type_line(self.m, "G")
        type_line(self.m, "310G")
        type_line(self.m, "300")
        self.assertEqual(regs(), (0x0310, 0x0301, 0x0300))
        type_line(self.m, "G")
        self.assertEqual(ran, [0x0300, 0x0310, 0x0310])
        self.m.poke(0x320, [0xAD] * 0x60)
        type_line(self.m, "320L", cycles=6_000_000)
        self.assertEqual(regs(), (0x035C, 0x0320, 0x0000))

    def test_ctrl_e_shows_and_opens_registers(self):
        self.m.poke(SAVEA, [0x0A, 0xFF, 0xD8, 0xB0, 0xF8])
        type_line(self.m, b"\x05")
        ls = lines(self.m)
        self.assertIn("A=0A X=FF Y=D8 P=B0 S=F8", ls)
        # the cursor is at the left after the command line: no blank row first
        self.assertEqual(ls[ls.index("A=0A X=FF Y=D8 P=B0 S=F8") - 1], "*")
        type_line(self.m, ":11 22")
        self.assertEqual(self.m.peek(SAVEA, 2), b"\x11\x22")

    @openii_only("the output hook must see the slot ROMs, as a card's "
                 "firmware needs; not reference-measured")
    def test_ctrl_e_prints_with_the_slot_roms_in(self):
        # The output hook: OR RDCXROM's bit 7 into $0370, then COUT1.  After
        # "300" the cursor is mid-line, so ctrl-E prints a carriage return
        # first: a card's hook (PR#1) is only reachable with INTCXROM off.
        self.m.poke(0x0360, [0x48, 0xAD, 0x15, 0xC0, 0x29, 0x80, 0x0D, 0x70, 0x03,
                             0x8D, 0x70, 0x03, 0x68, 0x4C, 0xF0, 0xFD])
        self.m.poke(0x0370, [0x00])
        self.m.poke(0x36, [0x60, 0x03])
        type_line(self.m, b"300 \x05")
        self.assertIn("A=", " ".join(lines(self.m)), "the registers were shown")
        self.assertEqual(self.m.peek(0x0370)[0], 0x00, "INTCXROM on at an output call")

    def test_go_passes_saved_registers(self):
        self.m.poke(SAVEA, [0x33, 0x44, 0x55, 0x00])
        type_line(self.m, "300:8D 10 03 8E 11 03 8C 12 03 60")
        type_line(self.m, "300G")
        self.assertEqual(self.m.peek(0x310, 3), b"\x33\x44\x55")

    def test_brk_reports_address_and_registers(self):
        type_line(self.m, "300:A9 42 00 00")
        type_line(self.m, "300G")
        out = after(self.m, "300G")
        # BRK at $0302: the saved and shown address is BRK + 2 (reset.brk.save.001 answer 1),
        # after a carriage return also at column 0 (monitor.brkdef.entry.001 answer 1)
        self.assertEqual(out[0], "", out)
        # four blanks, the registers from column 9 (reset.brk.state.001 answer 1:
        # '0305-    A=FF X=00 Y=FF P=30 S=E8'; basic.corpus.013 answer 1)
        self.assertRegex(out[1], r"^0304-    A=42 X=[0-9A-F]{2} Y=[0-9A-F]{2} P=[0-9A-F]{2} S=[0-9A-F]{2}$", out)
        self.assertEqual(self.m.peek(0x3A, 2), b"\x04\x03", "PCL/PCH")
        self.assertEqual(self.m.peek(SAVEA), b"\x42")

    def test_cold_start_sets_the_documented_brk_vector(self):
        self.assertEqual(self.m.peek(0x3F0, 2), b"\x59\xFA")


class TestOtherCommands(unittest.TestCase):
    def setUp(self):
        self.m = monitor()

    def test_hex_arithmetic(self):
        for cmd, want in (("20+13", "=33"), ("4A-C", "=3E"), ("FF+4", "=03"), ("3-4", "=FF")):
            type_line(self.m, cmd)
            self.assertEqual(after(self.m, cmd)[0], want, cmd)

    def test_inverse_and_normal(self):
        type_line(self.m, "I")
        self.assertEqual(self.m.peek(INVFLG), b"\x3F")
        type_line(self.m, "N")
        self.assertEqual(self.m.peek(INVFLG), b"\xFF")

    def test_ctrl_p_sends_output_to_the_slot(self):
        self.m.hook(0xC600, lambda mm, c: "stop")
        r = type_line(self.m, b"6\x10")
        self.assertEqual(r.outcome, HOOK_STOP)
        self.assertEqual(self.m.peek(0x36, 2), b"\x00\xC6")

    def test_ctrl_p_zero_restores_the_screen(self):
        self.m.poke(0x36, [0x00, 0x09])
        self.m.hook(0x0900, lambda mm, c: "rts")
        type_line(self.m, b"0\x10")
        self.assertEqual(self.m.peek(0x36, 2), bytes([self.m.syms["COUT1"] & 0xFF, self.m.syms["COUT1"] >> 8]))

    def test_ctrl_p_leaves_no_mode(self):
        # what follows on the line starts afresh: "300" opens and shows $300
        self.m.poke(0x300, 0xA5)
        type_line(self.m, b"0\x10300")
        self.assertEqual(shown(self.m, "0300")[:2], ["0300- A5", "*"])   # ctrl-P not shown

    def test_ctrl_k_takes_input_from_the_slot(self):
        self.m.hook(0xC500, lambda mm, c: "stop")
        r = type_line(self.m, b"5\x0b")
        self.assertEqual(r.outcome, HOOK_STOP)
        self.assertEqual(self.m.peek(0x38, 2), b"\x00\xC5")

    def test_ctrl_k_zero_restores_the_keyboard(self):
        # slot 5, then slot 0 on the same line; the output hook is left alone
        csw = self.m.peek(0x36, 2)
        type_line(self.m, b"5\x0b0\x0b")
        keyin = self.m.syms["KEYIN"]
        self.assertEqual(self.m.peek(0x38, 2), bytes([keyin & 0xFF, keyin >> 8]))
        self.assertEqual(self.m.peek(0x36, 2), csw)

    def test_ctrl_y_calls_the_user_vector(self):
        self.m.poke(0x3F8, [0x60])
        self.m.hook(0x03F8, lambda mm, c: "rts")
        type_line(self.m, b"\x19")
        r = type_line(self.m, "300")
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertEqual(shown(self.m, "300")[0][:5], "0300-")

    def test_ctrl_b_enters_basic(self):
        r = type_line(self.m, b"\x02")
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertEqual(lines(self.m)[self.m.peek(CV)[0]], "]")

    def test_unknown_command_beeps_and_drops_the_rest(self):
        self.m.poke(0x300, [0x11, 0x22])
        self.m.bus.events.clear()
        type_line(self.m, "300 Z 301")
        out = shown(self.m, "300 Z 301")
        self.assertEqual(out[0], "0300- 11")
        self.assertNotIn("0301- 22", out)
        self.assertTrue(any(e.addr == 0xC030 for e in self.m.bus.events), "bell")


class TestSearch(unittest.TestCase):
    """S: rows "AAAA-" where the byte and the next are $42, $43; A1 ends one
    past the last address checked (monitor.cmd.s.001)."""

    def test_no_match_and_continuing(self):
        m = monitor()
        m.poke(0x42, [0x11, 0x22])
        type_line(m, "300:EA EA EA 00")
        type_line(m, "300S")
        self.assertEqual(after(m, "300S")[:1], [""], "nothing printed; the usual blank row")
        self.assertEqual(m.peek(0x3C, 2), b"\x01\x03")
        type_line(m, "S")
        self.assertEqual(m.peek(0x3C, 2), b"\x02\x03", "S alone goes on from A1")
        self.assertEqual(m.peek(0x42, 2), b"\x11\x22", "the value stays")

    def test_value_from_v_and_the_range(self):
        m = monitor()
        type_line(m, "310:11 22 33 44 00 FF 22 11 44 33")
        type_line(m, "2211<310.31FS")
        self.assertEqual(after(m, "2211<310.31FS")[:2], ["", "0310-"], "S sends $8D before each row")
        self.assertEqual(m.peek(0x42, 2), b"\x11\x22")
        self.assertEqual(m.peek(0x3C, 2), b"\x20\x03", "A1 = A2 + 1")
        type_line(m, "3344<310.31FS")
        self.assertEqual(after(m, "3344<310.31FS")[1], "0318-")

    def test_every_match_in_order_and_the_pair_at_a2(self):
        m = monitor()
        m.poke(0x42, [0x00, 0xFF])
        type_line(m, "310:00 FF 00 FE 01 FF 00 00 FF 00 FF FF 00 FF")
        type_line(m, "310.31CS")
        out = after(m, "310.31CS")
        self.assertEqual(out[:5], ["", "0310-", "0317-", "0319-", "031C-"])
        self.assertEqual(lines(m)[m.peek(CV)[0]], "*", "the prompt right below the last row")

    @openii_only('a range that begins with the dot ("V<.A2S") goes on from A1: not measured')
    def test_a_range_from_the_dot(self):
        m = monitor()
        type_line(m, "310:11 22 33 44 00 FF 22 11 44 33")
        type_line(m, "30E")
        type_line(m, "2211<.31FS")
        self.assertEqual(after(m, "2211<.31FS")[:3], ["", "0310-", "*"])
        self.assertEqual(m.peek(0x3C, 2), b"\x20\x03")

    def test_a1_s_checks_one_address(self):
        m = monitor()
        m.poke(0x42, [0x00, 0xFF])
        type_line(m, "310:00 FF 00 FF")
        type_line(m, "312S")
        self.assertEqual(after(m, "312S")[1], "0312-")
        self.assertEqual(m.peek(0x3C, 2), b"\x13\x03")

    @openii_only("an S late on its line, after N: not measured. It is the mode that makes a range, not the place")
    def test_a1_s_late_on_a_line_checks_one_address(self):
        m = monitor()
        m.poke(0x42, [0x00, 0xFF])
        type_line(m, "310:00 FF 00 FF")
        type_line(m, "N N N 312S")
        self.assertEqual(after(m, "N N N 312S")[:3], ["", "0312-", "*"])
        self.assertEqual(m.peek(0x3C, 2), b"\x13\x03")


class TestList(unittest.TestCase):
    """L (monitor.list.disasm.001): 20 rows; address, bytes from column 8,
    mnemonic at 20, operand at 26; 65C02 additions and undefined opcodes
    are ??? and one byte; a branch shows its target."""

    SETUP = "300:A9 42 8D 00 C0 B1 3C 6C 00 03 D0 FE 02 1A 80 FA 60 10 7C B6 10 BE 00 20 61 10 0A 00 84 96 81 0C 95 20 4C 00 03"

    def listing(self, m, cmd):
        type_line(m, cmd, cycles=6_000_000)
        out = after(m, cmd)
        self.assertEqual(out[0], "", "a CR before each row")
        return out[1:21]

    def test_rows_and_continuation(self):
        m = monitor()
        type_line(m, self.SETUP)
        rows = self.listing(m, "300L")
        self.assertEqual(rows[0], "0300-   A9 42" + " " * 7 + "LDA   #$42")
        self.assertEqual(rows[1], "0302-   8D 00 C0" + " " * 4 + "STA   $C000")
        self.assertEqual([r[20:] for r in rows[2:10]],
                         ["LDA   ($3C),Y", "JMP   ($0300)", "BNE   $030A", "???", "???", "???", "???", "RTS"])
        self.assertEqual(rows[5], "030C-   02          ???")
        self.assertEqual([r[20:] for r in rows[10:20]],
                         ["BPL   $038F", "LDX   $10,Y", "LDX   $2000,Y", "ADC   ($10,X)", "ASL", "BRK",
                          "STY   $96", "STA   ($0C,X)", "STA   $20,X", "JMP   $0300"])
        self.assertEqual(m.peek(0x3A, 2), b"\x25\x03", "PCL/PCH after the last row")
        self.assertEqual(self.listing(m, "L")[0][:5], "0325-", "L alone continues")
        self.assertEqual(self.listing(m, "300l")[0][:5], "0300-", "lower case")
        self.assertFalse(m.bus.sw.intcxrom)

    def test_every_opcode(self):
        # opcode n at $1000 + 3n, then two NOPs; L walks the lot
        from harness.opcodes import OPCODES
        from .test_firmware import TestDiskEntries
        added = TestDiskEntries.ADDED_65C02
        m = monitor()
        for op in range(256):
            m.poke(0x1000 + 3 * op, [op, 0xEA, 0xEA])
        m.poke(0x3A, [0x00, 0x10])
        seen = {}
        while int.from_bytes(m.peek(0x3A, 2), "little") < 0x1300:
            for row in self.listing(m, "L"):
                addr = int(row[:4], 16)
                if addr < 0x1300 and addr % 3 == 0x1000 % 3:
                    seen[(addr - 0x1000) // 3] = row[20:23]
        for op in range(256):
            want = OPCODES[op][0] if op in OPCODES and op not in added else "???"
            self.assertEqual(seen.get(op), want, f"${op:02X}")

    def test_output_goes_through_a_slot_card(self):
        # answer 6: through COUT; a card's own ROM must be in for the call
        m = monitor()
        card = bytearray([0xEA] * 256)
        card[0:11] = bytes([0xEE, 0x00, 0x08, 0xD0, 0x03, 0xEE, 0x01, 0x08,   # a 16-bit count at $0800,
                            0x4C, 0xF0, 0xFD])                                #   then on to COUT1
        m.bus.slot_rom[1] = bytes(card)
        type_line(m, "1\x10")                                       # ctrl-P: output to slot 1
        m.poke(0x0800, [0, 0])
        type_line(m, "300L", cycles=6_000_000)
        count = int.from_bytes(m.peek(0x0800, 2), "little")
        self.assertGreater(count, 20 * 22, "every character of the listing")
        self.assertTrue(any(ln.startswith("0300-   ") for ln in lines(m)))
        self.assertFalse(m.bus.sw.intcxrom)


class TestLineInput(unittest.TestCase):
    def setUp(self):
        self.m = text_machine()
        self.m.poke(0x33, 0xBE)

    def getln(self, keys: bytes):
        self.m.bus.type_keys(keys)
        return self.m.call("GETLN", max_cycles=3_000_000)

    def test_controls_are_stored_and_print_nothing_visible(self):
        r = self.getln(b"A\x07B\r")
        self.assertEqual(r.x, 3)
        self.assertEqual(self.m.peek(0x200, 3), b"\xC1\x87\xC2")
        self.assertTrue(self.m.screen()[0].startswith(">AB "))

    def test_left_arrow_with_nothing_to_rub_out_cancels(self):
        # monitor.fd75.getln.001 answer 4: from index 0 left arrow cancels
        # with no backslash: return, prompt, start again at 0
        r = self.getln(b"\x08OK\r")
        self.assertEqual(r.x, 2)
        self.assertEqual(self.m.screen()[0].rstrip(), ">")
        self.assertTrue(self.m.screen()[1].startswith(">OK"))

    def test_rubbed_out_keys_stay_in_the_buffer(self):
        # answer 4: ABC, two left arrows, D, Return: $0203 keeps the $88
        r = self.getln(b"ABC\x08\x08D\r")
        self.assertEqual(r.x, 2)
        self.assertEqual(self.m.peek(0x200, 4), b"\xC1\xC4\x8D\x88")

    def test_ctrl_x_echoes_then_cancels(self):
        # answer 4: $98 to the output hook, then backslash, return, prompt
        r = self.getln(b"AB\x18OK\r")
        self.assertEqual(r.x, 2)
        self.assertTrue(self.m.screen()[0].startswith(">AB"))
        self.assertTrue(self.m.screen()[1].startswith(">OK"))
        self.assertEqual(self.m.peek(0x200, 3), b"\xCF\xCB\x8D")

    def test_controls_are_stored_and_echoed(self):
        # answer 5: A, ctrl-A, B, ctrl-G, Return; the bell rings
        self.m.bus.events.clear()
        r = self.getln(b"A\x01B\x07\r")
        self.assertEqual(r.x, 4)
        self.assertEqual(self.m.peek(0x200, 5), b"\xC1\x81\xC2\x87\x8D")
        self.assertTrue(any(e.addr == 0xC030 for e in self.m.bus.events))

    def test_return_clears_the_row_and_sets_y_and_flags(self):
        # monitor.getln.edit.001 answers 3, 4: the rest of the row blanked;
        # Y the window's width, $35 the same, N Z C clear
        self.m.poke(row_base(0), [0xD8] * 10)
        r = self.getln(b"AB\r")
        self.assertEqual(self.m.screen()[0].rstrip(), ">AB")
        self.assertEqual(r.y, 40)
        self.assertEqual(self.m.peek(0x35)[0], 40)
        self.assertEqual(r.p & 0x83, 0)

    def test_right_arrow_picks_up_the_screen(self):
        self.m.poke(row_base(0), [0xA0, 0xD8, 0xD9])     # " XY" after the prompt
        r = self.getln(b"\x15\x15\r")
        self.assertEqual(r.x, 2)
        # the screen bytes as they are (monitor.getln.pick.001 answer 1; it
        # corrects monitor.fd75.getln.001 answer 4's bit 7 clear, which held
        # only for the lab's key routine)
        self.assertEqual(self.m.peek(0x200, 2), b"\xD8\xD9")

    def test_right_arrow_keeps_each_cells_video(self):
        # monitor.getln.pick.001 answers 1-3, GETLN1 from column 0 of row 0
        # with 'FX' then 'YZ' there: what is stored (and echoed), and the
        # cells after.  INVERSE inverts a normal cell's echo like any print.
        for cells, invflg, screen in (
                ([0xC6, 0xD8], 0xFF, [0xC6, 0xD8]),        # normal stays normal
                ([0x06, 0x18], 0xFF, [0x06, 0x18]),        # inverse stays inverse
                ([0x46, 0x58], 0xFF, [0x46, 0x58]),        # flashing stays flashing
                ([0xC6, 0xD8], 0x3F, [0x06, 0x18])):       # after INVERSE
            with self.subTest(cells=cells, invflg=invflg):
                m = text_machine()
                m.poke(row_base(0), cells + [0xD9, 0xDA])
                m.poke(INVFLG, invflg)
                m.bus.type_keys(b"\x15\x15\r")
                r = m.call("GETLN1")
                self.assertEqual((r.a, r.x), (0x8D, 2))
                self.assertEqual(m.peek(0x0200, 3), bytes(cells + [0x8D]))
                self.assertEqual(m.peek(row_base(0), 2), bytes(screen))
                if invflg == 0xFF:                          # Return cleared the rest
                    self.assertEqual(m.peek(row_base(0) + 2, 2), b"\xA0\xA0")

    def test_bell_from_f8_and_cancel_at_256(self):
        # monitor.fd75.getln.001 answer 6: a bell after each character
        # stored at $F8 or above; none before
        self.m.bus.events.clear()
        r = self.getln(b"A" * 248 + b"\r")
        self.assertEqual((r.outcome, r.x), (RETURNED, 248))
        self.assertFalse(any(e.addr == 0xC030 for e in self.m.bus.events))
        r = self.getln(b"A" * 249 + b"\r")
        self.assertEqual((r.outcome, r.x), (RETURNED, 249))
        self.assertTrue(any(e.addr == 0xC030 for e in self.m.bus.events))
        r = self.getln(b"B" * 256 + b"OK\r")
        self.assertEqual(r.x, 2, "a 256-character line is cancelled")

    def test_editing_does_not_rely_on_the_output_hook_keeping_a(self):
        # every key but Return is echoed before it is acted on; a hook (DOS's,
        # a card's) need not hand the character back in A
        m = self.m
        m.poke(0x0900, [0x20, m.syms["COUT1"] & 0xFF, m.syms["COUT1"] >> 8, 0xA9, 0x00, 0x60])
        m.poke(0x36, [0x00, 0x09])
        r = self.getln(b"AB\x08C\r")
        self.assertEqual((r.x, m.peek(0x200, 3)), (2, b"\xC1\xC3\x8D"))
        r = self.getln(b"AB\x18OK\r")
        self.assertEqual((r.x, m.peek(0x200, 3)), (2, b"\xCF\xCB\x8D"))
        self.assertIn("\\", "".join(m.screen()), "ctrl-X's backslash")

    def test_getlnz_returns_first(self):
        self.m.poke(CH, 5)
        self.m.poke(row_base(0) + 10, [0xD8] * 10)      # the return is CROUT's:
        self.m.bus.type_keys(b"\r")                     #   the row is not cleared
        self.m.call("GETLNZ")
        self.assertEqual(self.m.screen()[1][0], ">")
        self.assertEqual(self.m.screen()[0][10:20], "X" * 10)

    def test_getln1_has_no_prompt(self):
        self.m.bus.type_keys(b"Q\r")
        self.m.call("GETLN1")
        self.assertEqual(self.m.screen()[0][0], "Q")

    def test_escape_codes_in_rdchar(self):
        m = self.m
        m.poke(CH, [10, 5])
        m.call("VTAB")
        m.bus.type_keys(b"\x1bA\x1bD\x1bKKK\x1bZZ")       # right; up; right x3 (escape mode); exit; key Z
        r = m.call("RDCHAR")
        self.assertEqual(r.a, 0xDA)
        self.assertEqual(m.peek(CH, 2), bytes([14, 4]))

    def test_each_escape_move(self):
        # the manual's escape moves, one key at a time from (10,5): A B C D
        # end escape mode, I J K M stay in it (ESC ends it)
        moves = {b"A": (1, 0), b"B": (-1, 0), b"C": (0, 1), b"D": (0, -1),
                 b"I": (0, -1), b"J": (-1, 0), b"K": (1, 0), b"M": (0, 1)}
        for key, (dx, dy) in moves.items():
            with self.subTest(key=key):
                m = text_machine()
                m.poke(CH, [10, 5])
                m.call("VTAB")
                m.bus.type_keys(b"\x1b" + key + (b"\x1bQ" if key in b"IJKM" else b"Q"))
                r = m.call("RDCHAR")
                self.assertEqual(r.a, 0xD1)
                self.assertEqual(m.peek(CH, 2), bytes([10 + dx, 5 + dy]))

    def test_getln_index_survives_escape_mode(self):
        # issue #1: ESCKEY's table search left X at the key's index ($FF for
        # the key ending escape mode), and GETLN keeps its buffer index in X.
        # GETLN with 'FXYZ' at columns 0-3: ESC K Return Ctrl-U Ctrl-U Return
        # stores 'YZ' from index 0 (monitor.getln.edit.001 answer 2; bit 7
        # as on screen, monitor.getln.pick.001 answer 1).
        for name, keys, want in (
                ("GETLN", b"\x1bK\r\x15\x15\r", b"\xD9\xDA\x8D"),
                ("GETLN1", b"\x1bK\r\x15\x15\r", b"\xD8\xD9\x8D"),
                ("GETLN1", b"\x1bA\x1bB\x15\x15\r", b"\xC6\xD8\x8D"),   # once-only moves
                ("GETLN1", b"\x1bKJ\x1b\x15\r", b"\xC6\x8D")):          # K, J; ESC ends it
            with self.subTest(name=name, keys=keys):
                m = text_machine()
                m.poke(row_base(0), [0xC6, 0xD8, 0xD9, 0xDA])
                m.poke(0x33, 0xBE)
                m.bus.type_keys(keys)
                r = m.call(name)
                self.assertEqual(r.x, len(want) - 1)
                self.assertEqual(m.peek(0x0200, len(want)), want)

    def test_rdchar_keeps_x_through_escape_mode(self):
        for keys in (b"\x1bDQ", b"\x1bKK\x1bQ", b"\x1bIZQ", b"\x1b@Q"):
            with self.subTest(keys=keys):
                m = text_machine()
                m.poke(CH, [10, 5])
                m.call("VTAB")
                m.bus.type_keys(keys)
                self.assertEqual(m.call("RDCHAR", x=0x5A).x, 0x5A)

    def test_escape_at_clears(self):
        m = self.m
        m.poke(row_base(3), [0xC1] * 40)
        m.bus.type_keys(b"\x1b@Q")
        m.call("RDCHAR")
        self.assertEqual(m.screen()[3].strip(), "")
        self.assertEqual(m.peek(CH, 2), b"\x00\x00")


class TestNewEntries(unittest.TestCase):
    def capture(self, m):
        out = []
        m.poke(0x36, [0x00, 0x09])
        m.hook(0x0900, lambda mm, c: (out.append(c.a & 0x7F), "rts")[1])
        return out

    def test_prntax_and_prntyx(self):
        m = text_machine()
        out = self.capture(m)
        m.call("PRNTAX", a=0x12, x=0x34)
        self.assertEqual(bytes(out), b"1234")
        out.clear()
        m.call("PRNTYX", y=0xAB, x=0xCD)
        self.assertEqual(bytes(out), b"ABCD")

    def test_prblnk_and_prbl2(self):
        m = text_machine()
        out = self.capture(m)
        m.call("PRBLNK")
        self.assertEqual(bytes(out), b"   ")
        out.clear()
        m.call("PRBL2", x=5)
        self.assertEqual(bytes(out), b" " * 5)
        out.clear()
        m.call("PRBL2", x=0)
        self.assertEqual(len(out), 256)

    def test_prerr(self):
        m = text_machine()
        out = self.capture(m)
        m.call("PRERR")
        self.assertEqual(bytes(out), b"ERR\x07")

    def test_setinv_setnorm_y(self):
        m = text_machine()
        r = m.call("SETINV")
        self.assertEqual((r.y, m.peek(INVFLG)), (0x3F, b"\x3F"))
        r = m.call("SETNORM")
        self.assertEqual((r.y, m.peek(INVFLG)), (0xFF, b"\xFF"))

    def test_clreol_cleop_clreop(self):
        m = text_machine(fill=0xAE, ch=10, cv=5)
        m.call("CLREOL")
        self.assertEqual(m.screen()[5], "." * 10 + " " * 30)
        m.call("VTAB")
        m.call("CLEOLZ", y=30)
        m.call("CLREOP")
        lines = m.screen()
        self.assertEqual(lines[4], "." * 40)
        self.assertTrue(all(ln == " " * 40 for ln in lines[6:]))
        self.assertEqual(m.peek(CH, 2), bytes([10, 5]), "the cursor stays")

    def test_home_and_clreop_return_y_0_and_basl(self):
        # monitor.clreop.cursor.001 answer 1 (A $80, the low byte of row 5's
        # base, Y $00, X kept, also with A $33 and Y $77 on entry);
        # monitor.home.window.001 answer 1 (A $00, Y $00, X kept)
        m = text_machine(fill=0xAE, ch=10, cv=5)
        r = m.call("CLREOP", a=0x33, x=0x5A, y=0x77)
        self.assertEqual((r.a, r.x, r.y, m.peek(CH, 2)), (0x80, 0x5A, 0x00, bytes([10, 5])))
        r = m.call("HOME", a=0x33, x=0x5A, y=0x77)
        self.assertEqual((r.a, r.x, r.y, m.peek(CH, 2)), (0x00, 0x5A, 0x00, bytes([0, 0])))

    def test_crout1_clears_then_returns(self):
        m = text_machine(fill=0xAE, ch=10, cv=5)
        m.call("CROUT1")
        self.assertEqual(m.screen()[5], "." * 10 + " " * 30)
        self.assertEqual(m.peek(CH, 2), bytes([0, 6]))

    def test_2a_takes_the_y_clreol_and_cleolz_are_called_with(self):
        # answer 3 of monitor.clreol.entry.001, monitor.cleolz.entry.001 and
        # monitor.crout1.entry.001: $2A $0A>$A5 with Y $A5 at $FC9C and at
        # $FD8B, $0A>$0A (written) with Y $0A at $FC9E
        for entry, y, ch, seed in (("CLREOL", 0xA5, 10, 0x0A), ("CROUT1", 0xA5, 10, 0x0A),
                                   ("CLEOLZ", 0x0A, 0, 0x77)):
            with self.subTest(entry=entry, y=y):
                m = text_machine(fill=0xAE, ch=ch, cv=5)
                m.poke(0x2A, seed)
                m.call(entry, x=0x5A, y=y)
                self.assertEqual(m.peek(0x2A)[0], y)

    @openii_only("the reading of three measured values: $2A is the caller's Y, whatever it is")
    def test_2a_for_values_not_measured(self):
        for entry, y in (("CLREOL", 0x00), ("CLEOLZ", 0x27), ("CLEOLZ", 0xFF), ("CROUT1", 0x12)):
            with self.subTest(entry=entry, y=y):
                m = text_machine(fill=0xAE, ch=10, cv=5)
                m.poke(0x2A, 0x77)
                m.call(entry, x=0x5A, y=y)
                self.assertEqual(m.peek(0x2A)[0], y)
        m = text_machine()
        m.poke(0x33, 0xBE)
        m.bus.type_keys(b"ABCDE\r")
        m.call("GETLN", max_cycles=3_000_000)
        self.assertEqual(m.peek(0x2A)[0], 6, "the Return's column")

    def test_2a_after_a_line_is_the_column_of_the_return(self):
        # monitor.getln.entry.001 and monitor.getlnz.entry.001 answer 3:
        # $2A $0A>$03 after '>AB' and Return (the Return's CLREOL has the
        # cursor's column in Y)
        for entry in ("GETLN", "GETLNZ"):
            with self.subTest(entry=entry):
                m = text_machine()
                m.poke(0x33, 0xBE)
                m.poke(0x2A, 0x0A)
                m.bus.type_keys(b"AB\r")
                m.call(entry, max_cycles=3_000_000)
                self.assertEqual(m.peek(0x2A)[0], 3)

    def test_vtabz_takes_a(self):
        m = text_machine()
        m.call("VTABZ", a=9)
        self.assertEqual(m.peek(0x28)[0] | m.peek(0x29)[0] << 8, row_base(9))

    def test_cr_and_lf_entries(self):
        m = text_machine(ch=7, cv=3)
        m.call("LF")
        self.assertEqual(m.peek(CH, 2), bytes([7, 4]))
        m.call("CR")
        self.assertEqual(m.peek(CH, 2), bytes([0, 5]))

    def test_init_and_settxt(self):
        m = text_machine(left=3, width=10, top=4, bottom=9)
        m.bus.sw.text = False
        m.bus.sw.page2 = True
        m.call("INIT")
        self.assertEqual(m.peek(0x20, 4), bytes([0, 40, 0, 24]))
        self.assertTrue(m.bus.sw.text)
        self.assertFalse(m.bus.sw.page2)

    def test_iosave_iorest_round_trip(self):
        m = text_machine()
        r = m.call("IOSAVE", a=0x11, x=0x22, y=0x33, p=0xED, sp=0xE0)
        # S saved is IOSAVE's own (the return address on top); A = P, X = S on
        # return, Y kept (monitor.iosave.regs.001 answers 1-3); entered with
        # D set, it saves D set and returns with it clear
        self.assertEqual(m.peek(SAVEA, 5), bytes([0x11, 0x22, 0x33, 0xED | 0x30, 0xDE]))
        self.assertEqual((r.a, r.x, r.y), (0xED | 0x30, 0xDE, 0x33))
        self.assertFalse(r.p & 0x08, "CLD")
        r = m.call("IOREST", a=0, x=0, y=0, p=0x24)
        self.assertEqual((r.a, r.x, r.y), (0x11, 0x22, 0x33))

    def test_move_and_verify_entries(self):
        m = text_machine()
        m.poke(0x1000, [9, 8, 7])
        m.poke(0x3C, [0x00, 0x10, 0x02, 0x10, 0, 0, 0x00, 0x20])
        m.call("MOVE")
        self.assertEqual(m.peek(0x2000, 3), bytes([9, 8, 7]))
        m.poke(0x3C, [0x00, 0x10, 0x02, 0x10, 0, 0, 0x00, 0x20])
        out = self.capture(m)
        m.call("VERIFY")
        self.assertEqual(out, [], "identical blocks print nothing")

    def test_idroutine_returns_with_carry_untouched(self):
        # TN-MISC-07: an 8-bit ROM returns from $FE1F at once; carry set on
        # return tells the caller it is not on a 16-bit machine.
        m = text_machine()
        for p in (0x25, 0x24):
            r = m.call("IDROUTINE", a=0x11, x=0x22, y=0x33, p=p)
            self.assertEqual((r.outcome, r.a, r.x, r.y, r.p & 1), (RETURNED, 0x11, 0x22, 0x33, p & 1))
        self.assertEqual(m.syms["IDROUTINE"], 0xFE1F)

    def test_bell1_keeps_x_and_ends_with_y_0(self):
        # monitor.bell1.entry.001: X kept, Y = 0, Z and C set
        r = text_machine().call("BELL1", x=0x5A, y=0xA5, max_cycles=500_000)
        self.assertEqual((r.outcome, r.x, r.y, r.p & 0x83), (RETURNED, 0x5A, 0x00, 0x03))

    def test_bell1_waits_then_sounds(self):
        # monitor.bell1.entry.001 answer 1: 192 speaker accesses 546 cycles
        # apart, the first 11664 cycles after the call starts and the last 14
        # before the return: 115964 cycles in all
        m = text_machine()
        m.bus.events.clear()
        c0 = m.cpu.cycles
        r = m.call("BELL1", x=0x5A, y=0xA5, max_cycles=500_000)
        at = [e.cycle - c0 for e in m.bus.events if e.addr == 0xC030]
        self.assertEqual((len(at), {b - a for a, b in zip(at, at[1:])}), (192, {546}))
        self.assertEqual((at[0], r.cycles - at[-1], r.cycles), (11664, 14, 115964))

    def brkdef(self, pc: int, **regs) -> Machine:
        m = text_machine()
        m.poke(0x3A, [pc & 0xFF, pc >> 8])
        m.poke(0x45, [0xFF, 0x00, 0xFF, 0x00, 0xFF])
        for addr, old in ((0x2A, 0x0A), (0x2E, 0x00), (0x2F, 0xFF), (0x35, 0x28), (0x40, 0x00), (0x41, 0xFF)):
            m.poke(addr, old)                    # as the lab's machine had them
        m.bus.events.clear()
        r = m.call("BRKDEF", sp=0xF0, max_cycles=3_000_000, stop_when_waiting=True, **regs)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        return m

    def test_brkdef_the_line_and_the_scratch_bytes(self):
        # monitor.brkdef.entry.001 answers 1-3, entered by a JSR with the
        # lab's power-up memory in $3A-$3B ($00 $FF) and $45-$49: a return,
        # 'FF00-    A=FF X=00 Y=FF P=00 S=FF' in columns 0-32 of row 1, one
        # bell, a return and '*'; it leaves $2A $20, $2E $82, $2F $02, $35
        # $00 and $40-$41 $45 $00
        m = self.brkdef(0xFF00, a=0x42, x=0x17, y=0x05)
        rows = [row.rstrip() for row in m.screen(hide_cursor=True)]
        self.assertEqual(rows[:3], ["", "FF00-    A=FF X=00 Y=FF P=00 S=FF", "*"])
        self.assertEqual(len([e for e in m.bus.events if e.addr == 0xC030]), 192, "one bell")
        self.assertEqual([m.peek(a)[0] for a in (0x2A, 0x2E, 0x2F, 0x35, 0x40, 0x41)],
                         [0x20, 0x82, 0x02, 0x00, 0x45, 0x00])
        self.assertEqual((m.peek(0x33)[0], m.peek(CH, 2)), (0xAA, bytes([1, 2])))

    def test_brkdef_decodes_the_instruction_it_shows(self):
        # open.differences.001 answer 5: $3A-$3B = $0300 and these bytes
        # there; $2A, $2E, $2F as $F88E leaves them for the first; the
        # row the same for all
        for code, want in (([0xEA], (0xEA, 0x00, 0x00)), ([0xA9, 0x01], (0xA9, 0x21, 0x01)),
                           ([0x20, 0x00, 0x03], (0x20, 0x82, 0x02)), ([0x00], (0x00, 0x00, 0x00)),
                           ([0xFF], (0x80, 0x00, 0x00)), ([0xB1, 0x3C], (0xB1, 0x4D, 0x01)),
                           ([0x6C, 0x00, 0x03], (0x6C, 0x4A, 0x02))):
            with self.subTest(code=bytes(code).hex()):
                m = text_machine()
                m.poke(0x0300, code)
                m = self.brkdef_at(m, 0x0300)
                self.assertEqual(tuple(m.peek(a)[0] for a in (0x2A, 0x2E, 0x2F)), want)
                self.assertEqual((m.peek(0x35)[0], m.peek(0x40, 2)), (0x00, b"\x45\x00"))
                rows = [row.rstrip() for row in m.screen(hide_cursor=True)]
                self.assertEqual(rows[1:3], ["0300-    A=FF X=00 Y=FF P=00 S=FF", "*"])

    def brkdef_at(self, m: Machine, pc: int) -> Machine:
        m.poke(0x3A, [pc & 0xFF, pc >> 8])
        m.poke(0x45, [0xFF, 0x00, 0xFF, 0x00, 0xFF])
        r = m.call("BRKDEF", y=0x05, sp=0xF0, max_cycles=3_000_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        return m

    def test_oldrst_one_bell_then_the_monitor(self):
        # monitor.oldrst.entry.001 answers 1, 2 and 4: normal video, the
        # Monitor's hooks and the full window; one bell (192 reads of $C030),
        # a carriage return and '*'; it waits on row 23 with the cursor in
        # column 1.  (S while it waits is 12 below the caller's there and 11
        # here: not asserted, and in docs/sources.md's list.)
        m = text_machine()
        m.poke(0x36, [0x00, 0x09, 0x00, 0x09])
        m.poke(0x20, [0x05, 0x14, 0x02, 0x10])
        m.poke(INVFLG, 0x3F)
        m.poke(0x33, 0xDD)
        m.bus.events.clear()
        r = m.call("OLDRST", x=0x5A, y=0xA5, sp=0xF0, max_cycles=3_000_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertEqual(len([e for e in m.bus.events if e.addr == 0xC030]), 192, "one bell")
        self.assertEqual((m.peek(0x36, 4).hex(), m.peek(0x20, 4).hex(), m.peek(INVFLG)[0], m.peek(0x33)[0]),
                         ("f0fd1bfd", "00280018", 0xFF, 0xAA))
        self.assertEqual((m.peek(CH)[0], m.peek(CV)[0], m.bus.main[0x07D0]), (1, 23, 0xAA))


if __name__ == "__main__":
    unittest.main()


class TestStandalone(unittest.TestCase):
    """reset.f8only.001: with $D000-$F7FF replaced in the language card and a
    copy of $F800-$FFFF above it, the Monitor behaves as from ROM.  Each
    session runs both ways (tools/contracts.py same_as_rom) with three fills,
    covering the lab's answer 4 (BRK, ctrl-Y, PR#3) and the paths moved into
    the internal ROM for room (escape keys, $FB60, $F88E, L, the messages)."""

    SESSIONS = {
        "brk": ("3A0:00\r3A0G\r", {"03F0": "59FA"}),
        "ctrl_y": ("\x19\r", {"03F8": "4C69FF"}),
        "pr3": ("3\x10\r300.30A\r", {}),
        "escape": ("300.30F\r\x1bA\x1bA\x1bD\x1bI\x1bI\x1bM\x1b@\r", {}),
        "fb60": ("FB60G\r", {}),
        "f88e": ("300:A9 AD 20 8E F8 60\r300G\r2E.2F\r", {}),
        "list_regs": ("300:EA EA 60\r300L\r\x05\r", {}),
        "todo_verify": ("S\r310<300.30AV\r", {}),
    }

    def run_session(self, keys, mem, fill):
        from tools import contracts
        c = {"id": "t.f8only", "entry": "MON", "status": "property_only", "source": "test",
             "setup": {"text_window": True, "lc_f8_only": fill, "keys": keys, "mem": mem},
             "assert": {"outcome": "waits_for_key", "same_as_rom": True}}
        return contracts.run_one(c)

    def test_sessions_match_rom(self):
        for name, (keys, mem) in self.SESSIONS.items():
            for fill in ("00", "60", "EA"):
                with self.subTest(session=name, fill=fill):
                    r = self.run_session(keys, mem, fill)
                    self.assertEqual(r["verdict"], "PASS", r["why"])

    def test_dump_and_list_show_the_slot_rom(self):
        # The handlers run with the internal ROM switched in; the bytes they
        # show and store are the user's view, slot ROMs in (XLDA1, XLDPC).
        m = monitor()
        m.bus.slot_rom[6] = bytes([0xA9, 0x42, 0xEA, 0x60, 0x00, 0x11, 0x22, 0x33] + [0xEA] * 248)
        type_line(m, "C600.C607")
        self.assertEqual(shown(m, "C600.C607")[0], "C600- A9 42 EA 60 00 11 22 33")
        type_line(m, "C600L", cycles=6_000_000)
        rows = after(m, "C600L")
        self.assertEqual(rows[1], "C600-   A9 42" + " " * 7 + "LDA   #$42")
        self.assertEqual(rows[3][20:], "RTS")
        self.assertFalse(m.bus.sw.intcxrom)


class TestGetlnFromIndex(unittest.TestCase):
    """$FD75 (owner's description, monitor.fd75.getln.001): from buffer index
    X, keys to $0200 + X until Return; A = $8D and X at the Return."""

    def run_fd75(self, x, keys):
        m = text_machine()
        m.poke(0x0200, [0x11, 0x22, 0x33])
        m.bus.type_keys(keys)
        r = m.call(0xFD75, x=x, max_cycles=2_000_000)
        self.assertEqual(r.outcome, RETURNED, (r.outcome, r.detail))
        return m, r

    def test_from_zero(self):
        m, r = self.run_fd75(0, "AB\r")
        self.assertEqual((r.a, r.x), (0x8D, 2))
        self.assertEqual(m.peek(0x0200, 3), bytes([0xC1, 0xC2, 0x8D]))

    def test_from_three_leaves_the_start_alone(self):
        m, r = self.run_fd75(3, "AB\r")
        self.assertEqual((r.a, r.x), (0x8D, 5))
        self.assertEqual(m.peek(0x0200, 6), bytes([0x11, 0x22, 0x33, 0xC1, 0xC2, 0x8D]))

    def test_echoes_without_a_prompt(self):
        m, _ = self.run_fd75(0, "AB\r")
        self.assertEqual(m.screen()[0][:3], "AB ")


class TestMiniAssembler(unittest.TestCase):
    """'!' (monitor.miniasm.001): "addr:instr" or " instr" a line; an
    accepted line becomes L's row for it, a refused one gets a caret and the
    bell; an empty line goes back to the Monitor."""

    def mini(self, *typed, end=True, hook=False):
        m = monitor()
        m.poke(0x0300, [0x55] * 0x40)  # nothing past an instruction is written
        out = []
        if hook:                       # the output hook's characters, then the screen
            m.poke(0x0900, [0x4C, m.syms["COUT1"] & 0xFF, m.syms["COUT1"] >> 8])
            m.poke(0x36, [0x00, 0x09])
            m.hook(0x0900, lambda mm, c: out.append(c.a))
        keys = "!\r" + "".join(t + "\r" for t in typed) + ("\r" if end else "")
        m.bus.type_keys(keys.encode())
        r = m.run(20_000_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, (r.outcome, r.detail))
        self.assertFalse(m.bus.sw.intcxrom)
        return m, out

    def caret(self, m, typed):
        """The caret's column under the last row showing '!' + typed."""
        ls = lines(m)
        i = max(k for k, ln in enumerate(ls) if ln == "!" + typed)
        self.assertEqual(ls[i + 1].strip(), "^", ls[i + 1])
        return ls[i + 1].index("^")

    def test_leaving_it_leaves_the_stack_as_the_monitor_had_it(self):
        # the Monitor's prompt, then "!", a line, an empty line: the prompt
        # again with S where it was (each use would otherwise leak)
        m = monitor()
        m.bus.type_keys(b"\r")
        self.assertEqual(m.run(5_000_000, stop_when_waiting=True).outcome, WAITING_FOR_KEY)
        sp = m.cpu.sp
        for _ in range(3):
            m.bus.type_keys(b"!\r300:NOP\r\r")
            self.assertEqual(m.run(20_000_000, stop_when_waiting=True).outcome, WAITING_FOR_KEY)
            self.assertEqual(m.cpu.sp, sp)

    def test_the_contract_session(self):
        m, out = self.mini("300:LDA #01", " STA 0400", " BNE 0300", " XYZ", hook=True)
        self.assertEqual(m.peek(0x0300, 7), bytes.fromhex("A9018D0004D0F9"))
        self.assertEqual(m.peek(0x3A, 2), b"\x07\x03", "past the last instruction stored")
        self.assertEqual(m.peek(0x33)[0], 0xAA, "the Monitor's prompt again")
        ls = lines(m)
        i = ls.index("*!")
        self.assertEqual(ls[i:i + 10], [
            "*!", "",
            "0300-   A9 01       LDA   #$01",
            "0302-   8D 00 04    STA   $0400",
            "0305-   D0 F9       BNE   $0300",
            "! XYZ", "    ^", "!", "", "*"])
        self.assertEqual(m.peek(CV)[0], i + 9)
        text = bytes(c & 0x7F for c in out).decode()
        self.assertEqual(text[text.index("!"):], (
            "!\r\r!"
            "300:LDA #01\r   \r0300-   A9 01       LDA   #$01\r!"
            " STA 0400\r   \r0302-   8D 00 04    STA   $0400\r!"
            " BNE 0300\r   \r0305-   D0 F9       BNE   $0300\r!"
            " XYZ\r    ^\x07\r!"
            "\r\r*"))

    def test_no_operand_row_ends_with_three_spaces(self):
        m, out = self.mini("300:NOP", hook=True)
        self.assertEqual(m.peek(0x0300, 2), b"\xEA\x55")
        text = bytes(c & 0x7F for c in out).decode()
        self.assertIn("\r0300-   EA          NOP   \r!", text)

    def test_operand_forms(self):
        # answer 5, each after LDA, stored in order from $0300
        forms = [("01", "A501"), ("0001", "A501"), ("01,X", "B501"), ("(01),Y", "B101"),
                 ("(01,X)", "A101"), ("$01", "A501"), ("#$01", "A901"), ("1", "A501"),
                 ("123", "AD2301"), ("12345", "AD4523"), ("0001,X", "B501"), ("01,Y", "B90100")]
        typed = ["300:LDA " + forms[0][0]] + [" LDA " + f for f, _ in forms[1:]]
        typed += [" JMP (0300)", " ASL", " ASL A", " ldx 10,y", " BEQ 0300"]
        m, _ = self.mini(*typed)
        want = bytes.fromhex("".join(b for _, b in forms) + "6C0003" + "0A" + "060A" + "B610")
        self.assertEqual(m.peek(0x0300, len(want)), want)
        end = 0x0300 + len(want)
        self.assertEqual(m.peek(end, 2), bytes([0xF0, (0x0300 - end - 2) & 0xFF]), "a branch back")

    def test_refused_lines_store_nothing_and_keep_the_address(self):
        m, _ = self.mini("300:LDA #01", " STA #01", " LDA (00),X", " BBR", " STZ 01", " INX")
        self.assertEqual(m.peek(0x0300, 4), b"\xA9\x01\xE8\x55")
        self.assertEqual(self.caret(m, " STA #01"), 8, "a form STA lacks: the last character")
        self.assertEqual(self.caret(m, " LDA (00),X"), 9, "no such form: after the number")
        self.assertEqual(self.caret(m, " BBR"), 4, "a 65C02 mnemonic is unknown")
        self.assertEqual(self.caret(m, " STZ 01"), 7)

    def test_more_carets(self):
        m, _ = self.mini("300:LDA #01", " BNE 0400", " LDA (01)", " JMP (0300,X)", "$300L")
        self.assertEqual(self.caret(m, " BNE 0400"), 9, "out of reach")
        self.assertEqual(self.caret(m, " LDA (01)"), 9)
        self.assertEqual(self.caret(m, " JMP (0300,X)"), 13)
        self.assertEqual(self.caret(m, "$300L"), 1, "not a command: under the $")
        self.assertEqual(m.peek(0x3A, 2), b"\x02\x03")

    def test_branch_reach(self):
        # +127 and -128 from the next instruction fit, one more does not;
        # a target one past the branch is offset $FF (the low byte borrows)
        m, _ = self.mini("300:BNE 0381", " BNE 0385", " BNE 0303", " BNE 0286", " BNE 0287")
        self.assertEqual(m.peek(0x0300, 7), bytes.fromhex("D07FD0FFD08055"))
        self.assertEqual(self.caret(m, " BNE 0385"), 9, "+128: out of reach")
        self.assertEqual(self.caret(m, " BNE 0287"), 9, "-129: out of reach")
        self.assertEqual(m.peek(0x3A, 2), b"\x06\x03")

    @openii_only("an operand with no number in it: the caret where the number should start (not measured)")
    def test_the_caret_with_no_number(self):
        m, _ = self.mini("300:LDA #01", " LDA Q", " LDA #", " INX")
        self.assertEqual(self.caret(m, " LDA Q"), 6)
        self.assertEqual(self.caret(m, " LDA #"), 7)
        self.assertEqual(m.peek(0x0300, 4), b"\xA9\x01\xE8\x55")

    def test_address_alone_moves_the_address(self):
        m, _ = self.mini("310:", " RTS")
        self.assertEqual(self.caret(m, "310:"), 5)
        self.assertEqual(m.peek(0x0310, 1), b"\x60")

    def test_the_monitor_works_after(self):
        m, _ = self.mini("300:LDA #01")
        type_line(m, "300.301")
        self.assertEqual(shown(m, "300.301")[0], "0300- A9 01")
