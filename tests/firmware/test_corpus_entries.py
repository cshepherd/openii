"""BASIC's internal addresses that programs in the owner's corpus call
(contract basic.corpus.001, measured by the lab: answers 1 and 2).  Each
test states the reference's interface as the ticket gives it; nothing here
comes from the programs' code.  Calls go from a trampoline at $0300, since
$0800 is the program's own page."""

import unittest

from harness.conformance import openii_only
from harness.machine import RETURNED, STOPPED_AT, TRAP_UNSUPPORTED, WAITING_FOR_KEY

from .test_basic import Session, word

TXT = 0x1000                    # expression text, as the lab placed it
TRAMP = 0x0300
TXTPTR, VALTYP, TEMPPT, LASTPT, FRETOP, FRESPC, MEMSIZ = 0xB8, 0x11, 0x52, 0x53, 0x6F, 0x71, 0x73
LINNUM, DATPTR, SUBFLG, CURLIN = 0x50, 0x7D, 0x14, 0x75
TXTTAB, VARTAB, ARYTAB, STREND, PRGEND = 0x67, 0x69, 0x6B, 0x6D, 0xAF
PLUSTK = 0xC8                   # '+' as BASIC stores it


def fac(value: float) -> list[int]:
    """$9D-$A2 for a value: exponent, four mantissa bytes (top bit implied
    set, as stored in the FAC), sign ($FF negative)."""
    if value == 0:
        return [0, 0, 0, 0, 0, 0]
    sign, v, e = (0xFF if value < 0 else 0), abs(value), 0
    while v >= 1:
        v, e = v / 2, e + 1
    while v < 0.5:
        v, e = v * 2, e - 1
    m = int(v * 2 ** 32)
    return [0x80 + e] + list(m.to_bytes(4, "big")) + [sign]


class Entries(unittest.TestCase):
    def setUp(self):
        self.s = Session()
        self.m = self.s.m

    def text(self, data: bytes):
        self.m.poke(TXT, list(data) + [0])
        self.m.poke(TXTPTR, [TXT & 0xFF, TXT >> 8])

    def call(self, name, **kw):
        kw.setdefault("sp", 0xF0)
        kw.setdefault("stop_when_waiting", True)   # an error ends at the prompt
        r = self.m.call(name, trampoline=TRAMP, **kw)
        if r.outcome == RETURNED and name not in ("BAS_D64B", "BAS_D66C", "BAS_D683"):   # these reset S
            self.assertEqual(r.sp, kw["sp"], f"{name} leaves S where the JSR found it")
        return r

    def flags(self):
        p = self.m.cpu.get_p()
        return {"n": bool(p & 0x80), "v": bool(p & 0x40), "z": bool(p & 0x02), "c": bool(p & 0x01)}

    def error(self, r, text):
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertIn(text, "\n".join(self.s.screen()))


class TestEvaluate(Entries):
    """$DD7B: one expression from the current character (answer 1)."""

    def test_a_number(self):
        self.text(b"12" + bytes([PLUSTK]) + b"3")
        r = self.call("BAS_DD7B", a=0x11, x=0x22, y=0x33)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        m = self.m
        self.assertEqual(m.peek(VALTYP)[0], 0x00)
        self.assertEqual((m.peek(0x9D)[0], m.peek(0x9E)[0], m.peek(0xA2)[0]), (0x84, 0xF0, 0x00))
        self.assertEqual(word(m, TXTPTR), TXT + 4, "on the end-of-line zero")
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x84, 0x00, 0xFF))
        f = self.flags()
        self.assertEqual((f["n"], f["z"], f["c"]), (True, False, False))

    def test_stops_at_the_comma(self):
        self.text(b"7,8")
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        self.assertEqual(word(self.m, TXTPTR), TXT + 1)

    def test_an_integer_variable_becomes_real(self):
        self.s.type("A% = -2")
        self.text(b"A%")
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        m = self.m
        self.assertEqual((m.peek(0x9D)[0], m.peek(0x9E)[0], m.peek(0xA2)[0]), (0x82, 0x80, 0xFF))

    def test_a_string_variable_is_its_own_descriptor(self):
        self.s.type('B$ = "HI"')
        self.assertEqual(word(self.m, VARTAB), 0x0803, "B$ is the first variable")
        tp = self.m.peek(TEMPPT)[0]
        self.text(b"B$")
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        m = self.m
        self.assertEqual(m.peek(VALTYP)[0], 0xFF)
        self.assertEqual(word(m, 0xA0), 0x0805)
        self.assertEqual(m.peek(0x9D, 3), m.peek(0x0805, 3))
        self.assertEqual((m.cpu.a, m.peek(TEMPPT)[0]), (2, tp))

    def test_a_literal_in_the_text_is_not_copied(self):
        self.text(b'"AB"')
        fretop = word(self.m, FRETOP)
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        m = self.m
        self.assertEqual((m.peek(TEMPPT)[0], m.peek(LASTPT)[0]), (0x58, 0x55))
        self.assertEqual(m.peek(0x55, 3), bytes([2, (TXT + 1) & 0xFF, (TXT + 1) >> 8]))
        self.assertEqual(word(m, 0xA0), 0x0055)
        self.assertEqual(word(m, FRETOP), fretop)

    def test_a_literal_in_page_2_is_copied_to_string_space(self):
        fretop = word(self.m, FRETOP)
        self.m.poke(0x0210, list(b'"AB"') + [0])
        self.m.poke(TXTPTR, [0x10, 0x02])
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        m = self.m
        self.assertEqual(word(m, FRETOP), fretop - 2)
        self.assertEqual(word(m, FRESPC), fretop)
        self.assertEqual(m.peek(0x55, 3), bytes([2, (fretop - 2) & 0xFF, (fretop - 2) >> 8]))
        self.assertEqual(m.peek(fretop - 2, 2), b"AB")

    def test_an_unclosed_literal_ends_at_the_end_of_line(self):
        self.text(b'"ABC')
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        self.assertEqual(self.m.peek(0x55)[0], 3)

    def test_nothing_to_evaluate_is_a_syntax_error(self):
        self.text(b"")
        self.error(self.call("BAS_DD7B"), "?SYNTAX ERROR")


class TestSynchr(Entries):
    """$DEC0: A must be the current character; $DEBE: a comma (answers 1, 2)."""

    def test_match_moves_past_spaces(self):
        self.text(b"X 7")
        r = self.call("BAS_DEC0", a=ord("X"), x=0x5A, y=0x33)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(word(self.m, TXTPTR), TXT + 2)
        self.assertEqual((self.m.cpu.a, self.m.cpu.x, self.m.cpu.y), (0x37, 0x5A, 0x00))
        self.assertFalse(self.flags()["c"], "a digit")

    def test_end_of_line_sets_z(self):
        self.text(b"X")
        self.assertEqual(self.call("BAS_DEC0", a=ord("X")).outcome, RETURNED)
        self.assertTrue(self.flags()["z"])

    def test_mismatch_is_a_syntax_error(self):
        self.text(b"Y")
        self.error(self.call("BAS_DEC0", a=ord("X")), "?SYNTAX ERROR")

    def test_comma(self):
        self.text(b", 7")
        r = self.call("BAS_DEBE", a=0x00, x=0x44)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((word(self.m, TXTPTR), self.m.cpu.a, self.m.cpu.x), (TXT + 2, 0x37, 0x44))

    def test_not_a_comma_is_a_syntax_error(self):
        self.text(b"7")
        self.error(self.call("BAS_DEBE"), "?SYNTAX ERROR")


class TestToAddress(Entries):
    """$E752: the FAC to 16 bits (answer 1)."""

    def convert(self, value):
        self.m.poke(0x9D, fac(value))
        return self.call("BAS_E752")

    def test_values(self):
        for value, want in ((1.7, 0x0001), (300, 0x012C), (65535, 0xFFFF), (-1, 0xFFFF), (-65535, 0x0001)):
            with self.subTest(value=value):
                r = self.convert(value)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                m = self.m
                self.assertEqual(word(m, LINNUM), want)
                self.assertEqual((m.cpu.a, m.cpu.y), (want >> 8, want & 0xFF))
                self.assertEqual((m.peek(0xA0)[0], m.peek(0xA1)[0]), (want >> 8, want & 0xFF))
                self.assertEqual(m.cpu.x, 0x9D)
                f = self.flags()
                self.assertEqual((f["n"], f["z"], f["c"]), (bool(want & 0x80), (want & 0xFF) == 0, False))

    def test_zero(self):
        self.assertEqual(self.convert(0).outcome, RETURNED)
        self.assertEqual((word(self.m, LINNUM), self.m.cpu.x), (0, 0x00))

    def test_negative_fractions_go_down_first(self):
        """basic.corpus.002 answer 5: -1.7 as -2, -0.5 as -1, -65535.5 as -65536."""
        for value, want in ((-1.7, 0xFFFE), (-0.5, 0xFFFF), (-65535.5, 0x0000)):
            with self.subTest(value=value):
                r = self.convert(value)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(self.m, LINNUM), want)
                self.assertEqual((self.m.cpu.a, self.m.cpu.y, self.m.cpu.x), (want >> 8, want & 0xFF, 0x9D))
                self.assertFalse(self.flags()["c"])

    def test_too_large(self):
        for value in (65536, -65536, -70000):
            with self.subTest(value=value):
                self.setUp()
                self.error(self.convert(value), "?ILLEGAL QUANTITY ERROR")


class TestCheckString(Entries):
    """$DD6C: VALTYP must be a string; nothing else read or changed
    (basic.corpus.002 answers 1-3)."""

    def test_a_string_returns_with_only_the_flags_changed(self):
        m = self.m
        for valtyp, p_out in ((0xFF, 0xF5), (0x80, 0xB7)):
            with self.subTest(valtyp=valtyp):
                m.poke(VALTYP, valtyp)
                self.text(b"7")
                zp = m.peek(0x00, 0x100)
                r = self.call("BAS_DD6C", a=0x05 if valtyp == 0xFF else 0x00, x=0x00, y=0xFF, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x05 if valtyp == 0xFF else 0x00, 0x00, 0xFF))
                self.assertEqual(m.cpu.get_p() & 0xC3, p_out & 0xC3)
                self.assertEqual(m.peek(0x00, 0x100), zp)

    def test_a_number_is_a_type_mismatch(self):
        for valtyp in (0x00, 0x7F):
            with self.subTest(valtyp=valtyp):
                self.setUp()
                self.m.poke(VALTYP, valtyp)
                self.error(self.call("BAS_DD6C", p=0x35), "?TYPE MISMATCH ERROR")

    def test_after_an_evaluation(self):
        """The SSI titles' use: $DD7B, then $DD6C."""
        self.text(b'"HELLO"')
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        self.assertEqual(self.call("BAS_DD6C").outcome, RETURNED)


class TestScratch(Entries):
    """$D64B: the program emptied and the variables cleared (answer 1)."""

    def test_new(self):
        s, m = self.s, self.m
        s.type("10 PRINT 1")
        s.type("A = 1")
        keep = {CURLIN: [0x34, 0x12], 0x77: [1, 2, 3], 0x7B: [4, 5], 0x12: [6], 0x13: [7],
                0x15: [8], 0x16: [9], 0xD8: [0x40], 0xDE: [0x2A], 0xF8: [0x11]}
        for a, v in keep.items():
            m.poke(a, v)
        m.poke(0x7A, 0x99)
        m.poke(SUBFLG, 0x80)
        m.poke(TEMPPT, 0x5B)
        memsiz = word(m, MEMSIZ)
        r = self.call("BAS_D64B", a=0x12, x=0x34, y=0x56, sp=0xEE)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(m.peek(0x0801, 2), b"\x00\x00")
        for a in (VARTAB, ARYTAB, STREND, PRGEND):
            self.assertEqual(word(m, a), 0x0803, f"${a:02X}")
        self.assertEqual(word(m, FRETOP), memsiz)
        self.assertEqual((word(m, TXTPTR), word(m, DATPTR)), (0x0800, 0x0800))
        self.assertEqual((m.peek(TEMPPT)[0], m.peek(SUBFLG)[0], m.peek(0x7A)[0]), (0x55, 0, 0))
        for a, v in keep.items():
            self.assertEqual(list(m.peek(a, len(v))), v, f"${a:02X} unchanged")
        self.assertEqual(m.cpu.sp, 0xF8, "S reset under the return address")
        self.assertEqual((m.cpu.a, m.cpu.x), (0x00, 0xF8))
        f = self.flags()
        self.assertEqual((f["n"], f["v"], f["z"], f["c"]), (False, False, True, True))


class TestMonitorGroup(Entries):
    """$FBC1, $FC1A, $FB72, $FB3C (basic.corpus.001 answer 1).  The window
    is the whole screen (WNDLFT 0) as the lab measured them."""

    WNDLFT, WNDWDTH, WNDTOP, WNDBTM, CH, CV, BASL = 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x28

    def test_row_address(self):
        m = self.m
        m.poke(self.WNDLFT, 0)
        m.poke(self.CV, 9)
        for row, want in ((0, 0x0400), (5, 0x0680), (23, 0x07D0), (24, 0x0478), (0xFF, 0x07F8)):
            with self.subTest(row=row):
                r = self.call("MON_FBC1", a=row, x=0x5A, y=0xA5, p=0x25)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(m, self.BASL), want)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (want & 0xFF, 0x5A, 0xA5))
                self.assertFalse(self.flags()["c"])
                self.assertEqual(m.peek(self.CV)[0], 9, "CV not changed")

    def test_row_address_as_measured(self):
        # monitor.lores.002 answer 5: the window's left edge is not added; A =
        # BASL, C clear; an even row: N clear, V kept, Z for a BASL of $00; an
        # odd one: N and V set; $28 and $29 only; 46 and 47 cycles
        m = self.m
        for row, want, p24, pe7 in ((0x05, 0x0680, 0xF4, 0xF4), (0x06, 0x0700, 0x36, 0x76),
                                    (0x0C, 0x0628, 0x34, 0x74), (0x17, 0x07D0, 0xF4, 0xF4),
                                    (0x18, 0x0478, 0x34, 0x74), (0xFF, 0x07F8, 0xF4, 0xF4)):
            for left in (0, 3):
                for entry_p, p in ((0x24, p24), (0xE7, pe7)):
                    with self.subTest(row=row, left=left, p=entry_p):
                        m.poke(self.WNDLFT, left)
                        m.poke(self.BASL, [0xEE, 0xEE])
                        zp = bytes(m.peek(0x00, 0x100))
                        r = self.call("MON_FBC1", a=row, x=0x5A, y=0x77, p=entry_p)
                        self.assertEqual(r.outcome, RETURNED, r.detail)
                        self.assertEqual(word(m, self.BASL), want)
                        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (want & 0xFF, 0x5A, 0x77, p))
                        self.assertEqual({i for i, (o, n) in enumerate(zip(zp, m.peek(0x00, 0x100))) if o != n},
                                         {0x28, 0x29})
                        self.assertEqual(r.cycles, 47 if row & 1 else 46)
        for row in range(24):                              # every row follows the rule
            for entry_p in (0x24, 0xE7):
                r = self.call("MON_FBC1", a=row, p=entry_p)
                base = 0x400 + (row & 7) * 0x80 + (row >> 3) * 0x28
                want = 0xF4 if row & 1 else 0x34 | (entry_p & 0x40) | (0x02 if not base & 0xFF else 0)
                self.assertEqual((word(m, self.BASL), r.p | 0x10), (base, want), (row, entry_p))

    def test_up_a_row(self):
        m = self.m
        m.poke(self.WNDLFT, [0, 40, 2, 24, 7, 5])        # WNDLFT..CV: top 2, CH 7, CV 5
        r = self.call("MON_FC1A", x=0x11, y=0x22, p=0x25)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((m.peek(self.CV)[0], word(m, self.BASL), m.peek(self.CH)[0]), (4, 0x0600, 7))
        self.assertEqual((m.cpu.x, m.cpu.y, self.flags()["c"]), (0x11, 0x22, False))

    def test_up_at_the_top_changes_nothing(self):
        m = self.m
        m.poke(self.WNDLFT, [0, 40, 5, 24, 7, 5])
        m.poke(self.BASL, [0x34, 0x12])
        r = self.call("MON_FC1A", x=0x11, y=0x22, p=0x24)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((m.peek(self.CV)[0], word(m, self.BASL)), (5, 0x1234))
        self.assertEqual((m.cpu.x, m.cpu.y, self.flags()["c"]), (0x11, 0x22, True))

    def test_power_up_byte_from_a(self):
        m = self.m
        for a, want in ((0x08, 0xAD), (0x00, 0xA5), (0xFF, 0x5A)):
            with self.subTest(a=a):
                m.poke(0x03F3, 0x77)
                r = self.call("MON_FB72", a=a, x=0x12, y=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.peek(0x03F4)[0], m.peek(0x03F3)[0]), (want, 0x77))
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (want, 0x12, 0x34))
                f = self.flags()
                self.assertEqual((f["n"], f["z"]), (bool(want & 0x80), want == 0))

    def test_setpwrc_still_reads_03f3(self):
        """basic.disks.001 answer 1, now that SETPWRC falls into $FB72."""
        self.m.poke(0x03F3, 0x08)
        self.assertEqual(self.call("SETPWRC", a=0x00).outcome, RETURNED)
        self.assertEqual((self.m.peek(0x03F4)[0], self.m.cpu.a), (0xAD, 0xAD))

    def test_whole_screen_window_touches_no_switch(self):
        m = self.m
        m.poke(self.WNDLFT, [5, 20, 3, 10, 9, 4])
        m.bus.read(0xC050)                                # graphics: a switch read
        self.assertFalse(m.bus.sw.text)
        r = self.call("MON_FB3C", x=0x77, y=0x00)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(self.WNDLFT, 6)), [0, 40, 0, 24, 9, 23], "CH unchanged")
        self.assertEqual(word(m, self.BASL), 0x07D0)
        self.assertEqual((m.cpu.a, m.cpu.y, m.cpu.x), (0xD0, 0x07, 0x77))
        self.assertFalse(m.bus.sw.text, "no soft switch is touched")


class TestEvaluateNumber(Entries):
    """$DD67: $DD7B, then a number is required (basic.corpus.001 answers 1, 2)."""

    def test_a_number(self):
        self.text(b"12" + bytes([PLUSTK]) + b"3")
        r = self.call("BAS_DD67", p=0xA5)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        m = self.m
        self.assertEqual((m.peek(0x9D)[0], m.peek(0x9E)[0], m.peek(VALTYP)[0]), (0x84, 0xF0, 0x00))
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y, word(m, TXTPTR)), (0x84, 0x00, 0xFF, TXT + 4))
        f = self.flags()
        self.assertEqual((f["n"], f["z"], f["c"]), (False, True, False))

    def test_a_string_is_a_type_mismatch(self):
        self.text(b'"AB"')
        self.error(self.call("BAS_DD67"), "?TYPE MISMATCH ERROR")


class TestEvaluateInteger(Entries):
    """$E105: a numeric expression to 0..32767 in $A0 (high), $A1 (low)
    (basic.corpus.001 answers 1, 2)."""

    def integer(self, text, **kw):
        self.text(text)
        return self.call("BAS_E105", **kw)

    def test_values(self):
        for text, want in ((b"2.5", 2), (b"300", 0x012C), (b"32767", 0x7FFF), (b"0", 0)):
            with self.subTest(text=text):
                r = self.integer(text, a=0x77)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                m = self.m
                self.assertEqual((m.peek(0xA0)[0], m.peek(0xA1)[0]), (want >> 8, want & 0xFF))
                self.assertEqual((m.peek(VALTYP)[0], word(m, TXTPTR)), (0x00, TXT + len(text)))
                self.assertTrue(self.flags()["z"])

    def test_an_expression_with_a_variable(self):
        self.s.type("A = 5")
        r = self.integer(b"A" + bytes([PLUSTK]) + b"1")
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(self.m.peek(0xA1)[0], 6)

    def test_a_missing_variable_is_zero_and_not_created(self):
        vartab = word(self.m, VARTAB)
        r = self.integer(b"QZ")
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((self.m.peek(0xA0)[0], self.m.peek(0xA1)[0]), (0, 0))
        self.assertEqual(word(self.m, ARYTAB), vartab, "no variable created")

    def test_out_of_range(self):
        for text in (b"32768", bytes([0xC9]) + b"1"):         # 32768; -1 (minus token)
            with self.subTest(text=text):
                self.setUp()
                self.error(self.integer(text), "?ILLEGAL QUANTITY ERROR")

    def test_a_string_is_a_type_mismatch(self):
        self.error(self.integer(b'"AB"'), "?TYPE MISMATCH ERROR")


class TestScreenVariants(Entries):
    """$FB33, $FB36, $F399: soft switches, then as $FB3C (basic.corpus.001
    answers 2, 3).  The simulator keeps switch state, not the order of the
    accesses, so the end state is what is checked."""

    WNDLFT, BASL = 0x20, 0x28

    def run_variant(self, name):
        m = self.m
        for a in (0xC050, 0xC053, 0xC055, 0xC057, 0xC059, 0xC05B, 0xC05C, 0xC05E):
            m.bus.read(a)                       # graphics, mixed, page 2, hi-res; AN0, AN1 on, AN2, AN3 off
        m.poke(self.WNDLFT, [5, 20, 3, 10, 9, 4])
        r = self.call(name, x=0x66)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(self.WNDLFT, 6)), [0, 40, 0, 24, 9, 23])
        self.assertEqual((word(m, self.BASL), m.cpu.x), (0x07D0, 0x66))
        sw = m.bus.sw
        return (sw.text, sw.mixed, sw.page2, sw.hires, list(sw.an))

    def test_fb2f_init_clears_48_then_as_fb33(self):
        # monitor.init.entry.001 answers 1, 3, 4: $00 to $48, then $C056,
        # $C054, $C051 read (no annunciator), the full window
        self.m.poke(0x48, 0x5A)
        self.assertEqual(self.run_variant("INIT"), (True, True, False, False, [True, True, False, False]))
        self.assertEqual(self.m.peek(0x48)[0], 0x00)

    def test_fb33_lo_res_page_1_text(self):
        self.assertEqual(self.run_variant("MON_FB33"), (True, True, False, False, [True, True, False, False]))

    def test_f399_page_1_text(self):
        self.assertEqual(self.run_variant("BAS_F399"), (True, True, False, True, [True, True, False, False]))

    def test_fb36_annunciators_and_page_1_text(self):
        self.assertEqual(self.run_variant("MON_FB36"), (True, True, False, True, [False, False, True, True]))


class TestHiresClear(Entries):
    """$F3F2, $F3E2, $F3D8 (basic.corpus.001 answer 1, answer 3 for $F3D8)."""

    HPAG = 0xE6

    def page(self, hi):
        return self.m.bus.main[hi << 8:(hi + 0x20) << 8]

    def dirty(self):
        for hi in (0x20, 0x40):
            self.m.poke(hi << 8, [0xAA] * 0x2000)
        self.m.poke(0x1C, 0x77)

    def test_f3f2_clears_the_page_hpag_selects(self):
        m = self.m
        for hpag, end in ((0x20, 0x40), (0x40, 0x60)):
            with self.subTest(hpag=hpag):
                self.dirty()
                m.poke(self.HPAG, hpag)
                sw = (m.bus.sw.text, m.bus.sw.hires, m.bus.sw.page2)
                r = self.call("BAS_F3F2", a=0x12, x=0x5A, y=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.page(hpag), bytes(0x2000))
                other = 0x60 - hpag
                self.assertEqual(self.page(other), bytes([0xAA]) * 0x2000, "the other page untouched")
                self.assertEqual((m.peek(0x1C)[0], m.peek(0x1B)[0]), (0x00, end))
                self.assertEqual((m.cpu.a, m.cpu.y, m.cpu.x), (0x00, 0x00, 0x5A))
                self.assertTrue(self.flags()["z"])
                self.assertEqual((m.bus.sw.text, m.bus.sw.hires, m.bus.sw.page2), sw, "no soft switch")

    def test_f3e2_page_1_mixed(self):
        m = self.m
        self.dirty()
        m.poke(self.HPAG, 0x40)                            # makes no difference
        r = self.call("BAS_F3E2", x=0x5A)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(self.page(0x20), bytes(0x2000))
        self.assertEqual(self.page(0x40), bytes([0xAA]) * 0x2000)
        self.assertEqual((m.peek(self.HPAG)[0], m.peek(0x1B)[0], m.cpu.x), (0x20, 0x40, 0x5A))
        sw = m.bus.sw
        self.assertEqual((sw.text, sw.mixed, sw.page2, sw.hires), (False, True, False, True))

    def test_f3d8_page_2_full(self):
        m = self.m
        self.dirty()
        m.bus.read(0xC053)                                 # mixed, to see it cleared
        r = self.call("BAS_F3D8", x=0x5A)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(self.page(0x40), bytes(0x2000))
        self.assertEqual(self.page(0x20), bytes([0xAA]) * 0x2000)
        self.assertEqual((m.peek(self.HPAG)[0], m.peek(0x1B)[0], m.cpu.x), (0x40, 0x60, 0x5A))
        sw = m.bus.sw
        self.assertEqual((sw.text, sw.mixed, sw.page2, sw.hires), (False, False, True, True))


class TestHiresFill(TestHiresClear):
    """$F3E4, $F3F4 (basic.corpus.014 answer 1) and the zero page they and
    $F3F2 may change (basic.corpus.004 answer 1)."""

    PAIRS = {0x2A: 0x55, 0x55: 0x2A, 0xAA: 0xD5, 0xD5: 0xAA, 0x40: 0x3F, 0x3F: 0x40, 0xC0: 0xBF}
    SAME = (0x00, 0x01, 0x02, 0x03, 0x7E, 0x7F, 0x80, 0x81, 0xFF)

    def test_f3e4_clears_from_the_page_in_a(self):
        # A $20 $2000-$3FFF, $40 $4000-$5FFF, $60 $6000-$7FFF, $10 $1000-$1FFF,
        # $41 $4100-$5FFF; HPAG := A; $1B the end page; A 0, Y 0, X kept, P $36
        m = self.m
        for a, end in ((0x20, 0x40), (0x40, 0x60), (0x60, 0x80), (0x10, 0x20), (0x41, 0x60)):
            with self.subTest(a=a):
                m.poke(0x0F00, [0xAA] * 0x7200)
                m.poke(0x1A, [0x55, 0x77, 0x99])
                r = self.call("BAS_F3E4", a=a, x=0x98, p=0x35)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                mem = m.bus.main
                self.assertEqual(mem[a << 8:end << 8], bytes((end - a) << 8))
                self.assertEqual(mem[(a << 8) - 1], 0xAA, "nothing below the start")
                self.assertEqual(mem[end << 8], 0xAA, "nothing past the boundary")
                self.assertEqual(list(m.peek(0x1A, 3)) + [m.peek(self.HPAG)[0]], [0x00, end, 0x00, a])
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x00, 0x98, 0x00, 0x02))
                sw = m.bus.sw
                self.assertEqual((sw.text, sw.mixed, sw.page2, sw.hires), (False, True, False, True))

    def test_f3f4_fills_with_a_and_its_partner(self):
        # even addresses A; odd ones A with bits 0-6 inverted when bits 6 and 5
        # differ, else A; $1C := A; C set for $7E, $7F, $FF; no soft switch
        m = self.m
        for a in list(self.PAIRS) + list(self.SAME):
            with self.subTest(a=f"${a:02X}"):
                self.dirty()
                m.poke(self.HPAG, 0x40)
                sw = (m.bus.sw.text, m.bus.sw.hires, m.bus.sw.page2, m.bus.sw.mixed)
                r = self.call("BAS_F3F4", a=a, x=0x9D, p=0x35)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                odd = self.PAIRS.get(a, a)
                self.assertEqual(self.page(0x40), bytes([a, odd]) * 0x1000)
                self.assertEqual(self.page(0x20), bytes([0xAA]) * 0x2000)
                self.assertEqual(list(m.peek(0x1A, 3)), [0x00, 0x60, a])
                self.assertEqual((r.a, r.x, r.y), (0x00, 0x9D, 0x00))
                self.assertEqual(r.p & 0x83, 0x02 | (a in (0x7E, 0x7F, 0xFF)), "Z set, N clear, C")
                self.assertEqual((m.bus.sw.text, m.bus.sw.hires, m.bus.sw.page2, m.bus.sw.mixed), sw)

    def test_only_1a_to_1c_change(self):
        # basic.corpus.004 answer 1: $F3F2 changes $1A-$1C (and $F3E2, $F3D8
        # HPAG) and nothing else in zero page; $F3F4 the same, alternating
        m = self.m
        for name, a in (("BAS_F3F2", 0x12), ("BAS_F3F4", 0x2A), ("BAS_F3F6", 0x00)):
            with self.subTest(name=name):
                m.poke(0x9D, [0x11, 0x22, 0x33, 0x44, 0x55, 0x66])
                m.poke(0x1A, [0x55, 0x77, 0x99])
                m.poke(self.HPAG, 0x20)
                before = bytes(m.peek(0, 0x100))
                r = self.call(name, a=a, x=0x5A)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                after = bytes(m.peek(0, 0x100))
                self.assertEqual({i for i in range(0x100) if before[i] != after[i]} - {0x1A, 0x1B, 0x1C}, set())


class TestOtherAnswered(Entries):
    """$EAF9, $DB02 (basic.corpus.001 answer 3) and $FD18 (answer 3)."""

    def test_eaf9_loads_the_fac_from_memory(self):
        m = self.m
        m.poke(0x1234, [0x84, 0x40, 0x00, 0x00, 0x00])     # 12, packed: sign in the mantissa's top bit
        m.poke(0xAC, 0x55)
        r = self.call("BAS_EAF9", a=0x34, y=0x12, x=0x77)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x9D, 5)), [0x84, 0xC0, 0, 0, 0])
        self.assertFalse(m.peek(0xA2)[0] & 0x80, "positive")
        self.assertEqual((word(m, 0x5E), m.peek(0xAC)[0]), (0x1234, 0x00))
        self.assertEqual((m.cpu.a, m.cpu.y, m.cpu.x), (0x84, 0x00, 0x77))

    def test_eaf9_negative(self):
        m = self.m
        m.poke(0x1234, [0x84, 0xC0, 0x00, 0x00, 0x00])     # -12
        self.assertEqual(self.call("BAS_EAF9", a=0x34, y=0x12).outcome, RETURNED)
        self.assertEqual((m.peek(0x9E)[0], bool(m.peek(0xA2)[0] & 0x80)), (0xC0, True))

    def test_db02_returns_at_once_changing_nothing(self):
        m = self.m
        zp = m.peek(0, 0x100)
        for p in (0x24, 0xE7):
            with self.subTest(p=p):
                r = self.call("BAS_DB02", a=0x12, x=0x34, y=0x56, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y, m.cpu.get_p() & 0xCF), (0x12, 0x34, 0x56, p & 0xCF))
                self.assertEqual(m.peek(0, 0x100), zp)

    def test_fd18_reads_through_ksw(self):
        m = self.m
        m.poke(0x0310, [0xA9, 0xC1, 0x60])                 # LDA #$C1; RTS
        m.poke(0x38, [0x10, 0x03])
        r = self.call("MON_FD18")
        self.assertEqual((r.outcome, m.cpu.a), (RETURNED, 0xC1), r.detail)

    def test_fd18_built_in_keyboard(self):
        m = self.m
        m.poke(0x38, [m.syms["KEYIN"] & 0xFF, m.syms["KEYIN"] >> 8])
        m.bus.type_keys("K")
        r = self.call("MON_FD18", stop_when_waiting=False)
        self.assertEqual((r.outcome, m.cpu.a), (RETURNED, 0xCB), r.detail)


class TestFreeString(Entries):
    """$E5FD: the string whose descriptor $A0-$A1 points at, freed if it is
    the top temporary (basic.corpus.001 answer 1)."""

    def test_a_temporary_on_top_is_freed(self):
        m = self.m
        fretop = word(m, FRETOP)
        m.poke(0x0210, list(b'"AB"') + [0])                # page 2: copied to string space
        m.poke(TXTPTR, [0x10, 0x02])
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        self.assertEqual((m.peek(TEMPPT)[0], word(m, FRETOP)), (0x58, fretop - 2))
        r = self.call("BAS_E5FD", x=0x99)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        addr = fretop - 2
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (2, addr & 0xFF, addr >> 8))
        self.assertEqual(word(m, 0x5E), addr)
        self.assertEqual((m.peek(TEMPPT)[0], m.peek(LASTPT)[0]), (0x55, 0x52))
        self.assertEqual(word(m, FRETOP), fretop, "it started at FRETOP")

    def test_a_variable_is_left_as_it_is(self):
        m = self.s.m
        self.s.type('B$ = "HI"')
        self.text(b"B$")
        self.assertEqual(self.call("BAS_DD7B").outcome, RETURNED)
        tp, fretop = m.peek(TEMPPT)[0], word(m, FRETOP)
        r = self.call("BAS_E5FD")
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(m.cpu.a, 2)
        self.assertEqual((m.peek(TEMPPT)[0], word(m, FRETOP)), (tp, fretop))

    def test_a_number_is_a_type_mismatch(self):
        self.m.poke(VALTYP, 0x00)
        self.error(self.call("BAS_E5FD"), "?TYPE MISMATCH ERROR")


class TestCompactStrings(Entries):
    """$E484: string space compacted, the strings in use moved up toward
    MEMSIZ with their descriptors, FRETOP raised (basic.corpus.001 answer 3)."""

    def test_garbage_is_reclaimed(self):
        s, m = self.s, self.m
        s.type('A$ = "HELLO"')
        s.type('A$ = A$ + "X"')                            # "HELLO" is garbage now
        before = word(m, FRETOP)
        r = self.call("BAS_E484")
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(word(m, FRETOP), word(m, MEMSIZ) - 6, "only HELLOX left")
        self.assertGreater(word(m, FRETOP), before)
        d = m.peek(0x0805, 3)                              # A$, the first variable
        self.assertEqual((d[0], d[1] | d[2] << 8), (6, word(m, FRETOP)))
        self.assertEqual(m.peek(word(m, FRETOP), 6), b"HELLOX")


class TestClearVariables(Entries):
    """$D66C: the variables cleared, the program kept (basic.corpus.003
    answers 1-3)."""

    def test_state(self):
        s, m = self.s, self.m
        s.type("10 PRINT 1")
        s.type("20 PRINT 2")
        s.type("A = 5")
        s.type("DIM B(3)")
        s.type('C$ = "XY" + "Z"')
        vartab, txttab, prgend = word(m, VARTAB), word(m, TXTTAB), word(m, PRGEND)
        self.assertGreater(word(m, STREND), vartab)
        prog = m.peek(txttab, vartab - txttab)
        m.poke(TXTPTR, [0x34, 0x12])
        keep = {CURLIN: [0x34, 0x12], 0x77: [1, 2, 3], 0x7B: [4, 5], 0x11: [0x80], 0x12: [6],
                0x13: [7], 0x15: [8], 0x16: [9], 0xD8: [0x40], 0xDE: [0x2A], 0xF8: [0x11]}
        for a, v in keep.items():
            m.poke(a, v)
        m.poke(0x7A, 0x99)
        m.poke(SUBFLG, 0x80)
        m.poke(TEMPPT, 0x5B)
        r = self.call("BAS_D66C", a=0x12, x=0x34, y=0x56, sp=0xF0)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((word(m, ARYTAB), word(m, STREND)), (vartab, vartab))
        self.assertEqual(word(m, FRETOP), word(m, MEMSIZ))
        self.assertEqual(word(m, DATPTR), txttab - 1)
        self.assertEqual((m.peek(TEMPPT)[0], m.peek(SUBFLG)[0], m.peek(0x7A)[0]), (0x55, 0, 0))
        self.assertEqual(m.peek(txttab, vartab - txttab), prog, "the program kept")
        self.assertEqual((word(m, TXTTAB), word(m, VARTAB), word(m, PRGEND)), (txttab, vartab, prgend))
        self.assertEqual(word(m, TXTPTR), 0x1234)
        for a, v in keep.items():
            self.assertEqual(list(m.peek(a, len(v))), v, f"${a:02X} unchanged")
        self.assertEqual((m.cpu.sp, m.cpu.a, m.cpu.x), (0xF8, 0x00, 0xF8))
        self.assertTrue(self.flags()["z"])

    def test_from_basic(self):
        s = self.s
        s.type("10 PRINT 7")
        s.type("A = 3")
        s.type("CALL 54892")
        self.assertEqual(s.out("PRINT 5;A"), ["50"])
        self.assertIn("10  PRINT 7", [ln.strip() for ln in s.out("LIST")], "the program kept")

    def test_the_line_goes_on(self):
        self.assertEqual(self.s.out("CALL 54892:PRINT 9"), ["9"])


class TestQuestionAndBell(Entries):
    """$DB5A and $FBE2 (basic.corpus.003 answer 4)."""

    def test_db5a_prints_a_question_mark(self):
        m = self.m
        m.poke(0x0310, [0x8D, 0x20, 0x03, 0xEE, 0x21, 0x03, 0x60])   # STA $0320; INC $0321; RTS
        m.poke(0x0320, [0, 0])
        m.poke(0x36, [0x10, 0x03])
        for a in (0x80, 0x41):
            with self.subTest(a=a):
                m.poke(0x0321, 0)
                r = self.call("BAS_DB5A", a=a, x=0x12, y=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.peek(0x0320)[0], m.peek(0x0321)[0]), (0xBF, 1))
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x3F, 0x12, 0x34))
                self.assertTrue(self.flags()["c"])

    def test_fbe2_sounds_the_bell(self):
        m = self.m
        m.bus.events.clear()
        r = self.call("MON_FBE2", x=0x77, y=0x12)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        clicks = [e for e in m.bus.events if 0xC030 <= e.addr <= 0xC03F]
        self.assertEqual(len(clicks), 192)
        self.assertLess(abs(r.cycles - 102_000) / 102_000, 0.05, r.cycles)
        self.assertEqual((m.cpu.y, m.cpu.x), (0x00, 0x77))
        f = self.flags()
        self.assertEqual((f["n"], f["z"], f["c"]), (False, True, True))


class TestCorpus004(Entries):
    """$EB2B, $E7BE, $FC70, $D3C3 (basic.corpus.004 answers 3-5)."""

    def test_eb2b_stores_the_fac_rounded(self):
        m = self.m
        for sign, first in ((0x00, 0x20), (0xFF, 0xA0)):
            with self.subTest(sign=sign):
                m.poke(0x9D, [0x84, 0xA0, 0x12, 0x34, 0x56, sign])
                m.poke(0xAC, 0x00)
                r = self.call("BAS_EB2B", x=0x00, y=0x79)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x7900, 5)), [0x84, first, 0x12, 0x34, 0x56])
                self.assertEqual((m.cpu.a, m.cpu.y, m.cpu.x, word(m, 0x5E)), (0x84, 0x00, 0x00, 0x7900))
        m.poke(0x9D, [0x84, 0xA0, 0x12, 0x34, 0x56, 0x00])
        m.poke(0xAC, 0x90)                                 # rounds the last byte up
        self.assertEqual(self.call("BAS_EB2B", x=0x00, y=0x79).outcome, RETURNED)
        self.assertEqual((m.peek(0x7904)[0], m.peek(0xA1)[0], m.peek(0xAC)[0]), (0x57, 0x57, 0x00))


    def test_e7be_adds_memory_to_the_fac(self):
        m = self.m
        for a, b, want in ((10, 5, 15), (10, -3, 7), (0, 5, 5)):
            with self.subTest(a=a, b=b):
                packed = fac(b)
                m.poke(0x1234, [packed[0], (packed[1] & 0x7F) | (packed[5] & 0x80)] + packed[2:5])
                m.poke(0x9D, fac(a))
                m.poke(0xAC, 0)
                r = self.call("BAS_E7BE", a=0x34, y=0x12)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x9D, 6))[:2], fac(want)[:2])
                self.assertEqual(word(m, 0x5E), 0x1234)
                self.assertEqual(m.peek(0xA5)[0], packed[0], "the operand unpacked in ARG")


    def test_d3c3_copies_memory(self):
        m = self.m
        m.poke(0x1000, list(range(1, 0x11)))
        m.poke(0x3010, 0xEE)
        m.poke(0x94, [0x00, 0x30, 0x00, 0x10])
        r = self.call("BAS_D3C3", x=1, y=0x0F, a=0x41)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(m.peek(0x3000, 0x10), bytes(range(1, 0x11)))
        self.assertEqual(m.peek(0x3010)[0], 0xEE, "nothing else changed")
        self.assertEqual(list(m.peek(0x94, 4)), [0x00, 0x2F, 0x00, 0x0F])
        self.assertEqual((m.cpu.x, m.cpu.y, self.flags()["z"]), (0, 0, True))


    def test_d3c3_pages(self):
        m = self.m
        m.poke(0x1000, [0x00] + [0x5A] * 0xFF)             # a zero last byte: A $00 as answered
        m.poke(0x1100, [0x77] * 6)
        m.poke(0x94, [0x00, 0x31, 0x00, 0x11])
        r = self.call("BAS_D3C3", x=2, y=0x05)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(m.peek(0x3100, 6), bytes([0x77]) * 6)
        self.assertEqual(m.peek(0x3000, 0x100), bytes([0x00] + [0x5A] * 0xFF))
        self.assertNotEqual(m.peek(0x3106)[0], 0x77)
        self.assertEqual(list(m.peek(0x94, 4)), [0x00, 0x2F, 0x00, 0x0F])
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0, 0, 0))

    def test_fc70_scrolls_the_window(self):
        m = self.m
        m.poke(0x20, [4, 10, 5, 10, 7, 3])                 # WNDLFT 4, WIDTH 10, TOP 5, BTM 10, CH 7, CV 3
        for row in range(24):
            base = 0x400 + (row & 7) * 0x80 + (row >> 3) * 0x28
            m.poke(base, [0xC1 + row] * 40)
        r = self.call("MON_FC70", x=0x5A)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        def row(n):
            return m.peek(0x400 + (n & 7) * 0x80 + (n >> 3) * 0x28, 40)
        for n in range(5, 9):
            self.assertEqual(row(n)[4:14], bytes([0xC1 + n + 1]) * 10, f"row {n}")
            self.assertEqual(row(n)[:4] + row(n)[14:], bytes([0xC1 + n]) * 30, f"row {n} outside")
        self.assertEqual(row(9)[4:14], bytes([0xA0]) * 10)
        self.assertEqual(row(4), bytes([0xC1 + 4]) * 40)
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0]), (7, 3), "CH, CV unchanged")
        self.assertEqual((word(m, 0x28), word(m, 0x2A)), (0x04AC, 0x04AC))
        self.assertEqual((m.cpu.a, m.cpu.y, m.cpu.x), (0xAC, 10, 0x5A))



class TestCorpus005(Entries):
    """$D566 and $D823 (basic.corpus.005 answers 1-3), and $FE8B (basic.corpus.001
    answer 3)."""

    def test_d566_runs_the_program_afresh(self):
        s = self.s
        s.type("10 PRINT 7;A")
        s.type("A = 5")
        self.assertEqual(s.out("CALL 54630"), ["70"])

    def test_d566_never_returns_to_its_caller(self):
        s = self.s
        s.type("10 PRINT 7;A")
        s.type("A = 5")
        self.assertEqual(s.out("CALL 54630:PRINT 9"), ["70"])
        self.assertEqual(s.out("FOR I = 1 TO 3:CALL 54630:NEXT"), ["70"])

    def test_d566_reads_data_from_the_start(self):
        s = self.s
        s.type("10 READ X:PRINT X")
        s.type("20 DATA 4,6")
        s.type("RUN")
        self.assertEqual(s.out("CALL 54630"), ["4"])

    def test_d566_without_a_program(self):
        s, m = self.s, self.m
        self.assertEqual(s.out("CALL 54630"), [])
        self.assertEqual(word(m, TXTPTR), word(m, TXTTAB) - 1)

    def test_d566_ignores_txtptr_and_a(self):
        m = self.m
        self.s.type("10 PRINT 7")
        self.text(b"20")
        r = self.call("BAS_D566", a=0x32)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertIn("]7", self.s.screen())             # printed on the prompt's row

    def test_d823_runs_the_rest_of_the_line(self):
        self.assertEqual(self.s.out("CALL 55331:PRINT 9"), ["9"])
        self.assertEqual(self.s.out("CALL 55331:PRINT 5:PRINT 6"), ["5", "6"])

    def test_d823_goes_on_with_the_next_line(self):
        s, m = self.s, self.m
        s.type("10 PRINT 1")
        s.type("20 PRINT 2")
        txttab = word(m, TXTTAB)
        line20 = word(m, txttab)                       # line 10's link
        m.poke(TXTPTR, [(line20 - 1) & 0xFF, (line20 - 1) >> 8])   # line 10's end
        m.poke(0x75, [10, 0])                          # CURLIN 10
        r = self.call("BAS_D823")
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertIn("]2", s.screen())                  # on the prompt's row: line 20 only
        self.assertNotIn("]1", s.screen())

    def test_d823_reports_anything_else(self):
        self.text(b"X")
        self.error(self.call("BAS_D823"), "?SYNTAX ERROR")

    def test_fe8b_sets_the_input_hook(self):
        m = self.m
        keyin = m.syms["KEYIN"]
        for a, want in ((0x00, keyin), (0x03, 0xC300), (0x06, 0xC600)):
            with self.subTest(a=a):
                m.poke(0x38, [0x11, 0x22])
                csw = m.peek(0x36, 2)
                r = self.call("MON_FE8B", a=a)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(m, 0x38), want)
                self.assertEqual(m.peek(0x36, 2), csw, "the output hook is left alone")
                self.assertEqual(m.peek(0x3E)[0], a, "$3E receives A")


class TestConintTail(Entries):
    """$E6FE: CONINT after its POSINT (basic.corpus.001 answer 3)."""

    def test_byte_in_x_and_the_current_character(self):
        m = self.m
        self.text(b",5")
        m.poke(0x9D, [0x88, 0x00, 0x00, 0x00, 0x2A, 0x00])   # FAC $A0 $00, $A1 $2A
        r = self.call("BAS_E6FE", y=0x37)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((m.cpu.x, m.cpu.a, m.cpu.y), (0x2A, 0x2C, 0x37))
        self.assertEqual(list(m.peek(0x9D, 6)), [0x88, 0x00, 0x00, 0x00, 0x2A, 0x00], "FAC kept")
        self.assertFalse(self.flags()["z"])

    def test_more_than_a_byte_is_refused(self):
        self.text(b",5")
        self.m.poke(0x9D, [0x90, 0x00, 0x00, 0x01, 0x2A, 0x00])   # $A0 $01
        self.error(self.call("BAS_E6FE"), "?ILLEGAL QUANTITY ERROR")


def packed(value: float) -> list[int]:
    """The five-byte form $EB2B stores: exponent, mantissa with the sign in
    bit 7 of its first byte."""
    f = fac(value)
    return [f[0], (f[1] & 0x7F) | (f[5] & 0x80)] + f[2:5]


def value(f) -> float:
    """$9D-$A2 back to a number."""
    if f[0] == 0:
        return 0.0
    m = int.from_bytes(bytes(f[1:5]), "big") / 2 ** 32
    return (-1 if f[5] & 0x80 else 1) * m * 2.0 ** (f[0] - 0x80)


class TestArithmetic(Entries):
    """ComputerCrosswords' arithmetic (basic.corpus.006 answer 1)."""

    MEM = 0x1000

    def setfac(self, v, x=0):
        self.m.poke(0x9D, fac(v))
        self.m.poke(0xAC, x)

    def num(self, v, at=MEM):
        self.m.poke(at, packed(v))

    def facv(self):
        return value(self.m.peek(0x9D, 6))

    def ok(self, name, **kw):
        r = self.call(name, **kw)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return r

    def test_efae_is_rnd_of_the_fac(self):
        # basic.corpus.005 answer 2 (h): BASIC evaluates RND at $EFAE.  A
        # title's own call gets the same routine: the FAC is the argument and
        # the result, the sequence is BASIC's, and X on entry does not matter.
        s = self.s
        s.type("X = RND(-7)")
        want = [float(s.out("PRINT RND(1)")[0]) for _ in range(2)]
        seeded = float(s.out("PRINT RND(-7)")[0])
        s.type("X = RND(-7)")                         # the same sequence again
        got = []
        for x in (0x00, 0x77):
            self.setfac(1.0)
            self.ok("BAS_EFAE", a=0x5A, x=x, y=0x88)
            got.append(self.facv())
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=8)
            self.assertTrue(0 <= g < 1)
        self.assertNotEqual(got[0], got[1])
        self.setfac(0.0)                              # RND(0): the last one again
        self.ok("BAS_EFAE", x=0x77)
        self.assertEqual(self.facv(), got[1])
        self.setfac(-7.0)                             # a negative argument seeds
        self.ok("BAS_EFAE", x=0x00)
        self.assertAlmostEqual(self.facv(), seeded, places=8)

    def test_e9e3_loads_arg(self):
        m = self.m
        for f, a in ((2.5, 3.0), (-2.5, 6.0), (0.0, -0.75)):
            with self.subTest(f=f, a=a):
                self.setfac(f)
                self.num(a)
                self.ok("BAS_E9E3", a=0x00, y=0x10, x=0x37)
                arg = list(m.peek(0xA5, 6))           # the sign: bit 7 of $AA (and of $AB)
                self.assertEqual(arg[:5] + [arg[5] & 0x80], fac(a)[:5] + [fac(a)[5] & 0x80])
                self.assertEqual(m.peek(0xAB)[0] & 0x80, (fac(f)[5] ^ fac(a)[5]) & 0x80)
                self.assertEqual(word(m, 0x5E), 0x1000)
                self.assertEqual(self.facv(), f, "FAC unchanged")
                self.assertEqual((m.cpu.a, m.cpu.y, m.cpu.x), (fac(a)[0], 0, 0x37))

    def test_e9e9_takes_index_and_an_offset(self):
        m = self.m
        self.num(7.0, 0x1018)
        self.num(-9.0, 0x101D)
        for y, want, at in ((4, 7.0, 0x1018), (9, -9.0, 0x101D)):
            with self.subTest(y=y):
                m.poke(0x5E, [0x18, 0x10])
                self.ok("BAS_E9E9", y=y)
                arg = list(m.peek(0xA5, 6))
                self.assertEqual(arg[:5] + [arg[5] & 0x80], fac(want)[:5] + [fac(want)[5] & 0x80])
                self.assertEqual((m.cpu.y, m.cpu.a), (y - 4, fac(want)[0]))

    def test_ebb2_compares(self):
        m = self.m
        for f, mem, want in ((2.5, 3, 0xFF), (-2.5, -6, 0x01), (3, 3, 0x00)):
            with self.subTest(f=f, mem=mem):
                self.setfac(f)
                self.num(mem)
                self.ok("BAS_EBB2", a=0x00, y=0x10)
                self.assertEqual((m.cpu.a, m.cpu.x, word(m, 0x60)), (want, packed(mem)[0], 0x1000))
                fl = self.flags()
                self.assertEqual((fl["n"], fl["z"]), (want == 0xFF, want == 0))
                self.assertEqual(self.facv(), f)

    def test_fbfc_changes_nothing(self):
        m = self.m
        r = self.ok("MON_FBFC", a=0x12, x=0x34, y=0x56, p=0xF5)
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y, m.cpu.get_p() | 0x30), (0x12, 0x34, 0x56, 0xF5))
        self.assertLess(r.cycles, 40)

    def test_eb53_arg_to_fac(self):
        m = self.m
        m.poke(0xA5, fac(-4.5))
        self.setfac(1.0)
        self.ok("BAS_EB53", y=0x22)
        self.assertEqual(self.facv(), -4.5)
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (fac(-4.5)[0], 0, 0x22))


    def test_e7c1_adds_arg(self):
        m = self.m
        for f, a, ab, want in ((2.5, 10, 0, 12.5), (-2.5, 0.75, 0xFF, -1.75), (0, 7, 0, 7),
                               (2.5, -10, 0xFF, -7.5), (2.5, -10, 0x00, -12.5)):
            with self.subTest(f=f, a=a, ab=ab):
                self.setfac(f)
                m.poke(0xA5, fac(a))
                m.poke(0xAB, ab)
                for p in (0x00, 0x02):          # whatever Z it is entered with
                    self.setfac(f)
                    m.poke(0xA5, fac(a))
                    self.ok("BAS_E7C1", a=0x84, p=p)
                    self.assertEqual(self.facv(), want)


    def test_memory_and_fac(self):
        for name, mem, f, want in (("BAS_E7A7", 3, 2.5, 0.5), ("BAS_E7A7", -6, -2.5, -3.5),
                                   ("BAS_E97F", 3, 2.5, 7.5), ("BAS_E97F", -6, -2.5, 15), ("BAS_E97F", 0.5, 0, 0),
                                   ("BAS_EA66", 3, 2.5, 1.2), ("BAS_EA66", -6, -2.5, 2.4)):
            with self.subTest(name=name, mem=mem, f=f):
                self.setfac(f)
                self.num(mem)
                self.ok(name, a=0x00, y=0x10)
                self.assertAlmostEqual(self.facv(), want, places=6)
                if name != "BAS_EA66":
                    self.assertEqual(word(self.m, 0x5E), 0x1000)


    def test_ea66_by_zero(self):
        self.setfac(0)
        self.num(3)
        self.error(self.call("BAS_EA66", a=0x00, y=0x10), "?DIVISION BY ZERO ERROR")


    def test_eb72_rounds(self):
        m = self.m
        for x, last, after in ((0x80, 0x35, 0x00), (0x7F, 0x34, 0xFE), (0x00, 0x34, 0x00)):
            with self.subTest(x=x):
                m.poke(0x9D, [0x84, 0xA0, 0x12, 0x34, 0x34, 0x00])
                m.poke(0xAC, x)
                self.ok("BAS_EB72", x=0x11, y=0x22)
                self.assertEqual((m.peek(0xA1)[0], m.peek(0xAC)[0]), (last, after))
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x84, 0x11, 0x22))
        m.poke(0x9D, [0x84, 0xFF, 0xFF, 0xFF, 0xFF, 0x00])
        m.poke(0xAC, 0x80)
        self.ok("BAS_EB72")
        self.assertEqual(list(m.peek(0x9D, 5)), [0x85, 0x80, 0x00, 0x00, 0x00], "the next power of two")


    def test_eb32_stores_unrounded(self):
        m = self.m
        m.poke(0x9D, [0x84, 0xA0, 0x12, 0x34, 0x56, 0x00])
        m.poke(0xAC, 0x90)
        m.poke(0x5E, [0x00, 0x79])
        self.ok("BAS_EB32", x=0x44)
        self.assertEqual(list(m.peek(0x7900, 5)), [0x84, 0x20, 0x12, 0x34, 0x56])
        self.assertEqual((m.peek(0xAC)[0], m.cpu.a, m.cpu.y, m.cpu.x), (0, 0x84, 0, 0x44))


    def test_ebb8_compares_at_an_offset(self):
        m = self.m
        self.num(3, 0x1005)
        self.setfac(2.5)
        m.poke(0x60, [0x00, 0x10])
        self.ok("BAS_EBB8", y=5, a=0x77)
        self.assertEqual(m.cpu.a, 0xFF)


    def test_eed0_negates(self):
        m = self.m
        for f, sign in ((2.5, 0xFF), (-2.5, 0x00), (0, None)):
            with self.subTest(f=f):
                self.setfac(f)
                self.ok("BAS_EED0", x=0x11, y=0x22)
                self.assertEqual(self.facv(), -f if f else 0)
                if sign is not None:
                    self.assertEqual(m.cpu.a, sign)
                self.assertEqual((m.cpu.x, m.cpu.y), (0x11, 0x22))


    def test_ec23_int(self):
        for f, want in ((2.5, 2), (-2.5, -3), (0, 0)):
            with self.subTest(f=f):
                self.setfac(f)
                self.ok("BAS_EC23")
                self.assertEqual(self.facv(), want)
                self.assertEqual(self.m.cpu.y, 0)


    def test_rot_and_scale(self):
        m = self.m
        for name, at in (("BAS_F724", 0xF9), ("BAS_F72A", 0xE7)):
            with self.subTest(name=name):
                m.poke(at, 0)
                self.ok(name, a=0x12, x=0x34, y=0x56)
                self.assertEqual(m.peek(at)[0], 0x34)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x12, 0x34, 0x56))


class TestCorpus007(Entries):
    """$FF65, $F390, $DE59, $E77E (basic.corpus.007 answers 1 and 2)."""

    def test_ff65_bell_then_the_monitor(self):
        m = self.m
        m.poke(0x33, 0xDD)
        m.bus.events.clear()
        for a, x, y in ((0x00, 0x00, 0x00), (0xFF, 0x80, 0x7F)):
            with self.subTest(a=a):
                r = self.call("MON_FF65", a=a, x=x, y=y, max_cycles=3_000_000)
                self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
                self.assertEqual(m.peek(0x33)[0], 0xAA, "prompt '*'")
                self.assertEqual(self.s.screen()[m.peek(0x25)[0]].rstrip(), "*")
        clicks = [e for e in m.bus.events if 0xC030 <= e.addr <= 0xC03F]
        self.assertEqual(len(clicks), 2 * 192, "a bell each time")

    def test_ff65_takes_monitor_commands(self):
        m = self.m
        m.poke(0x1000, [0xA9, 0x5C])
        self.s.m.bus.type_keys(b"1000.1001\r")
        r = self.call("MON_FF65", max_cycles=6_000_000)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertIn("1000- A9 5C", "\n".join(self.s.screen()))

    def test_f390_is_gr(self):
        m = self.m
        m.poke(0x20, [0, 40, 5, 23, 9, 9])            # WNDLFT..CV
        m.poke(0x30, 0x55)
        m.poke(0x0400, [0xA0] * 40)                   # text row 0 (lo-res rows 0-1)
        m.poke(0x0750, [0xA0] * 40)                   # text row 22, below the lo-res area
        m.bus.events.clear()
        r = self.call("BAS_F390", a=0x2A, x=0xEE, y=0x0D)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        sw = [e.addr for e in m.bus.events if 0xC050 <= e.addr <= 0xC057]
        self.assertEqual(sw, [0xC056, 0xC053, 0xC050, 0xC053])
        self.assertEqual(list(m.peek(0x22, 2)), [20, 24], "WNDTOP, WNDBTM")
        self.assertEqual(list(m.peek(0x0400, 40)), [0] * 40)
        self.assertEqual(list(m.peek(0x0750, 40)), [0xA0] * 40, "text rows not cleared")
        self.assertEqual(m.peek(0x30)[0], 0x00, "COLOR")
        self.assertEqual((m.peek(0x25)[0], m.peek(0x24)[0], word(m, 0x28)), (23, 0, 0x07D0))
        self.assertEqual(list(m.peek(0x2D, 2)), [39, 0xF0], "V2 and $2E")
        self.assertEqual(m.cpu.x, 0xEE)

    def test_de59_sets_arisgn(self):
        m = self.m
        for a, sgn, want in ((0xF0, 0x3C, 0xCC), (0x00, 0x3C, 0x3C), (0x12, 0x00, 0x12)):
            for f in (10.0, 0.0):
                with self.subTest(a=a, sgn=sgn, f=f):
                    m.poke(0x9D, fac(f)[:5] + [sgn])
                    r = self.call("BAS_DE59", a=a, x=0x5A, y=0xA5)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(m.peek(0xAB)[0], want)
                    self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (fac(f)[0], 0x5A, 0xA5))
                    self.assertEqual((self.flags()["n"], self.flags()["z"]), (f != 0, f == 0))
                    self.assertEqual(list(m.peek(0x9D, 6)), fac(f)[:5] + [sgn], "FAC unchanged")

    def test_e77e_is_pokes_store(self):
        m = self.m
        m.poke(0x1000, [0x00, 0x77])
        m.poke(LINNUM, [0x00, 0x10])
        r = self.call("BAS_E77E", a=0x99, x=0x20, y=0x44)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x1000, 2)), [0x20, 0x77])
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x20, 0x20, 0x00))


class TestCorpus008(Entries):
    """basic.corpus.008 answers 1 and 2."""

    WNDLFT, WNDWDTH, WNDTOP, WNDBTM, CH, CV, BASL = 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x28

    def test_f1d8_calls_the_fac_as_an_address(self):
        m = self.m
        m.poke(0x1200, [0x85, 0x06, 0x86, 0x07, 0x84, 0x08, 0x60])    # STA $06; STX $07; STY $08; RTS
        for f in (4608.0, 4608.0 - 65536):
            with self.subTest(f=f):
                m.poke(0x9D, fac(f))
                r = self.call("BAS_F1D8", a=0x11, x=0x22, y=0x33)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x06, 3)), [0x12, 0x9D, 0x00])
                self.assertEqual(word(m, LINNUM), 0x1200)

    def test_f1d8_out_of_range(self):
        self.m.poke(0x9D, fac(70000.0))
        self.error(self.call("BAS_F1D8"), "?ILLEGAL QUANTITY")

    def test_f259_vtab(self):
        m = self.m
        m.poke(self.WNDLFT, [0, 40, 10, 24, 5, 0])
        r = self.call("BAS_F259", x=3)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((m.peek(self.CV)[0], word(m, self.BASL)), (2, 0x0500), "whatever the window")
        self.assertEqual((m.cpu.x, m.cpu.a), (2, 0x00))
        for x in (0, 25):
            with self.subTest(x=x):
                self.error(self.call("BAS_F259", x=x), "?ILLEGAL QUANTITY")

    def test_f7ea_htab(self):
        m = self.m
        for x, ch, down in ((9, 8, 0), (41, 0, 1), (0, 15, 6), (255, 14, 6)):
            with self.subTest(x=x):
                m.poke(self.WNDLFT, [0, 40, 0, 24, 30, 2])
                m.poke(self.BASL, [0x00, 0x05])
                r = self.call("BAS_F7EA", x=x)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.peek(self.CH)[0], m.peek(self.CV)[0], m.cpu.x), (ch, 2 + down, ch))
                rows = [0x0500, 0x0580, 0x0600, 0x0680, 0x0700, 0x0780, 0x0428]   # rows 2 to 8
                self.assertEqual(word(m, self.BASL), rows[down])

    def test_db57_prints_a_space(self):
        m = self.m
        m.poke(0x0310, [0x8D, 0x20, 0x03, 0xEE, 0x21, 0x03, 0x60])   # STA $0320; INC $0321; RTS
        m.poke(0x0320, [0, 0])
        m.poke(0x36, [0x10, 0x03])
        r = self.call("BAS_DB57", a=0x41, x=0x12, y=0x34)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((m.peek(0x0320)[0], m.peek(0x0321)[0]), (0xA0, 1))
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x20, 0x12, 0x34))

    def test_d553_reads_a_key(self):
        m = self.m
        m.bus.type_keys(b"Q")
        r = self.call("BAS_D553", a=0x05, x=0xFC, y=0x01)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x51, 0xFC, 0x00))

    def test_d52c_reads_a_line(self):
        m = self.m
        m.bus.type_keys(b"HELLO\r")
        r = self.call("BAS_D52C", a=0x29, x=0x24, y=0x20)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(m.peek(0x33)[0], 0x80)
        self.assertEqual(bytes(m.peek(0x0200, 6)), b"HELLO\x00")
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x00, 0xFF, 0x01))
        screen = "\n".join(self.s.screen())
        self.assertIn("HELLO", screen)
        self.assertNotIn("?", screen, "the $80 prompt shows nothing")

    def test_eb82_sign(self):
        m = self.m
        for f, want in ((2.5, 0x01), (-0.5, 0xFF), (0.0, 0x00)):
            with self.subTest(f=f):
                m.poke(0x9D, fac(f))
                r = self.call("BAS_EB82", a=0x81, x=0xED, y=0x00)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (want, 0xED, 0x00))
                self.assertEqual((self.flags()["n"], self.flags()["z"]), (want == 0xFF, want == 0))
                self.assertEqual(list(m.peek(0x9D, 6)), fac(f))

    def test_da65_stores_an_integer(self):
        m = self.m
        m.poke(0x85, [0x00, 0x10])
        for f, hi, lo in ((422.0, 0x01, 0xA6), (-2.7, 0xFF, 0xFD)):
            with self.subTest(f=f):
                m.poke(0x9D, fac(f) + [0])
                r = self.call("BAS_DA65", a=0xBE, x=0x00, y=0x17)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x1000, 2)), [hi, lo])
                self.assertEqual(list(m.peek(0xA0, 2)), [hi, lo])
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (lo, 0x9D, 0x01))
        m.poke(0x9D, fac(40000.0))
        self.error(self.call("BAS_DA65"), "?ILLEGAL QUANTITY")

    def test_f277_inverse(self):
        m = self.m
        m.poke(0x32, 0xFF)
        r = self.call("BAS_F277", a=0xF2, x=0x55, y=0x01)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(m.peek(0x32)[0], 0x3F)
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x3F, 0x00, 0x01))

    def test_f818_and_f831_return_at_once(self):
        m = self.m
        for name in ("MON_F818", "MON_F831"):
            with self.subTest(name=name):
                m.bus.events.clear()
                before = list(m.peek(0, 0x100))
                r = self.call(name, a=0x42, x=0x60, y=0x01, p=0x35)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y, m.cpu.get_p() & 0xCF), (0x42, 0x60, 0x01, 0x05))
                self.assertEqual(list(m.peek(0, 0x100)), before)
                self.assertLess(r.cycles, 20)

    def test_fc20_up_a_row_unchecked(self):
        m = self.m
        for cv, want in ((13, 12), (0, 0xFF), (5, 4)):
            with self.subTest(cv=cv):
                m.poke(self.WNDLFT, [3, 37, 5, 24, 0, cv])
                r = self.call("MON_FC20", a=0x0D, x=0xF5, y=0x00)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(m.peek(self.CV)[0], want)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (m.peek(self.BASL)[0], 0xF5, 0x00))
        m.poke(self.CV, 13)
        self.call("MON_FC20")
        self.assertEqual(word(m, self.BASL), 0x0628 + 3, "row 12 plus WNDLFT")


class TestCorpus009(Entries):
    """$F114, where the titles' rewritten CHRGET ends (basic.corpus.009 answer 1)."""

    def test_classifies_the_character(self):
        m = self.m
        m.poke(0xB8, [0x34, 0x12])
        # (A, P on entry, P after): N V I Z C compared (mask $C7)
        cases = [(0x31, 0x24, 0x34), (0x2F, 0x24, 0x35), (0x3A, 0x24, 0x37), (0x3B, 0x24, 0x35),
                 (0x00, 0x24, 0x37), (0x41, 0x24, 0x35), (0xB1, 0x24, 0x35), (0xFF, 0x24, 0xB5),
                 (0x31, 0xE7, 0x34), (0x00, 0xE7, 0x37), (0x3A, 0xE7, 0x77), (0x41, 0xE7, 0x75),
                 (0xFF, 0xE7, 0xF5)]
        for a, p, want in cases:
            with self.subTest(a=a, p=p):
                before = list(m.peek(0, 0x100))
                r = self.call("BAS_F114", a=a, x=0x20, y=0x01, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (a, 0x20, 0x01))
                self.assertEqual(m.cpu.get_p() & 0xC7, want & 0xC7)
                self.assertEqual(list(m.peek(0, 0x100)), before, "TXTPTR and memory unchanged")

    def test_a_space_does_not_return(self):
        m = self.m
        m.poke(0xB8, [0x00, 0x10])
        r = self.call("BAS_F114", a=0x20, max_cycles=200_000)
        self.assertNotEqual(r.outcome, RETURNED)
        self.assertGreater(word(m, 0xB8), 0x1100, "TXTPTR runs on")



if __name__ == "__main__":
    unittest.main()


class TestCorpus010(Entries):
    """MatheMagic's and f15se's integer routines (basic.corpus.010 answer 1)."""

    def test_dee9_fetches_an_integer_variable(self):
        m = self.m
        for stored, want in (([0x01, 0xA6], 422), ([0xFF, 0xFD], -3), ([0x80, 0x00], -32768),
                             ([0x7F, 0xFF], 32767), ([0x00, 0x00], 0), ([0x00, 0x01], 1)):
            with self.subTest(stored=stored):
                m.poke(0x9D, [0x55] * 6)
                m.poke(0xA0, [0x00, 0x10])
                m.poke(0x1000, stored)
                r = self.call("BAS_DEE9", a=0x12, x=0x34, y=0x56)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                f = list(m.peek(0x9D, 6))
                self.assertEqual(value(f), want)
                if want == 0:
                    self.assertEqual((f[0], f[5]), (0, 0), "exponent 0, FACSGN cleared")
                self.assertEqual(m.cpu.a, f[0], "A = the exponent")
                self.assertEqual(self.flags()["z"], want == 0)
                self.assertEqual(m.cpu.y, 0)
                self.assertEqual(f[4], 0, "$A1 left $00")

    def test_ebf2_makes_a_32_bit_integer(self):
        # basic.corpus.010 answer 1 (made with $AC $55, .011 answer 1) and
        # .011 answer 1: (value, $AC on entry, result, $AC on return)
        m = self.m
        for v, ac, want, ac_out in ((173.6, 0x55, 0x000000AD, None), (0.7, 0x55, 0, None),
                                    (70000, 0x55, 0x00011170, None), (2147483000, 0x55, 0x7FFFFD78, None),
                                    (5e9, 0x55, 0, None), (-2.5, 0x55, 0xFFFFFFFD, 0xFF),
                                    (-70000, 0x55, 0xFFFEEE8F, 0xFF), (-70000, 0x00, 0xFFFEEE90, 0x00),
                                    (-70000, 0x80, 0xFFFEEE8F, 0xFF), (-70000, 0x01, 0xFFFEEE8F, 0xFF),
                                    (-1.0, 0x00, 0xFFFFFFFF, 0x00), (-256.0, 0x00, 0xFFFFFF00, 0x00),
                                    (-2.5, 0x00, 0xFFFFFFFD, 0x00), (70000, 0x80, 0x00011170, 0x00)):
            with self.subTest(v=v, ac=ac):
                f = fac(v)
                m.poke(0x9D, f)
                m.poke(0xAC, ac)
                r = self.call("BAS_EBF2", a=0x12, x=0x34, y=0x56)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(int.from_bytes(bytes(m.peek(0x9E, 4)), "big"), want)
                self.assertEqual(list(m.peek(0x9D, 1)) + list(m.peek(0xA2, 1)), [f[0], f[5]],
                                 "exponent and FACSGN kept")
                if ac_out is not None:
                    self.assertEqual(m.peek(0xAC, 1)[0], ac_out, "$AC on return")
                self.assertEqual((m.cpu.x, m.cpu.y), (0x9D, 0))

    def test_ebf2_with_fac_zero(self):
        # basic.corpus.011 answer 2
        m = self.m
        m.poke(0x9D, [0x00, 0x12, 0x34, 0x56, 0x78, 0x00])
        m.poke(0xAC, 0x55)
        r = self.call("BAS_EBF2", a=0x12, x=0x34, y=0x56)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x9E, 4)), [0, 0, 0, 0])
        self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (0x00, 0x34, 0x00))
        self.assertEqual(m.cpu.get_p() & 0xC3, 0x36 & 0xC3)
        self.assertEqual(m.peek(0xAC, 1)[0], 0x55)

    def test_da6b_stores_an_integer(self):
        m = self.m
        for hi, lo in ((0x01, 0xA6), (0xFF, 0xFD)):
            with self.subTest(hi=hi):
                m.poke(0x9D, [0x90, 0x12, 0x34, hi, lo, 0x00])
                m.poke(0x85, [0x00, 0x10])
                m.poke(0x1000, [0, 0, 0x77])
                before = list(m.peek(0, 0x100))
                r = self.call("BAS_DA6B", a=0x12, x=0x34, y=0x56)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x1000, 3)), [hi, lo, 0x77])
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y), (lo, 0x34, 1))
                self.assertEqual(list(m.peek(0, 0x100)), before, "FAC and zero page unchanged")


class TestNumberReader(Entries):
    """$EC4A reads a number from the text (basic.corpus.001 answer 3; titles
    in .008 answer 1 and .012)."""

    MINUTK = 0xC9                     # our tokenizer's minus (src/basic/basic.s)

    def read(self, text: bytes):
        self.text(text)
        c = text[0]
        p = 0x24 | (0 if 0x30 <= c <= 0x39 else 1)       # carry clear for a digit, as CHRGOT
        r = self.call("BAS_EC4A", a=c, x=0x34, y=0x56, p=p)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return value(list(self.m.peek(0x9D, 6))), word(self.m, TXTPTR) - TXT

    def test_numbers(self):
        for text, want, after in ((b"12.5,", 12.5, 4), (b".5:", 0.5, 2), (b"1E3", 1000.0, 3),
                                  (b"7", 7.0, 1), (b"0)", 0.0, 1)):
            with self.subTest(text=text):
                v, used = self.read(text)
                self.assertAlmostEqual(v, want, places=6)
                self.assertEqual(used, after, "TXTPTR on the first character after the number")

    def test_minus_token_is_not_taken(self):
        self.m.poke(0x9D, fac(5.0))
        v, used = self.read(bytes([self.MINUTK]) + b"3")
        self.assertEqual((v, used), (0.0, 0))


class TestCorpus014(Entries):
    """The survey's root causes (basic.corpus.014)."""

    def window(self, left=0, width=40, row=5, ch=0):
        m = self.m
        m.poke(0x20, [left, width, 0, 24, ch, row])        # WNDLFT WNDWDTH WNDTOP WNDBTM CH CV
        base = 0x400 + (row & 7) * 0x80 + (row >> 3) * 0x28 + left
        m.poke(0x28, [base & 0xFF, base >> 8])
        return base

    def test_fbfd_stores_as_given_and_advances(self):
        # answer 4: A at BASL + CH exactly as given (no INVFLG mask), CH + 1;
        # A = the new CH, Y = the old CH, X unchanged, N set, Z and C clear.
        m = self.m
        m.poke(0x32, [0x3F])                                # INVFLG: inverse
        for left, width in ((0, 40), (5, 20)):
            for ch in range(width - 1):
                for a in (0x4E, 0x0E, 0xE1, 0x20, 0xFF):
                    with self.subTest(left=left, ch=ch, a=a):
                        base = self.window(left, width, ch=ch)
                        r = self.call("MON_FBFD", a=a, x=0x07, p=0x24)
                        self.assertEqual(r.outcome, RETURNED, r.detail)
                        self.assertEqual(m.peek(base + ch)[0], a)
                        self.assertEqual((r.a, r.x, r.y, m.peek(0x24)[0]), (ch + 1, 0x07, ch, ch + 1))
                        self.assertEqual(r.p & 0xC3, 0x80, "N set, V, Z, C clear")

    def test_dfe3_finds_or_makes_the_variable(self):
        # answer 6, no variables yet: the name at the current character, the
        # first two characters counting, % integer, $ string; a new one 7
        # bytes at ARYTAB; TXTPTR after the name; A/Y = VARPNT, X 0, P $34
        m = self.m
        cases = ((b"AB%=5", 3, (0xC1, 0xC2), 0x80, 0x00),
                 (b"X", 1, (0x58, 0x00), 0x00, 0x00),
                 (b"X$", 2, (0x58, 0x80), 0x00, 0xFF),
                 (b"LONGNAME=1", 8, (0x4C, 0x4F), 0x00, 0x00))
        for text, after, name, intflg, valtyp in cases:
            with self.subTest(text=text):
                self.setUp()
                m = self.m
                self.text(text)
                r = self.call("BAS_DFE3", a=0x5A, x=0x77, y=0x66, p=0xF7)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(m, TXTPTR), TXT + after, "TXTPTR after the name")
                self.assertEqual(tuple(m.peek(0x81, 2)), name)
                self.assertEqual((word(m, 0x83), word(m, 0x9B)), (0x0805, 0x0803), "VARPNT, LOWTR")
                self.assertEqual((word(m, ARYTAB), word(m, STREND)), (0x080A, 0x080A))
                self.assertEqual((m.peek(0x12)[0] & 0x80, m.peek(VALTYP)[0]), (intflg, valtyp))
                self.assertEqual(list(m.peek(0x0805, 5)), [0] * 5, "a zero value")
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x05, 0x00, 0x08, 0x00))

    def test_dfe3_finds_an_existing_variable(self):
        # the Home Filer demo: 'OP%' made (VARNAM $CF $D0), then found again;
        # X the entry's high byte (basic.corpus.017 answer 2)
        m = self.m
        self.text(b"OP%")
        self.call("BAS_DFE3")
        self.text(b"OP%")
        r = self.call("BAS_DFE3")
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(tuple(m.peek(0x81, 2)), (0xCF, 0xD0))
        self.assertEqual((word(m, ARYTAB), word(m, 0x83)), (0x080A, 0x0805), "not made twice")
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x05, 0x08, 0x08, 0x00))

    def make(self, *names):
        for n in names:
            self.text(n)
            self.assertEqual(self.call("BAS_DFE3").outcome, RETURNED, n)

    def test_dfe3_found_as_basic_corpus_017_measured(self):
        # answer 2: five reals at $0803, $080A ... $081F, ARYTAB $0826.  Found:
        # A/Y = VARPNT, X = the entry's high byte, N Z C clear, the table not
        # moved, TXTPTR after the name; a new one: X $00, ARYTAB up by 7
        m = self.m
        self.make(b"A", b"B", b"C", b"D", b"E")
        self.assertEqual((word(m, ARYTAB), word(m, STREND)), (0x0826, 0x0826))
        for name, entry in ((b"A", 0x0803), (b"B", 0x080A), (b"C", 0x0811), (b"E", 0x081F)):
            with self.subTest(name=name):
                self.text(name)
                r = self.call("BAS_DFE3", a=0x5A, x=0x77, y=0x66, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), ((entry + 2) & 0xFF, 0x08, 0x08, 0x00))
                self.assertEqual((word(m, 0x83), word(m, 0x9B)), (entry + 2, entry), "VARPNT, LOWTR")
                self.assertEqual((tuple(m.peek(0x81, 2)), word(m, TXTPTR)), ((name[0], 0x00), TXT + 1))
                self.assertEqual((word(m, ARYTAB), word(m, STREND)), (0x0826, 0x0826))
        self.text(b"F")
        r = self.call("BAS_DFE3", p=0x34)
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x28, 0x00, 0x08, 0x00))
        self.assertEqual((word(m, ARYTAB), word(m, STREND)), (0x082D, 0x082D))

    def test_dfe3_found_by_type_and_past_an_array(self):
        # answer 2: I% and S$ found as the second and third entries; I alone
        # is another variable; an array after the table changes nothing
        m = self.m
        self.make(b"A", b"I%", b"S$")
        self.text(b"I%")
        r = self.call("BAS_DFE3")
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x0C, 0x08, 0x08, 0x00))
        self.assertEqual((word(m, 0x83), m.peek(0x12)[0], tuple(m.peek(0x81, 2)), word(m, TXTPTR)),
                         (0x080C, 0x80, (0xC9, 0x80), TXT + 2))
        self.text(b"S$")
        r = self.call("BAS_DFE3")
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x13, 0x08, 0x08, 0x00))
        self.assertEqual((word(m, 0x83), m.peek(VALTYP)[0], word(m, TXTPTR)), (0x0813, 0xFF, TXT + 2))
        top = word(m, ARYTAB)
        self.text(b"I")
        r = self.call("BAS_DFE3")
        self.assertEqual((r.x, word(m, ARYTAB)), (0x00, top + 7), "I is not I%")
        self.setUp()
        m = self.m
        self.make(b"A", b"Q(3)")
        self.text(b"A")
        r = self.call("BAS_DFE3")
        self.assertEqual((r.a, r.x, r.y), (0x05, 0x08, 0x08))

    def test_dfe3_found_across_a_page(self):
        # answer 2: 37 reals from $0803: D6, the 37th, is at $08FF, its value
        # at $0901: A $01, X $08 (the entry's page), Y $09, C set
        m = self.m
        names = [f"{c}{d}".encode() for c in "ABC" for d in range(10)] + [f"D{d}".encode() for d in range(7)]
        self.make(*names)
        for name, want in ((b"D6", (0x01, 0x08, 0x09, 0x01)), (b"D5", (0xFA, 0x08, 0x08, 0x00)),
                           (b"A0", (0x05, 0x08, 0x08, 0x00))):
            with self.subTest(name=name):
                self.text(name)
                r = self.call("BAS_DFE3", p=0x34)
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), want)
        self.assertEqual((word(m, 0x83), word(m, 0x9B)), (0x0805, 0x0803))
        self.text(b"D7")
        r = self.call("BAS_DFE3", p=0x34)
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x08, 0x00, 0x09, 0x00))

    def test_e6f8_reads_a_byte(self):
        # basic.corpus.017 answer 1: the expression at TXTPTR as a byte in X,
        # truncated; Y 0; A and N Z C as CHRGOT leaves them for the character
        # after it, TXTPTR on it; A X Y on entry not used
        m = self.m
        P, M, T = bytes([0xC8]), bytes([0xC9]), bytes([0xCA])
        cases = ((b"5", 0x05, 0x00, 0x03), (b"0", 0x00, 0x00, 0x03), (b"255", 0xFF, 0x00, 0x03),
                 (b"3.7", 0x03, 0x00, 0x03), (b"255.9", 0xFF, 0x00, 0x03), (b"(7)", 0x07, 0x00, 0x03),
                 (b"2" + P + b"3", 0x05, 0x00, 0x03), (b"300" + M + b"100", 0xC8, 0x00, 0x03),
                 (M + b"0", 0x00, 0x00, 0x03), (b"5,6", 0x05, 0x2C, 0x01), (b"5:", 0x05, 0x3A, 0x03),
                 (b"5X", 0x05, 0x58, 0x01), (b"2+3", 0x02, 0x2B, None), (b" 42", 0x2A, 0x00, 0x03),
                 (b"1;", 0x01, 0x3B, 0x01), (b"N" + P + b"12\xC5", 0x0C, 0xC5, 0x81))
        for text, x, a, flags in cases:
            for regs in ((0x00, 0x00, 0x00, 0x22), (0xFF, 0xFF, 0xFF, 0xF7), (0x5A, 0x77, 0x88, 0x34)):
                with self.subTest(text=text, regs=regs):
                    self.text(text)
                    m.poke(VALTYP, [0xFF])
                    r = self.call("BAS_E6F8", a=regs[0], x=regs[1], y=regs[2], p=regs[3])
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((r.x, r.y, r.a), (x, 0x00, a))
                    if flags is not None:
                        self.assertEqual(r.p & 0xC3, flags)
                    self.assertEqual(r.p & 0x04, regs[3] & 0x04, "I as on entry")
                    after = TXT + len(text) - (0 if a == 0 else len(text) - text.index(bytes([a])))
                    self.assertEqual((word(m, TXTPTR), m.peek(VALTYP)[0]), (after, 0x00))

    def test_e6f8_leaves_the_value_in_the_fac_and_reads_variables(self):
        # answer 1: the FAC holds the integer: the exponent, $00 $00, then the
        # value at $A0-$A1; a variable A holding 200 gives $C8
        m = self.m
        for text, fac in ((b"5", [0x83, 0, 0, 0, 0x05]), (b"255", [0x88, 0, 0, 0, 0xFF]), (b"1", [0x81, 0, 0, 0, 0x01])):
            self.text(text)
            self.call("BAS_E6F8")
            self.assertEqual(list(m.peek(0x9D, 5)), fac, text)
        self.make(b"A")
        m.poke(word(m, 0x83), [0x88, 0x48, 0x00, 0x00, 0x00])        # 200
        self.text(b"A")
        r = self.call("BAS_E6F8")
        self.assertEqual((r.x, r.y, r.a), (0xC8, 0x00, 0x00))

    def test_e6f8_errors(self):
        # answer 1: above 255 or negative (even -.5): ?ILLEGAL QUANTITY; a
        # string: ?TYPE MISMATCH; no expression: ?SYNTAX ERROR
        M, T = bytes([0xC9]), bytes([0xCA])
        for text, msg in ((b"256", "?ILLEGAL QUANTITY ERROR"), (b"65535", "?ILLEGAL QUANTITY ERROR"),
                          (b"1E3", "?ILLEGAL QUANTITY ERROR"), (M + b"1", "?ILLEGAL QUANTITY ERROR"),
                          (M + b".5", "?ILLEGAL QUANTITY ERROR"), (b"10" + T + b"30", "?ILLEGAL QUANTITY ERROR"),
                          (b'"X"', "?TYPE MISMATCH ERROR"), (b"", "?SYNTAX ERROR"), (b",", "?SYNTAX ERROR")):
            with self.subTest(text=text):
                self.setUp()
                self.text(text)
                self.error(self.call("BAS_E6F8"), msg)

    def test_dfe3_array_and_bad_name(self):
        # 'Q(3)': the array Q, 11 reals (STREND $0803 to $0841), element $0819,
        # X $0F, TXTPTR after the ')'; a non-letter: ?SYNTAX ERROR
        m = self.m
        self.text(b"Q(3)")
        r = self.call("BAS_DFE3")
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((r.a, r.x, r.y), (0x19, 0x0F, 0x08))
        self.assertEqual((word(m, STREND), word(m, TXTPTR)), (0x0841, TXT + 4))
        self.setUp()
        self.text(b"1A")
        self.error(self.call("BAS_DFE3"), "?SYNTAX ERROR")

    def test_f000_matches_blitzkriegs_call(self):
        # basic.corpus.016 answer 2 (no general interface: basic.corpus.014
        # answer 1): A $00 X $38 Y $00 P $35, FAC $0F $12 $08 $55 $00 $00;
        # returns A X Y $00, P $36, the FAC zero (exponent $00)
        m = self.m
        m.poke(0x9D, [0x0F, 0x12, 0x08, 0x55, 0x00, 0x00])
        r = self.call("BAS_F000", a=0x00, x=0x38, y=0x00, p=0x35)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x00, 0x00, 0x00, 0x02))
        self.assertEqual(m.peek(0x9D)[0], 0x00, "the FAC zero")

    def test_f000_zero_result_in_full(self):
        # open.differences.001 answer 4 (1): for FAC - ARG from -1 to 0.999
        # the FAC exponent, $A2 and $AC $00, ARG $00 $80 $00 $00 $00 $00,
        # A X Y $00, N V C clear and Z set, whatever A X Y P came in
        m = self.m
        for fac, arg, regs in ((bytes([0x7F, 0x80, 0, 0, 0, 0]), bytes(6), (0xFF, 0xFF, 0xFF, 0xE7)),
                               (bytes([0x81, 0x80, 0, 0, 0, 0xFF]), bytes([0x81, 0x80, 0, 0, 0, 0xFF]), (0x00, 0x38, 0x00, 0x35))):
            with self.subTest(fac=fac.hex(), p=regs[3]):
                m.poke(0x9D, fac)
                m.poke(0xA5, arg)
                m.poke(0xAC, 0x08)
                a, x, y, p = regs
                r = self.call("BAS_F000", a=a, x=x, y=y, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x00, 0x00, 0x00, 0x02))
                self.assertEqual((m.peek(0x9D)[0], m.peek(0xA2)[0], m.peek(0xAC)[0]), (0, 0, 0))
                self.assertEqual(bytes(m.peek(0xA5, 6)), bytes([0x00, 0x80, 0, 0, 0, 0]))

    def test_fe7f_returns_at_once(self):
        # answer 1: A, X, Y and every flag unchanged; no memory change
        m = self.m
        self.call("MON_FE7F")                               # the trampoline in place
        for p in (0xB5, 0x30, 0xFF):
            with self.subTest(p=p):
                before = bytes(m.peek(0, 0x800))
                r = self.call("MON_FE7F", a=0xA9, x=0x98, y=0x25, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x30), (0xA9, 0x98, 0x25, p | 0x30))
                self.assertEqual(bytes(m.peek(0x200, 0x600)), before[0x200:])

    def test_fbfd_wraps_at_the_window_edge(self):
        # answer 4: CH 39 of 40 wraps to row 6, A $00; CH 19 of 20 at WNDLFT 5, A $05.
        m = self.m
        m.bus.kbd_latch = 0x8D          # as in TestLf002: Z clear says the byte shared a bit with Y
        for left, width, want in ((0, 40, 0x00), (5, 20, 0x05)):
            with self.subTest(left=left):
                self.window(left, width, ch=width - 1)
                r = self.call("MON_FBFD", a=0xC1, x=0xFF)
                self.assertEqual((r.a, r.x, r.y), (want, 0xFF, width - 1))
                self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0]), (0, 6))
                self.assertEqual(r.p & 0xC3, 0x00, "P $34: N, Z, C clear")
                self.assertEqual(list(m.peek(0x28, 2)), [0x00 + left, 0x07])

    def test_fbfd_controls(self):
        # answer 4: $80-$9F are controls, not stored; Y = the character.
        m = self.m
        m.bus.kbd_latch = 0x8D          # as in TestLf002
        base = self.window(ch=5)
        r = self.call("MON_FBFD", a=0x8D)
        self.assertEqual((r.a, r.y, r.p & 0xC3, m.peek(0x24)[0], m.peek(0x25)[0]), (0x00, 0x8D, 0x00, 0, 6))
        self.window(ch=5)
        r = self.call("MON_FBFD", a=0x8A)
        self.assertEqual((r.a, r.y, m.peek(0x24)[0], m.peek(0x25)[0]), (0x00, 0x8A, 5, 6))
        self.window(ch=5)
        r = self.call("MON_FBFD", a=0x88)
        self.assertEqual((r.a, r.y, r.p & 0x01, m.peek(0x24)[0]), (0x88, 0x88, 0x01, 4))
        for a, n, c in ((0x80, 0x80, 0), (0x9B, 0, 1), (0x9F, 0, 1)):
            with self.subTest(a=a):
                m.poke(base + 5, [0xA0])
                self.window(ch=5)
                r = self.call("MON_FBFD", a=a)
                self.assertEqual((r.a, r.y, r.p & 0x81, m.peek(0x24)[0]), (a, a, n | c, 5))
                self.assertEqual(m.peek(base + 5)[0], 0xA0, "not stored")
        self.window(ch=5)
        r = self.call("MON_FBFD", a=0x87, max_cycles=2_000_000)
        self.assertEqual((r.y, r.p & 0x03), (0x00, 0x03), "the bell: Y $00, Z and C set")

    # A recording output hook at $0310: each character to $0340 + n, n at
    # $033E; returns with A, X and Y as they came.
    HOOK = [0x8E, 0x3F, 0x03, 0xAE, 0x3E, 0x03, 0x9D, 0x40, 0x03,
            0xEE, 0x3E, 0x03, 0xAE, 0x3F, 0x03, 0x60]

    def hook(self):
        m = self.m
        m.poke(0x0310, self.HOOK)
        m.poke(0x033E, [0])
        m.poke(0x36, [0x10, 0x03])

    def sent(self) -> bytes:
        return bytes(self.m.peek(0x0340, self.m.peek(0x033E)[0]))

    def test_db5c_applies_the_flash_mask(self):
        # answer 2: A | $80, and from $A0 up | the byte at $F3; returns the
        # hook's A with bit 7 clear, X and Y unchanged, C set, N clear, Z from A.
        m = self.m
        m.poke(0xF1, [0x01])
        for f3, a, out in ((0x00, 0x46, 0xC6), (0x00, 0x8D, 0x8D), (0x40, 0x31, 0xF1), (0x40, 0x20, 0xE0),
                           (0x40, 0x46, 0xC6), (0x40, 0x07, 0x87), (0x01, 0x46, 0xC7), (0x01, 0x66, 0xE7),
                           (0x01, 0x20, 0xA1), (0x01, 0x31, 0xB1), (0xFF, 0x41, 0xFF), (0xFF, 0x0D, 0x8D)):
            with self.subTest(f3=f3, a=a):
                self.hook()
                m.poke(0xF3, [f3])
                r = self.call("BAS_DB5C", a=a, x=0x12, y=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.sent(), bytes([out]))
                self.assertEqual((r.a, r.x, r.y), (out & 0x7F, 0x12, 0x34))
                self.assertEqual(r.p & 0x83, 0x01, "C set, N and Z clear")

    def test_db5c_returns_what_the_hook_returns(self):
        # answer 2: a hook returning $00, $55, $FF, $80 gives $00 (P $37), $55, $7F, $00.
        m = self.m
        m.poke(0xF1, [0x01])
        m.poke(0xF3, [0x00])
        m.poke(0x36, [0x10, 0x03])
        for back, want in ((0x00, 0x00), (0x55, 0x55), (0xFF, 0x7F), (0x80, 0x00)):
            with self.subTest(back=back):
                m.poke(0x0310, [0xA9, back, 0x60])          # LDA #back; RTS
                r = self.call("BAS_DB5C", a=0x46)
                self.assertEqual(r.a, want)
                self.assertEqual(r.p & 0x83, 0x03 if want == 0 else 0x01)

    def test_d697_txtptr_from_txttab(self):
        # answer 1: TXTPTR := TXTTAB - 1; A = its high byte; X, Y kept; N Z
        # from A; C set but for TXTTAB $0000; V clear
        m = self.m
        for txttab, p in ((0x0801, 0x35), (0x0800, 0x35), (0x4001, 0x35), (0x9600, 0xB5),
                          (0x8001, 0xB5), (0x0000, 0xB4)):
            with self.subTest(txttab=hex(txttab)):
                m.poke(TXTTAB, [txttab & 0xFF, txttab >> 8])
                r = self.call("BAS_D697", a=0x12, x=0x34, y=0x56, p=0x74)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                new = (txttab - 1) & 0xFFFF
                self.assertEqual(word(m, TXTPTR), new)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x30), (new >> 8, 0x34, 0x56, p | 0x30))

    def test_d849_datptr_from_txttab(self):
        # answer 1: DATPTR := TXTTAB - 1; A, Y = it; X kept; N Z from Y; C set
        # unless the low byte was zero; V clear
        m = self.m
        for txttab, p in ((0x0801, 0x35), (0x0800, 0x34), (0x8001, 0xB5), (0x0000, 0xB4)):
            with self.subTest(txttab=hex(txttab)):
                m.poke(TXTTAB, [txttab & 0xFF, txttab >> 8])
                r = self.call("BAS_D849", a=0xFD, x=0x38, y=0x1B, p=0x76)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                new = (txttab - 1) & 0xFFFF
                self.assertEqual(word(m, DATPTR), new)
                self.assertEqual((r.a, r.y, r.x, r.p | 0x30), (new & 0xFF, new >> 8, 0x38, p | 0x30))

    def test_e5e2_copies_and_advances_frespc(self):
        # answer 1: A bytes from Y,X to FRESPC, FRESPC += A, INDEX = the source;
        # A = the new low byte, X kept, Y $00; V C from the addition, N Z from
        # the low byte (the high byte when it carried)
        m = self.m
        for frespc, n, p in ((0x5069, 36, 0xF4), (0x50F0, 36, 0x35), (0x507F, 1, 0xF4),
                             (0x5080, 128, 0x75), (0x5069, 0, None)):
            with self.subTest(frespc=hex(frespc), n=n):
                src = bytes((i * 7 + 3) & 0xFF for i in range(n))
                m.poke(0x8A69, list(src) or [0])
                m.poke(frespc, [0xEE] * (n + 1))
                m.poke(FRESPC, [frespc & 0xFF, frespc >> 8])
                r = self.call("BAS_E5E2", a=n, x=0x69, y=0x8A, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(bytes(m.peek(frespc, n + 1)), src + b"\xee")
                self.assertEqual((word(m, FRESPC), word(m, 0x5E)), (frespc + n, 0x8A69))
                self.assertEqual((r.a, r.x, r.y), ((frespc + n) & 0xFF, 0x69, 0x00))
                if p is not None:
                    self.assertEqual(r.p | 0x30, p | 0x30)

    def test_f265_speed_from_x(self):
        # answer 1: $F1 := 256 - n; X = $F1, A = 255 - n; N Z from X; Y, C, V kept
        m = self.m
        for n, f1, a in ((0, 0x00, 0xFF), (1, 0xFF, 0xFE), (2, 0xFE, 0xFD), (20, 0xEC, 0xEB),
                         (127, 0x81, 0x80), (128, 0x80, 0x7F), (254, 0x02, 0x01), (255, 0x01, 0x00)):
            for p in (0x30, 0x71):
                with self.subTest(n=n, p=p):
                    r = self.call("BAS_F265", a=0x4C, x=n, y=0x01, p=p)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((m.peek(0xF1)[0], r.x, r.a, r.y), (f1, f1, a, 0x01))
                    nz = (0x80 if f1 & 0x80 else 0) | (0x02 if f1 == 0 else 0)
                    self.assertEqual(r.p & 0xC3, nz | (p & 0x41))

    def test_dad7_carries_on_with_print(self):
        # answer 1, text at $1000: each item as PRINT does, a return unless the
        # statement ends in ';' or ','; TXTPTR on the colon or the line's end;
        # X $00, Y = the length of the last item
        m = self.m
        m.poke(0xF1, [0x01])
        m.poke(0xF3, [0x00])
        for text, out, after, y in ((b'"HELLO"', b"HELLO\r", 7, 5), (b'"HELLO";X', b"HELLO0\r", 9, 1),
                                    (b'""', b"\r", 2, 0), (b'"AB":PRINT', b"AB\r", 4, 2),
                                    (b"5", b"5\r", 1, 1), (b'"HELLO', b"HELLO\r", 6, 5)):
            with self.subTest(text=text):
                self.hook()
                self.text(text)
                r = self.call("BAS_DAD7", a=0x00, x=0x28, y=0x17, p=0x36)   # A not used
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.sent(), bytes(c | 0x80 for c in out))
                self.assertEqual((word(m, TXTPTR), r.x, r.y), (TXT + after, 0x00, y))

    def test_e51b_adds_8f_to_index(self):
        # answer 5: INDEX $5E-$5F += the byte at $8F; A, X = the new INDEX
        # (low, high), Y 0, Z set, N clear, C the low byte's carry; A and X
        # on entry are not used
        m = self.m
        for step, before, after, carry in ((3, 0x0858, 0x085B, 0), (3, 0x08FE, 0x0901, 1), (3, 0xFFFF, 0x0002, 1),
                                           (5, 0x0858, 0x085D, 0), (0, 0x0858, 0x0858, 0), (0xFE, 0x0858, 0x0956, 1),
                                           (3, 0x085B, 0x085E, 0)):
            with self.subTest(step=step, before=hex(before)):
                m.poke(0x8F, [step])
                m.poke(0x5E, [before & 0xFF, before >> 8])
                r = self.call("BAS_E51B", a=0x00, x=0xFE, y=0x77, p=0xB5 if carry == 0 else 0xB4)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(m, 0x5E), after)
                self.assertEqual((r.a, r.x, r.y, r.p & 0x83), (after & 0xFF, after >> 8, 0x00, 0x02 | carry))

    def test_e90f_z_set_returns_at_once(self):
        # answer 1: Z set on entry: only C cleared; A, X, Y, the rest kept
        m = self.m
        m.poke(0x9E, [0x12, 0x34, 0x56, 0x78])
        for p in (0x37, 0x77, 0xF7):
            with self.subTest(p=p):
                r = self.call("BAS_E90F", a=0x5A, x=0x9D, y=0xFB, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x30), (0x5A, 0x9D, 0xFB, (p & ~1) | 0x30))
                self.assertEqual(list(m.peek(0x9E, 4)), [0x12, 0x34, 0x56, 0x78])

    def test_e90f_shifts_right_copying_the_top_bit(self):
        # answer 1: the mantissa at X+1..X+4 and A right -Y bits, the top bit
        # copied; Y 0, A the new extension, X kept, Z set, N C clear, V kept
        m = self.m
        for x, mant, y, want, a in ((0x9D, 0x12345678, 0xFB, 0x0091A2B3, 0xC0),
                                    (0xA5, 0x9ABCDEF0, 0xFB, 0xFCD5E6F7, 0x80),
                                    (0x9D, 0x12345678, 0xFF, 0x091A2B3C, 0x00),
                                    (0x9D, 0x12345678, 0x00, 0x00000000, 0x00)):
            for p in (0x30, 0x70):
                with self.subTest(x=hex(x), y=hex(y), p=p):
                    m.poke(x + 1, list(mant.to_bytes(4, "big")))
                    r = self.call("BAS_E90F", a=0x00, x=x, y=y, p=p)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(int.from_bytes(bytes(m.peek(x + 1, 4)), "big"), want)
                    self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (a, x, 0x00, 0x02 | (p & 0x40)))

    def test_f730_finds_the_shape(self):
        # answer 1: table at $60B0, 3 shapes at offsets $0008, $0150, $036A:
        # $1A-$1B := the shape; A = ROT, X = $1A, Y = 2X + 1, C clear; X = 0
        # takes the count byte and the next as the offset
        m = self.m
        m.poke(0x60B0, [0x03, 0x00, 0x08, 0x00, 0x50, 0x01, 0x6A, 0x03])
        m.poke(0xE8, [0xB0, 0x60])
        m.poke(0xF9, [0x00])
        self.text(b"")
        for x, addr in ((1, 0x60B8), (2, 0x6200), (3, 0x641A), (0, 0x60B3)):
            with self.subTest(x=x):
                r = self.call("BAS_F730", a=0x60, x=x, y=0x00, p=0x75)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(m, 0x1A), addr)
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x00, addr & 0xFF, 2 * x + 1, 0x02))
        m.poke(0x6000, [200])                               # shape 130: its offset at
        m.poke(0x6000 + 260, [0x34, 0x12])                  #   table + 260, past a page
        m.poke(0xE8, [0x00, 0x60])
        r = self.call("BAS_F730", x=130)
        self.assertEqual((word(m, 0x1A), r.y), (0x7234, 261 & 0xFF))
        m.poke(0xE8, [0xB0, 0x60])
        m.poke(0xF9, [0x90])
        r = self.call("BAS_F730", x=2)
        self.assertEqual((r.a, r.p & 0x83), (0x90, 0x80), "A = ROT, N from it")
        self.error(self.call("BAS_F730", x=4), "?ILLEGAL QUANTITY ERROR")

    def test_ed19_prints_in_and_the_line_number(self):
        # answer 1: " IN " and CURLIN unsigned, no return; A = the last digit as
        # $DB5C returns it, X $00, Y = the number of digits, P $37.
        m = self.m
        m.poke(0xF1, [0x01])
        m.poke(0xF3, [0x00])
        for line in (0, 10, 255, 1234, 63999, 65535):
            with self.subTest(line=line):
                self.hook()
                m.poke(0x75, [line & 0xFF, line >> 8])
                r = self.call("BAS_ED19", a=0x12, x=0x34, y=0x56, p=0xE4)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                digits = str(line).encode()
                self.assertEqual(self.sent(), bytes(c | 0x80 for c in b" IN " + digits))
                self.assertEqual((r.a, r.x, r.y), (digits[-1], 0x00, len(digits)))
                self.assertEqual(r.p & 0xC3, 0x03, "C and Z set, N clear")

    def test_ed19_on_the_power_on_zero_page(self):
        # answer 1: CURLIN $00FF, TEMPPT $00, $F1 $FF, $F3 $FF: ' IN 255' with
        # every character sent as $FF; returns A $7F X $00 Y $03 P $37.
        m = self.m
        self.hook()
        m.poke(0x75, [0xFF, 0x00])
        m.poke(0x52, [0x00])
        m.poke(0xF1, [0xFF])
        m.poke(0xF3, [0xFF])
        r = self.call("BAS_ED19", y=0x0E, max_cycles=3_000_000)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(self.sent(), bytes([0xFF] * 7), "spaces too: $A0 is past $A0")
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x7F, 0x00, 0x03, 0x03))

    def test_ed19_with_the_descriptor_stack_full(self):
        # answer 1: TEMPPT $5E: ?FORMULA TOO COMPLEX ERROR, no return.
        m = self.m
        m.poke(0xF1, [0x01])
        m.poke(0xF3, [0x00])
        m.poke(0x52, [0x5E])
        self.error(self.call("BAS_ED19"), "FORMULA TOO COMPLEX")

    def test_ed2e_prints_the_fac(self):
        # answer 1: the FAC as PRINT prints a number, no spaces, no return;
        # A = the last character, X $00, Y = the count, P $37.
        m = self.m
        m.poke(0xF1, [0x01])
        m.poke(0xF3, [0x00])
        for v, text in ((0, "0"), (1, "1"), (-1, "-1"), (0.5, ".5"), (1234.5, "1234.5"),
                        (1e10, "1E+10"), (1.5e-5, "1.5E-05"), (123456789, "123456789"),
                        (1 / 3, ".333333333"), (65535, "65535"), (-0.25, "-.25")):
            with self.subTest(v=v):
                self.hook()
                m.poke(0x9D, fac(v))
                r = self.call("BAS_ED2E", a=0x12, x=0x34, y=0x56)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.sent(), bytes(c | 0x80 for c in text.encode()))
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (ord(text[-1]), 0x00, len(text), 0x03))

    def test_vtab_entries_return_basl_and_keep_c(self):
        # answer 3: $FC24 takes the row in A (bits 0-4), $FC22 from CV; BASL :=
        # the row's address + WNDLFT, A = BASL low; X, Y and CV unchanged.
        # C, D and I unchanged.  With $C015's byte $00, as in every title's
        # call, Z is set and N and V clear (open.differences.001 answer 3)
        m = self.m
        m.bus.kbd_latch = 0x00
        rows = {0: 0x400, 1: 0x480, 7: 0x780, 8: 0x428, 12: 0x628, 23: 0x7D0, 24: 0x478, 31: 0x7F8,
                0x80: 0x400, 0xFF: 0x7F8}
        for left in (0, 5, 40):
            for row, base in rows.items():
                if left and row in (24, 31, 0xFF):
                    continue
                for p in (0x24, 0x25, 0xE5, 0xE0):          # D clear: never measured set
                    for entry in ("VTABZ", "VTAB"):
                        with self.subTest(left=left, row=row, p=p, entry=entry):
                            m.poke(0x20, [left])
                            m.poke(0x25, [row if entry == "VTAB" else 3])
                            r = self.call(entry, a=row if entry == "VTABZ" else 0x5A, x=0x07, y=0x99, p=p)
                            want = base + left
                            self.assertEqual(word(m, 0x28), want)
                            self.assertEqual((r.a, r.x, r.y), (want & 0xFF, 0x07, 0x99))
                            self.assertEqual(r.p & 0xCF, (p & 0x0D) | 0x02, "Z set, N V clear, C D I kept")

    def c015(self, byte):
        """$C015 reads `byte`: bit 7 is INTCXROM, bits 0-6 the keyboard latch's."""
        self.m.bus.kbd_latch = byte & 0x7F
        self.m.bus.kbd_strobe = False
        self.m.bus.sw.intcxrom = bool(byte & 0x80)

    def test_vtab_flags_follow_the_c015_byte_and_y(self):
        # open.differences.001 answer 3: N and V are bits 7 and 6 of the
        # byte read at $C015; Z is set exactly when that byte AND Y is zero
        # (Y returned unchanged).  TABV the same.  Not the row, WNDLFT, A,
        # X or P: basic.corpus.014's A $0A calls had Y $06, its A $0B ones $00
        m = self.m
        for byte in (0x00, 0x01, 0x02, 0x04, 0x06, 0x08, 0x0D, 0x40, 0x7F):
            for y in (0x00, 0x01, 0x02, 0x04, 0x06, 0x0D, 0xFF):
                for entry in ("VTABZ", "VTAB", "TABV"):
                    with self.subTest(byte=f"{byte:02X}", y=f"{y:02X}", entry=entry):
                        self.c015(byte)
                        m.poke(0x25, [3])
                        r = self.call(entry, a=0x0A, x=0x07, y=y, p=0x25)
                        z = 0x02 if not byte & y else 0x00
                        self.assertEqual(r.y, y)
                        self.assertEqual(r.p & 0xC3, (byte & 0xC0) | z | 0x01, "N V from the byte, Z its AND with Y, C kept")

    def test_cout1_carriage_return_takes_v_from_the_c015_byte(self):
        # answer 3: COUT1 printing a carriage return: V is bit 6 of the
        # byte; N and Z are as Y gives them, whatever the byte
        m = self.m
        for byte in (0x00, 0x40, 0x80, 0xFF):
            for y, nz in ((0x00, 0x02), (0xFF, 0x80)):
                with self.subTest(byte=f"{byte:02X}", y=y):
                    self.c015(byte)
                    m.poke(0x25, [5])
                    r = self.call("COUT1", a=0x8D, y=y)
                    self.assertEqual(r.p & 0xC2, (byte & 0x40) | nz)

    def test_window_entries_take_n_and_v_from_the_c015_byte_z_set(self):
        # answer 3: HOME, CLREOP, INIT and SETTXT: N and V bits 7 and 6 of
        # the byte, Z set whatever bits the Y they return ($00 for HOME and
        # CLREOP, $07 for INIT and SETTXT) shares with it
        m = self.m
        for byte in (0x00, 0x0D, 0x40, 0x7F):
            for entry, y_out in (("HOME", 0x00), ("CLREOP", 0x00), ("INIT", 0x07), ("SETTXT", 0x07)):
                for y in (0x00, 0xFF):
                    with self.subTest(byte=f"{byte:02X}", entry=entry, y=y):
                        self.c015(byte)
                        r = self.call(entry, a=0x00, x=y, y=y, p=0x24)
                        self.assertEqual((r.y, r.p & 0xC2), (y_out, (byte & 0xC0) | 0x02))


class TestCorpus019(Entries):
    """Monitor addresses the corpus calls (basic.corpus.019)."""

    A1L, A2L = 0x3C, 0x3E

    def window(self, left=0, width=40, row=5, ch=0, bottom=24):
        m = self.m
        m.poke(0x20, [left, width, 0, bottom, ch, row])    # WNDLFT WNDWDTH WNDTOP WNDBTM CH CV
        base = 0x400 + (row & 7) * 0x80 + (row >> 3) * 0x28 + left
        m.poke(0x28, [base & 0xFF, base >> 8])
        return base

    @openii_only("the titles use nothing $F893 returns (answer 3); that it changes nothing is OpenII's")
    def test_f893_returns(self):
        # answer 3: the titles use nothing it returns; OpenII's returns at
        # once and changes nothing
        m = self.m
        before = bytes(m.peek(0x0000, 0x100)) + bytes(m.peek(0x0400, 0x400))
        r = self.call("MON_F893", a=0x12, x=0x60, y=0xFF, p=0xB4, sp=0xFB)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x12, 0x60, 0xFF, 0xB4))
        self.assertEqual(bytes(m.peek(0x0000, 0x100)) + bytes(m.peek(0x0400, 0x400)), before)
        self.assertLess(r.cycles, 20)

    def test_fcba_compares_a1_with_a2_and_steps_a1(self):
        # answer 5: C := A1 >= A2 before the step; A = the high bytes'
        # difference less the borrow, V its overflow; N and Z from the last
        # byte incremented; X, Y kept; $3C, and $3D on a wrap; 32 or 36 cycles
        m = self.m
        for a1, a2, a, p, after in ((0x1000, 0x2000, 0xF0, 0x34, 0x1001), (0x2000, 0x1000, 0x10, 0x35, 0x2001),
                                    (0x1234, 0x1234, 0x00, 0x35, 0x1235), (0x10FF, 0x2000, 0xF0, 0x34, 0x1100),
                                    (0x12FF, 0x12FF, 0x00, 0x35, 0x1300), (0x1080, 0x1000, 0x00, 0xB5, 0x1081),
                                    (0x1000, 0x1001, 0xFF, 0x34, 0x1001), (0x7F00, 0xFF00, 0x80, 0x74, 0x7F01),
                                    (0xFF00, 0x7F00, 0x80, 0x35, 0xFF01), (0x0000, 0xFFFF, 0x00, 0x34, 0x0001),
                                    (0xFFFF, 0xFFFF, 0x00, 0x37, 0x0000), (0xFFFF, 0x0000, 0xFF, 0x37, 0x0000),
                                    (0x7FCE, 0x7FFF, 0xFF, 0xB4, 0x7FCF), (0x8FFF, 0x8FFF, 0x00, 0xB5, 0x9000),
                                    (0x26FD, 0x26FD, 0x00, 0xB5, 0x26FE), (0x271C, 0x26FD, 0x00, 0x35, 0x271D)):
            for entry_p in (0x24, 0xE7):
                with self.subTest(a1=a1, a2=a2, p=entry_p):
                    m.poke(self.A1L, [a1 & 0xFF, a1 >> 8, a2 & 0xFF, a2 >> 8])
                    zp = bytes(m.peek(0x00, 0x100))
                    r = self.call("MON_FCBA", a=0x26, x=0x08, y=0x04, p=entry_p)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x08, 0x04, p))
                    self.assertEqual((word(m, self.A1L), word(m, self.A2L)), (after, a2))
                    self.assertEqual({i for i, (o, n) in enumerate(zip(zp, m.peek(0x00, 0x100))) if o != n}
                                     - {0x3C, 0x3D}, set())
                    self.assertEqual(r.cycles, 36 if a1 & 0xFF == 0xFF else 32)

    def test_fdf6_prints_a_as_given(self):
        # answer 6: COUT1 without the INVFLG mask.  A, X and Y come back as
        # given, Y is saved at $35, CH moves on; N and Z are Y's and C is clear
        # after an ordinary character, whatever the flags were
        m = self.m
        m.poke(0x32, [0x3F])
        for a in (0xC1, 0x41, 0x01, 0x20, 0xA0, 0xE1, 0xFF):
            for entry_p in (0x24, 0xE7):
                with self.subTest(a=a, p=entry_p):
                    base = self.window(row=3, ch=7)
                    r = self.call("MON_FDF6", a=a, x=0x12, y=0x21, p=entry_p)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((m.peek(base + 7)[0], m.peek(0x24)[0], m.peek(0x35)[0]), (a, 8, 0x21))
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x12, 0x21, 0x34))
        base = self.window(row=3, ch=7)
        self.call("COUT1", a=0xC1, x=0x12, y=0x21)          # $FDF0 masks: $01
        self.assertEqual(m.peek(base + 7)[0], 0x01)
        base = self.window(row=3, ch=39)                    # the last column wraps
        self.call("MON_FDF6", a=0xDB, y=0x21)
        self.assertEqual((m.peek(base + 39)[0], m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)), (0xDB, 0, 4, 0x0600))

    def test_fdf6_controls_act_as_in_cout1(self):
        # answer 6: $8D, $8A, $88 and $87 act and $9B prints nothing; C is set
        # after a backspace, the bell or a scroll and clear after a return
        m = self.m
        screen = lambda: bytes(m.peek(0x0400, 0x400))
        self.window(row=1, ch=0x12)
        before = screen()
        r = self.call("MON_FDF6", a=0x8D, x=0xFF, y=0xFF, p=0xB5)      # davids_midnight_magic's first
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x8D, 0xFF, 0xFF, 0xB4))
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28), m.peek(0x35)[0]), (0, 2, 0x0500, 0xFF))
        self.assertEqual(screen(), before)
        self.window(row=4, ch=9)
        r = self.call("MON_FDF6", a=0x8A, x=0x12, y=0x21)
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28), r.p | 0x10), (9, 5, 0x0680, 0x34))
        self.window(row=4, ch=9)
        r = self.call("MON_FDF6", a=0x88, x=0x12, y=0x21)
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], r.a, r.x, r.y, r.p | 0x10), (8, 4, 0x88, 0x12, 0x21, 0x35))
        self.window(row=4, ch=9)
        before = screen()
        r = self.call("MON_FDF6", a=0x9B, x=0x12, y=0x21)
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], screen()), (9, 4, before))
        m.bus.events.clear()
        r = self.call("MON_FDF6", a=0x87, x=0x12, y=0x21)
        self.assertEqual(len([e for e in m.bus.events if e.addr == 0xC030]), 192)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10, screen()), (0x87, 0x12, 0x21, 0x35, before))

    def test_a_return_that_scrolls_comes_back_with_carry_set(self):
        # answer 6 ($35 after a scroll), and basic.corpus.018 answer 4: a
        # title's $FDF0 with a return, A=$8D X=$40 Y=$01, comes back P=$35
        m = self.m
        for entry in ("COUT1", "MON_FDF6"):
            with self.subTest(entry=entry):
                self.window(row=23, ch=5)
                m.poke(0x0400, [0xC1] * 40)
                m.poke(0x0480, [0xC2] * 40)
                r = self.call(entry, a=0x8D, x=0x40, y=0x01, p=0x35)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x8D, 0x40, 0x01, 0x35))
                self.assertEqual((m.peek(0x0400)[0], m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)),
                                 (0xC2, 0, 23, 0x07D0))
                self.window(row=22, ch=5)                   # no scroll: carry clear
                r = self.call(entry, a=0x8D, x=0x40, y=0x01, p=0x35)
                self.assertEqual((r.p | 0x10, m.peek(0x25)[0]), (0x34, 23))

    def test_a_line_feed_below_the_window_scrolls_it_and_stays(self):
        # monitor.lf.002 answer 2: with the cursor already past the window's
        # bottom (POKE 35,20 on row 23) the window scrolls, CV is left and
        # BASL is on CV's row (TestLf002 has the lab's cases)
        m = self.m
        self.window(row=23, ch=5, bottom=20)
        m.poke(0x0400, [0xC1] * 40)
        m.poke(0x0480, [0xC2] * 40)
        m.poke(0x07D0, [0xC3] * 40)
        r = self.call("COUT1", a=0x8D, x=0x40, y=0x01)
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)), (0, 23, 0x07D0))
        self.assertEqual((m.peek(0x0400)[0], m.peek(0x05D0)[0], m.peek(0x07D0)[0]), (0xC2, 0xA0, 0xC3))
        self.assertEqual(r.p & 0x01, 0x01)



class TestCorpus018(Entries):
    """BASIC addresses the corpus calls (basic.corpus.018 answers 1, 2, 4, 6
    and 7; basic.corpus.006 answer 1 for $F605 and $F661).  The lab's P
    values have bit 4 set; the cycles are from its JSR to the return."""

    MINUS = bytes([0xC9])
    OLDLIN, OLDTEXT = 0x77, 0x79

    def test_d998_adds_y_to_txtptr(self):
        # answer 1: (TXTPTR, Y: TXTPTR after, A, P); 25 cycles, 29 on a carry
        m = self.m
        for tp, y, after, a, p in ((0x0909, 0x03, 0x090C, 0x0C, 0x34), (0x0909, 0x00, 0x0909, 0x09, 0x34),
                                   (0x0909, 0x80, 0x0989, 0x89, 0xB4), (0x0909, 0xFF, 0x0A08, 0x08, 0x35),
                                   (0x10FE, 0x03, 0x1101, 0x01, 0x35), (0x10FF, 0x01, 0x1100, 0x00, 0x35),
                                   (0x12F0, 0x10, 0x1300, 0x00, 0x35), (0x1000, 0x00, 0x1000, 0x00, 0x36),
                                   (0x1270, 0x20, 0x1290, 0x90, 0xF4), (0xFFFE, 0x05, 0x0003, 0x03, 0x37)):
            for p_in in (0x34, 0xF7):               # the flags on entry are not used: the carry is not added
                with self.subTest(tp=tp, y=y, p_in=p_in):
                    m.poke(TXTPTR, [tp & 0xFF, tp >> 8])
                    zp = bytes(m.peek(0, 0x100))
                    r = self.call("BAS_D998", a=0x22, x=0x12, y=y, p=p_in)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(word(m, TXTPTR), after)
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x12, y, p))
                    self.assertEqual(r.cycles, 29 if p & 0x01 else 25)
                    changed = {i for i, (b, c) in enumerate(zip(zp, m.peek(0, 0x100))) if b != c}
                    self.assertLessEqual(changed, {0xB8, 0xB9})

    def test_d995_moves_txtptr_to_the_statements_end(self):
        # answer 7: a colon outside quotes or the line's end; Y = the bytes
        # passed, A = TXTPTR's new low byte, X $3A, or $00 inside an open
        # quote; $0D-$0E are working bytes
        m = self.m
        fifty = b"1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20"
        self.assertEqual(len(fifty), 50)
        for text, n, x, cycles in ((b"ABC:DEF", 3, 0x3A, 133), (b"ABC", 3, 0x3A, None),
                                   (b'A"B:C"D:E', 7, 0x3A, None), (b":X", 0, 0x3A, None),
                                   (b"", 0, 0x3A, 71), (b'AB"C:D', 6, 0x00, None),
                                   (b'"":""":Q', 2, 0x3A, None), (fifty + b":", 50, 0x3A, 1026),
                                   (b"A" + bytes([0xBA]) + b"B:", 3, 0x3A, None)):   # a token is a byte like another
            with self.subTest(text=text):
                self.text(text)
                zp = bytes(m.peek(0, 0x100))
                r = self.call("BAS_D995", a=0x00, x=0x02, y=0x02, p=0x37)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(m, TXTPTR), TXT + n)
                self.assertEqual((r.a, r.x, r.y), ((TXT + n) & 0xFF, x, n))
                self.assertEqual(list(m.peek(0x0D, 2)), [0x00, 0x3A] if x else [0x3A, 0x00])
                changed = {i for i, (b, c) in enumerate(zip(zp, m.peek(0, 0x100))) if b != c}
                self.assertLessEqual(changed, {0x0D, 0x0E, 0xB8, 0xB9})
                if cycles:
                    self.assertEqual(r.cycles, cycles)

    def test_d995_as_video_vegas_enters_it(self):
        # answer 7: TXTPTR $0957 to $0979, A=$79 X=$3A Y=$22 P=$34
        m = self.m
        m.poke(0x0957, list(b"X" * 0x22 + b":"))
        m.poke(TXTPTR, [0x57, 0x09])
        r = self.call("BAS_D995", a=0x00, x=0x02, y=0x02, p=0x37)
        self.assertEqual((word(m, TXTPTR), r.a, r.x, r.y, r.p | 0x10), (0x0979, 0x79, 0x3A, 0x22, 0x34))

    def line(self, entry, x, keys):
        m = self.m
        m.poke(0x0200, [0xEE] * 16)
        m.bus.type_keys(keys)
        self.row = m.peek(0x25)[0]
        r = self.call(entry, a=0x17, x=x, y=0x09, p=0x36)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0xFF, 0x01, 0x34))
        return r

    def test_d52e_reads_a_line_with_the_prompt_in_x(self):
        # answer 2: X is stored in $33 and shown; the line goes to $0200
        # with bit 7 clear and $00 for the return
        m = self.m
        for x, keys, shown in ((0xBF, b"HELLO", "?HELLO"), (0xDD, b'A1,B2 "C"', ']A1,B2 "C"'),
                               (0x80, b"HI", "HI"), (0xBF, b"", "?"), (0xC1, b"Z", "AZ")):
            with self.subTest(x=x, keys=keys):
                self.setUp()
                m = self.m
                self.s.type("HOME")
                self.line("BAS_D52E", x, keys + b"\r")
                self.assertEqual(m.peek(0x33)[0], x)
                self.assertEqual(bytes(m.peek(0x0200, len(keys) + 1)), keys + b"\x00")
                self.assertEqual(self.s.screen()[self.row][1:], shown, "after HOME's own ]")

    def test_d52e_prompt_zero_is_an_inverse_at_sign(self):
        m = self.m
        self.s.type("HOME")
        col = m.peek(0x24)[0]
        base = word(m, 0x28)
        self.line("BAS_D52E", 0x00, b"Z\r")
        self.assertEqual(list(m.peek(base + col, 2)), [0x00, 0xDA], "the prompt, then the Z typed")

    def test_d52c_is_d52e_with_no_prompt(self):
        m = self.m
        self.s.type("HOME")
        self.line("BAS_D52C", 0xBF, b"HI\r")
        self.assertEqual(m.peek(0x33)[0], 0x80)
        self.assertEqual(bytes(m.peek(0x0200, 3)), b"HI\x00")
        self.assertEqual(self.s.screen()[self.row][1:], "HI")

    def test_input_with_its_own_prompt_still_reads_a_line(self):
        # INPUT "..."; reads through the same line reader, past its prompt
        s = self.s
        s.type('10 INPUT "NAME ";A$: PRINT "<";A$;">"')
        s.m.bus.type_keys(b"RUN\rBOB\r")
        r = s.m.run(30_000_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        text = "\n".join(s.screen())
        self.assertIn("NAME BOB", text)
        self.assertIn("<BOB>", text)
        self.assertNotIn("?", text)

    def test_a_long_line_is_cut_at_239_characters(self):
        m = self.m
        m.bus.type_keys(b"A" * 250 + b"\r")
        r = self.call("BAS_D52C", max_cycles=30_000_000)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        line = bytes(m.peek(0x0200, 0x100))
        self.assertEqual(line.index(0), 0xEF)
        self.assertEqual(line[:0xEF], b"A" * 0xEF)

    def test_d898_continues_from_the_saved_place(self):
        # answer 7: TXTPTR := OLDTEXT, CURLIN := OLDLIN; A, Y = OLDLIN, X $D2,
        # N and Z from Y, C kept; 41 cycles
        m = self.m
        for oldtext, oldlin, p_in, p in ((0x41CF, 0x003C, 0xB5, 0x37), (0x41CF, 0x003C, 0x36, 0x36),
                                         (0x0850, 0xFDE8, 0x24, 0xB4), (0x0100, 0x0000, 0x25, 0x37)):
            with self.subTest(oldtext=oldtext, oldlin=oldlin, p_in=p_in):
                m.poke(self.OLDTEXT, [oldtext & 0xFF, oldtext >> 8])
                m.poke(self.OLDLIN, [oldlin & 0xFF, oldlin >> 8])
                m.poke(CURLIN, [0x3C, 0xFF])
                r = self.call("BAS_D898", a=0xC6, x=0x04, y=0x00, p=p_in)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((word(m, TXTPTR), word(m, CURLIN)), (oldtext, oldlin))
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (oldlin & 0xFF, 0xD2, oldlin >> 8, p))
                self.assertEqual(r.cycles, 41)

    def test_d898_with_nothing_to_continue(self):
        for oldtext in (0x00CF, 0x0000):
            with self.subTest(oldtext=oldtext):
                self.setUp()
                self.m.poke(self.OLDTEXT, [oldtext & 0xFF, oldtext >> 8])
                self.error(self.call("BAS_D898"), "?CAN'T CONTINUE ERROR")

    def test_cont_still_refuses_what_follows_it(self):
        # CONT's own entry returns at once when something follows the word
        s = self.s
        s.type("10 PRINT 1: STOP: PRINT 2")
        s.type("RUN")
        self.assertEqual(s.out("CONT")[-1], "2")
        s.type("RUN")
        self.assertIn("?SYNTAX ERROR", s.out("CONT 5"))

    def test_dec9_is_the_syntax_error(self):
        # answer 7: never returns, whatever the registers
        self.error(self.call("BAS_DEC9", a=0x12, x=0x34, y=0x56, p=0xF7), "?SYNTAX ERROR")
        self.assertNotIn(" IN ", "\n".join(self.s.screen()))

    def test_dec9_from_a_program_names_the_line(self):
        s = self.s
        self.assertEqual(0xDEC9, 57033)
        s.type("20 CALL 57033")
        self.assertIn("?SYNTAX ERROR IN 20", s.out("RUN"))

    def test_dec9_goes_to_the_onerr_line(self):
        s = self.s
        s.type("10 ONERR GOTO 100")
        s.type("20 CALL 57033")
        s.type("30 END")
        s.type("100 PRINT PEEK(222); PEEK(218) + 256 * PEEK(219)")
        self.assertEqual(s.out("RUN"), ["1620"], "error 16 on line 20")

    def test_df5d_zeroes_the_fac(self):
        # answer 7: A = X = Y = 0, P $37, the FAC $9D-$A2 and VALTYP zero,
        # whatever came in; nothing else in zero page but the FAC's rounding
        # byte $AC, which is written with $00 (basic.corpus.021 answer 1)
        m = self.m
        for a, x, y, p, f in ((0xFF, 0x8D, 0x00, 0xB5, [0x8F, 0xFF, 0xFF, 0x00, 0x00, 0xFF]),
                              (0x01, 0x00, 0x00, 0x34, [0x8A, 0x00, 0x00, 0x00, 0x01, 0x00]),
                              (0x80, 0x8D, 0xFF, 0x76, fac(-1.0)), (0x05, 0x00, 0x03, 0x35, fac(0.0))):
            with self.subTest(a=a, p=p):
                m.poke(0x9D, f)
                m.poke(VALTYP, 0xFF)
                zp = bytes(m.peek(0, 0x100))
                r = self.call("BAS_DF5D", a=a, x=x, y=y, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0x00, 0x00, 0x37))
                self.assertEqual(list(m.peek(0x9D, 6)) + [m.peek(VALTYP)[0]], [0] * 7)
                changed = {i for i, (b, c) in enumerate(zip(zp, m.peek(0, 0x100))) if b != c}
                self.assertLessEqual(changed, {VALTYP, 0xAC} | set(range(0x9D, 0xA3)))
                self.assertLessEqual(r.cycles, 244)

    def test_e74c_is_a_comma_and_a_byte(self):
        # answer 7: X = the value (also in the FAC), Y $00, A = the next
        # character with CHRGOT's flags, TXTPTR on it
        m = self.m
        for text, x, a, p, at in ((b",5", 0x05, 0x00, 0x37, 2), (b",255", 0xFF, 0x00, 0x37, 4),
                                  (b", 7,8", 0x07, 0x2C, 0x35, 3), (b",9:", 0x09, 0x3A, 0x37, 2),
                                  (b",3.7X", 0x03, 0x58, 0x35, 4)):
            with self.subTest(text=text):
                self.text(text)
                r = self.call("BAS_E74C", a=0x97, x=0x9D, y=0x1D, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, x, 0x00, p))
                self.assertEqual(word(m, TXTPTR), TXT + at)
                self.assertEqual(list(m.peek(0xA0, 2)), [0x00, x], "the value, as CONINT leaves the FAC")

    def test_e74c_reads_a_variable(self):
        self.s.type("A = 200")
        self.text(b",A")
        r = self.call("BAS_E74C")
        self.assertEqual((r.outcome, r.x, r.y), (RETURNED, 0xC8, 0x00))

    def test_e74c_costs_the_comma_over_e6f8(self):
        # answer 7: ',5' takes 1,487 cycles and $E6F8 on '5' 1,438, with the
        # same registers: 49 for the comma
        self.text(b",5")
        with_comma = self.call("BAS_E74C", a=0x97, x=0x9D, y=0x1D, p=0x34)
        self.text(b"5")
        without = self.call("BAS_E6F8", a=0x97, x=0x9D, y=0x1D, p=0x34)
        self.assertEqual((with_comma.a, with_comma.x, with_comma.y, with_comma.p),
                         (without.a, without.x, without.y, without.p))
        self.assertEqual(with_comma.cycles - without.cycles, 1487 - 1438)

    def test_e74c_errors(self):
        for text, error in ((b"5", "?SYNTAX ERROR"), (b" ,5", "?SYNTAX ERROR"), (b",", "?SYNTAX ERROR"),
                            (b",256", "?ILLEGAL QUANTITY ERROR"), (b"," + self.MINUS + b"1", "?ILLEGAL QUANTITY ERROR"),
                            (b',"A"', "?TYPE MISMATCH ERROR")):
            with self.subTest(text=text):
                self.setUp()
                self.text(text)
                self.error(self.call("BAS_E74C"), error)

    def test_e7aa_is_arg_minus_fac(self):
        # answer 2: (ARG, FAC: result; A X Y P; cycles).  The registers are
        # by-products; OpenII's come out the same.  The cycles are within
        # one or two of the lab's (a branch across a page costs one)
        m = self.m
        tenth, three_tenths = [0x7D, 0xCC, 0xCC, 0xCC, 0xCD, 0x00], [0x7F, 0x99, 0x99, 0x99, 0x9A, 0x00]
        for arg, f, want, a, x, y, p, cycles in (
                (fac(32.0), fac(31.0), fac(1.0), 0x81, 0x04, 0x00, 0xB4, 386),
                (fac(5.0), fac(3.0), fac(2.0), 0x82, 0x40, 0x00, 0xB4, 266),
                (fac(3.0), fac(5.0), fac(-2.0), 0x82, 0x40, 0x00, 0xB4, 248),
                (fac(5.0), fac(5.0), fac(0.0), 0x00, 0x00, 0x00, 0x37, 296),
                (fac(-1.0), fac(-1.0), fac(0.0), 0x00, 0x00, 0x00, 0x37, 296),
                (fac(0.0), fac(3.0), fac(-3.0), 0x00, 0xA5, 0x00, 0x36, 51),
                (fac(5.0), fac(0.0), fac(5.0), 0x83, 0x00, 0x77, 0x36, 112),
                (fac(-5.0), fac(3.0), fac(-8.0), 0x00, 0x9D, 0x00, 0x36, 221),
                (fac(5.0), fac(-3.0), fac(8.0), 0x00, 0x9D, 0x00, 0x36, 221),
                (fac(0.0), fac(0.0), fac(0.0), 0x00, 0x00, 0x77, 0x36, 112),
                (tenth, three_tenths, [0x7E, 0xCC, 0xCC, 0xCC, 0xCD, 0xFF], 0x7E, 0x66, 0x00, 0x34, 295)):
            for a_in, x_in, p_in in ((0x85, 0x86, 0x34), (0x00, 0xFF, 0x35)):
                with self.subTest(arg=arg, f=f, a_in=a_in):
                    m.poke(0xA5, arg)
                    m.poke(0x9D, f)
                    m.poke(0xAC, 0x00)
                    r = self.call("BAS_E7AA", a=a_in, x=x_in, y=0x77, p=p_in)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    got = list(m.peek(0x9D, 6))
                    if want[0] == 0:
                        self.assertEqual(got[0], 0x00, "zero is a zero exponent")
                    else:
                        self.assertEqual(got, want)
                    if p_in == 0x34:
                        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, x, y, p))
                        self.assertAlmostEqual(r.cycles, cycles, delta=2)

    def test_e7aa_keeps_v_and_c_when_an_operand_is_zero(self):
        # answer 2: P $77 instead of $36 when entered with $67
        m = self.m
        m.poke(0xA5, fac(5.0))
        m.poke(0x9D, fac(0.0))
        r = self.call("BAS_E7AA", a=0x85, x=0x86, y=0x00, p=0x67)
        self.assertEqual(r.p | 0x10, 0x77)

    def test_e7aa_overflow(self):
        m = self.m
        m.poke(0xA5, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00])
        m.poke(0x9D, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF])
        self.error(self.call("BAS_E7AA"), "?OVERFLOW ERROR")

    def test_efae_registers(self):
        # answer 6: positive: X $C9, Y $00, A = the FAC's first byte; zero:
        # the seed unchanged, A = X = Y = 0, P $36, 119 cycles; negative:
        # X $C9, Y $00, P $34.  (The seed's own bytes are not in the answer,
        # and the time of the other two cases follows the seed.)
        m = self.m
        for f in (1.0, 12345.5, 1e-5):
            with self.subTest(f=f):
                m.poke(0x9D, fac(f))
                r = self.call("BAS_EFAE", a=0x81, x=0x00, y=0x08, p=0xB4)
                self.assertEqual((r.outcome, r.x, r.y, r.a), (RETURNED, 0xC9, 0x00, m.peek(0x9D)[0]))
        seed = bytes(m.peek(0xC9, 5))
        m.poke(0x9D, fac(0.0))
        r = self.call("BAS_EFAE", a=0x81, x=0x55, y=0x08, p=0xB4)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10, r.cycles), (0x00, 0x00, 0x00, 0x36, 119))
        self.assertEqual(bytes(m.peek(0xC9, 5)), seed)
        for f in (-1.0, -2.0):
            with self.subTest(f=f):
                m.poke(0x9D, fac(f))
                r = self.call("BAS_EFAE", a=0x81, x=0x00, y=0x08, p=0xB5)
                self.assertEqual((r.outcome, r.x, r.y, r.p | 0x10), (RETURNED, 0xC9, 0x00, 0x34))

    def test_f5cb_reads_the_position_from_the_cursor(self):
        # answer 4: ($26-$27, $E5, $30: x, y); A = x's low byte, Y kept, P $34,
        # $36 when x's low byte is 0, $35 from 256 up; nothing else written
        m = self.m
        for base, col, mask, x, y in ((0x2000, 0, 0x81, 0, 0), (0x2000, 0, 0x82, 1, 0), (0x2000, 0, 0xC0, 6, 0),
                                      (0x2000, 1, 0x81, 7, 0), (0x2000, 39, 0xC0, 279, 0), (0x2400, 0, 0x81, 0, 1),
                                      (0x2080, 0, 0x81, 0, 8), (0x2028, 0, 0x81, 0, 64), (0x3228, 14, 0x84, 100, 100),
                                      (0x3FD0, 39, 0xC0, 279, 191), (0x5FD0, 39, 0xC0, 279, 191),
                                      (0x5D00, 3, 0x82, 22, 23), (0x4180, 0, 0x84, 2, 24), (0x2000, 5, 0x80, 35, 0)):
            for hpag in (0x20, 0x40):               # $E6 is not used
                with self.subTest(base=base, col=col, mask=mask, hpag=hpag):
                    m.poke(0x26, [base & 0xFF, base >> 8])
                    m.poke(0xE5, col)
                    m.poke(0x30, mask)
                    m.poke(0xE0, [0xAA, 0xAA, 0xAA])
                    m.poke(0xE6, hpag)
                    zp = bytes(m.peek(0, 0x100))
                    r = self.call("BAS_F5CB", a=0xF5, x=0x9D, y=0xCB, p=0xB4)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((word(m, 0xE0), m.peek(0xE2)[0]), (x, y))
                    p = 0x35 if x > 255 else 0x36 if x & 0xFF == 0 else 0x34
                    self.assertEqual((r.a, r.y, r.p | 0x10), (x & 0xFF, 0xCB, p))
                    changed = {i for i, (b, c) in enumerate(zip(zp, m.peek(0, 0x100))) if b != c}
                    self.assertLessEqual(changed, {0xE0, 0xE1, 0xE2})
                    self.assertLessEqual(r.cycles, 150, "the reference: 92 to 138")

    # Shapes of our own.  SQUARE: two plotted steps right, down, left and up,
    # twice each byte, back where it began.  SLIDE: five moves right and
    # five down, nothing plotted.
    SQUARE = [0x2D, 0x2D, 0x36, 0x36, 0x3F, 0x3F, 0x24, 0x24, 0x00]
    SLIDE = [0x09, 0x09, 0x11, 0x12, 0x12, 0x00]
    TABLE, SHAPE = 0x1800, 0x1804

    def hgr(self, shape, scale=1, color=3):
        self.setUp()
        s, m = self.s, self.m
        m.poke(self.TABLE, [1, 0, 4, 0] + shape)
        m.poke(0xE8, [self.TABLE & 0xFF, self.TABLE >> 8])
        for line in ("HGR", f"HCOLOR={color}", f"SCALE={scale}", "ROT=0", "HPLOT 100,100"):
            s.type(line)
        return m

    def page(self):
        return bytes(self.m.peek(0x2000, 0x2000))

    def test_f601_draws_the_shape_at_x_y(self):
        # answer 2: as DRAW, with the shape's address in X, Y and the
        # rotation in A (its low six bits; ROT is not read).  Returns
        # A = X = 0, Y = $E5, Z set; $1A-$1B on the closing $00; $E0-$E2 kept
        end = self.SHAPE + len(self.SQUARE) - 1
        for rot, scale, color in ((0, 1, 3), (16, 1, 3), (8, 3, 5), (0x40, 1, 3), (0x50, 1, 3), (32, 2, 3)):
            with self.subTest(rot=rot, scale=scale, color=color):
                m = self.hgr(self.SQUARE, scale, color)
                self.s.type(f"ROT={rot & 0x3F}")
                self.s.type("DRAW 1")
                want = self.page()
                self.assertGreater(sum(want), 0)
                m = self.hgr(self.SQUARE, scale, color)
                m.poke(0xF9, 0x25)
                r = self.call("BAS_F601", a=rot, x=self.SHAPE & 0xFF, y=self.SHAPE >> 8, p=0xF5)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.page(), want)
                self.assertEqual((r.a, r.x, r.y, r.p & 0x82), (0x00, 0x00, m.peek(0xE5)[0], 0x02))
                self.assertEqual((word(m, 0x1A), list(m.peek(0xE0, 3))), (end, [100, 0, 100]))

    def test_rotations_differ(self):
        # the comparison above means something: a quarter turn is another picture
        pages = []
        for rot in (0, 16):
            self.hgr(self.SQUARE)
            self.call("BAS_F601", a=rot, x=self.SHAPE & 0xFF, y=self.SHAPE >> 8)
            pages.append(self.page())
        self.assertNotEqual(*pages)

    def test_f605_draws_the_shape_at_1a(self):
        # basic.corpus.006 answer 1: A = the rotation; ROT not read, X not used
        for rot, scale in ((0, 1), (16, 1), (8, 3)):
            with self.subTest(rot=rot, scale=scale):
                m = self.hgr(self.SQUARE, scale)
                self.s.type(f"ROT={rot}")
                self.s.type("DRAW 1 AT 100,100")
                want = self.page()
                m = self.hgr(self.SQUARE, scale)
                m.poke(0xF9, 0x25)
                m.poke(0x1A, [self.SHAPE & 0xFF, self.SHAPE >> 8])
                r = self.call("BAS_F605", a=rot, x=0x77, y=0x66)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.page(), want)
                self.assertEqual((r.a, r.x), (0x00, 0x00))

    def test_f661_is_xdraw_of_the_shape_at_1a(self):
        # basic.corpus.006 answer 1: identical to the XDRAW statement; over a
        # DRAW of the same shape it leaves the page as before
        for rot, scale in ((0, 1), (16, 1), (8, 3)):
            with self.subTest(rot=rot, scale=scale):
                m = self.hgr(self.SQUARE, scale)
                self.s.type("HCOLOR=0")
                self.s.type("HPLOT 100,100")            # an empty page, the position kept
                empty = self.page()
                self.assertEqual(sum(empty), 0)
                self.s.type(f"ROT={rot}")
                self.s.type("XDRAW 1")
                want = self.page()
                self.assertNotEqual(want, empty)
                self.s.type("XDRAW 1")
                self.assertEqual(self.page(), empty)
                m.poke(0xF9, 0x25)
                for after in (want, empty):
                    m.poke(0x1A, [self.SHAPE & 0xFF, self.SHAPE >> 8])
                    r = self.call("BAS_F661", a=rot, x=0x77, y=0x66)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(self.page(), after)
                    self.assertEqual((r.a, r.x), (0x00, 0x00))

    def test_call_62923_after_draw_gives_where_the_shape_ended(self):
        # answer 4: after HPLOT 100,100 and DRAW, $E0-$E2 still read 100,
        # 100; after CALL 62923 they read the end.  SLIDE ends 5 right and 5
        # down; at SCALE 3, 15 and 15; a quarter turn at SCALE 2: 10 left, 10 down
        for scale, rot, x, y in ((1, 0, 105, 105), (3, 0, 115, 115), (2, 16, 90, 110)):
            with self.subTest(scale=scale, rot=rot):
                m = self.hgr(self.SLIDE, scale)
                self.s.type(f"ROT={rot}")
                self.s.type("DRAW 1")
                self.assertEqual((word(m, 0xE0), m.peek(0xE2)[0]), (100, 100))
                self.s.type("CALL 62923")
                self.assertEqual((word(m, 0xE0), m.peek(0xE2)[0]), (x, y))

    def test_call_62923_after_hplot_changes_nothing(self):
        m = self.hgr(self.SLIDE)
        for line in ("HPLOT 17,33", "HPLOT 20,20 TO 270,150"):
            self.s.type(line)
            before = list(m.peek(0xE0, 3))
            self.s.type("CALL 62923")
            self.assertEqual(list(m.peek(0xE0, 3)), before)


class TestLf002(Entries):
    """A line feed with the cursor on the window's bottom edge or below it
    (monitor.lf.002).  The lab's setup: the window 0/40/0/24 and a blank
    page, then WNDBTM $14, CH $05 and the CV of the case, BASL/BASH left at
    $0400; row r holds the letter 'A' + r in columns 0, 20 and 39."""

    BLANK = bytes([0xA0] * 40)

    def setUp(self):
        super().setUp()
        # Z on return follows $C015's byte AND Y (open.differences.001
        # answer 3).  The lab's Z clear with Y $A5 and with Y $28 says its
        # byte shared bits with both, as $0D does: the keyboard latch's low
        # bits after the Return that ran its code
        self.m.bus.kbd_latch = 0x8D

    @staticmethod
    def base(row):
        return 0x400 + (row & 7) * 0x80 + (row >> 3) * 0x28

    def fill(self, cv, top=0, bottom=0x14):
        m = self.m
        m.poke(0x20, [0, 40, top, bottom, 5, cv])           # WNDLFT WNDWDTH WNDTOP WNDBTM CH CV
        m.poke(0x28, [0x00, 0x04])
        m.poke(0x32, [0xFF])
        for r in range(24):
            row = bytearray(self.BLANK)
            row[0] = row[20] = row[39] = 0xC1 + r
            m.poke(self.base(r), row)
        return self.rows()

    def rows(self):
        return [bytes(self.m.peek(self.base(r), 40)) for r in range(24)]

    def scrolled(self, before, top=0, bottom=0x14):
        """Rows top to bottom-2 take the row below; row bottom-1 is blank."""
        return before[:top] + before[top + 1:bottom] + [self.BLANK] + before[bottom:]

    def changed(self, zp):
        return {i for i, (o, n) in enumerate(zip(zp, self.m.peek(0, 0x100))) if o != n}

    def test_on_the_edge_or_below_it_the_window_scrolls_and_cv_stays(self):
        # answer 1: (CV: BASL/BASH after).  CV as it was, A = BASL, X kept,
        # Y $28, P $35 whatever the flags were; 800 cells written and no
        # screen hole; $2A-$2B end on row 19.  The reference: 15,140 cycles
        m = self.m
        for cv, base in ((0x17, 0x07D0), (0x14, 0x0650), (0x15, 0x06D0), (0x13, 0x05D0), (0x16, 0x0750),
                         (0x18, 0x0478)):
            for p in (0x24, 0xE7):
                with self.subTest(cv=cv, p=p):
                    before = self.fill(cv)
                    page, zp = bytearray(m.peek(0x0400, 0x400)), bytes(m.peek(0, 0x100))
                    for r, row in enumerate(self.scrolled(before)):
                        page[self.base(r) - 0x400:self.base(r) - 0x400 + 40] = row
                    r = self.call("LF", a=0x00, x=0x5A, y=0xA5, p=p)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(bytes(m.peek(0x0400, 0x400)), bytes(page))
                    self.assertEqual((m.peek(0x25)[0], m.peek(0x24)[0], word(m, 0x28), word(m, 0x2A)),
                                     (cv, 5, base, 0x05D0))
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (base & 0xFF, 0x5A, 0x28, 0x35))
                    self.assertLessEqual(self.changed(zp), {0x25, 0x28, 0x29, 0x2A, 0x2B})
                    self.assertLess(r.cycles, 17_000)

    def test_inside_the_window_the_cursor_moves_down(self):
        # answer 1: CV $12 goes to $13 and CV $FF to $00, with no scroll:
        # A = BASL, X and Y kept, P $34; 170 and 169 cycles
        m = self.m
        for cv, after, base, cycles in ((0x12, 0x13, 0x05D0, 170), (0xFF, 0x00, 0x0400, 169)):
            with self.subTest(cv=cv):
                before = self.fill(cv)
                zp = bytes(m.peek(0, 0x100))
                r = self.call("LF", a=0x00, x=0x5A, y=0xA5, p=0x24)
                self.assertEqual(self.rows(), before)
                self.assertEqual((m.peek(0x25)[0], m.peek(0x24)[0], word(m, 0x28)), (after, 5, base))
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (base & 0xFF, 0x5A, 0xA5, 0x34))
                self.assertLessEqual(self.changed(zp), {0x25, 0x28, 0x29})
                self.assertLessEqual(r.cycles, cycles)

    def test_the_scroll_starts_at_the_windows_top(self):
        # answer 1: WNDTOP 5, CV $17: rows 5 to 18 take the row below, row 19
        # is blanked, rows 0 to 4 and 20 to 23 stay.  The reference: 11,394
        before = self.fill(0x17, top=5)
        r = self.call("LF", a=0x00, x=0x5A, y=0xA5)
        self.assertEqual(self.rows(), self.scrolled(before, top=5))
        self.assertEqual(self.rows()[:5] + self.rows()[20:], before[:5] + before[20:])
        self.assertEqual((self.m.peek(0x25)[0], word(self.m, 0x28)), (0x17, 0x07D0))
        self.assertLess(r.cycles, 12_700)

    def test_through_cout1(self):
        # answer 2: $8D and $8A through $FDF0 give answer 1's line feed; $8D
        # puts CH at 0 first.  A, X and Y come back as given, P $B5 after a
        # scroll and $B4 without one; Y is saved at $35
        m = self.m
        for a, ch in ((0x8D, 0), (0x8A, 5)):
            for cv, after, base, scroll in ((0x17, 0x17, 0x07D0, True), (0x14, 0x14, 0x0650, True),
                                            (0x15, 0x15, 0x06D0, True), (0x13, 0x13, 0x05D0, True),
                                            (0x12, 0x13, 0x05D0, False)):
                with self.subTest(a=a, cv=cv):
                    before = self.fill(cv)
                    zp = bytes(m.peek(0, 0x100))
                    r = self.call("COUT1", a=a, x=0x5A, y=0xA5, p=0x35)
                    self.assertEqual(self.rows(), self.scrolled(before) if scroll else before)
                    self.assertEqual((m.peek(0x25)[0], m.peek(0x24)[0], word(m, 0x28), m.peek(0x35)[0]),
                                     (after, ch, base, 0xA5))
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x5A, 0xA5, 0xB5 if scroll else 0xB4))
                    self.assertLessEqual(self.changed(zp), {0x24, 0x25, 0x28, 0x29, 0x2A, 0x2B, 0x35})
                    if not scroll:
                        self.assertLessEqual(r.cycles, 259 if a == 0x8D else 252)

    def test_basic_after_poke_35_20_on_row_23(self):
        # answer 3: VTAB 23 puts the prompt on row 23.  POKE 35,20 typed
        # there: its Return scrolls the whole screen, the return before the
        # prompt rows 0 to 19 only, and the prompt is written on row 23.
        # From then on every line is typed on row 23 and stays there, rows
        # 20 to 22 never move, and what a PRINT prints at row 23, column 0,
        # is overwritten by the prompt
        s, m = self.s, self.m
        row = m.peek(0x25)[0]
        self.assertGreaterEqual(row, 2)
        s.type("VTAB 23")
        scr = s.screen()
        self.assertEqual((scr[row], scr[23], m.peek(0x25)[0]), ("]VTAB 23", "]", 23))
        s.type("POKE 35,20")
        scr = s.screen()
        self.assertEqual((scr[row - 2], scr[22], scr[23], m.peek(0x25)[0]), ("]VTAB 23", "]POKE 35,20", "]", 23))
        self.assertEqual([t for i, t in enumerate(scr) if i not in (row - 2, 22, 23)], [""] * 21)
        for letter in "ABC":
            with self.subTest(letter=letter):
                s.type(f'PRINT "{letter}"')
                scr = s.screen()
                self.assertEqual(scr[:22], [""] * 22)
                self.assertEqual((scr[22], scr[23]), ("]POKE 35,20", f'] RINT "{letter}"'))  # the cursor is on the P
                self.assertEqual((m.peek(0x25)[0], m.peek(0x24)[0]), (23, 1))


class TestCorpus020(Entries):
    """Addresses from the lab's report on newly failing disks and from
    OpenII's own 60 s runs (basic.corpus.020).  The lab's P values have bit 4
    set; the cycles are from its JSR to the return."""

    A1L, A2L, A4L = 0x3C, 0x3E, 0x42
    SQUARE, SLIDE = TestCorpus018.SQUARE, TestCorpus018.SLIDE
    TABLE, SHAPE = TestCorpus018.TABLE, TestCorpus018.SHAPE
    hgr, page = TestCorpus018.hgr, TestCorpus018.page

    def changed(self, zp):
        return {i for i, (o, n) in enumerate(zip(zp, self.m.peek(0, 0x100))) if o != n}

    # ---- $D683 (answer 1)

    def test_d683_empties_the_stack_and_returns(self):
        # S $F8 whatever it was; A $00, X $F8, Y = the low byte of the
        # return address as stacked, Z set and N clear, C and V as on entry;
        # TEMPPT $52 = $55, $7A and SUBFLG $14 = 0, and ERRFLG $D8 is kept; 47 cycles
        m = self.m
        for sp in (0xF0, 0xC0):
            for p, out in ((0x24, 0x36), (0xE7, 0x77)):
                with self.subTest(sp=sp, p=p):
                    m.poke(0x52, [0x5B])
                    m.poke(0x7A, [0x41])
                    m.poke(0x14, [0x80])
                    m.poke(0xD8, [0x80])
                    zp = bytes(m.peek(0, 0x100))
                    r = self.call("BAS_D683", a=0x12, x=0x34, y=0x56, p=p, sp=sp)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((r.sp, r.a, r.x, r.y, r.p | 0x10), (0xF8, 0x00, 0xF8, (TRAMP + 2) & 0xFF, out))
                    self.assertEqual([m.peek(a)[0] for a in (0x52, 0x7A, 0x14, 0xD8)], [0x55, 0x00, 0x00, 0x80])
                    self.assertEqual(self.changed(zp), {0x52, 0x7A, 0x14})
                    self.assertLessEqual(r.cycles, 47)

    def test_d683_by_a_jump_returns_to_what_is_on_the_stack(self):
        # (b): jumped to from code that was itself called, control goes back
        # after that call (50 cycles); with $60 and $FF pushed first it goes
        # to $6100 with A $00, Y $FF.  S $F8 each time, from both depths
        m = self.m
        m.poke(0x0310, [0x4C, 0x83, 0xD6])                              # JMP $D683
        m.poke(0x0320, [0xA9, 0x60, 0x48, 0xA9, 0xFF, 0x48, 0x4C, 0x83, 0xD6])
        self.assertEqual(m.addr("BAS_D683"), 0xD683)
        for sp in (0xF0, 0xC0):
            with self.subTest(sp=sp):
                r = m.call(0x0310, sp=sp, trampoline=TRAMP)
                self.assertEqual((r.outcome, r.sp, r.a, r.y), (RETURNED, 0xF8, 0x00, (TRAMP + 2) & 0xFF))
                self.assertLessEqual(r.cycles, 50)
                m.cpu.pc, m.cpu.sp = 0x0320, sp
                r = m.run(1000, stop_at={0x6100})
                self.assertEqual((r.outcome, r.pc, r.sp, r.a, r.y), (STOPPED_AT, 0x6100, 0xF8, 0x00, 0xFF))

    S_STUB = [0xBA, 0x8E, 0x10, 0x03, 0x60]                             # TSX / STX $0310 / RTS

    def test_call_54915_at_the_top_of_a_program_goes_on(self):
        # (c): the next statement runs; S in a CALL is 246 before and after
        s = self.s
        s.m.poke(0x0300, self.S_STUB)
        for line in ('10 PRINT "A":CALL 768:S=PEEK(784):CALL 54915:CALL 768:PRINT "B";S;PEEK(784)', '20 PRINT "C"'):
            s.type(line)
        self.assertEqual(s.out("RUN"), ["A", "B246246", "C"])

    def test_call_54915_in_a_subroutine_forgets_gosub_and_for(self):
        # (c): two GOSUBs and a FOR deep, S in a CALL is 214 before and 246
        # after, and then RETURN and NEXT find nothing; without the CALL the
        # program runs to its end
        for last, error in (("RETURN", "?RETURN WITHOUT GOSUB ERROR IN 200"), ("NEXT", "?NEXT WITHOUT FOR ERROR IN 200")):
            for call, want in (("CALL 54915:", ["214", "246", "", error]), ("", ["214", "214", "END"])):
                with self.subTest(last=last, call=call):
                    self.setUp()
                    s = self.s
                    s.m.poke(0x0300, self.S_STUB)
                    for line in ("10 GOSUB 100", '20 PRINT "END":END', "100 FOR I=1 TO 1:GOSUB 200:NEXT:RETURN",
                                 f"200 CALL 768:PRINT PEEK(784):{call}CALL 768:PRINT PEEK(784):{last}"):
                        s.type(line)
                    if not call and last == "NEXT":
                        continue                    # NEXT in the subroutine ends the loop there: not the lab's program
                    self.assertEqual(s.out("RUN"), want)

    def test_call_54915_at_the_prompt(self):
        # (c): nothing is printed and the prompt comes back; variables,
        # arrays and strings are kept; CONT has nothing to continue
        s = self.s
        self.assertEqual(s.out("CALL 54915"), [])
        self.assertEqual(s.out("PRINT 5"), ["5"])
        self.assertEqual(s.out('A$="X"+"Y":B=5:DIM C(3):C(1)=7:CALL 54915:PRINT A$;B;C(1)'), ["XY57"])
        for typed, want in (("CALL 54915", ["", "?CAN'T CONTINUE ERROR"]), ("PRINT 9", ["2"])):
            with self.subTest(typed=typed):
                self.setUp()
                s = self.s
                s.type("10 PRINT 1:STOP:PRINT 2")
                self.assertEqual(s.out("RUN"), ["1", "BREAK IN 10"])
                s.type(typed)
                self.assertEqual(s.out("CONT"), want)

    def test_call_54915_keeps_data_and_onerr(self):
        # (c): the DATA pointer; ERRFLG 128 before and after, the next
        # line's error still reaching the handler with code 133; in a
        # handler RESUME still resumes
        s = self.s
        for line in ("10 READ A:CALL 54915:READ B:PRINT A;B", "20 DATA 1,2,3"):
            s.type(line)
        self.assertEqual(s.out("RUN"), ["12"])
        self.setUp()
        s = self.s
        for line in ("10 ONERR GOTO 100", "20 PRINT PEEK(216):CALL 54915:PRINT PEEK(216)", "30 PRINT 1/0", "40 END",
                     '100 PRINT "E";PEEK(222):END'):
            s.type(line)
        self.assertEqual(s.out("RUN"), ["128", "128", "E133"])
        self.setUp()
        s = self.s
        for line in ("10 ONERR GOTO 100", "20 IF X=0 THEN PRINT 1/0", '30 PRINT "BACK":END',
                     "100 X=1:PRINT PEEK(216):CALL 54915:PRINT PEEK(216):RESUME"):
            s.type(line)
        self.assertEqual(s.out("RUN"), ["128", "128", "BACK"])

    # ---- $F280 (answer 2)

    def test_f280_is_flash(self):
        # INVFLG $32 = $7F and $F3 = $40 whatever they were; A $7F, X $40, Y
        # kept, N and Z clear, C, V and I as on entry; nothing else written;
        # 25 cycles.  The last two cases: mastertype2's call and MatheMagic's
        m = self.m
        for (a, x, y, p, out), (inv, f3) in zip(((0x12, 0x34, 0x56, 0x37, 0x35), (0x00, 0x00, 0x00, 0x24, 0x34),
                                                 (0xFF, 0xFF, 0xFF, 0xE7, 0x75), (0x80, 0x01, 0x7F, 0xA6, 0x34),
                                                 (0x20, 0x86, 0x0E, 0x37, 0x35), (0x81, 0x01, 0x00, 0x37, 0x35)),
                                                ((0xFF, 0x00), (0x3F, 0x00), (0x00, 0xFF), (0x7F, 0x40), (0xFF, 0x00),
                                                 (0xFF, 0x00))):
            with self.subTest(p=p, inv=inv):
                m.poke(0x32, [inv])
                m.poke(0xF3, [f3])
                zp = bytes(m.peek(0, 0x100))
                r = self.call("BAS_F280", a=a, x=x, y=y, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x7F, 0x40, y, out))
                self.assertEqual((m.peek(0x32)[0], m.peek(0xF3)[0]), (0x7F, 0x40))
                self.assertLessEqual(self.changed(zp), {0x32, 0xF3})
                self.assertEqual(r.cycles, 25)

    def test_flash_inverse_and_normal_statements(self):
        # answer 2: $32 and $F3 after each
        s, m = self.s, self.m
        for line, want in (("FLASH", (0x7F, 0x40)), ("INVERSE", (0x3F, 0x00)), ("NORMAL", (0xFF, 0x00)),
                           ("FLASH", (0x7F, 0x40)), ("NORMAL", (0xFF, 0x00))):
            with self.subTest(line=line):
                s.type(line)
                self.assertEqual((m.peek(0x32)[0], m.peek(0xF3)[0]), want)

    # ---- $F65D and $F661 (answer 3)

    def xdraw(self, entry, shape, rot=0, scale=1, p=0x24, at=None):
        """A fresh page with HPLOT 100,100, the shape's bytes at `at`, then
        the entry; returns the machine and the call's result."""
        at = at or self.SHAPE
        m = self.hgr(shape, scale)
        m.poke(0xF9, 0x25)                                  # ROT is not read
        m.poke(at, shape)
        if entry == "BAS_F65D":
            m.poke(0x1A, [self.TABLE & 0xFF, self.TABLE >> 8])      # not used
            r = self.call(entry, a=rot, x=at & 0xFF, y=at >> 8, p=p)
        else:
            m.poke(0x1A, [at & 0xFF, at >> 8])
            r = self.call(entry, a=rot, x=0x77, y=0x66, p=p)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return m, r

    def test_f65d_is_f661_with_the_address_in_x_y(self):
        # the page equals XDRAW's byte for byte; A = the rotation's low six
        # bits; A = X = 0, Y = $E5, P $37; $1A-$1B on the closing $00 and
        # $E0-$E2 kept; the flags on entry are not used; 6 cycles over $F661
        end = self.SHAPE + len(self.SQUARE) - 1
        for rot, scale in ((0, 1), (16, 1), (0, 3), (8, 3), (0x50, 1)):
            for p in (0x24, 0xE7):
                with self.subTest(rot=rot, scale=scale, p=p):
                    self.hgr(self.SQUARE, scale)
                    self.s.type(f"ROT={rot & 0x3F}")
                    self.s.type("XDRAW 1")
                    want = self.page()
                    m, r = self.xdraw("BAS_F65D", self.SQUARE, rot, scale, p)
                    self.assertEqual(self.page(), want)
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0x00, m.peek(0xE5)[0], 0x37))
                    self.assertEqual((word(m, 0x1A), list(m.peek(0xE0, 3))), (end, [100, 0, 100]))
                    m, r2 = self.xdraw("BAS_F661", self.SQUARE, rot, scale, p)
                    self.assertEqual(self.page(), want)
                    self.assertEqual(r.cycles - r2.cycles, 6)

    def test_f661_returns_the_column_and_whether_it_plotted(self):
        # Y = the value left in $E5; A = X = 0; Z set, N and V clear; C set
        # when the shape plotted a dot and clear when it only moved,
        # whatever the flags were.  SLIDE ends five to the right: $E5 from
        # $0E to $0F
        for entry in ("BAS_F661", "BAS_F65D", "BAS_F605", "BAS_F601"):
            for shape, p_out, col in ((self.SQUARE, 0x37, 0x0E), (self.SLIDE, 0x36, 0x0F)):
                for p in (0x24, 0xE7):
                    with self.subTest(entry=entry, plots=p_out & 1, p=p):
                        m = self.hgr(shape)
                        m.poke(0x1A, [self.SHAPE & 0xFF, self.SHAPE >> 8])
                        x, y = (self.SHAPE & 0xFF, self.SHAPE >> 8) if entry in ("BAS_F65D", "BAS_F601") else (0x77, 0x66)
                        r = self.call(entry, a=0, x=x, y=y, p=p)
                        self.assertEqual(r.outcome, RETURNED, r.detail)
                        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0x00, col, p_out))
                        self.assertEqual((m.peek(0xE5)[0], word(m, 0x1A)), (col, self.SHAPE + len(shape) - 1))

    def where(self):
        """The position the shape ended on, as CALL 62923 reads it back."""
        self.call("BAS_F5CB")
        e0 = self.m.peek(0xE0, 3)
        return e0[0] | e0[1] << 8, e0[2]

    def test_a_shapes_first_byte_is_drawn_before_any_test_for_the_end(self):
        # the end of a shape is the first $00 after its first byte.  $00
        # $00: one move up (SCALE rows) and nothing plotted, $1A-$1B on the
        # second byte, P $36; a $24 after that is not reached
        for shape in ([0x00, 0x00], [0x00, 0x00, 0x24, 0x00]):
            for scale in (1, 3):
                for entry in ("BAS_F661", "BAS_F65D", "BAS_F605", "BAS_F601"):
                    with self.subTest(shape=shape, scale=scale, entry=entry):
                        m = self.hgr(shape, scale)
                        before = self.page()
                        m.poke(0x1A, [self.SHAPE & 0xFF, self.SHAPE >> 8])
                        x, y = (self.SHAPE & 0xFF, self.SHAPE >> 8) if entry in ("BAS_F65D", "BAS_F601") else (0x77, 0x66)
                        r = self.call(entry, a=0, x=x, y=y)
                        self.assertEqual(r.outcome, RETURNED, r.detail)
                        self.assertEqual((self.page(), word(m, 0x1A)), (before, self.SHAPE + 1))
                        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0x00, m.peek(0xE5)[0], 0x36))
                        self.assertEqual(self.where(), (100, 100 - scale))

    def dots(self):
        """The lit dots of page 1, as (x, y)."""
        page, lit = self.page(), set()
        for y in range(192):
            base = (y & 7) << 10 | (y >> 3 & 7) << 7 | (y >> 6) * 0x28
            for col in range(40):
                lit |= {(col * 7 + bit, y) for bit in range(7) if page[base + col] >> bit & 1}
        return lit

    def test_a_shape_goes_on_after_a_first_byte_of_zero(self):
        # $00 $24 $00: the move up, then two dots going up, $1A-$1B two on,
        # P $37.  $24 $00: two dots from the start, $1A-$1B one on.  The
        # page has HPLOT 100,100's dot: DRAW lights dots, XDRAW inverts them
        start = {(100, 100)}
        for shape, ys, end in (([0x00, 0x24, 0x00], (99, 98), 97), ([0x24, 0x00], (100, 99), 98)):
            drawn = {(100, y) for y in ys}
            for entry, want in (("BAS_F605", start | drawn), ("BAS_F661", start ^ drawn)):
                with self.subTest(shape=shape, entry=entry):
                    m = self.hgr(shape)
                    self.assertEqual(self.dots(), start)
                    m.poke(0x1A, [self.SHAPE & 0xFF, self.SHAPE >> 8])
                    r = self.call(entry, a=0, x=0x77, y=0x66)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(self.dots(), want)
                    self.assertEqual((word(m, 0x1A), r.p | 0x10), (self.SHAPE + len(shape) - 1, 0x37))
                    self.assertEqual(self.where(), (100, end))

    def test_speedy_majongs_first_xdraw_returns_as_measured(self):
        # the title's jump to $F661 comes back with A = X = 0, Y $23 (the
        # column of 245) and P $37; $E0-$E2 as they were
        m = self.hgr(self.SQUARE)
        self.s.type("HPLOT 245,94")
        m.poke(0x1A, [self.SHAPE & 0xFF, self.SHAPE >> 8])
        r = self.call("BAS_F661", a=0x00, x=0x8B, y=0xBF, p=0x34)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0x00, 0x23, 0x37))
        self.assertEqual(list(m.peek(0xE0, 3)), [0xF5, 0x00, 0x5E])

    # ---- $FCB4 (answer 4)

    def test_fcb4_steps_a4_and_is_fcba(self):
        # (A1, A2, A4: A, P, A1 after, A4 after, cycles).  X and Y kept; the
        # flags on entry are not used; $42, and $43 on a wrap, besides
        # $FCBA's $3C and $3D.  The last three: OilRig's calls
        m = self.m
        for a1, a2, a4, a, p, a1n, a4n, cycles in (
                (0x1000, 0x2000, 0x1000, 0xF0, 0x34, 0x1001, 0x1001, 40),
                (0x2000, 0x1000, 0x1000, 0x10, 0x35, 0x2001, 0x1001, 40),
                (0x1234, 0x1234, 0x10FF, 0x00, 0x35, 0x1235, 0x1100, 44),
                (0x10FF, 0x2000, 0x10FF, 0xF0, 0x34, 0x1100, 0x1100, 48),
                (0xFFFF, 0xFFFF, 0xFFFF, 0x00, 0x37, 0x0000, 0x0000, 48),
                (0xFFFF, 0x0000, 0x1000, 0xFF, 0x37, 0x0000, 0x1001, 44),
                (0x0000, 0xFFFF, 0xFFFF, 0x00, 0x34, 0x0001, 0x0000, 44),
                (0x7F00, 0xFF00, 0x00FF, 0x80, 0x74, 0x7F01, 0x0100, 44),
                (0xFF00, 0x7F00, 0x7FFF, 0x80, 0x35, 0xFF01, 0x8000, 44),
                (0x1000, 0x1001, 0x1000, 0xFF, 0x34, 0x1001, 0x1001, 40),
                (0x12FF, 0x12FF, 0x12FF, 0x00, 0x35, 0x1300, 0x1300, 48),
                (0x1080, 0x1000, 0x807F, 0x00, 0xB5, 0x1081, 0x8080, 40),
                (0x1FCE, 0x44E9, 0x1000, 0xDA, 0xB4, 0x1FCF, 0x1001, 40),
                (0x1FCF, 0x44E9, 0x1001, 0xDA, 0xB4, 0x1FD0, 0x1002, 40),
                (0x118C, 0x7E4A, 0x101B, 0x93, 0xB4, 0x118D, 0x101C, 40)):
            for entry_p in (0x24, 0xE7):
                with self.subTest(a1=a1, a2=a2, a4=a4, p=entry_p):
                    m.poke(self.A1L, [a1 & 0xFF, a1 >> 8, a2 & 0xFF, a2 >> 8])
                    m.poke(self.A4L, [a4 & 0xFF, a4 >> 8])
                    zp = bytes(m.peek(0, 0x100))
                    r = self.call("MON_FCB4", a=0x42, x=0x08, y=0x04, p=entry_p)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x08, 0x04, p))
                    self.assertEqual((word(m, self.A1L), word(m, self.A2L), word(m, self.A4L)), (a1n, a2, a4n))
                    self.assertLessEqual(self.changed(zp), {0x3C, 0x3D, 0x42, 0x43})
                    self.assertEqual(r.cycles, cycles)

    # ---- $DF60 (answer 5)

    def test_df60_leaves_one_in_the_fac(self):
        # the FAC = 1 ($81 $80 and zeros) and VALTYP 0 whatever came in; A
        # $81, X $01, Y $00, P $B4; nothing else in zero page; 351 cycles.
        # The first case is f15se's first use
        m = self.m
        for a, x, y, p, f in ((0x00, 0x01, 0x00, 0x37, [0x00, 0x00, 0x00, 0x00, 0x01, 0x00]),
                              (0xFF, 0x8D, 0xFF, 0xF7, fac(7.0)), (0x80, 0x08, 0x03, 0x24, fac(-1.0)),
                              (0x05, 0x00, 0x01, 0x76, fac(0.0)), (0x01, 0x00, 0x00, 0x35, [0x8A, 0, 0, 0, 0, 0])):
            with self.subTest(a=a, p=p):
                m.poke(0x9D, f)
                m.poke(VALTYP, 0xFF)
                zp = bytes(m.peek(0, 0x100))
                r = self.call("BAS_DF60", a=a, x=x, y=y, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x81, 0x01, 0x00, 0xB4))
                self.assertEqual(list(m.peek(0x9D, 6)) + [m.peek(VALTYP)[0]], [0x81, 0x80, 0, 0, 0, 0, 0])
                self.assertLessEqual(self.changed(zp), {VALTYP, 0xAC} | set(range(0x9D, 0xA3)))   # $AC: TestCorpus021
                self.assertLessEqual(r.cycles, 351)

    def test_df5d_and_df60_differ_only_in_the_value(self):
        # answer 5: $DF5D leaves 0 and $DF60 leaves 1, 107 cycles later
        m = self.m
        m.poke(0x9D, fac(7.0))
        r0 = self.call("BAS_DF5D", a=0x05, x=0x08, y=0x03)
        zero = list(m.peek(0x9D, 6))
        m.poke(0x9D, fac(7.0))
        r1 = self.call("BAS_DF60", a=0x05, x=0x08, y=0x03)
        self.assertEqual((zero, list(m.peek(0x9D, 6))), ([0] * 6, [0x81, 0x80, 0, 0, 0, 0]))
        self.assertEqual(m.addr("BAS_DF60") - m.addr("BAS_DF5D"), 3)
        self.assertLessEqual(abs((r1.cycles - r0.cycles) - 107), 8)


class TestCorpus021(Entries):
    """The FAC's rounding byte $AC after $DF5D and $DF60, and what $EB2B
    then stores (basic.corpus.021 answers 1 and 2)."""

    SEVEN = [0x83, 0xE0, 0x00, 0x00, 0x00, 0x00]
    # registers on return entered with I set, the FAC, the five bytes $EB2B stores, the reference's cycles
    WANT = {"BAS_DF60": ((0x81, 0x01, 0x00, 0xB4), [0x81, 0x80, 0, 0, 0, 0], [0x81, 0, 0, 0, 0], 351),
            "BAS_DF5D": ((0x00, 0x00, 0x00, 0x37), [0] * 6, [0] * 5, 244)}

    def enter(self, name, ac, p=0x24, f=None):
        m = self.m
        m.poke(0x9D, f or self.SEVEN)
        m.poke(0xAC, ac)
        m.poke(VALTYP, 0x00)
        zp = bytes(m.peek(0, 0x100))
        r = self.call(name, a=0x05, x=0x08, y=0x03, p=p)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return r, {i for i, (b, c) in enumerate(zip(zp, m.peek(0, 0x100))) if b != c}

    def test_both_write_zero_to_the_rounding_byte(self):
        # answer 1: $AC holds $00 on return whatever it held before; the
        # registers, the FAC and $11 as they always are; no other zero-page
        # byte differs
        m = self.m
        for name, (regs, f, _, cycles) in self.WANT.items():
            for ac in (0x80, 0xFF, 0x01, 0x7F, 0x00):
                with self.subTest(entry=name, ac=ac):
                    r, changed = self.enter(name, ac)
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x10), regs)
                    self.assertEqual(list(m.peek(0x9D, 6)), f)
                    self.assertEqual((m.peek(0xAC)[0], m.peek(VALTYP)[0]), (0x00, 0x00))
                    self.assertLessEqual(changed, {0xAC} | set(range(0x9D, 0xA3)))
                    self.assertLessEqual(r.cycles, cycles)

    def test_the_i_flag_comes_back_as_it_went_in(self):
        # answer 1: P $B4 and $37 entered with P $24 or $E7; entered with I
        # clear (P $20), $B0 and $33
        for name, (regs, *_) in self.WANT.items():
            for p, want in ((0x24, regs[3]), (0xE7, regs[3]), (0x20, regs[3] & ~0x04)):
                with self.subTest(entry=name, p=p):
                    r, _ = self.enter(name, 0x80, p=p)
                    self.assertEqual(r.p | 0x10, want)

    def test_eb2b_then_stores_the_number_exactly(self):
        # answer 2: X and Y the address, $EB2B after either entry: 1 or 0
        # exactly, whatever $AC and the FAC held before, and $AC $00 after
        m = self.m
        before = ([(self.SEVEN, ac) for ac in (0x80, 0xFF, 0x01, 0x7F, 0x00)]
                  + [(fac(-1.0), 0x80), (fac(0.0), 0x80), ([0x98, 0xFF, 0xFF, 0xFF, 0xFF, 0x00], 0x80)])
        for name, (_, _, stored, _) in self.WANT.items():
            for f, ac in before:
                with self.subTest(entry=name, fac=f, ac=ac):
                    self.enter(name, ac, f=f)
                    m.poke(0x7000, [0xEE] * 5)
                    self.assertEqual(self.call("BAS_EB2B", x=0x00, y=0x70).outcome, RETURNED)
                    self.assertEqual((list(m.peek(0x7000, 5)), m.peek(0xAC)[0]), (stored, 0x00))

    def test_eb2b_rounds_up_when_the_rounding_byte_is_80_or_more(self):
        # answer 2, for comparison: $AC set by hand just before $EB2B.  From
        # $80 up it adds one in the last place (for a FAC of 1 the FAC's own
        # $A1 becomes $01); below $80 it adds nothing; a FAC of zero is
        # stored as zero whatever $AC holds; $AC is $00 afterwards every time
        m = self.m
        one = [0x81, 0x80, 0, 0, 0, 0]
        for f, plain in ((one, [0x81, 0, 0, 0, 0]), (self.SEVEN, [0x83, 0x60, 0, 0, 0]), ([0] * 6, [0] * 5)):
            for ac in (0x00, 0x01, 0x7F, 0x80, 0xFF):
                with self.subTest(fac=f, ac=ac):
                    up = 1 if ac >= 0x80 and f[0] else 0
                    m.poke(0x9D, f)
                    m.poke(0xAC, ac)
                    m.poke(0x7000, [0xEE] * 5)
                    self.assertEqual(self.call("BAS_EB2B", x=0x00, y=0x70).outcome, RETURNED)
                    self.assertEqual(list(m.peek(0x7000, 5)), plain[:4] + [plain[4] + up])
                    self.assertEqual(m.peek(0xAC)[0], 0x00)
                    if f is one:
                        self.assertEqual(m.peek(0xA1)[0], up)


class TestCorpus022(Entries):
    """$DF83 compares two strings and leaves 1 or 0 in the FAC
    (basic.corpus.022).  The first string is the one whose descriptor
    $A0-$A1 points to, the second the one whose descriptor $A8-$A9 points
    to; $16 says which relations are asked for.  Descriptors and texts are
    where the lab put them."""

    D1, D2, T1, T2 = 0x6000, 0x6010, 0x6100, 0x6200
    ONE = ((0x81, 0x01, 0x00, 0xB4), [0x81, 0x80, 0, 0, 0, 0])      # $DF60's results
    ZERO = ((0x00, 0x00, 0x00, 0x37), [0] * 6)                      # $DF5D's
    ALWAYS = {0x5E, 0x5F, 0xA8, 0xA9, 0xAC} | set(range(0x9D, 0xA3))
    # first, second: the masks that give 1, the reference's cycles for a 0 and for a 1 (answer 2)
    PAIRS = ((b"AB", b"AC", {1, 3, 5, 7}, 492, 565), (b"AB", b"AB", {2, 3, 6, 7}, 504, 577),
             (b"AC", b"AB", {4, 5, 6, 7}, 493, 566), (b"A", b"AB", {1, 3, 5, 7}, 488, 561),
             (b"AB", b"A", {4, 5, 6, 7}, 488, 561), (b"", b"AB", {1, 3, 5, 7}, 468, 541),
             (b"AB", b"", {4, 5, 6, 7}, 468, 541), (b"", b"", {2, 3, 6, 7}, 464, 537))

    def strings(self, first, second, d1=None, d2=None, t1=None, t2=None):
        """Each text is followed by a byte that is not part of it (unless
        the other text lies there)."""
        m = self.m
        d1, d2, t1, t2 = d1 or self.D1, d2 or self.D2, t1 or self.T1, t2 or self.T2
        for text, at in ((first, t1), (second, t2)):
            m.poke(at + len(text), 0xFF)
        for text, d, at in ((first, d1, t1), (second, d2, t2)):
            if text:
                m.poke(at, list(text))
            m.poke(d, [len(text), at & 0xFF, at >> 8])
        m.poke(0xA0, [d1 & 0xFF, d1 >> 8])
        m.poke(0xA8, [d2 & 0xFF, d2 >> 8])
        return t2

    def compare(self, mask, a=0xBF, x=0xFF, y=0x00, p=0xB5, sp=0xF0):
        m = self.m
        m.poke(0x16, mask)
        m.poke(0xAC, 0x0A)
        zp = bytes(m.peek(0, 0x100))
        r = self.call("BAS_DF83", a=a, x=x, y=y, p=p, sp=sp)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return r, {i for i, (o, n) in enumerate(zip(zp, m.peek(0, 0x100))) if o != n}

    def result(self, r):
        return (r.a, r.x, r.y, r.p | 0x10), list(self.m.peek(0x9D, 6))

    def test_it_is_where_the_title_jumps(self):
        self.assertEqual(self.m.addr("BAS_DF83"), 0xDF83)

    def test_each_relation_for_each_mask(self):
        # answer 2: bit 0 asks 'first less than second', bit 1 'equal', bit
        # 2 'first greater'; 1 when any relation asked for holds.  A shorter
        # prefix is less, an empty string is less than any other, two empty
        # strings are equal.  Answer 1: $5E-$5F and $A8-$A9 end up holding
        # the address of the second text, $AC $00; nothing else in zero page
        # changes, and nothing is written through the pointers
        m = self.m
        for first, second, ones, cycles0, cycles1 in self.PAIRS:
            for mask in range(8):
                with self.subTest(first=first, second=second, mask=mask):
                    t2 = self.strings(first, second)
                    ram = bytes(m.peek(0x6000, 0x300))
                    r, changed = self.compare(mask)
                    self.assertEqual(self.result(r), self.ONE if mask in ones else self.ZERO)
                    self.assertLessEqual(changed, self.ALWAYS)
                    self.assertEqual((word(m, 0x5E), word(m, 0xA8), m.peek(0xAC)[0]), (t2, t2, 0x00))
                    self.assertEqual(bytes(m.peek(0x6000, 0x300)), ram)
                    self.assertLessEqual(r.cycles, cycles1 if mask in ones else cycles0)

    def test_characters_compare_as_unsigned_bytes(self):
        # answer 2: no folding of case and no masking of the top bit
        for big, small in ((b"a", b"A"), (b"\xC1", b"\x41"), (b"\xFF", b"\x00")):
            for first, second, mask in ((big, small, 4), (small, big, 1)):
                for asked in (1, 2, 4):
                    with self.subTest(first=first, second=second, mask=asked):
                        self.strings(first, second)
                        r, _ = self.compare(asked)
                        self.assertEqual(self.result(r), self.ONE if asked == mask else self.ZERO)

    def test_only_three_bits_of_the_mask_count(self):
        # answer 2: $08 to $80 and $F8 give 0 for a less, an equal and a
        # greater pair; $F9, $FA, $FC and $FF give what 1, 2, 4 and 7 give,
        # in the same cycles
        for first, second, ones, _, _ in self.PAIRS[:3]:
            for mask in (0x08, 0x10, 0x20, 0x40, 0x80, 0xF8):
                with self.subTest(first=first, second=second, mask=mask):
                    self.strings(first, second)
                    self.assertEqual(self.result(self.compare(mask)[0]), self.ZERO)
            for mask in (0xF9, 0xFA, 0xFC, 0xFF):
                with self.subTest(first=first, second=second, mask=mask):
                    self.strings(first, second)
                    high = self.compare(mask)[0]
                    self.assertEqual(self.result(high), self.ONE if mask & 7 in ones else self.ZERO)
                    self.strings(first, second)
                    self.assertEqual(self.compare(mask & 7)[0].cycles, high.cycles)

    def test_what_comes_in_is_not_used(self):
        # answer 1: A, X, Y, the flags N, V, Z and C, and the old contents
        # of $9D-$9F, $A2, $AC and $5E-$5F make no difference to registers,
        # RAM or cycles, for a result of 1 or of 0; S is as before the call
        m = self.m
        for mask in (1, 4):
            seen = set()
            for a, x, y, p, sp, old in ((0x00, 0x00, 0x00, 0x24, 0xF0, 0x00), (0xBF, 0x55, 0x55, 0xB5, 0x80, 0xFF),
                                        (0xFF, 0xFF, 0xFF, 0xE7, 0xF0, 0x5A)):
                with self.subTest(mask=mask, a=a, p=p):
                    self.strings(b"AB", b"AC")
                    m.poke(0x9D, [old] * 3)
                    m.poke(0xA2, old)
                    m.poke(0x5E, [old, old])
                    m.poke(0x16, mask)
                    m.poke(0xAC, old)
                    r = self.call("BAS_DF83", a=a, x=x, y=y, p=p, sp=sp)
                    self.assertEqual(self.result(r), self.ONE if mask == 1 else self.ZERO)
                    seen.add((r.cycles, bytes(m.peek(0, 0x100))))
            self.assertEqual(len(seen), 1, "the same RAM and the same cycles each time")

    def test_i_and_d_come_back_as_they_went_in(self):
        # answer 1: entered with I clear (P $20) P is $B0 and $33; D is not
        # cleared: entered with D set it is still set on return
        for mask, flags in ((1, 0xB4), (0, 0x37)):
            self.strings(b"AB", b"AC")
            self.assertEqual(self.compare(mask, p=0x20)[0].p | 0x10, flags & ~0x04)
            for p in (0x28, 0x2C, 0xEF):
                with self.subTest(mask=mask, p=p):
                    self.strings(b"AB", b"AC")
                    self.assertEqual(self.compare(mask, p=p)[0].p & 0x08, 0x08)

    def test_valtyp_is_left_alone(self):
        # answer 2: $11 stays $FF, $00 or $55, after a 1 and after a 0
        for v in (0xFF, 0x00, 0x55):
            for mask in (1, 0):
                with self.subTest(valtyp=v, mask=mask):
                    self.strings(b"AB", b"AC")
                    self.m.poke(VALTYP, v)
                    self.compare(mask)
                    self.assertEqual(self.m.peek(VALTYP)[0], v)

    def test_long_strings_and_one_descriptor_given_twice(self):
        # answer 1: it returns for 255-character strings (20 cycles more
        # for each pair of equal characters: 5,564 for a 0) and for the same
        # descriptor given as both strings
        self.strings(b"Z" * 255, b"Z" * 255, t2=0x6300)
        r, _ = self.compare(5)
        self.assertEqual(self.result(r), self.ZERO)
        self.assertLessEqual(r.cycles, 5564)
        self.strings(b"Z" * 255, b"Z" * 254 + b"Y", t2=0x6300)
        self.assertEqual(self.result(self.compare(4)[0]), self.ONE)
        self.strings(b"AB", b"AC", d2=self.D1, t2=self.T1)          # both pointers on one descriptor: "AC"
        self.assertEqual(self.result(self.compare(2)[0]), self.ONE)

    # ---- the temporaries (answer 3): descriptors at $55, $58 and $5B, $52
    # the low byte of the next free one, $53-$54 the address of the newest

    def temps(self, tempp, last, fretop):
        m = self.m
        m.poke(0x52, [tempp, last, 0x00])
        m.poke(0x6F, [fretop & 0xFF, fretop >> 8])

    def after(self):
        m = self.m
        return m.peek(0x52)[0], word(m, 0x53), word(m, 0x6F)

    def let_go(self, want, cycles, tempp, last, fretop, text=(b"AB", b"AC"), **where):
        for mask, res in ((0, self.ZERO), (1, self.ONE)):
            with self.subTest(mask=mask, **where):
                self.strings(*text, **where)
                self.temps(tempp, last, fretop)
                held = bytes(self.m.peek(0x55, 9))
                r, changed = self.compare(mask)
                self.assertEqual(self.result(r), res)
                self.assertEqual(self.after(), want)
                self.assertLessEqual(changed, self.ALWAYS | {0x52, 0x53, 0x6F, 0x70})
                self.assertEqual(bytes(self.m.peek(0x55, 9)), held, "the descriptors keep their values")
                if mask == 0:
                    self.assertLessEqual(r.cycles, cycles)

    def test_the_newest_temporary_is_let_go(self):
        # (a) the first descriptor the newest temporary and its text the
        # lowest string: $52 = $55, $53-$54 = $0052, $6F-$70 up by the length
        self.let_go((0x55, 0x0052, 0x9002), 533, 0x58, 0x55, 0x9000, d1=0x0055, t1=0x9000)
        self.let_go((0x55, 0x0052, 0x91B8), 99999, 0x58, 0x55, 0x90F0, text=(b"A" * 200, b"AC"), d1=0x0055, t1=0x90F0)
        # its text not the lowest: $6F-$70 unchanged
        self.let_go((0x55, 0x0052, 0x8FF8), 511, 0x58, 0x55, 0x8FF8, d1=0x0055, t1=0x9000)
        # (b) the second descriptor instead: exactly the same
        self.let_go((0x55, 0x0052, 0x9002), 533, 0x58, 0x55, 0x9000, d2=0x0055, t2=0x9000)
        self.let_go((0x55, 0x0052, 0x8FF8), 511, 0x58, 0x55, 0x8FF8, d2=0x0055, t2=0x9000)

    def test_variables_and_older_temporaries_are_kept(self):
        # (c) both descriptors those of variables: $52, $53-$54 and $6F-$70
        # unchanged, also when a variable's text is the lowest string
        self.let_go((0x58, 0x0055, 0x9000), 492, 0x58, 0x55, 0x9000)
        self.let_go((0x58, 0x0055, 0x9000), 492, 0x58, 0x55, 0x9000, t1=0x9000)
        self.let_go((0x58, 0x0055, 0x9000), 492, 0x58, 0x55, 0x9000, t2=0x9000)
        # (d) a descriptor at $55 that is not the newest (HealthTest's case)
        self.let_go((0x55, 0x0052, 0x9000), 497, 0x55, 0x52, 0x9000, d1=0x0055, t1=0x9000)

    def test_two_temporaries_first_then_second(self):
        # (e) the second the older, at $55, the first the newest, at $58
        # with its text the lowest: both are let go.  The other way round
        # only the newest is: the first is dealt with before the second
        self.let_go((0x55, 0x0052, 0x9004), 574, 0x5B, 0x58, 0x9000, d1=0x0058, t1=0x9000, d2=0x0055, t2=0x9002)
        self.let_go((0x58, 0x0055, 0x9002), 538, 0x5B, 0x58, 0x9000, d1=0x0055, t1=0x9002, d2=0x0058, t2=0x9000)

    def test_one_temporary_given_twice_is_let_go_once(self):
        # (f)
        m = self.m
        self.strings(b"AB", b"AB", d1=0x0055, t1=0x9000, d2=0x0055, t2=0x9000)
        self.temps(0x58, 0x55, 0x9000)
        r, _ = self.compare(2)
        self.assertEqual(self.result(r), self.ONE)
        self.assertEqual(self.after(), (0x55, 0x0052, 0x9002))

    # ---- HealthTest (answer 4)

    def test_healthtests_jump_returns_and_leaves_chrget_alone(self):
        # jumped to with A $BF, X $FF, Y $00, P $B5, S $F2; $16 $00, the
        # first descriptor the temporary at $55 (11 characters at $0A52, not
        # the newest), the second the three bytes at $0000.  It returns to
        # the address on the stack with S $F4, A = X = Y = $00, P $37.  What
        # differs in zero page: $5E-$5F and $A8-$A9, a copy of $0001-$0002;
        # $9D-$A0, zero; $AC, $00.  The failure it mended wrote $B1
        m = self.m
        m.poke(0x0310, [0x4C, 0x83, 0xDF])                          # JMP $DF83
        m.poke(0x0A52, list(b"RUN PROGRAM"))
        m.poke(0x16, 0x00)
        m.poke(0x52, [0x55, 0x52, 0x00, 0x0B, 0x52, 0x0A])
        m.poke(0x9D, [0x0B, 0x52, 0x0A, 0x55, 0x00, 0x00])
        m.poke(0xA8, [0x00, 0x00])
        m.poke(0xAC, 0x0A)
        zp = bytes(m.peek(0, 0x100))
        r = m.call(0x0310, a=0xBF, x=0xFF, y=0x00, p=0xB5, sp=0xF4, trampoline=TRAMP)
        self.assertEqual((r.outcome, r.sp), (RETURNED, 0xF4), r.detail)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0x00, 0x00, 0x37))
        now = bytes(m.peek(0, 0x100))
        self.assertEqual({i for i in range(0x100) if zp[i] != now[i]} - {0x5E, 0x5F, 0xA8, 0xA9},
                         {0x9D, 0x9E, 0x9F, 0xA0, 0xAC})
        self.assertEqual((now[0x5E:0x60], now[0xA8:0xAA], now[0x9D:0xA3], now[0xAC]), (zp[1:3], zp[1:3], bytes(6), 0x00))
        self.assertEqual(now[0xB1:0xC9], zp[0xB1:0xC9], "CHRGET and TXTPTR")
        self.assertLessEqual(r.cycles, 491 + 3)                     # the report's direct call, and the JMP


class TestCorpus023(Entries):
    """The byte at $E005, the third byte of the warm-start entry, which
    best_of_muse reads as data (basic.corpus.023)."""

    def test_the_warm_starts_third_byte_is_the_one_the_title_accepts(self):
        # answer 2: exactly one value sends the title on to $D683, and the
        # ticket does not give it.  tools/bytesweep.py found it from the
        # title alone, on 256 variants of OpenII's own image: $D4
        m = self.m
        self.assertEqual(m.addr("BASIC_WARM"), 0xE003)
        self.assertEqual(m.bus.rom[0xE005 - 0xC000], 0xD4)

    @openii_only("how OpenII comes by that byte: its warm start begins with a call into page $D4")
    def test_the_warm_start_begins_with_a_call_into_page_d4(self):
        m = self.m
        rom = lambda a, n: list(m.bus.rom[a - 0xC000:a - 0xC000 + n])
        self.assertEqual(rom(0xE003, 3)[::2], [0x20, 0xD4])
        self.assertEqual(m.internal("WARMSTK") >> 8, 0xD4)
        self.assertEqual(rom(m.internal("WARMSTK"), 3), [0x4C, 0x83, 0xD6], "a jump to the stack reset, $D683")

    def test_the_titles_jump_to_d683(self):
        # answer 4 and the ticket's observed block: jumped to with A $08, X
        # $98, Y $00, P $35 and a return address on the stack, it returns
        # there with A $00, X $F8, S $F8; P $37 (Z set, N clear, C, V and I
        # as on entry)
        m = self.m
        m.poke(0x0310, [0x4C, 0x83, 0xD6])
        r = m.call(0x0310, a=0x08, x=0x98, y=0x00, p=0x35, sp=0xF0, trampoline=TRAMP)
        self.assertEqual((r.outcome, r.a, r.x, r.sp, r.p | 0x10), (RETURNED, 0x00, 0xF8, 0xF8, 0x37))



class TestCorpus024(Entries):
    """Three of BASIC's string routines, which HomeFilerDemo calls one after
    the other, and the address Word Attack Editor arrives at when its own
    code switches the ROM back in (basic.corpus.024).  String space is where
    the lab put it: the bottom at $9000, the top at $9600."""

    ROOM = {0x13, 0x6F, 0x70, 0x71, 0x72, 0x8C, 0x8D, 0x9D, 0x9E, 0x9F}        # all $E3D5 writes
    # and a collection, as the ticket lists it ($8A, the low byte of the
    # pointer whose high byte is $8B, is not written)
    COLLECT = {0x5E, 0x5F, 0x8B, 0x8F, 0x94, 0x95, 0x9B, 0x9C}

    def space(self, bottom=0x9000, top=0x9600, arrays=0x8000):
        """No variables, no arrays and no temporary in use."""
        m = self.m
        for a in (VARTAB, ARYTAB, STREND):
            m.poke(a, [arrays & 0xFF, arrays >> 8])
        m.poke(FRETOP, [bottom & 0xFF, bottom >> 8])
        m.poke(MEMSIZ, [top & 0xFF, top >> 8])
        m.poke(TEMPPT, [0x55, 0x52, 0x00])

    def entered(self, name, **kw):
        m = self.m
        zp, ram = bytes(m.peek(0, 0x100)), bytes(m.peek(0x0400, 0xBC00))     # (the call itself is at $0300)
        r = self.call(name, **kw)
        if r.outcome == RETURNED:
            self.assertEqual(bytes(m.peek(0x0400, 0xBC00)), ram, "nothing outside the zero page is written")
        return r, {i for i, (o, n) in enumerate(zip(zp, m.peek(0, 0x100))) if o != n}

    # ---- $E3D5: room for a new string (answer 1)

    def room(self, a, flag=0x04, **kw):
        m = self.m
        m.poke(0x13, flag)
        m.poke(0xA0, [0x34, 0x12, 0x77])
        m.poke(0x8C, [0xEE, 0xEE])
        m.poke(FRESPC, [0xEE, 0xEE])
        m.poke(0x9D, [0xEE] * 3)
        return self.entered("BAS_E3D5", a=a, **kw)

    def test_the_three_are_where_the_title_calls_them(self):
        m = self.m
        self.assertEqual([m.addr(n) for n in ("BAS_E3D5", "BAS_E42A", "BAS_E604", "MON_FE12")],
                         [0xE3D5, 0xE42A, 0xE604, 0xFE12])

    def test_e3d5_takes_room_below_the_bottom(self):
        # A = the length.  $6F-$70 goes down by it; A comes back as given, X
        # and Y the block's address; $71-$72 the same address, $9D-$9F a
        # descriptor of the block, $8C-$8D what $A0-$A1 held, $13 shifted
        # right.  The block is not written
        m = self.m
        for a, x, y, p, cycles in ((0x05, 0xFB, 0x8F, 0x35, 93), (0x01, 0xFF, 0x8F, 0x35, 93),
                                   (0xFF, 0x01, 0x8F, 0xB5, 93), (0x80, 0x80, 0x8F, 0xF5, 93),
                                   (0x00, 0x00, 0x90, 0x37, 92)):
            with self.subTest(a=a):
                self.space()
                r, changed = self.room(a)
                at = 0x9000 - a
                self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, a, x, y, p))
                self.assertEqual((word(m, FRETOP), word(m, FRESPC), list(m.peek(0x9D, 3)), word(m, 0x8C)),
                                 (at, at, [a, at & 0xFF, at >> 8], 0x1234))
                self.assertEqual((m.peek(0x13)[0], list(m.peek(0xA0, 3))), (0x02, [0x34, 0x12, 0x77]))
                self.assertLessEqual(changed, self.ROOM)
                self.assertLessEqual(r.cycles, cycles)

    def test_e3d5_shifts_the_flag_at_13_right(self):
        for flag, after in ((0xFF, 0x7F), (0x81, 0x40), (0x04, 0x02)):
            with self.subTest(flag=flag):
                self.space()
                self.room(5, flag=flag)
                self.assertEqual(self.m.peek(0x13)[0], after)

    def test_e3d5_uses_only_a(self):
        # X, Y and N, V, Z, C on entry are not used; I comes back as it went in
        for x, y, p, back in ((0x00, 0x00, 0x24, 0x35), (0xFF, 0xFF, 0xE7, 0x35), (0x5A, 0xA5, 0x20, 0x31)):
            with self.subTest(x=x, y=y, p=p):
                self.space()
                r, _ = self.room(5, x=x, y=y, p=p)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x05, 0xFB, 0x8F, back))

    def test_e3d5_fits_down_to_the_end_of_arrays(self):
        # the block may begin exactly at $6D-$6E: no collection ($13 is only shifted)
        m = self.m
        self.space(arrays=0x8FFB)
        r, changed = self.room(5)
        self.assertEqual((r.outcome, r.x, r.y, m.peek(0x13)[0]), (RETURNED, 0xFB, 0x8F, 0x02))
        self.assertLessEqual(changed, self.ROOM)
        self.assertLessEqual(r.cycles, 97)

    def test_e3d5_collects_when_there_is_no_room(self):
        # one byte short: string space is collected and the request tried
        # again.  No string is in use, so the room is found under the top
        m = self.m
        self.space(arrays=0x8FFC)
        m.poke(0x8A, [0xA5])
        r, changed = self.room(5)
        self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, 0x05, 0xFB, 0x95, 0x35))
        self.assertEqual(m.peek(0x8A)[0], 0xA5, "$8A not written")
        self.assertEqual((word(m, FRETOP), m.peek(0x13)[0]), (0x95FB, 0x80))
        self.assertLessEqual(changed, self.ROOM | self.COLLECT)
        self.assertLessEqual(r.cycles, 268 + 6)                     # the reference: 268.  The collector is the port's

    def test_e3d5_reports_out_of_memory_when_collecting_does_not_help(self):
        for free in (2, 4):
            with self.subTest(free=free):
                self.setUp()
                self.space(bottom=0x9000, top=0x9000, arrays=0x9000 - free)
                r, _ = self.room(5)
                self.error(r, "?OUT OF MEMORY ERROR")
        self.setUp()
        self.space(bottom=0x9000, top=0x9000, arrays=0x8FFE)
        r, _ = self.room(0)                                         # nothing asked for: it returns
        self.assertEqual((r.outcome, r.x, r.y, r.p | 0x10), (RETURNED, 0x00, 0x90, 0x37))

    # ---- $E42A: a temporary of the descriptor in $9D-$9F (answer 2)

    def temporary(self, tempp, **kw):
        m = self.m
        self.space()
        m.poke(TEMPPT, [tempp, 0x77, 0x66])
        m.poke(0x9D, [0x05, 0x34, 0x12, 0xEE, 0xEE, 0xEE])
        m.poke(VALTYP, 0x00)
        m.poke(0xAC, 0x0A)
        return self.entered("BAS_E42A", **kw)

    def test_e42a_makes_a_temporary_of_the_descriptor(self):
        # the three bytes go to where $52 points; $A0-$A1 point at them, $53
        # too ($54 is not written), $11 becomes $FF, $52 goes up by 3.
        # Returns A = the byte from $9F, X = the new $52, Y = $FF; $A2 and
        # the rounding byte are left alone
        m = self.m
        for tempp in (0x55, 0x58, 0x5B):
            with self.subTest(tempp=tempp):
                r, changed = self.temporary(tempp, a=0xAA, x=0xBB, y=0xCC)
                self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, 0x12, tempp + 3, 0xFF, 0x34))
                self.assertEqual(list(m.peek(tempp, 3)), [0x05, 0x34, 0x12])
                self.assertEqual((list(m.peek(TEMPPT, 3)), word(m, 0xA0)), ([tempp + 3, tempp, 0x66], tempp))
                self.assertEqual((m.peek(VALTYP)[0], m.peek(0xA2)[0], m.peek(0xAC)[0]), (0xFF, 0xEE, 0x0A))
                self.assertLessEqual(changed, {TEMPPT, LASTPT, VALTYP, 0xA0, 0xA1, tempp, tempp + 1, tempp + 2})
                self.assertLessEqual(r.cycles, 66)

    def test_e42a_uses_52_as_it_stands(self):
        # any other value of $52 is used as it is; C says it was $5E or more
        m = self.m
        for tempp, p in ((0x56, 0x34), (0xF0, 0xB5)):
            with self.subTest(tempp=tempp):
                r, _ = self.temporary(tempp)
                self.assertEqual((r.outcome, r.x, r.p | 0x10), (RETURNED, tempp + 3, p))
                self.assertEqual((list(m.peek(tempp, 3)), word(m, 0xA0)), ([0x05, 0x34, 0x12], tempp))

    def test_e42a_keeps_v_d_and_i(self):
        for p, back in ((0x20, 0x30), (0x64, 0x74), (0xA7, 0x34)):
            with self.subTest(p=p):
                r, _ = self.temporary(0x55, p=p)
                self.assertEqual(r.p | 0x10, back)

    def test_e42a_with_all_three_in_use_is_formula_too_complex(self):
        r, _ = self.temporary(0x5E)
        self.error(r, "?FORMULA TOO COMPLEX ERROR")

    # ---- $E604: let go of a string (answer 3)

    def string(self, at, text_at, length=2):
        self.m.poke(at, [length, text_at & 0xFF, text_at >> 8])

    def let_go(self, at, x=0x5A, p=0x24):
        self.m.poke(0x5E, [0xEE, 0xEE])
        return self.entered("BAS_E604", a=at & 0xFF, y=at >> 8, x=x, p=p)

    def test_e604_gives_the_length_and_the_address(self):
        # (a) not the newest temporary: A = the length, X and Y the text's
        # address, $5E-$5F the same, and nothing else changes
        m = self.m
        for at, tempp, last, cycles in ((0x6000, 0x58, 0x55, 84),       # a variable's descriptor
                                        (0x0058, 0x5B, 0x55, 89),       # a slot that is not the newest
                                        (0x6055, 0x58, 0x55, 89),       # both bytes of the address count
                                        (0x0055, 0x55, 0x52, 89)):      # a slot, with no temporary in use
            with self.subTest(at=at):
                self.space()
                m.poke(TEMPPT, [tempp, last, 0x00])
                self.string(at, 0x6100)
                r, changed = self.let_go(at)
                self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0x02, 0x00, 0x61))
                self.assertEqual((word(m, 0x5E), changed), (0x6100, {0x5E, 0x5F}))
                self.assertLessEqual(r.cycles, cycles)
                if at == 0x6000:
                    self.assertEqual(r.p | 0x10, 0x35)

    def test_e604_takes_the_newest_temporary_off(self):
        # (b) $52 goes down by 3 and $53 is 3 below it; when the text is the
        # lowest string, $6F-$70 goes up by the length, which gives the room back
        m = self.m
        for tempp, text_at, length, bottom, p, cycles in ((0x58, 0x9000, 2, 0x9002, 0x34, 125),
                                                          (0x5B, 0x9000, 2, 0x9002, 0x34, 125),
                                                          (0x58, 0x90FF, 2, 0x9101, 0x35, 129),   # C: the carry
                                                          (0x58, 0x9000, 0, 0x9000, 0x36, 125),
                                                          (0x58, 0x9002, 2, 0x9000, 0x35, 108)):   # not the lowest
            with self.subTest(tempp=tempp, text_at=text_at, length=length):
                self.space(bottom=min(text_at, bottom))
                at = tempp - 3
                m.poke(TEMPPT, [tempp, at, 0x00])
                self.string(at, text_at, length)
                held = bytes(m.peek(0x55, 9))
                r, changed = self.let_go(at)
                self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, length, text_at & 0xFF, text_at >> 8, p))
                self.assertEqual((list(m.peek(TEMPPT, 3)), word(m, 0x5E), word(m, FRETOP)),
                                 ([at, at - 3, 0x00], text_at, bottom))
                self.assertLessEqual(changed, {0x5E, 0x5F, TEMPPT, LASTPT, FRETOP, FRETOP + 1})
                self.assertEqual(bytes(m.peek(0x55, 9)), held, "the descriptor is not touched")
                self.assertLessEqual(r.cycles, cycles)

    def test_e604_uses_only_a_and_y(self):
        for x, p, back in ((0x00, 0x24, 0x34), (0xFF, 0xE7, 0x74), (0x5A, 0x20, 0x30)):   # V, I as on entry
            with self.subTest(x=x, p=p):
                self.space()
                self.m.poke(TEMPPT, [0x58, 0x55, 0x00])
                self.string(0x0055, 0x9000)
                r, _ = self.let_go(0x0055, x=x, p=p & ~0x08)
                self.assertEqual((r.a, r.x, r.y, (r.p | 0x10) & ~0x40), (0x02, 0x00, 0x90, back & ~0x40))

    # ---- HomeFilerDemo's three calls (answers 1 to 3)

    def test_homefilerdemos_calls_leave_string_space_as_it_was(self):
        # from $890C, $8913 and $891A at 15.97 s: room for 255 bytes, a
        # temporary of it, and the temporary let go again.  Together they
        # leave string space and the temporaries as they were and give the
        # title, in X and Y, the address of 255 bytes under the bottom
        m = self.m
        self.space(bottom=0x763A, top=0x9600, arrays=0x4000)
        m.poke(0x13, 0x3F)
        m.poke(FRESPC, [0xFF, 0x95])
        m.poke(0x8C, [0x55, 0x00])
        m.poke(0x55, [0x04, 0xE9, 0x0A])
        m.poke(0x5E, [0x00, 0x0C])
        m.poke(0x9D, [0x81, 0x00, 0x00, 0x00, 0x01, 0x00])           # $A0-$A1 = $0100
        m.poke(VALTYP, 0xFF)
        before = bytes(m.peek(0, 0x100))
        r, changed = self.entered("BAS_E3D5", a=0xFF, x=0x01, y=0x00, p=0xB5)
        self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, 0xFF, 0x3B, 0x75, 0xB5))
        self.assertEqual(changed, self.ROOM)
        self.assertEqual((m.peek(0x13)[0], word(m, FRETOP), word(m, FRESPC), word(m, 0x8C), list(m.peek(0x9D, 3))),
                         (0x1F, 0x753B, 0x753B, 0x0100, [0xFF, 0x3B, 0x75]))
        r, changed = self.entered("BAS_E42A", a=r.a, x=r.x, y=r.y, p=0xB5)
        self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, 0x75, 0x58, 0xFF, 0x34))
        self.assertEqual(changed, {0x52, 0x53, 0x55, 0x56, 0x57, 0xA0, 0xA1})
        self.assertEqual((list(m.peek(0x52, 2)), list(m.peek(0x55, 3)), word(m, 0xA0)), ([0x58, 0x55], [0xFF, 0x3B, 0x75], 0x0055))
        r, changed = self.entered("BAS_E604", a=0x55, x=0x58, y=0x00, p=0x36)
        self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, 0xFF, 0x3B, 0x75, 0xB5))
        self.assertEqual(changed, {0x52, 0x53, 0x5E, 0x5F, 0x6F, 0x70})
        self.assertEqual((list(m.peek(0x52, 2)), word(m, 0x5E), word(m, FRETOP)), ([0x55, 0x52], 0x753B, 0x763A))
        now = bytes(m.peek(0, 0x100))
        self.assertEqual((now[0x52:0x55], now[0x6F:0x71]), (before[0x52:0x55], before[0x6F:0x71]))

    # ---- $FE12: Word Attack Editor (answer 5)

    def resume(self, status, to=0x15D4, a=0x7F, x=0x2D, y=0x04, sp=0xEA):
        m = self.m
        m.poke(0x0100 + sp + 1, [status, to & 0xFF, to >> 8])
        cpu = m.cpu
        cpu.a, cpu.x, cpu.y, cpu.sp, cpu.pc = a, x, y, sp, 0xFE12
        cpu.set_p(0x37)
        low = bytes(m.peek(0, 0x0800))
        r = m.run(200, stop_at={to})
        self.assertEqual((r.outcome, cpu.pc), (STOPPED_AT, to), r.detail)
        self.assertEqual(bytes(m.peek(0, 0x0800)), low, "nothing is written")
        return cpu.a, cpu.x, cpu.y, cpu.sp, cpu.get_p() | 0x30

    def test_fe12_resumes_the_program_from_the_frame_on_the_stack(self):
        # the title's own code switches the ROM in under itself, so the
        # processor goes on at $FE12 with a status byte and an address above
        # S, laid out as an interrupt leaves them.  Control goes to that
        # address with that status, A, X and Y untouched, S three higher
        self.assertEqual(self.resume(0x65), (0x7F, 0x2D, 0x04, 0xED, 0x75))
        for status in (0x00, 0x24, 0x30, 0xE7, 0xFF):
            with self.subTest(status=status):
                self.assertEqual(self.resume(status, to=0x6123, a=0x01, x=0x02, y=0x03, sp=0xC0),
                                 (0x01, 0x02, 0x03, 0xC3, status | 0x30))


class TestCorpus027(Entries):
    """basic.corpus.027: addresses development titles call that OpenII had
    not listed (answers 1, 3 and 4)."""

    HPAG = 0xE6

    # ---- $DD6A: a number expected (answer 3)

    def test_dd6a_a_number_returns_with_the_flags_of_bit_valtyp(self):
        m = self.m
        for valtyp, a, p_in, p_out in ((0x00, 0x00, 0x34, 0x36), (0x00, 0x00, 0x35, 0x36), (0x00, 0x00, 0xB0, 0x32),
                                       (0x40, 0x00, 0x34, 0x76), (0x40, 0x00, 0xB0, 0x72), (0x40, 0x40, 0x34, 0x74),
                                       (0x7F, 0x01, 0x34, 0x74), (0x00, 0xFF, 0x34, 0x36)):
            with self.subTest(valtyp=valtyp, a=a, p=p_in):
                m.poke(VALTYP, valtyp)
                low = bytes(m.peek(0, 0x0300))
                r = self.call("BAS_DD6A", a=a, x=0x5A, y=0x33, p=p_in)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x30), (a, 0x5A, 0x33, p_out))
                self.assertEqual(bytes(m.peek(0, 0x0100)), low[:0x100], "zero page unchanged")

    def test_dd6a_a_string_is_a_type_mismatch(self):
        for valtyp in (0xFF, 0x80):
            with self.subTest(valtyp=valtyp):
                self.setUp()
                self.m.poke(VALTYP, valtyp)
                self.error(self.call("BAS_DD6A"), "?TYPE MISMATCH ERROR")

    # ---- $E6F5: CHRGET, then a byte (answer 3)

    def test_e6f5_skips_a_character_then_reads_a_byte(self):
        m = self.m
        for text, x, a, flags, moved in ((b",7:", 0x07, 0x3A, 0x03, 2), (b"#200)", 0xC8, 0x29, 0x01, 4),
                                         (b",2*3+1:", 0x02, 0x2A, 0x01, 2), (b",  9 :", 0x09, 0x3A, 0x03, 5),
                                         (b",12:", 0x0C, 0x3A, 0x03, 3)):
            with self.subTest(text=text):
                self.text(text)
                r = self.call("BAS_E6F5", a=0x20, x=0x9D, y=0x37, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.x, r.y, r.a, r.p & 0xC3), (x, 0x00, a, flags))
                self.assertEqual(word(m, TXTPTR), TXT + moved)

    def test_e6f5_out_of_range(self):
        self.text(b",300:")
        self.error(self.call("BAS_E6F5"), "?ILLEGAL QUANTITY ERROR")

    # ---- $DEB8: a closing parenthesis (answer 4)

    def test_deb8_a_closing_parenthesis(self):
        m = self.m
        for text, a, z, c, moved in ((b"):", 0x3A, True, None, 1), (b")X", 0x58, False, True, 1),
                                     (b")7", 0x37, False, False, 1), (b")", 0x00, True, None, 1),
                                     (b")  X", 0x58, False, True, 3)):
            with self.subTest(text=text):
                self.text(text)
                r = self.call("BAS_DEB8", a=0x29, x=0x20, y=0x00, p=0x31)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, word(m, TXTPTR)), (a, 0x20, 0x00, TXT + moved))
                self.assertEqual(bool(r.p & 0x02), z)
                if c is not None:
                    self.assertEqual(bool(r.p & 0x01), c)

    def test_deb8_anything_else_is_a_syntax_error(self):
        self.text(b",")
        self.error(self.call("BAS_DEB8", a=0x29), "?SYNTAX ERROR")

    # ---- $F3D9, $F3DB, $F3DE: HGR2 without showing page 2 (answers 1, 4)

    def test_f3d9_f3db_f3de_clear_page_2_and_leave_page2_alone(self):
        m = self.m
        for addr, mixed_after in ((0xF3D9, False), (0xF3DB, False), (0xF3DE, True)):
            for a, hpag, p_in, p_out in ((0x20, 0x20, 0x34, 0x36), (0x40, 0x40, 0xF3, 0x72)):
                with self.subTest(addr=f"${addr:04X}", a=a, hpag=hpag):
                    for hi in (0x20, 0x40):
                        m.poke(hi << 8, [0xAA] * 0x2000)
                    m.poke(self.HPAG, hpag)
                    m.poke(0x1A, [0x77, 0x77])
                    m.bus.read(0xC053)                       # mixed on
                    m.bus.read(0xC054)                       # page 1 shown
                    r = self.call(addr, a=a, x=0x5A, y=0x11, p=p_in)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(m.bus.main[0x4000:0x6000], bytes(0x2000))
                    self.assertEqual(m.bus.main[0x2000:0x4000], bytes([0xAA]) * 0x2000, "page 1 untouched")
                    self.assertEqual((m.peek(self.HPAG)[0], list(m.peek(0x1A, 2))), (0x40, [0x00, 0x60]))
                    self.assertEqual((r.a, r.x, r.y, r.p | 0x30), (0x00, 0x5A, 0x00, p_out))
                    sw = m.bus.sw
                    self.assertEqual((sw.text, sw.hires, sw.page2, sw.mixed), (False, True, False, mixed_after))

    # ---- $FEB9, $FE9E, $FEA1 and $F830 (answers 1, 3, 4)

    def test_feb9_loads_the_registers_and_goes_through_pcl(self):
        # answer 1: A X Y P from $45-$48, on to ($3A) with nothing pushed
        m = self.m
        m.poke(0x0900, [0x8D, 0x00, 0x0A, 0x8E, 0x01, 0x0A, 0x8C, 0x02, 0x0A,   # STA STX STY $0A00..
                        0x08, 0x68, 0x8D, 0x03, 0x0A, 0x60])                    # PHP PLA STA $0A03 RTS
        m.poke(0x45, [0x11, 0x22, 0x33, 0xC3])
        m.poke(0x3A, [0x00, 0x09])
        r = self.call(0xFEB9, a=0x55, x=0x66, y=0x77, p=0xE5)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x0A00, 4)), [0x11, 0x22, 0x33, 0xF3])

    def test_f830_clears_the_lores_screen_and_07f8(self):
        # $F830 is VLINE's branch offset, $6D: ADC abs with $F831-$F832 as its
        # operand, then on at $F833, where CLRSCR's bytes are a jump to a
        # piece that clears $07F8 (VLLOOP, at $F831 + $6D, keeps VLINE's 461
        # cycles).  answer 1: as CLRSCR; COLOR 0, V2 $2F, GBASL/GBASH $07D0,
        # $2E $F0, A $2F, Y $FF, X kept, N and C set; basic.corpus.035
        # answer 6: $07F8 $00, the other screen holes untouched
        m = self.m
        m.poke(0x0400, [0x55] * 0x400)
        before = bytearray(m.peek(0, 0x100))
        r = self.call(0xF830, a=0xF8, x=0x9D, y=0x30, p=0x34)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x30), (0x2F, 0x9D, 0xFF, 0xB5))
        for a, v in ((0x30, 0x00), (0x2D, 0x2F), (0x26, 0xD0), (0x27, 0x07), (0x2E, 0xF0)):
            before[a] = v
        self.assertEqual(bytes(m.peek(0, 0x100)), bytes(before), "zero page")
        screen = m.peek(0x0400, 0x400)
        rows = [base + third * 0x28 for base in range(0x0000, 0x0400, 0x80) for third in range(3)]
        self.assertEqual({screen[r + c] for r in rows for c in range(40)}, {0x00}, "every block black")
        holes = {base + 0x78 + i for base in range(0, 0x400, 0x80) for i in range(8)}
        self.assertEqual(screen[0x3F8], 0x00, "$07F8")
        self.assertEqual({screen[h] for h in holes - {0x3F8}}, {0x55}, "the other screen holes left alone")

    def test_fe9e_and_fea1_set_a_hook(self):
        # answers 3, 4: Z set at $FE9E: (X) := Y, $FD; Z clear, or $FEA1:
        # (X) := $00, A OR $C0, and A returns that byte, Y $00.  C kept; Z
        # set and N clear as in every measured return (BROADSID P $37 to
        # $37, CaveOfTime1 and 2 $B4 to $36); V masked.
        m = self.m
        r = self.call(0xFE9E, a=0xD0, x=0x98, y=0x07, p=0x37)
        self.assertEqual((r.outcome, list(m.peek(0x98, 2)), r.a, r.x, r.y), (RETURNED, [0x07, 0xFD], 0xFD, 0x98, 0x07))
        self.assertEqual(r.p & 0x83, 0x03)
        for addr in (0xFE9E, 0xFEA1):
            for c in (0, 1):
                with self.subTest(addr=hex(addr), c=c):
                    r = self.call(addr, a=0x07, x=0x36, y=0x0F, p=0xB4 | c)
                    self.assertEqual((r.outcome, list(m.peek(0x36, 2)), r.a, r.x, r.y),
                                     (RETURNED, [0x00, 0xC7], 0xC7, 0x36, 0x00))
                    self.assertEqual(r.p & 0x83, 0x02 | c)
        # X = $FF wraps: the high byte to $00
        m.poke(0x00, [0x55])
        r = self.call(0xFEA1, a=0x07, x=0xFF, y=0x0F, p=0xB4)
        self.assertEqual((m.peek(0xFF)[0], m.peek(0x00)[0]), (0x00, 0xC7))

    # open.differences.004 answer 3: P on return by the last key, X $38,
    # Y $F0, INTCXROM off; A on entry $00 $07 $08 $0F $10 $C7 $D0 $FD.
    FE_AS = (0x00, 0x07, 0x08, 0x0F, 0x10, 0xC7, 0xD0, 0xFD)
    FE_P = {   # key: ($FEA1 and $FE9E with Z clear, $FE9E with Z set)
        0x8D: ((0x36, 0x34, 0x34, 0x34, 0x36, 0x34, 0x36, 0x34),
               (0x36, 0x34, 0x34, 0x34, 0x36, 0x34, 0x36, 0x34)),
        0xC1: ((0x74,) * 8,
               (0x76, 0x74, 0x76, 0x74, 0x76, 0x74, 0x74, 0x74)),
        0xB1: ((0x36, 0x34, 0x36, 0x34, 0x34, 0x34, 0x34, 0x34),
               (0x36, 0x34, 0x36, 0x34, 0x34, 0x34, 0x34, 0x34)),
    }

    def fe_call(self, addr, a, p, key, strobe=False):
        m = self.m
        m.bus.kbd_latch, m.bus.kbd_strobe = key, strobe
        m.poke(0x38, [0x11, 0x22])
        m.bus.events.clear()
        r = self.call(addr, a=a, x=0x38, y=0xF0, p=p)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return r, [(e.kind, e.addr) for e in m.bus.events]

    def test_fe9e_and_fea1_flags_follow_c015(self):
        m = self.m
        for key, (zc, zs) in self.FE_P.items():
            for i, a in enumerate(self.FE_AS):
                for addr, p_in, want in ((0xFEA1, 0x34, zc[i]), (0xFEA1, 0x36, zc[i]), (0xFEA1, 0xB4, zc[i]),
                                         (0xFE9E, 0x34, zc[i]), (0xFE9E, 0x36, zs[i])):
                    with self.subTest(key=f"${key:02X}", addr=f"${addr:04X}", a=f"${a:02X}", p=f"${p_in:02X}"):
                        r, io = self.fe_call(addr, a, p_in, key, strobe=(i % 2 == 0))
                        self.assertEqual(r.p | 0x30, want)
                        if addr == 0xFE9E and p_in & 0x02:
                            self.assertEqual((r.a, r.y, list(m.peek(0x38, 2))), (0xFD, 0xF0, [0xF0, 0xFD]))
                        else:
                            self.assertEqual((r.a, r.y, list(m.peek(0x38, 2))), (a | 0xC0, 0x00, [0x00, a | 0xC0]))
                        self.assertEqual(r.x, 0x38)
                        self.assertEqual(io, [("r", 0xC015), ("w", 0xC007), ("w", 0xC006)])
                        self.assertFalse(m.bus.sw.intcxrom)

    def test_fe9e_and_fea1_with_intcxrom_on_leave_it_on(self):
        # answer 3: N set as well ($FEA1, last key Return: $B4 for all eight
        # values of A; $FE9E with Z clear is the same), and no write of $C006
        m = self.m
        for addr in (0xFEA1, 0xFE9E):
            for a in self.FE_AS:
                with self.subTest(addr=f"${addr:04X}", a=f"${a:02X}"):
                    m.bus.sw.intcxrom = True
                    r, io = self.fe_call(addr, a, 0x34, 0x8D)
                    self.assertEqual(r.p | 0x30, 0xB4)   # ($FE9E with Z clear is $FEA1's)
                    self.assertEqual(io, [("r", 0xC015), ("w", 0xC007)])
                    self.assertTrue(m.bus.sw.intcxrom)
                    m.bus.sw.intcxrom = False


class TestCorpus025(Entries):
    """basic.corpus.025 answer 5: $FC10, $FBE4 and $FF70, which
    cracking_utils1, TennisChampionship and FIREORGN CALL."""

    def window(self, left=0, width=40, top=0, bottom=24, ch=0, cv=0):
        self.m.poke(0x20, [left, width, top, bottom, ch, cv])

    # ---- $FC10: the cursor a column left

    def test_fc10_within_the_row(self):
        m = self.m
        for ch, p in ((5, 0x34), (1, 0x36), (39, 0x34)):
            for c in (0, 1):
                with self.subTest(ch=ch, c=c):
                    self.window(ch=ch, cv=5)
                    m.poke(0x28, [0x11, 0x22])
                    r = self.call("MON_FC10", a=0x5A, x=0x9D, y=0x10, p=0x34 | c)
                    self.assertEqual((r.outcome, r.a, r.x, r.y, r.p | 0x10), (RETURNED, 0x5A, 0x9D, 0x10, p | c))
                    self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)), (ch - 1, 5, 0x2211))

    def test_fc10_from_column_0_up_a_row(self):
        m = self.m
        screen = bytes(m.peek(0x0400, 0x400))
        zp = bytearray(m.peek(0, 0x100))
        self.window(ch=0, cv=5)
        zp[0x20:0x26] = m.peek(0x20, 6)
        r = self.call("MON_FC10", a=0x11, x=0x22, y=0x33, p=0x35)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x00, 0x22, 0x33, 0x36))
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)), (39, 4, 0x0600))
        zp[0x24], zp[0x25], zp[0x28], zp[0x29] = 39, 4, 0x00, 0x06
        self.assertEqual(bytes(m.peek(0, 0x100)), bytes(zp), "only $24, $25, $28, $29")
        self.assertEqual(bytes(m.peek(0x0400, 0x400)), screen, "no screen cell")
        self.window(ch=0, cv=23)
        r = self.call("MON_FC10")
        self.assertEqual((r.a, m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)), (0x50, 39, 22, 0x0750))
        self.window(left=5, width=20, top=3, ch=0, cv=5)
        self.call("MON_FC10")
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)), (19, 4, 0x0605))
        self.window(ch=200, cv=5)                     # as 0
        self.call("MON_FC10")
        self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0]), (39, 4))

    def test_fc10_on_or_above_the_top_row_keeps_the_row(self):
        m = self.m
        for top, width, cv, a, p in ((0, 40, 0, 0x00, 0x37), (3, 20, 3, 0x03, 0x37), (5, 40, 2, 0x05, 0x35)):
            with self.subTest(top=top, cv=cv):
                self.window(top=top, width=width, ch=0, cv=cv)
                m.poke(0x28, [0x11, 0x22])
                r = self.call("MON_FC10", a=0xEE, x=0x22, y=0x33, p=0x34)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (a, 0x22, 0x33, p))
                self.assertEqual((m.peek(0x24)[0], m.peek(0x25)[0], word(m, 0x28)), (width - 1, cv, 0x2211))

    def test_fc10_cracking_utils1s_first_call(self):
        m = self.m
        self.window(ch=1, cv=5)
        r = self.call("MON_FC10", a=0xFC, x=0x9D, y=0x10, p=0x34, sp=0xF6)
        self.assertEqual((r.a, r.x, r.y, r.p | 0x10, m.peek(0x24)[0]), (0xFC, 0x9D, 0x10, 0x36, 0))

    # ---- $FBE4: a tone of Y toggles

    def test_fbe4_toggles_the_speaker_y_times(self):
        # 546 cycles a toggle, + 5 from the first instruction to the first
        # after the return; this harness counts the JSR's 6 as well
        m = self.m
        ram = bytes(m.peek(0, 0xC000))
        for y, n in ((1, 1), (2, 2), (0x10, 16), (0, 256)):
            with self.subTest(y=y):
                m.bus.events.clear()
                r = self.call("MON_FBE4", a=0x11, x=0x9D, y=y, p=0xF4, max_cycles=200_000)
                self.assertEqual((r.outcome, r.x, r.y, r.p & 0xC3), (RETURNED, 0x9D, 0x00, 0x03))
                self.assertEqual(r.cycles, 546 * n + 5 + 6)
                self.assertEqual([e.addr for e in m.bus.events if 0xC000 <= e.addr <= 0xC0FF], [0xC030] * n)
        after = bytes(m.peek(0, 0xC000))
        for lo, hi in ((0x0000, 0x0100), (0x0200, TRAMP), (TRAMP + 5, 0xC000)):   # (the trampoline, the stack)
            self.assertEqual(after[lo:hi], ram[lo:hi], "no RAM changed")

    def test_fbe4_tennischampionships_call(self):
        r = self.call("MON_FBE4", a=0xFB, x=0x9D, y=0xE4, p=0xB4, sp=0xF6, max_cycles=200_000)
        self.assertEqual((r.x, r.y, r.p | 0x10, r.cycles), (0x9D, 0x00, 0x37, 124_493 + 6))

    # ---- $FF70: the input buffer's line as Monitor commands

    def test_ff70_runs_the_line_in_the_buffer_then_waits_at_the_prompt(self):
        m = self.m
        m.poke(0x0200, [c | 0x80 for c in b"1000:A1 B2 C3\r"])
        m.poke(0x31, 0xFF)                            # not read
        r = self.call("MON_FF70", a=0xFF, x=0x9D, y=0x70, max_cycles=3_000_000)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertEqual(list(m.peek(0x1000, 3)), [0xA1, 0xB2, 0xC3])
        self.assertEqual(m.peek(0x33)[0], 0xAA, "the '*' prompt")
        self.assertEqual(self.s.screen()[m.peek(0x25)[0]].rstrip(), "*")
        # a line that only names an address shows it, whatever mode $31 holds
        m.poke(0x0200, [c | 0x80 for c in b"1000\r"])
        m.poke(0x31, 0x02)                            # (OpenII's ':' mode)
        r = self.call("MON_FF70", max_cycles=3_000_000)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertIn("1000- A1", "\n".join(self.s.screen()))

    def test_ff70_from_basic_goes_on_through_g(self):
        # answer 5: store three bytes, N, then D823G (NEWSTT): the program
        # goes on at the statement after the CALL
        out = self.s.out(
            "NEW",
            '10 A$ = "1000:A1 B2 C3 N D823G": FOR I = 1 TO LEN (A$): POKE 511 + I, ASC ( MID$ (A$,I,1)) + 128: NEXT',
            '15 CALL -144: PRINT "SAME LINE"',
            '20 PRINT PEEK (4096);" ";PEEK (4097);" ";PEEK (4098)',
            "RUN")
        self.assertEqual([ln.strip() for ln in out if ln.strip()], ["SAME LINE", "161 178 195"])

    def test_ff70_g_reaches_its_target_with_one_return_address(self):
        # answer 5: FIREORGN's calls enter $FF70 with S $F6, then $F2: the
        # first one's D823G left BASIC at $F4, 2 below; basic.corpus.036
        # answer 2: under G's return address lies the CALL's
        m = self.m
        m.poke(0x1000, [0xBA, 0x8E, 0x00, 0x03, 0x60])           # TSX: STX $0300: RTS
        m.poke(0x0200, [c | 0x80 for c in b"1000G\r"])
        r = self.call("MON_FF70", sp=0xF0, max_cycles=3_000_000)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, r.detail)
        self.assertEqual(m.peek(0x0300)[0], 0xEE - 2, "the entry's S is $EE")

    def test_ff70_from_basic_goes_on_with_s_4_lower(self):
        # answer 5: "S is 4 lower than before the CALL": G's return address
        # and the CALL's own stay.  A routine called before and after
        # stores the S it is entered with
        out = self.s.out(
            "NEW",
            '10 A$ = "N D823G": FOR I = 1 TO LEN (A$): POKE 511 + I, ASC ( MID$ (A$,I,1)) + 128: NEXT',
            "12 POKE 768,186: POKE 769,142: POKE 770,16: POKE 771,3: POKE 772,96",
            "14 CALL 768: S = PEEK (784)",
            "15 CALL -144: CALL 768: PRINT S - PEEK (784)",
            "RUN")
        self.assertEqual([ln.strip() for ln in out if ln.strip()], ["4"])


def fac025(v: float) -> list[int]:
    """$9D-$A2 for v: exponent, four mantissa bytes (top bit set), sign."""
    if v == 0:
        return [0, 0, 0, 0, 0, 0]
    sign, v, e = (0x80 if v < 0 else 0x00), abs(v), 0
    while v >= 1:
        v, e = v / 2, e + 1
    while v < 0.5:
        v, e = v * 2, e - 1
    m = round(v * 2 ** 32)
    return [0x80 + e] + list(m.to_bytes(4, "big")) + [sign]


class TestCorpus025Basic(Entries):
    """basic.corpus.025 answers 1-4 and 6: STR$, HTAB 0, a length of 0 in
    MID$, $E6FB's rule, LIST inside a program."""

    def test_str_and_print_take_the_space_the_reference_does(self):     # answer 1
        s = self.s
        self.assertEqual(s.out('A$="":B$="":X=FRE(0):A$=STR$(12):B$=STR$(34):PRINT A$+B$;" ";X-FRE(0)'),
                         ["1234 4"])
        self.assertEqual(s.out("PRINT STR$(1200)+STR$(0)"), ["12000"])
        self.assertEqual(s.out("PRINT STR$(-12)+STR$(34)+STR$(-5)"), ["-1234-5"])
        self.assertEqual(s.out("X=FRE(0): PRINT 12345;: PRINT X-FRE(0)"), ["123450"])

    def htab(self, n, cols80=False):
        s = self.s
        s.type(f'HOME: VTAB 5: HTAB {n}: PRINT "X";: POKE 768,PEEK(36): POKE 769,PEEK(37)'
               + (": POKE 770,PEEK(1403)" if cols80 else ""))
        rows = s.m.bus.text_lines(cols80=True) if cols80 else s.screen()
        at = [(r, ln.index("X")) for r, ln in enumerate(rows) if "X" in ln]
        return at, list(s.m.peek(0x0300, 3 if cols80 else 2)), rows

    def test_htab_0_counts_as_256(self):                                 # answer 2
        for n, at, ch_cv in ((0, (10, 15), [0x10, 0x0A]), (1, (4, 0), [1, 4]), (40, (4, 39), [0, 5]),
                             (41, (5, 0), [1, 5]), (81, (6, 0), [1, 6]), (255, (10, 14), [0x0F, 0x0A])):
            with self.subTest(n=n):
                got, mem, _ = self.htab(n)
                self.assertEqual((got, mem), ([at], ch_cv))
        _, _, rows = self.htab(256)
        self.assertIn("?ILLEGAL QUANTITY ERROR", rows)

    def test_htab_0_in_80_columns(self):                                 # answer 2, after PR#3
        self.s.type("PR#3")
        for n, at, col in ((0, (7, 15), 0x10), (1, (4, 0), 0x01), (40, (4, 39), 0x28), (41, (4, 40), 0x29),
                           (81, (5, 0), 0x01), (255, (7, 14), 0x0F)):
            with self.subTest(n=n):
                got, mem, _ = self.htab(n, cols80=True)
                self.assertEqual((got, mem), ([at], [0, at[0], col]))

    def test_a_length_of_0_in_mid_but_not_left_or_right(self):           # answer 3
        err = ["<", "?ILLEGAL QUANTITY ERROR"]
        for e, want in (('MID$("AB",1,0)', ["<>"]), ('MID$("AB",3,0)', ["<>"]), ('LEFT$("AB",0)', err),
                        ('RIGHT$("AB",0)', err), ('MID$("AB",0)', err), ('MID$("AB",0,1)', err),
                        ('MID$("AB",1,256)', err), ('MID$("AB",2,0)', ["<>"]), ('MID$("",1,0)', ["<>"]),
                        ('MID$("AB",3)', ["<>"]), ('MID$("AB",4)', ["<>"]), ('MID$("AB",255,255)', ["<>"]),
                        ('MID$("AB",1,255)', ["<AB>"]), ('RIGHT$("AB",3)', ["<AB>"]),
                        ('LEFT$("AB",256)', err), ('MID$("AB",256)', err)):
            with self.subTest(e=e):
                self.assertEqual(self.s.out(f'PRINT "<";{e};">"'), want)

    def test_chr_and_pdl_still_refuse_a_string(self):
        # $E6FB lost its type check (answer 4); these two kept theirs
        for e in ('PRINT CHR$("A")', 'PRINT PDL("A")'):
            with self.subTest(e=e):
                self.assertEqual(self.s.out(e), ["", "?TYPE MISMATCH ERROR"])

    # ---- $E6FB (answer 4)

    def e6fb(self, v, text=b":", valtyp=0x00, ac=0x00, a4=0x00, **kw):
        m = self.m
        m.poke(0x9D, fac025(v) if isinstance(v, (int, float)) else v)
        m.poke(VALTYP, valtyp)
        m.poke(0xAC, ac)
        m.poke(0xA4, a4)
        self.text(text)
        kw.setdefault("p", 0x24)
        return self.call("BAS_E6FB", **kw)

    def test_f504_walks_every_row_of_both_pages(self):
        m = self.m
        for page in (0x20, 0x40):
            m.poke(0xE6, page)
            m.poke(0x26, [0x00, page])
            for y in range(1, 193):
                with self.subTest(page=page, y=y):
                    self.call(0xF504, max_cycles=2_000)
                    y0 = y % 192
                    want = (page << 8) + (y0 & 7) * 0x400 + ((y0 >> 3) & 7) * 0x80 + (y0 >> 6) * 0x28
                    self.assertEqual(word(m, 0x26), want)

    def test_e6fb_oilrigs_call_makes_no_type_check(self):
        m = self.m
        r = self.e6fb([0x81, 0x80, 0, 0, 0, 0], valtyp=0xFF, a=0x81, x=0x40, y=0x00, p=0xB4, sp=0xF4)
        self.assertEqual((r.outcome, r.x, r.y), (RETURNED, 0x01, 0x00))
        self.assertEqual(list(m.peek(0x9D, 6)), [0x81, 0, 0, 0, 1, 0])

    def test_e6fb_returns_the_whole_part_from_0_to_255(self):
        m = self.m
        for v, x in ((0, 0), (0.25, 0), (0.5, 0), (0.99, 0), (1, 1), (1.5, 1), (1.99, 1), (2, 2), (100, 100),
                     (200, 200), (255, 255), (255.5, 255), (255.996, 255)):
            for valtyp in (0x00, 0xFF):
                with self.subTest(v=v, valtyp=valtyp):
                    r = self.e6fb(v, valtyp=valtyp)
                    self.assertEqual((r.outcome, r.x, r.y), (RETURNED, x, 0))
                    if v:
                        self.assertEqual((m.peek(0x9D)[0], list(m.peek(0x9E, 4)), m.peek(0xA2)[0]),
                                         (fac025(v)[0], [0, 0, 0, x], 0))
        r = self.e6fb(255.996, ac=0xFF)                 # $AC on entry does not round up
        self.assertEqual(r.x, 255)

    def test_e6fb_refuses_256_and_up_and_any_negative(self):
        for v in (256, 256.5, 1000, 32767, 32768, 65535, 65536, 1e6, 2 ** 23, 2 ** 24, 2 ** 31, 2 ** 32, 1e10,
                  1e30, -0.25, -0.5, -0.99, -1, -1.5, -255, -256):
            with self.subTest(v=v):
                r = self.e6fb(v)
                self.assertNotEqual(r.outcome, RETURNED)
                self.assertIn("?ILLEGAL QUANTITY ERROR", self.s.screen())
        self.assertNotEqual(self.e6fb([0x81, 0x80, 0, 0, 0, 0x80]).outcome, RETURNED, "negative: $A2 bit 7")
        self.assertEqual(self.e6fb([0x81, 0x80, 0, 0, 0, 0x01]).x, 1)

    def test_e6fb_reads_a4(self):
        for v, a4 in ((200, 0x01), (200, 0x80), (200, 0xFF), (1, 0xFF)):
            with self.subTest(v=v, a4=a4):
                self.assertNotEqual(self.e6fb(v, a4=a4).outcome, RETURNED)

    def test_e6fb_returns_chrgots_character_and_flags(self):
        m = self.m
        for text, a, p in ((b":", 0x3A, 0x37), (b"", 0x00, 0x37), (b"A", 0x41, 0x35), (b"5", 0x35, 0x34),
                           (b",", 0x2C, 0x35)):
            with self.subTest(text=text):
                r = self.e6fb(200, text=text)
                self.assertEqual((r.a, r.p | 0x10, word(m, TXTPTR)), (a, p, TXT))
        r = self.e6fb(200, text=b" :")
        self.assertEqual((r.a, word(m, TXTPTR)), (0x3A, TXT + 1), "a space skipped")

    # ---- LIST in a program (answer 6)

    def test_list_in_a_program_goes_on(self):
        progs = (
            (('10 PRINT "A": LIST 20: PRINT "B"', '20 PRINT "C"'), ["A", "", ' 20  PRINT "C"', "B", "C"]),
            (('10 PRINT "A": LIST : PRINT "B"', '20 PRINT "C"'),
             ["A", "", ' 10  PRINT "A": LIST : PRINT "B"', ' 20  PRINT "C"', "B", "C"]),
            (('10 PRINT "A": LIST 20,20: PRINT "B"', '20 PRINT "C"'), ["A", "", ' 20  PRINT "C"', "B", "C"]),
            (('10 PRINT "A": LIST 20', '20 PRINT "C"'), ["A", "", ' 20  PRINT "C"', "C"]),
            # one CR more when it stops at a line past the range than off the end
            (('10 PRINT "A": LIST 20: PRINT "B"', '20 PRINT "C"', '30 PRINT "D"'),
             ["A", "", ' 20  PRINT "C"', "", "B", "C", "D"]),
            (('10 PRINT "A": LIST 15: PRINT "B"', '20 PRINT "C"'), ["A", "", "", "B", "C"]),
            (('10 PRINT "A": LIST 30: PRINT "B"', '20 PRINT "C"'), ["A", "", "B", "C"]),
            (('10 PRINT "A"', '20 LIST 10', '30 PRINT "C"'), ["A", "", ' 10  PRINT "A"', "", "C"]),
            # the CR before the first line: after PRINT "A"; the row reads A
            (('10 PRINT "A";: LIST 20: PRINT "B"', '20 PRINT "C"'), ["A", ' 20  PRINT "C"', "B", "C"]),
        )
        for lines, want in progs:
            with self.subTest(lines=lines):
                self.assertEqual(Session().out("NEW", *lines, "RUN"), want)

    def test_a_new_variable_is_its_name_and_five_zeros(self):
        # OpenII made a loop of BASIC's five stores (room for basic.corpus.025)
        s, m = self.s, self.m
        s.type("NEW")
        vartab = word(m, 0x69)
        m.poke(vartab, [0xFF] * 32)
        s.type("B% = 1")
        self.assertEqual(list(m.peek(vartab, 7)), [0xC2, 0x80, 0x00, 0x01, 0x00, 0x00, 0x00])

    # ---- $F504 (answer 7)

    def test_f504_moves_the_hi_res_row_pointer_down_a_line(self):
        # Writes only $26-$27; A = the new $27, X and Y kept.
        m = self.m
        for hpag, old, new in ((0x20, 0x21D0, 0x25D0), (0x20, 0x2000, 0x2400), (0x20, 0x3DD0, 0x2250),
                               (0x20, 0x3C00, 0x2080), (0x20, 0x3C80, 0x2100), (0x20, 0x3F80, 0x2028),
                               (0x20, 0x3FA8, 0x2050), (0x20, 0x3FD0, 0x2000), (0x40, 0x4000, 0x4400),
                               (0x40, 0x5C00, 0x4080), (0x40, 0x5F80, 0x4028), (0x40, 0x5FD0, 0x4000),
                               (0x20, 0x5F80, 0x2028), (0x40, 0x3F80, 0x4028)):
            with self.subTest(hpag=hpag, old=hex(old)):
                m.poke(0xE6, hpag)
                m.poke(0x26, [old & 0xFF, old >> 8])
                zp = bytearray(m.peek(0, 0x100))
                r = self.call(0xF504, a=0x1C, x=0x00, y=0x0A, p=0x34, max_cycles=2_000)
                self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, new >> 8, 0x00, 0x0A))
                zp[0x26], zp[0x27] = new & 0xFF, new >> 8
                self.assertEqual(bytes(m.peek(0, 0x100)), bytes(zp), "only $26-$27")
        m.poke(0xE6, 0x20)
        m.poke(0x26, [0xD0, 0x21])
        r = self.call(0xF504, a=0x1C, x=0x00, y=0x0A, p=0x34, sp=0xEC, max_cycles=2_000)
        self.assertLessEqual(r.cycles, 23 + 6, "QUESTRN0's first call: 23 on the reference")

    def test_pr_and_in_set_their_own_hook_and_nothing_else(self):
        # PR# and IN# share one body now (room for $F504): PR#n / IN#n the
        # hook := $Cn00 through $FEA1, 0 the screen / the keyboard
        s, m = self.s, self.m
        cout1, keyin = m.syms["COUT1"], m.syms["KEYIN"]
        m.poke(0x3E, 0x5A)
        s.type("PR#5: POKE 768,PEEK(54): POKE 769,PEEK(55): POKE 770,PEEK(56): POKE 771,PEEK(57): PR#0:"
               " POKE 772,PEEK(54): POKE 773,PEEK(55): POKE 774,PEEK(56): POKE 775,PEEK(57)")
        self.assertEqual(list(m.peek(0x0300, 8)), [0x00, 0xC5, keyin & 0xFF, keyin >> 8,
                                                   cout1 & 0xFF, cout1 >> 8, keyin & 0xFF, keyin >> 8])
        s.type("IN#6: POKE 768,PEEK(54): POKE 769,PEEK(55): POKE 770,PEEK(56): POKE 771,PEEK(57): IN#0:"
               " POKE 772,PEEK(54): POKE 773,PEEK(55): POKE 774,PEEK(56): POKE 775,PEEK(57)")
        self.assertEqual(list(m.peek(0x0300, 8)), [cout1 & 0xFF, cout1 >> 8, 0x00, 0xC6,
                                                   cout1 & 0xFF, cout1 >> 8, keyin & 0xFF, keyin >> 8])
        s.type("POKE 62,90: PR#5: POKE 768,PEEK(62): PR#0")
        self.assertEqual(m.peek(0x0300)[0], 0x5A, "PR#n writes no $3E")
        self.assertEqual(s.out("PR#8"), ["", "?ILLEGAL QUANTITY ERROR"])


class TestCarry001(Entries):
    """monitor.carry.001: the flags INIT, HOME, SETNORM, SETVID and SETKBD
    return (answer 1), and $FE98 (answer 2), which CarmenWorld2 calls with
    carry set."""

    D, I, C = 0x08, 0x04, 0x01

    def test_the_five_entries_keep_d_i_and_c(self):
        # answer 1: every flag in both states; D, I and C come back as they
        # went in (SETNORM's V too); N, V and Z as stated, whatever they were
        m = self.m
        want = {0xFB2F: (0x00, 0x02, False), 0xFC58: (0x00, 0x02, False), 0xFE93: (0x00, 0x02, False),
                0xFE89: (0x00, 0x02, False), 0xFE84: (0x80, 0x00, True)}
        for addr, (n, z, v_kept) in want.items():
            regs = {}
            for p in (0x24, 0x25, 0x26, 0xA4, 0x64, 0x2C, 0x20, 0xE7):
                with self.subTest(addr=f"${addr:04X}", p=f"${p:02X}"):
                    m.poke(0x20, [0, 40, 0, 24, 0, 0])
                    r = self.call(addr, a=0x00, x=0x5A, y=0x11, p=p)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    keep = self.D | self.I | self.C | (0x40 if v_kept else 0)
                    self.assertEqual(r.p & keep, p & keep, "kept as they went in")
                    self.assertEqual((r.p & 0x80, r.p & 0x02), (n, z), "N and Z")
                    if not v_kept:
                        self.assertEqual(r.p & 0x40, 0, "V clear")
                    if not p & self.D:
                        regs.setdefault((r.a, r.x, r.y), []).append(p)
            self.assertEqual(len(regs), 1, f"${addr:04X}: A, X, Y the same whatever the flags: {regs}")

    def test_fe98_with_carry_set_sets_the_hook_x_names(self):
        # answer 2 (a): CarmenWorld2's call: A $FD X $36 Y $F0 P $37 returns
        # A $FD X $36 Y $00, C and Z set, N and V clear, the hook $00 $FD;
        # $38-$39 and $3E not changed.  (c): A $00, $07, $C3 give $C0, $C7,
        # $C3; Y makes no difference; X $38 changes KSW instead.
        m = self.m
        for a, x, y, hook in ((0xFD, 0x36, 0xF0, 0xFD), (0x00, 0x36, 0x00, 0xC0), (0x07, 0x36, 0x12, 0xC7),
                              (0xC3, 0x36, 0xF0, 0xC3), (0xFD, 0x38, 0xF0, 0xFD)):
            with self.subTest(a=f"${a:02X}", x=f"${x:02X}", y=f"${y:02X}"):
                m.poke(0x36, [0x11, 0x22, 0x33, 0x44])
                m.poke(0x3E, [0x77])
                r = self.call(0xFE98, a=a, x=x, y=y, p=0x37)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y), (hook, x, 0x00))
                self.assertEqual(r.p & 0xC3, 0x03, "C and Z set, N and V clear")
                other = 0x38 if x == 0x36 else 0x36
                self.assertEqual(list(m.peek(x, 2)), [0x00, hook])
                self.assertEqual(list(m.peek(other, 2)), [0x11, 0x22] if other == 0x36 else [0x33, 0x44])
                self.assertEqual(m.peek(0x3E)[0], 0x77, "$3E not changed")

    @openii_only("OpenII leaves this form out and traps; the reference prints (answer 2 d)")
    def test_fe98_with_carry_clear_is_not_supported(self):
        # answer 2 (d): output in the form of the Monitor's Verify command,
        # which OpenII does not do: it stops at its trap, never a hook change
        m = self.m
        m.poke(0x36, [0x11, 0x22])
        r = self.call(0xFE98, a=0xFD, x=0x36, y=0xF0, p=0x36)
        self.assertEqual(r.outcome, TRAP_UNSUPPORTED, r.detail)
        self.assertEqual(list(m.peek(0x36, 2)), [0x11, 0x22])


class TestCorpus030(Entries):
    """basic.corpus.030: $E108, $DB41, $E764 and $EB21, which softporn
    enters.  Direct calls as the lab made them: FAC $9D-$A2, $AC its
    rounding byte; P as the trampoline returns it, compared with B and bit 5
    set."""

    FAC, FACOV = 0x9D, 0xAC
    HOOK = [0x8E, 0x3F, 0x03, 0xAE, 0x3E, 0x03, 0x9D, 0x40, 0x03,
            0xEE, 0x3E, 0x03, 0xAE, 0x3F, 0x03, 0x60]

    def hook(self):
        m = self.m
        m.poke(0x0310, self.HOOK)
        m.poke(0x033E, [0])
        m.poke(0x36, [0x10, 0x03])
        m.poke(0xF1, [0x01])
        m.poke(0xF3, [0x00])

    def sent(self) -> bytes:
        return bytes(self.m.peek(0x0340, self.m.peek(0x033E)[0]))

    # ---- $E108 (answer 1)

    def test_e108_makes_a_whole_number_of_the_fac(self):
        m = self.m
        for value, hi, lo in ((5, 0x00, 0x05), (1000, 0x03, 0xE8), (32767, 0x7F, 0xFF)):
            with self.subTest(value=value):
                f = fac(value)
                m.poke(self.FAC, f)
                r = self.call("BAS_E108", a=0x55, x=0x66, y=0x77, p=0xE7)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(self.FAC, 6)), [f[0], 0x00, 0x00, hi, lo, f[5]])
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x00, 0x9D, 0x00, 0x02), "Z set, N and C clear")

    def test_e108_drops_a_fraction(self):
        m = self.m
        m.poke(self.FAC, fac(0.5))
        r = self.call("BAS_E108")
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x9E, 4)), [0, 0, 0, 0])
        self.assertEqual((r.a, m.peek(self.FACOV)[0], r.p & 0x83), (0x80, 0x80, 0x80))

    def test_e108_refuses_negative_and_too_large(self):
        for value in (-1, 32768, 40000):
            with self.subTest(value=value):
                self.m.poke(self.FAC, fac(value))
                self.error(self.call("BAS_E108"), "?ILLEGAL QUANTITY ERROR")

    # ---- $DB41 (answer 2)

    def test_db41_prints_x_characters_from_index(self):
        m = self.m
        m.poke(0x4000, [0x41, 0x42, 0x43, 0x44, 0x45, 0x46])
        for x, y in ((1, 0), (2, 1), (3, 2), (4, 0)):
            with self.subTest(x=x, y=y):
                self.hook()
                m.poke(0x5E, [0x00, 0x40])
                r = self.call("BAS_DB41", x=x, y=y)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.sent(), bytes(0xC1 + i for i in range(x)), "from the first, whatever Y is")
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x41 + x - 1, 0x00, x, 0x03))
                self.assertEqual(list(m.peek(0x5E, 2)), [0x00, 0x40])

    def test_db41_with_x_zero_prints_nothing(self):
        m = self.m
        self.hook()
        m.poke(0x5E, [0x00, 0x40])
        r = self.call("BAS_DB41", a=0x12, x=0x00, y=0x34, p=0x24)
        self.assertEqual((r.outcome, self.sent(), r.x, r.p & 0xC3), (RETURNED, b"", 0x00, 0x02))

    # ---- $E764 (answer 3)

    def test_e764_peeks_the_fac_address_and_keeps_linnum(self):
        m = self.m
        m.poke(0x4000, [0x5A])
        for value in (16384, 16384.25):
            with self.subTest(value=value):
                m.poke(self.FAC, fac(value))
                m.poke(0x50, [0x34, 0x12])
                r = self.call("BAS_E764", a=0x89, x=0x9D, y=0x00, p=0xB4)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(self.FAC, 6)), [0x87, 0xB4, 0x00, 0x00, 0x00, 0x00], "90")
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (0x87, 0x5A, 0x00, 0x80))
                self.assertEqual(list(m.peek(0x50, 2)), [0x34, 0x12], "LINNUM kept")

    def test_e764_refuses_65536(self):
        self.m.poke(self.FAC, fac(65536))
        self.error(self.call("BAS_E764"), "?ILLEGAL QUANTITY ERROR")

    # ---- $EB21 (answer 3)

    def test_eb21_packs_the_rounded_fac_at_93(self):
        m = self.m
        for f, ov, packed, p in (([0x81, 0x80, 0, 0, 0, 0x00], 0x00, [0x81, 0x00, 0, 0, 0], 0x80),
                                 ([0x83, 0xA0, 0, 0, 0, 0xFF], 0x00, [0x83, 0xA0, 0, 0, 0], 0x80),
                                 ([0x81, 0x80, 0, 0, 1, 0x00], 0x80, [0x81, 0x00, 0, 0, 2], 0x81),
                                 ([0x81, 0x80, 0, 0, 1, 0x00], 0x7F, [0x81, 0x00, 0, 0, 1], 0x80),
                                 ([0x00, 0x12, 0x34, 0x56, 0x78, 0x00], 0x00, [0x00, 0x12, 0x34, 0x56, 0x78], 0x02)):
            with self.subTest(f=f, ov=ov):
                m.poke(self.FAC, f)
                m.poke(self.FACOV, [ov])
                m.poke(0x93, [0xEE] * 5)
                r = self.call("BAS_EB21", a=0x04, x=0x60, y=0x04, p=0x24)   # the lab's P
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x93, 5)), packed)
                self.assertEqual((r.a, r.x, r.y, r.p & 0x83), (packed[0], 0x93, 0x00, p))
                self.assertEqual((list(m.peek(0x5E, 2)), m.peek(self.FACOV)[0]), ([0x93, 0x00], 0x00))


class TestCorpus031(Entries):
    """basic.corpus.031: $F6B9 and $E306, which Oregon Trail's disk 1
    enters in lines 1005 and 1015."""

    MULTK, MINUTK = PLUSTK + 2, PLUSTK + 1

    # ---- $F6B9 (answer 1)

    def test_f6b9_reads_a_coordinate_pair(self):
        m = self.m
        star, plus = bytes([self.MULTK]), bytes([PLUSTK])
        for text, p_in, a, x, y, p_out in ((b"32,63", 0x30, 0x3F, 0x20, 0x00, 0x30),
                                           (b"32,63", 0xE7, 0x3F, 0x20, 0x00, 0x34),
                                           (b"279,191", 0x24, 0xBF, 0x17, 0x01, 0xB4),
                                           (b"0,0", 0x24, 0x00, 0x00, 0x00, 0x36),
                                           (b"2" + star + b"3" + plus + b"0.7,4" + plus + b"1", 0x24, 0x05, 0x06, 0x00, 0x34)):
            with self.subTest(text=text, p=p_in):
                self.text(text)
                m.poke(0xE0, [0x12, 0x00, 0x34])
                r = self.call("BAS_F6B9", a=0x55, x=0x66, y=0x77, p=p_in)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y), (a, x, y))
                self.assertEqual(r.p & 0xC7, p_out & 0xC7, "N Z from A, C V clear, I kept")
                self.assertEqual((word(m, LINNUM), list(m.peek(0xA0, 2))), (x | y << 8, [0x00, a]))
                self.assertEqual(word(m, TXTPTR), TXT + len(text), "after the second expression")
                self.assertEqual(list(m.peek(0xE0, 3)), [0x12, 0x00, 0x34], "HPLOT's position kept")

    def test_f6b9_starts_at_txtptr_itself(self):
        self.text(b"32,63")
        r = self.call("BAS_F6B9")
        self.assertEqual(r.x, 32, "not 2: the character at TXTPTR is the first")

    def test_f6b9_refuses_what_is_off_the_screen(self):
        for text in (b"280,10", b"10,192", bytes([self.MINUTK]) + b"1,5"):
            with self.subTest(text=text):
                self.text(text)
                self.error(self.call("BAS_F6B9"), "?ILLEGAL QUANTITY ERROR")
        self.text(b"5")
        self.error(self.call("BAS_F6B9"), "?SYNTAX ERROR")

    # ---- $E306 (answer 2)

    def test_e306_returns_while_a_program_runs(self):
        m = self.m
        for curlin, regs, p_in, x, p_out in ((0x03F7, (0x31, 0x04, 0x22), 0x30, 0x04, 0x30),
                                             (0x03F7, (0x00, 0x00, 0x00), 0xE7, 0x04, 0x75),
                                             (0xFE00, (0x00, 0x00, 0x00), 0x24, 0xFF, 0xB4)):
            with self.subTest(curlin=curlin, p=p_in):
                m.poke(CURLIN, [curlin & 0xFF, curlin >> 8])
                a, xin, y = regs
                r = self.call("BAS_E306", a=a, x=xin, y=y, p=p_in)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y), (a, x, y))
                self.assertEqual(r.p & 0xCF, p_out & 0xCF, "N Z from X; C V I D kept")

    def test_e306_at_the_prompt_is_an_illegal_direct_error(self):
        self.m.poke(CURLIN, [0x00, 0xFF])
        self.error(self.call("BAS_E306"), "?ILLEGAL DIRECT ERROR")


class TestCorpus032(Entries):
    """basic.corpus.032: the eight ROM entries TheCorrespondent uses. Direct
    calls as the lab made them (S $F0; FAC $9D-$A2, $AC its rounding byte;
    FORPNT $85-$86; INDEX $5E-$5F)."""

    FAC, FACOV, FORPNT, INDEX = 0x9D, 0xAC, 0x85, 0x5E
    MULTK, MINUTK = PLUSTK + 2, PLUSTK + 1
    HOOK = [0x8E, 0x3F, 0x03, 0xAE, 0x3E, 0x03, 0x9D, 0x40, 0x03,
            0xEE, 0x3E, 0x03, 0xAE, 0x3F, 0x03, 0x60]

    def hook(self):
        m = self.m
        m.poke(0x0310, self.HOOK)
        m.poke(0x033E, [0])
        m.poke(0x36, [0x10, 0x03])
        m.poke(0xF1, [0x01])
        m.poke(0xF3, [0x00])

    def sent(self) -> bytes:
        return bytes(self.m.peek(0x0340, self.m.peek(0x033E)[0]))

    # ---- $E74F (answer 1): GETBYT, 3 cycles more

    def test_e74f_reads_a_byte_as_getbyt_does(self):
        m = self.m
        star, plus = bytes([self.MULTK]), bytes([PLUSTK])
        for text, x, a, used in ((b"123:", 0x7B, 0x3A, 3), (b"255:", 0xFF, 0x3A, 3), (b"0:", 0x00, 0x3A, 1),
                                 (b"2" + star + b"3" + plus + b"1:", 0x07, 0x3A, 5), (b"1.9:", 0x01, 0x3A, 3),
                                 (b"99", 0x63, 0x00, 2)):
            with self.subTest(text=text):
                self.text(text)
                r = self.call("BAS_E74F", a=0x00, x=0x11, y=0x14, p=0xE7)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.x, r.a, r.y, r.p & 0xC3), (x, a, 0x00, 0x03), "C and Z set, N and V clear")
                self.assertEqual(r.sp, 0xF0, "S as before")
                self.assertEqual(word(m, TXTPTR), TXT + used)
                self.text(text)
                g = self.call("BAS_E6F8", a=0x00, x=0x11, y=0x14, p=0xE7)
                self.assertEqual((g.x, g.a, g.y, g.p), (r.x, r.a, r.y, r.p), "as $E6F8")

    def test_e74f_errors_as_getbyt_does(self):
        for text, err in ((b"256", "?ILLEGAL QUANTITY ERROR"), (bytes([self.MINUTK]) + b"1", "?ILLEGAL QUANTITY ERROR"),
                          (b"A$", "?TYPE MISMATCH ERROR"), (b"", "?SYNTAX ERROR")):
            with self.subTest(text=text):
                self.text(text)
                self.error(self.call("BAS_E74F"), err)

    # ---- $DA63 (answer 2): the FAC into the variable at FORPNT, by N

    def test_da63_stores_a_real_with_n_clear(self):
        m = self.m
        for f, ov, a_in, stored in ((fac(112), 0x00, 0x00, [0x87, 0x60, 0, 0, 0]),
                                    (fac(-112), 0x00, 0x80, [0x87, 0xE0, 0, 0, 0]),
                                    ([0x81, 0x80, 0x00, 0x00, 0xFF, 0x00], 0x80, 0x00, [0x81, 0x00, 0x00, 0x01, 0x00])):
            with self.subTest(f=f):
                m.poke(self.FAC, f)
                m.poke(self.FACOV, [ov])
                m.poke(self.FORPNT, [0x00, 0x41])
                m.poke(0x4100, [0xEE] * 5)
                r = self.call("BAS_DA63", a=a_in, x=0x70, y=0x00, p=0x36)   # N clear (A $80: the flag counts)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x4100, 5)), stored)
                self.assertEqual((r.a, r.x, r.y, r.p & 0x80), (stored[0], 0x00, 0x00, 0x80))
                self.assertEqual(word(m, self.INDEX), 0x4100)

    def test_da63_stores_an_integer_with_n_set(self):
        m = self.m
        for value, stored in ((112, [0x00, 0x70]), (-112, [0xFF, 0x90])):
            with self.subTest(value=value):
                m.poke(self.FAC, fac(value))
                m.poke(self.FACOV, [0])
                m.poke(self.FORPNT, [0x00, 0x41])
                m.poke(0x4100, [0xEE] * 3)
                r = self.call("BAS_DA63", a=0x00, p=0xB4)                        # N set
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x4100, 3)), stored + [0xEE])
                self.assertEqual(r.a, stored[1], "A = the low byte")
                self.assertEqual(list(m.peek(0x9E, 4)), [0xFF, 0xFF] + stored if value < 0 else [0, 0] + stored)
        m.poke(self.FAC, fac(40000))
        self.error(self.call("BAS_DA63", p=0xB4), "?ILLEGAL QUANTITY ERROR")

    # ---- $DAD2 (answer 2): a carriage return

    def test_dad2_sends_one_return(self):
        for x, y, p in ((0x00, 0x04, 0x33), (0x5A, 0xA5, 0xE4)):
            with self.subTest(p=p):
                self.hook()
                r = self.call("BAS_DAD2", a=0xD4, x=x, y=y, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.sent(), b"\x8d")
                self.assertEqual((r.x, r.y, r.p & 0x07), (x, y, 0x01 | (p & 0x04)), "X Y kept, C set, Z clear, I kept")

    # ---- $DEB2 (answer 2): an expression in parentheses

    def test_deb2_evaluates_in_parentheses(self):
        m = self.m
        plus = bytes([PLUSTK])
        for text, f, a, used, zc in ((b"(65532),", [0x90, 0xFF, 0xFC, 0x00, 0x00], 0x2C, 7, 0x01),
                                     (b"(2" + plus + b"3):", [0x83, 0xA0, 0x00, 0x00, 0x00], 0x3A, 5, 0x03),
                                     (b"(7)1", [0x83, 0xE0, 0x00, 0x00, 0x00], 0x31, 3, 0x00)):
            with self.subTest(text=text):
                self.text(text)
                r = self.call("BAS_DEB2", a=0x00, x=0xA6, y=0x00, p=0xE7)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(self.FAC, 5)), f)
                self.assertEqual((r.a, r.x, r.y, word(m, TXTPTR)), (a, 0x00, 0x00, TXT + used))
                self.assertEqual(r.p & 0x83, zc, "N clear, Z and C as CHRGET leaves them")
                self.assertEqual(r.sp, 0xF0, "S as before")

    def test_deb2_needs_both_parentheses(self):
        for text in (b"7)", b"77)", b"(7:"):
            with self.subTest(text=text):
                self.text(text)
                self.error(self.call("BAS_DEB2"), "?SYNTAX ERROR")

    # ---- $E07D (answer 2): a capital letter?

    def test_e07d_sets_carry_for_capital_letters_only(self):
        for a in range(256):
            r = self.call("BAS_E07D", a=a, x=0x35, y=0x01, p=0x31 if a & 1 else 0x70)
            self.assertEqual((r.a, r.x, r.y, r.p & 0x01), (a, 0x35, 0x01, int(0x41 <= a <= 0x5A)), hex(a))

    # ---- $E6DC (answer 2): the string at $A0-$A1 freed, its length returned

    def desc(self, at: int, tempp: int, lastpt: int, fretop: int):
        m = self.m
        m.poke(at, [0x05, 0x00, 0x43])                         # 5 bytes at $4300
        m.poke(0xA0, [at & 0xFF, at >> 8])
        m.poke(TEMPPT, [tempp])
        m.poke(LASTPT, [lastpt, 0x00])
        m.poke(FRETOP, [fretop & 0xFF, fretop >> 8])
        m.poke(VALTYP, [0xFF])

    def test_e6dc_returns_the_length_and_frees(self):
        m = self.m
        for at, tempp, lastpt, fretop, want_tp, want_lp, want_fretop in (
                (0x4200, 0x58, 0x55, 0x9000, 0x58, 0x55, 0x9000),     # not a temporary
                (0x0055, 0x58, 0x55, 0x9000, 0x55, 0x52, 0x9000),     # the newest temporary
                (0x0055, 0x58, 0x55, 0x4300, 0x55, 0x52, 0x4305)):    # ... and the lowest string
            with self.subTest(at=at, fretop=fretop):
                self.desc(at, tempp, lastpt, fretop)
                r = self.call("BAS_E6DC", a=0x04, x=0x00, y=0xFF, p=0x30)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.y, r.x, m.peek(VALTYP)[0], r.p & 0x82), (5, 5, 0, 0, 0x00))
                self.assertEqual(word(m, self.INDEX), 0x4300)
                self.assertEqual((m.peek(TEMPPT)[0], m.peek(LASTPT)[0], word(m, FRETOP)), (want_tp, want_lp, want_fretop))
        self.desc(0x4200, 0x58, 0x55, 0x9000)
        m.poke(0x4200, [0x00])
        r = self.call("BAS_E6DC")
        self.assertEqual((r.a, r.y, r.p & 0x82), (0, 0, 0x02), "length 0: Z set")

    # ---- $EB9D (answer 2): a 16-bit whole number into the FAC

    def test_eb9d_floats_an_unsigned_number(self):
        m = self.m
        # P is given in full for 112 ($B0) and zero ($33); for the others, N and Z.
        for x, hi_lo, f, a, mask, nzc in ((0x90, 0x0070, [0x87, 0xE0, 0x00], 0x87, 0x83, 0x80),
                                          (0x90, 0x1234, [0x8D, 0x91, 0xA0], 0x8D, 0x82, 0x80),
                                          (0x90, 0xFFFF, [0x90, 0xFF, 0xFF], 0x90, 0x82, 0x80),
                                          (0x90, 0x8000, [0x90, 0x80, 0x00], 0x90, 0x82, 0x80),
                                          (0x88, 0x0070, [0x7F, 0xE0, 0x00], 0x7F, 0x82, 0x00),
                                          (0x90, 0x0000, [0x00], 0x00, 0x83, 0x03)):
            for a_in, p_in in ((0x00, 0x32), (0xFF, 0xE7)):
                with self.subTest(hi_lo=hex(hi_lo), x=x, p=p_in):
                    m.poke(self.FAC, [0x55, hi_lo >> 8, hi_lo & 0xFF, 0x66, 0x77, 0xFF])
                    m.poke(self.FACOV, [0x88])
                    r = self.call("BAS_EB9D", a=a_in, x=x, y=0x2B, p=p_in)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual(list(m.peek(self.FAC, len(f))), f)
                    if f != [0x00]:
                        self.assertEqual(list(m.peek(0xA0, 3)) + [m.peek(self.FACOV)[0]], [0, 0, 0, 0])
                    self.assertEqual((r.a, r.y, r.p & mask), (a, 0x00, nzc), "N from A; Z and C set for zero")

    # ---- $FFA7 (answer 2): hex digits from the input buffer into A2

    def test_ffa7_reads_hex_into_a2(self):
        m = self.m
        hi = lambda s: bytes(c | 0x80 for c in s)
        for buf, y, a2, x, y_out in ((hi(b"1F3\r"), 0, 0x01F3, 1, 4), (hi(b"ABCD\r"), 0, 0xABCD, 1, 5),
                                     (hi(b"12345\r"), 0, 0x2345, 1, 6), (hi(b"G\r"), 0, 0x0000, 0, 1),
                                     (hi(b" 12\r"), 0, 0x0000, 0, 1), (hi(b"XX7F,"), 2, 0x007F, 1, 5),
                                     (hi(b"67") + b"\x00", 0, 0x0067, 1, 3)):
            for x_in in (0x2B, 0x00):
                with self.subTest(buf=buf, x=x_in):
                    m.poke(0x0200, buf)
                    m.poke(0x3E, [0x5A, 0xA5])
                    m.poke(0x3C, [0x11, 0x22])
                    r = self.call("MON_FFA7", a=0x00, x=x_in, y=y, p=0x32)
                    self.assertEqual(r.outcome, RETURNED, r.detail)
                    self.assertEqual((word(m, 0x3E), r.x, r.y), (a2, x, y_out))
                    self.assertEqual(r.p & 0x04, 0x00, "I as on entry")
                    self.assertEqual(word(m, 0x3C), 0x2211, "A1 untouched")
        m.poke(0x0200, hi(b"5\r"))
        r = self.call("MON_FFA7", a=0x00, x=0x2B, y=0, p=0x36)
        self.assertEqual(r.p & 0x04, 0x04, "I as on entry")


class TestCorpus033(Entries):
    """basic.corpus.033 answer 1: $FB51, which How About A Nice Game of Chess
    calls in its boot: the window's width 40 and bottom 24, the cursor on
    row 23; WNDLFT, WNDTOP, CH and INVFLG kept."""

    def test_fb51_full_width_and_bottom_cursor_on_row_23(self):
        m = self.m
        # WNDLFT WNDWDTH WNDTOP WNDBTM CH CV before; A X Y P in; BASL after
        for win, ch, cv, regs, basl in (((0, 40, 0, 24), 0, 3, (0x00, 0x36, 0xFF, 0x30), 0x07D0),
                                        ((5, 20, 4, 12), 7, 6, (0x00, 0x36, 0xFF, 0x30), 0x07D5),
                                        ((2, 32, 16, 20), 3, 18, (0xFF, 0xFF, 0xFF, 0xE7), 0x07D2),
                                        ((0, 40, 0, 24), 16, 0, (0xFD, 0x36, 0xFF, 0xB5), 0x07D0)):
            with self.subTest(win=win, ch=ch, cv=cv):
                m.poke(0x20, list(win) + [ch, cv])
                m.poke(0x32, [0x3F])
                m.poke(0x0400, [0xC1, 0xC2])
                m.poke(0x07D0, [0xC3])
                a, x, y, p = regs
                r = self.call("MON_FB51", a=a, x=x, y=y, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x20, 6)), [win[0], 40, win[2], 24, ch, 23])
                self.assertEqual(word(m, 0x28), basl)
                self.assertEqual(m.peek(0x32)[0], 0x3F, "INVFLG kept")
                self.assertEqual(list(m.peek(0x0400, 2)) + list(m.peek(0x07D0, 1)), [0xC1, 0xC2, 0xC3], "no cell")
                self.assertEqual((r.a, r.x, r.y, r.sp), (basl & 0xFF, x, 0x07, 0xF0))
                self.assertEqual(r.p & 0xC5, p & 0x05, "N and V clear, C and I kept")

    def test_fb51_the_titles_call(self):
        m = self.m
        m.poke(0x20, [0, 0, 0, 0, 0, 0])
        r = self.call("MON_FB51", a=0xFD, x=0x36, y=0xFF, p=0xB5)
        self.assertEqual((r.a, r.x, r.y, r.p & 0xC7), (0xD0, 0x36, 0x07, 0x07))
        self.assertEqual((m.peek(0x21)[0], m.peek(0x23)[0], m.peek(0x25)[0], word(m, 0x28)), (0x28, 0x18, 0x17, 0x07D0))

    def test_fb51_keeps_40_columns_with_the_80_column_display_on(self):
        m = self.m
        m.poke(0x20, [0, 80, 0, 24, 0, 3])
        m.bus.write(0xC00D, 0)                       # 80-column display on
        r = self.call("MON_FB51", a=0x00, x=0x00, y=0x00, p=0x30)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((m.peek(0x21)[0], m.peek(0x23)[0], m.peek(0x25)[0], word(m, 0x28)), (40, 24, 23, 0x07D0))


class TestCorpus034(Entries):
    """basic.corpus.034 answer 1: $FB93, which ZAXXON_128K_hr calls once and
    ignores the result of (answer 4). OpenII has the measured part only, by
    the owner's ruling of 2026-12-16: it returns with X, Y and S kept, C set,
    V clear, D and I kept, nothing written. On the reference A, N and Z are a
    function of A, X and D whose values were withheld."""

    def test_fb93_the_titles_call(self):
        m = self.m
        m.bus.writes = {}
        r = self.call("MON_FB93", a=0xD0, x=0x97, y=0x07, p=0x36)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((r.x, r.y, r.p & 0x4D), (0x97, 0x07, 0x05), "X Y kept; C set, V clear, D clear, I set")
        written = sorted(a for a in m.bus.writes
                         if not (0x0100 <= a < 0x0200 or TRAMP <= a < TRAMP + 16))
        self.assertEqual(written, [], "nothing written outside the stack and the call's trampoline")

    def test_fb93_keeps_x_y_d_i_and_sets_c_clears_v(self):
        for a, x, y, p in ((0x00, 0x00, 0x00, 0x24), (0xFF, 0xFF, 0xFF, 0xE7),
                           (0x5A, 0x5A, 0xA5, 0x6C), (0x80, 0x01, 0x7F, 0x48)):
            with self.subTest(a=a, x=x, y=y, p=p):
                r = self.call("MON_FB93", a=a, x=x, y=y, p=p)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.x, r.y), (x, y))
                self.assertEqual(r.p & 0x4D, (p & 0x0C) | 0x01, "C set, V clear, D and I kept")


class TestCorpus035(Entries):
    """basic.corpus.035: unlisted addresses titles enter, now placed on
    purpose. (The I/O hooks $FE98, $FE9E, $FEA1, HGR2's $F3D9, $F3DB, $F3DE
    and $F830 were measured in basic.corpus.027: TestCorpus027.)"""

    def regs(self, r):
        return r.a, r.x, r.y

    # answer 5: $D39A, the block move man_eng, soloflt and StarshipCommander
    # jump to (with a return address of their own pushed; here a JSR).
    def test_d39a_man_engs_first_move(self):
        m = self.m
        src = [(0x31 * i + 7) & 0xFF for i in range(0x17)]
        m.poke(0x4020, src)
        m.poke(0x8B70, [0xEE] * 0x20)
        m.poke(0x9B, [0x20, 0x40])          # source start
        m.poke(0x96, [0x37, 0x40])          # source end (one past)
        m.poke(0x94, [0x8D, 0x8B])          # destination end (one past)
        m.poke(0x5E, [0x0E])
        r = self.call("BAS_D39A", a=0x40, x=0x20, y=0x04, p=0x34)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x8B76, 0x17)), src, "23 bytes, ending just below $8B8D")
        self.assertEqual((m.peek(0x8B75)[0], m.peek(0x8B8D)[0]), (0xEE, 0xEE), "nothing either side")
        self.assertEqual((r.a, r.x, r.y), (src[0], 0x00, 0x00), "A the byte from the source start")
        self.assertTrue(r.p & 0x02, "Z set")
        self.assertEqual((word(m, 0x96), word(m, 0x94), m.peek(0x5E)[0], word(m, 0x9B)),
                         (0x3F20, 0x8A76, 0x17, 0x4020), "the starts minus $100, the length, $9B kept")

    def test_d39a_registers_not_used(self):
        for x, y in ((0x00, 0x00), (0x10, 0x05), (0x03, 0x04)):
            with self.subTest(x=x, y=y):
                self.setUp()
                m = self.m
                m.poke(0x4000, list(range(1, 17)))
                m.poke(0x9B, [0x00, 0x40])
                m.poke(0x96, [0x10, 0x40])
                m.poke(0x94, [0x20, 0x60])
                r = self.call("BAS_D39A", a=0x00, x=x, y=y)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x6010, 16)), list(range(1, 17)))
                self.assertEqual(self.regs(r), (0x01, 0x00, 0x00))

    def test_d39a_across_pages(self):
        m = self.m
        data = [(i * 7 + 3) & 0xFF for i in range(640)]
        m.poke(0x3F00, data)
        m.poke(0x9B, [0x00, 0x3F])
        m.poke(0x96, [0x80, 0x41])
        m.poke(0x94, [0x80, 0x71])
        r = self.call("BAS_D39A", a=0x00, x=0x00, y=0x00)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x6F00, 640)), data)

    # answer 5: $D539, the input line's end (MicroDiary, with BASIC's line
    # read's return on the stack).
    def test_d539_ends_the_line(self):
        line = [c | 0x80 for c in b"PRINT 12"] + [0x8D, 0xC1]
        for x, plain in ((0x08, b"PRINT 12"), (0x03, b"PRI"), (0x00, b"")):
            with self.subTest(x=x):
                self.setUp()
                m = self.m
                m.poke(0x0200, line)
                r = self.call("BAS_D539", a=0x02, x=x, y=0x04, p=0x35)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.regs(r), (0x00, 0xFF, 0x01))
                self.assertEqual(list(m.peek(0x0200, x + 1)), list(plain) + [0x00])
                self.assertEqual(list(m.peek(0x0201 + x, 10 - x - 1)), line[x + 1:], "the rest untouched")

    # answer 2: $DEBB, '(' then the next character (modem_util).
    def test_debb_past_the_parenthesis(self):
        self.text(b"(F$")
        r = self.call("BAS_DEBB", a=0x28, x=0xF8, y=0x5E, p=0x35)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(self.regs(r), (ord("F"), 0xF8, 0x00))
        self.assertEqual(word(self.m, TXTPTR), TXT + 1)
        self.assertEqual(r.p & 0x83, 0x01, "a letter: C set, N and Z clear")
        self.text(b"(1")
        r = self.call("BAS_DEBB", a=0x00, x=0x00, y=0x00, p=0x35)
        self.assertEqual((r.a, r.p & 0x03), (ord("1"), 0x00), "a digit: C clear")
        self.text(b"(")
        r = self.call("BAS_DEBB", a=0x00, x=0x00, y=0x00, p=0x34)
        self.assertEqual((r.a, r.p & 0x03), (0x00, 0x03), "the line's end: Z and C set")

    def test_debb_anything_else_is_a_syntax_error(self):
        for text in (b" (", b"1"):
            with self.subTest(text=text):
                self.setUp()
                self.text(text)
                self.error(self.call("BAS_DEBB", a=0x28, x=0, y=0), "?SYNTAX ERROR")

    # answer 4: $E82E, the FAC normalized (pirates).
    def test_e82e_normalizes(self):
        # exponent, mantissa, $AC, FACSGN -> exponent, mantissa, X
        for exp, man, ac, sgn, exp2, man2, x in (
                (0x81, [0x80, 0, 0, 0], 0x00, 0x00, 0x81, [0x80, 0, 0, 0], 0x80),
                (0x81, [0x40, 0, 0, 0], 0x00, 0x00, 0x80, [0x80, 0, 0, 0], 0x40),
                (0x90, [0x00, 0x12, 0x34, 0x56], 0x00, 0x00, 0x85, [0x91, 0xA2, 0xB0, 0x00], 0x12),
                (0x85, [0x0F, 0, 0, 0], 0x00, 0x80, 0x81, [0xF0, 0, 0, 0], 0x0F),
                (0x85, [0, 0, 0, 0x01], 0x80, 0x00, 0x66, [0xC0, 0, 0, 0], 0x01),
                (0x81, [0x03, 0xFF, 0xDB, 0x9B], 0x00, 0x00, 0x7B, [0xFF, 0xF6, 0xE6, 0xC0], 0x03)):
            with self.subTest(exp=exp, man=man, ac=ac):
                self.setUp()
                m = self.m
                m.poke(0x9D, [exp] + man + [sgn])
                m.poke(0xAC, [ac])
                r = self.call("BAS_E82E", a=0x9D, x=0x00, y=0x00, p=0xB5)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(m.peek(0x9D, 6)), [exp2] + man2 + [sgn], "FACSGN kept")
                self.assertEqual(list(m.peek(0xAC))[0], 0x00)
                self.assertEqual(self.regs(r), (exp2, x, 0x00))
                self.assertEqual(r.p & 0x83, 0x80 if exp2 & 0x80 else 0x00, "N from A, Z and C clear")

    def test_e82e_zero_results(self):
        for exp, man, ac in ((0x90, [0, 0, 0, 0], 0xC0), (0x00, [0x40, 0, 0, 0], 0x00),
                             (0x08, [0x00, 0x01, 0x00, 0x00], 0x00)):
            with self.subTest(exp=exp, man=man):
                self.setUp()
                m = self.m
                m.poke(0x9D, [exp] + man + [0x80])
                m.poke(0xAC, [ac])
                r = self.call("BAS_E82E", a=0x9D, x=0x00, y=0x00, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.peek(0x9D)[0], m.peek(0xA2)[0]), (0x00, 0x00), "zero, sign positive")
                self.assertEqual((r.a, r.p & 0x03), (0x00, 0x03), "A $00, Z and C set")

    # answer 2: $EBAF, FACSGN shifted right (TELLSTAR).
    def test_ebaf_shifts_facsgn(self):
        for sgn, out, c in ((0x49, 0x24, 1), (0x80, 0x40, 0), (0x01, 0x00, 1), (0xFF, 0x7F, 1)):
            with self.subTest(sgn=sgn):
                self.m.poke(0xA2, [sgn])
                r = self.call("BAS_EBAF", a=0x80, x=0xFF, y=0x00, p=0xF4)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(self.m.peek(0xA2))[0], out)
                self.assertEqual(self.regs(r), (0x80, 0xFF, 0x00), "A, X, Y kept")
                self.assertEqual(r.p & 0xC3, 0x40 | c | (0x02 if out == 0 else 0), "N clear, V kept, Z, C")

    # answer 3: $FBF4, the cursor right (PlayWriter).
    def window(self, ch, cv, left=0x00, width=0x28):
        self.m.poke(0x20, [left, width, 0x00, 0x18, ch, cv])

    def test_fbf4_playwriters_calls(self):
        for ch in range(4):
            with self.subTest(ch=ch):
                self.window(ch, 0x03)
                r = self.call("MON_FBF4", a=0xA0, x=0xA0, y=ch, p=0x37 if ch == 0 else 0x35)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(self.regs(r), (ch + 1, 0xA0, ch))
                self.assertEqual(r.p & 0x83, 0x80, "N set, Z and C clear")
                self.assertEqual(list(self.m.peek(0x24, 2)), [ch + 1, 0x03], "CH + 1, CV kept")

    def test_fbf4_below_the_width_no_wrap(self):
        for ch, width in ((0x26, 0x28), (0x1F, 0x24)):
            with self.subTest(ch=ch, width=width):
                self.window(ch, 0x03, 0x28 - width, width)
                r = self.call("MON_FBF4", a=0x00, x=0x5A, y=0xA5, p=0x37)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(self.m.peek(0x24, 2)), [ch + 1, 0x03])
                self.assertEqual(self.regs(r), (ch + 1, 0x5A, 0xA5))
                self.assertEqual(r.p & 0x01, 0x00, "C clear: below WNDWDTH")

    def test_fbf4_wraps_at_the_windows_edge(self):
        for ch, cv, left, width, cv2, basl in ((0x27, 0x03, 0x00, 0x28, 0x04, 0x0600),
                                               (0x28, 0x03, 0x00, 0x28, 0x04, 0x0600),
                                               (0x23, 0x03, 0x04, 0x24, 0x04, 0x0604),
                                               (0x27, 0x16, 0x00, 0x28, 0x17, 0x07D0)):
            with self.subTest(ch=ch, cv=cv, left=left):
                self.window(ch, cv, left, width)
                r = self.call("MON_FBF4", a=0x00, x=0x5A, y=0xA5, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(list(self.m.peek(0x24, 2)), [0x00, cv2], "column 0 of the next line")
                self.assertEqual(word(self.m, 0x28), basl)
                self.assertEqual(self.regs(r), (basl & 0xFF, 0x5A, 0xA5), "A = BASL, X and Y kept")

    def test_fbfc_still_returns_at_once(self):
        # basic.corpus.006 answer 2: $FBFC is now ADVANCE's RTS.
        self.window(0x05, 0x03)
        r = self.call("MON_FBFC", a=0x12, x=0x34, y=0x56, p=0xE7)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual((r.a, r.x, r.y, r.p & 0xCF), (0x12, 0x34, 0x56, 0xC7))
        self.assertEqual(list(self.m.peek(0x24))[0], 0x05)

    # answer 3: $FC68, BASL for CV (Summer Games disk 1, Winter_Games).
    def test_fc68_sets_basl_for_cv(self):
        for cv, left, a, basl in ((0x03, 0x00, 0x00, 0x0580), (0x03, 0x00, 0x1F, 0x0580),
                                  (0x10, 0x00, 0x05, 0x0450), (0x17, 0x00, 0x05, 0x07D0),
                                  (0x03, 0x04, 0x05, 0x0584), (0x05, 0x00, 0x05, 0x0680)):
            with self.subTest(cv=cv, left=left, a=a):
                self.window(0x07, cv, left, 0x28 - left)
                self.m.poke(0x28, [0xD0, 0x07])
                r = self.call("MON_FC68", a=a, x=0x03, y=0x00, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(self.m, 0x28), basl)
                self.assertEqual(self.regs(r), (basl & 0xFF, 0x03, 0x00), "A = BASL, X and Y kept")
                self.assertEqual(list(self.m.peek(0x24, 2)), [0x07, cv], "CH and CV kept")

    def test_fc68_at_the_bottom_scrolls(self):
        m = self.m
        self.window(0x00, 0x18)
        m.poke(0x0480, [0xC1] * 40)        # row 1
        r = self.call("MON_FC68", a=0x00, x=0x03, y=0x00, p=0x34, max_cycles=200_000)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual(list(m.peek(0x25))[0], 0x17, "CV one less")
        self.assertEqual(word(m, 0x28), 0x07D0)
        self.assertEqual(list(m.peek(0x0400, 40)), [0xC1] * 40, "row 1 now row 0")

    def test_fc68_registers_with_and_without_a_scroll(self):
        # open.differences.003 answer 1 (the keyboard latch $8D, the Return
        # that ran the lab's code): CV $18 scrolls, whatever Y, and returns
        # A $D0 X $03 Y $28 P $35, CV $17, BASL and $2A-$2B $07D0; CV $10
        # does not, A $50 X $03 Y $05 P $34, BASL $0450
        m = self.m
        for cv, y, want, basl in ((0x18, 0x00, (0xD0, 0x03, 0x28, 0x35), 0x07D0), (0x18, 0x05, (0xD0, 0x03, 0x28, 0x35), 0x07D0),
                                  (0x18, 0x27, (0xD0, 0x03, 0x28, 0x35), 0x07D0), (0x10, 0x05, (0x50, 0x03, 0x05, 0x34), 0x0450)):
            with self.subTest(cv=cv, y=y):
                self.window(0x00, cv)
                m.bus.kbd_latch = 0x8D
                r = self.call("MON_FC68", a=0x00, x=0x03, y=y, p=0x34, max_cycles=200_000)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), want)
                self.assertEqual((m.peek(0x25)[0], word(m, 0x28)), (min(cv, 0x17), basl))
                if cv == 0x18:
                    self.assertEqual(word(m, 0x2A), 0x07D0)

    # ---- the hi-res four (answers 3 and 4: BasicBuildingBlocks1) ----

    HBAS, HMASK, HCOLOR1, HNDX, HPAG, HCOLL, HDIR, HDIRA = 0x26, 0x30, 0x1C, 0xE5, 0xE6, 0xEA, 0xD1, 0xD3

    @staticmethod
    def row(line):
        """A hi-res line's address on page 1 (TRM87 ch. 2's layout)."""
        return 0x2000 + (line & 7) * 0x400 + ((line >> 3) & 7) * 0x80 + (line >> 6) * 0x28

    def test_f48a_moves_right_within_the_byte(self):
        for mask, new in ((0x81, 0x82), (0x01, 0x82), (0x82, 0x84), (0xA0, 0xC0)):
            with self.subTest(mask=hex(mask)):
                self.setUp()
                m = self.m
                m.poke(self.HMASK, [mask])
                m.poke(self.HNDX, [0x33])
                r = self.call("BAS_F48A", a=0x00, x=0x0C, y=0x02, p=0x35)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(m.peek(self.HMASK)[0], new)
                self.assertEqual(self.regs(r), (new, 0x0C, 0x02), "A the new HMASK, X and Y kept")
                self.assertEqual(m.peek(self.HNDX)[0], 0x33, "$E5 not written")

    def test_f48a_from_bit_6_the_next_byte(self):
        for mask, y, ny in ((0xC0, 0x05, 0x06), (0x40, 0x10, 0x11), (0xC0, 0x27, 0x00)):
            with self.subTest(mask=hex(mask), y=y):
                self.setUp()
                m = self.m
                m.poke(self.HMASK, [mask])
                r = self.call("BAS_F48A", a=0x00, x=0x0C, y=y, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual((m.peek(self.HMASK)[0], m.peek(self.HNDX)[0]), (0x81, ny))
                self.assertEqual(self.regs(r), (0xFE, 0x0C, ny))

    def test_f4d5_moves_up_a_line(self):
        for old, new in ((0x2080, 0x3C00), (0x2400, 0x2000), (0x3FD0, 0x3BD0),
                         (0x2028, 0x3F80), (0x2000, 0x3FD0), (0x4080, 0x5C00)):
            with self.subTest(old=hex(old)):
                self.setUp()
                m = self.m
                m.poke(self.HBAS, [old & 0xFF, old >> 8])
                m.poke(self.HPAG, [0x60])           # not read
                r = self.call("BAS_F4D5", a=0x00, x=0x08, y=0x03, p=0x34)
                self.assertEqual(r.outcome, RETURNED, r.detail)
                self.assertEqual(word(m, self.HBAS), new)
                self.assertEqual(self.regs(r), (new >> 8, 0x08, 0x03), "A the new $27")
                self.assertTrue(r.p & 0x01, "C set, as BasicBuildingBlocks1's call returned")

    def test_f4d5_every_line(self):
        for page in (0x0000, 0x2000):
            for line in range(192):
                m = self.m
                old = self.row(line) + page
                m.poke(self.HBAS, [old & 0xFF, old >> 8])
                r = self.call("BAS_F4D5", a=0x00, x=0x00, y=0x00, p=0x34)
                self.assertEqual(word(m, self.HBAS), self.row((line - 1) % 192) + page, f"line {line}")
                self.assertTrue(r.p & 0x01, f"C, line {line}")

    def plot(self, name, old, mask, colour, d1=0x04, d3=0x00, y=0x02):
        m = self.m
        m.poke(self.HBAS, [0x80, 0x20])
        m.poke(0x2080 + y, [old])
        m.poke(self.HMASK, [mask])
        m.poke(self.HCOLOR1, [colour])
        m.poke(self.HCOLL, [0x00])
        m.poke(self.HDIR, [d1])
        m.poke(self.HDIRA, [d3])
        r = self.call(name, a=0x09, x=0x00, y=y, p=0x74)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return r, m.peek(0x2080 + y)[0], m.peek(self.HCOLL)[0]

    def test_f4b3_draws_the_dot(self):
        for old, mask, colour, new, coll in ((0x00, 0x82, 0xFF, 0x82, 0), (0x80, 0x82, 0x7F, 0x02, 0),
                                             (0x7F, 0x02, 0x55, 0x7D, 0), (0x02, 0x82, 0x00, 0x00, 0),
                                             (0x02, 0x82, 0x7F, 0x02, 1), (0x55, 0x82, 0x00, 0x55, 1)):
            with self.subTest(old=hex(old), mask=hex(mask), colour=hex(colour)):
                self.setUp()
                r, byte, c = self.plot("BAS_F4B3", old, mask, colour)
                self.assertEqual((byte, c), (new, coll))
                self.assertEqual((r.x, r.y), (0x00, 0x02))
                self.assertEqual(word(self.m, self.HBAS), 0x3C00, "then up a line ($D1 $04)")

    def test_f49c_xdraws_the_dot(self):
        for old, mask, new, coll in ((0x20, 0x81, 0x21, 1), (0x01, 0x81, 0x00, 0), (0x80, 0x82, 0x82, 1),
                                     (0x7F, 0x82, 0x7D, 0), (0x02, 0x02, 0x00, 0), (0x00, 0xA0, 0x20, 1),
                                     (0x20, 0xA0, 0x00, 0)):
            with self.subTest(old=hex(old), mask=hex(mask)):
                self.setUp()
                r, byte, c = self.plot("BAS_F49C", old, mask, 0x7F)
                self.assertEqual((byte, c), (new, coll))
                self.assertEqual((r.x, r.y), (0x00, 0x02))

    def test_f4b3_f49c_directions(self):
        for name in ("BAS_F4B3", "BAS_F49C"):
            with self.subTest(name=name, d1=0x07):
                self.setUp()
                r, byte, _ = self.plot(name, 0x00, 0xA0, 0x7F, d1=0x07)
                self.assertEqual((byte, self.m.peek(self.HMASK)[0], word(self.m, self.HBAS)),
                                 (0x20, 0x90, 0x2080), "plots, then left")
                self.assertEqual(r.a, 0x90)
            with self.subTest(name=name, d1=0x06):
                self.setUp()
                self.m.poke(self.HPAG, [0x20])
                r, byte, _ = self.plot(name, 0x00, 0xA0, 0x7F, d1=0x06)
                self.assertEqual((byte, word(self.m, self.HBAS)), (0x20, 0x2480), "plots, then down")
            with self.subTest(name=name, d1=0x00):
                self.setUp()
                r, byte, _ = self.plot(name, 0x00, 0xA0, 0x7F, d1=0x00)
                self.assertEqual((byte, word(self.m, self.HBAS)), (0x00, 0x3C00), "only moves up")
                self.assertEqual(r.a, 0x3C)
            with self.subTest(name=name, d1=0x01, d3=0xFF):
                self.setUp()
                r, byte, _ = self.plot(name, 0x00, 0xA0, 0x7F, d1=0x01, d3=0xFF)
                self.assertEqual((self.m.peek(self.HMASK)[0], word(self.m, self.HBAS)), (0xA0, 0x3C00),
                                 "$D3 $FF turns right into up")
            with self.subTest(name=name, d1=0x01, d3=0x80):
                self.setUp()
                r, byte, _ = self.plot(name, 0x00, 0xA0, 0x7F, d1=0x01, d3=0x80)
                self.assertEqual(self.m.peek(self.HMASK)[0], 0xC0, "$D3 $80 changes nothing")

    def test_f4b3_basicbuildingblocks1s_call(self):
        r, byte, _ = self.plot("BAS_F4B3", 0x00, 0x82, 0x7F, d1=0x01)
        self.assertEqual(self.m.peek(self.HMASK)[0], 0x84)
        self.assertEqual(self.regs(r), (0x84, 0x00, 0x02))

    def test_f49c_f4b3_right_past_bit_6(self):
        for name in ("BAS_F4B3", "BAS_F49C"):
            with self.subTest(name=name):
                self.setUp()
                r, _, _ = self.plot(name, 0x00, 0xC0, 0x7F, d1=0x01, y=0x27)
                self.assertEqual((self.m.peek(self.HMASK)[0], self.m.peek(self.HNDX)[0]), (0x81, 0x00))
                self.assertEqual(self.regs(r), (0xFE, 0x00, 0x00), "Y $00 after $27")


class TestCorpus036Basic(Entries):
    """basic.corpus.036 answers 2-6: the BASIC addresses the PDSOF disks'
    Applesoft programs enter (1987update2, business2, utilities1, graphics2)."""

    def program(self):
        for ln in ('10 PRINT "ONE"', '20 PRINT "TWO"', '40 PRINT "FOUR"'):
            self.s.type(ln)
        self.assertEqual(word(self.m, PRGEND), 0x0825, "the lines are at $0801, $080C and $0817")

    # ---- DYNOMATH (answer 2)
    def test_d9c6_returns_to_the_callers_caller(self):
        m = self.m
        m.poke(0x4000, [0x20, 0x10, 0x40, 0x60])                 # JSR $4010: RTS
        m.poke(0x4010, [0x20, 0xC6, 0xD9, 0x00])                 # JSR $D9C6: BRK
        r = self.call(0x4000, a=0x55, x=0x66, y=0x77)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0x40, 0x66, 0x77), r.detail)

    def test_a_line_of_monitor_commands_goes_back_to_basic(self):
        # CALL -144 on '... N D9C6G': the statement after the CALL, then the
        # next line; S as before, so a FOR loop around it goes on
        out = self.s.out(
            "NEW",
            '10 A$ = "1000:A1 N D9C6G": FOR I = 1 TO LEN (A$): POKE 511 + I, ASC ( MID$ (A$,I,1)) + 128: NEXT',
            '15 FOR J = 1 TO 2: CALL -144: PRINT "SAME LINE";J: NEXT',
            "20 PRINT PEEK (4096)", "RUN")
        self.assertEqual([ln.strip() for ln in out if ln.strip()], ["SAME LINE1", "SAME LINE2", "161"])

    def test_d61a_finds_the_line_numbered_in_50(self):
        self.program()
        for line, at, c in ((0, 0x0801, False), (10, 0x0801, True), (20, 0x080C, True), (30, 0x0817, False),
                            (40, 0x0817, True), (50, 0x0823, False), (63999, 0x0823, False)):
            with self.subTest(line=line):
                self.m.poke(LINNUM, [line & 0xFF, line >> 8])
                r = self.call("BAS_D61A")
                self.assertEqual((r.outcome, word(self.m, 0x9B), self.flags()["c"], r.x), (RETURNED, at, c, at >> 8))
                if c:
                    self.assertTrue(self.flags()["z"])

    def test_d3d6_checks_the_stacks_room(self):
        for a, back in ((0, 0x36), (1, 0x38), (3, 0x3C), (0x10, 0x56), (0x40, 0xB6), (0x80, 0x37)):
            with self.subTest(a=a):
                r = self.call("BAS_D3D6", a=a, y=0x77)
                self.assertEqual((r.outcome, r.a, r.x, r.y, self.m.peek(0x5E)[0], self.flags()["c"]),
                                 (RETURNED, back, 0xEE, 0x77, back, True))
        self.assertEqual(self.call("BAS_D3D6", a=3, sp=0x3E).outcome, RETURNED, "S $3C at the entry")
        self.error(self.call("BAS_D3D6", a=3, sp=0x3D), "?OUT OF MEMORY ERROR")

    def test_d941_goes_to_the_line_numbered_in_50(self):
        self.program()
        for here in (0x0805, 0x0810, 0x081B):
            for line, at in ((10, 0x0800), (20, 0x080B), (40, 0x0816)):
                with self.subTest(here=hex(here), line=line):
                    self.m.poke(TXTPTR, [here & 0xFF, here >> 8])
                    self.m.poke(CURLIN, [20, 0])
                    self.m.poke(LINNUM, [line, 0])
                    r = self.call("BAS_D941")
                    self.assertEqual((r.outcome, word(self.m, TXTPTR), word(self.m, 0x9B)), (RETURNED, at, at + 1))
                    self.assertEqual((r.a, r.x, r.y, word(self.m, CURLIN), word(self.m, 0x0D)), (at >> 8, 0x08, 2, 20, 0))
        self.m.poke(TXTPTR, [0x05, 0x08])
        self.m.poke(LINNUM, [30, 0])
        self.error(self.call("BAS_D941"), "?UNDEF'D STATEMENT ERROR")

    def test_d412_reports_the_error_in_x(self):
        for x, text in ((0x00, "?NEXT WITHOUT FOR"), (0x10, "?SYNTAX"), (0x16, "?RETURN WITHOUT GOSUB"),
                        (0x35, "?ILLEGAL QUANTITY"), (0x4D, "?OUT OF MEMORY"), (0x5A, "?UNDEF'D STATEMENT")):
            with self.subTest(x=hex(x)):
                self.s.type("HOME")
                self.error(self.call("BAS_D412", x=x), text + " ERROR")
        out = self.s.out("10 ONERR GOTO 100", "20 POKE 768,162: POKE 769,90: POKE 770,76: POKE 771,18: POKE 772,212: CALL 768",
                         "100 PRINT PEEK (222);" + '" ";' + "PEEK (218) + 256 * PEEK (219)", "RUN")
        self.assertEqual(out, ["90 20"])

    # ---- AMPERSAND UTILITIES (answer 3)
    def amper(self, addr):
        self.program()
        self.s.type(f"POKE 1013,76: POKE 1014,{addr & 255}: POKE 1015,{addr >> 8}")

    def test_the_ampersand_on_d6a5_lists(self):
        self.amper(0xD6A5)
        one, two, four = ' 10  PRINT "ONE"', ' 20  PRINT "TWO"', ' 40  PRINT "FOUR"'
        for typed, want in (("&", [one, two, four]), ("& 20", [two]), ("& 10,20", [one, two]), ("&20,", [two, four]),
                            ("&,20", [one, two]), ("&10-20", [one, two]), ("&30", [])):
            with self.subTest(typed=typed):
                self.s.type("HOME")
                self.assertEqual([ln for ln in self.s.out(typed) if ln], want)
        self.s.type("HOME")
        self.assertEqual([ln for ln in self.s.out('&10:PRINT "X"') if ln], [one, "X"])
        self.assertIn("?SYNTAX ERROR", self.s.out("&A"))

    def test_the_ampersand_on_d6a5_in_a_program(self):
        self.amper(0xD6A5)
        self.s.type('20 & 10,20: PRINT "SAME LINE"')
        self.assertEqual([ln for ln in self.s.out("RUN") if ln],
                         ["ONE", ' 10  PRINT "ONE"', ' 20  & 10,20: PRINT "SAME LINE"', "SAME LINE", "FOUR"])

    def test_the_ampersand_on_d912_runs(self):
        self.amper(0xD912)
        for typed, want in (("&", ["ONE", "TWO", "FOUR"]), ("& 20", ["TWO", "FOUR"]), ("& 10,20", ["ONE", "TWO", "FOUR"])):
            with self.subTest(typed=typed):
                self.s.type("HOME")
                self.assertEqual([ln for ln in self.s.out(typed) if ln], want)
        for typed in ("&30", "&HELLO"):
            self.assertIn("?UNDEF'D STATEMENT ERROR", "\n".join(self.s.out(typed)))
        self.s.type("X=5:&20")
        self.assertEqual(self.s.out("PRINT X"), ["0"])

    def test_the_ampersand_on_d912_in_a_program_is_a_run(self):
        self.amper(0xD912)
        out = self.s.out('10 X = X + 1: PRINT "ONE";X', "20 & 40", '30 PRINT "THREE"', '40 PRINT "FOUR";X', "RUN")
        self.assertEqual(out, ["ONE1", "FOUR0"])

    # ---- FILE CABINET (answer 4)
    def test_e3ed_makes_a_string_of_text_in_memory(self):
        m = self.m
        for at, text, addr, top in ((0x0200, b"ABC", 0xBFFD, 0xBFFD), (0x4000, b"ABC", 0x4000, 0xC000),
                                    (0x0200, b"", 0xC000, 0xC000), (0x4000, b"L" * 200, 0x4000, 0xC000)):
            with self.subTest(at=hex(at), n=len(text)):
                m.poke(FRETOP, [0x00, 0xC0])
                m.poke(TEMPPT, [0x55])
                m.poke(0x0D, [0, 0])
                m.poke(at, list(text) + [0])
                r = self.call("BAS_E3ED", a=at & 0xFF, y=at >> 8)
                self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, addr >> 8, 0x58, 0xFF))
                self.assertEqual(list(m.peek(0x9D, 3)), [len(text), addr & 0xFF, addr >> 8])
                self.assertEqual((word(m, FRETOP), m.peek(VALTYP)[0], word(m, 0xA0)), (top, 0xFF, 0x55))
                self.assertEqual((m.peek(addr, len(text)), word(m, 0xAD)), (text, at + len(text)))

    def test_e73d_points_txtptr_past_the_text(self):
        self.m.poke(0xAD, [0x06, 0x02])
        r = self.call("BAS_E73D", a=0x9A)
        self.assertEqual((r.outcome, r.a, r.x, r.y, word(self.m, TXTPTR), r.cycles), (RETURNED, 0x9A, 0x06, 0x02, 0x0206, 24))

    def test_da7b_stores_the_string(self):
        m = self.m
        m.poke(FRETOP, [0xF0, 0xBF])
        for d, desc, want in ((0x55, 0xBFF0, 0xBFF0), (0x55, 0x4200, 0x4200), (0x4300, 0x4200, 0x4200), (0x4300, 0xBFF0, 0xBFED)):
            with self.subTest(d=hex(d), text=hex(desc)):
                m.poke(FRETOP, [0xF0, 0xBF])
                m.poke(TEMPPT, [0x58, 0x55] if d == 0x55 else [0x55, 0x00])
                m.poke(desc, list(b"XYZ"))
                m.poke(d, [3, desc & 0xFF, desc >> 8])
                m.poke(0xA0, [d & 0xFF, d >> 8])
                m.poke(0x85, [0x00, 0x41])
                r = self.call("BAS_DA7B")
                self.assertEqual((r.outcome, r.a, r.y), (RETURNED, want >> 8, 2), r.detail)
                self.assertEqual((list(m.peek(0x4100, 3)), m.peek(want, 3)), ([3, want & 0xFF, want >> 8], b"XYZ"))
                self.assertEqual(word(m, FRETOP), want if want == 0xBFED else 0xBFF0)

    def test_d863_is_the_ctrl_c_test_for_a(self):
        for a in (0x41, 4, 2):
            r = self.call("BAS_D863", a=a, y=0x77)
            self.assertEqual((r.outcome, r.a, r.x, r.y, self.flags()["c"]), (RETURNED, a, 0xFF, 0x77, a >= 3))
        # JSR $030A: a routine that jumps to it with 3: BREAK, and CONT goes on
        self.setUp()
        self.s.type("10 POKE 778,169: POKE 779,3: POKE 780,76: POKE 781,99: POKE 782,216")
        self.assertIn("BREAK IN 20", self.s.out('20 CALL 778: PRINT "ON"', "RUN"))
        self.assertEqual(self.s.out("CONT"), ["ON"])
        # under ONERR, code 255 whatever A is
        self.s.type("5 ONERR GOTO 90")
        self.s.type("15 POKE 779,65")
        self.assertEqual(self.s.out("90 PRINT PEEK (222)", "RUN"), ["255"])

    # ---- FP LISTER.EXP, DISK ARRANGER.EXP (answer 5)
    def test_eafb_loads_with_the_low_byte_in_5e(self):
        for v, a in ((1, 0x81), (-3.25, 0x82), (123456, 0x91), (0, 0x00)):
            with self.subTest(v=v):
                f = fac025(v)
                self.m.poke(0x4010, [f[0], (f[1] & 0x7F) | f[5]] + f[2:5] if v else [0] * 5)
                self.m.poke(0x5E, [0x10])
                r = self.call("BAS_EAFB", x=0x66, y=0x40)
                self.assertEqual((r.outcome, r.a, r.x, r.y, self.flags()["z"]), (RETURNED, a, 0x66, 0, v == 0))
                self.assertEqual((self.m.peek(0x5F)[0], self.m.peek(0xAC)[0], self.m.peek(0xA2)[0] >> 7), (0x40, 0, v < 0))

    def test_ebb4_compares_with_the_low_byte_in_60(self):
        for fac, num, a in ((1, 1, 0), (1, 2, 0xFF), (2, 1, 1), (-1, 1, 0xFF), (1, -1, 1), (-1, -2, 1), (-2, -1, 0xFF),
                            (0, 1, 0xFF), (1, 0, 1), (0, 0, 0), (0, -1, 1), (-1, 0, 0xFF), (100, 1, 1), (-1, -1, 0)):
            with self.subTest(fac=fac, num=num):
                n = fac025(num)
                self.m.poke(0x9D, fac025(fac))
                self.m.poke(0xAC, [0])
                self.m.poke(0x4010, [n[0], (n[1] & 0x7F) | n[5]] + n[2:5] if num else [0] * 5)
                self.m.poke(0x60, [0x10])
                r = self.call("BAS_EBB4", y=0x40)
                self.assertEqual((r.outcome, r.a, self.m.peek(0x61)[0]), (RETURNED, a, 0x40))

    # ---- HI-RES SCREEN FUNCTION (answer 6)
    def test_da5b_stores_by_the_stacked_types(self):
        m = self.m
        for v, itype, want in ((1, 0, [0x81, 0, 0, 0, 0]), (-3.25, 0, [0x82, 0xD0, 0, 0, 0]), (0, 0, [0] * 5),
                               (1, 0x80, [0, 1]), (3.7, 0x80, [0, 3]), (-3.7, 0x80, [0xFF, 0xFC]), (32767, 0x80, [0x7F, 0xFF])):
            with self.subTest(v=v, itype=itype):
                m.poke(0x4000, [0xA9, itype, 0x48, 0xA9, 0x00, 0x48, 0x4C, 0x5B, 0xDA])   # push both, JMP $DA5B
                m.poke(VALTYP, [0])
                m.poke(0x9D, fac025(v))
                m.poke(0xAC, [0])
                m.poke(0x85, [0x00, 0x41])
                m.poke(0x4100, [0xEE] * 5)
                self.assertEqual(self.call(0x4000).outcome, RETURNED)
                self.assertEqual(list(m.peek(0x4100, len(want))), want)
        m.poke(VALTYP, [0xFF])
        m.poke(0x4000, [0xA9, 0, 0x48, 0x48, 0x4C, 0x5B, 0xDA])
        self.error(self.call(0x4000), "?TYPE MISMATCH ERROR")

    # ---- answer 9
    def test_a_typed_line_keeps_239_characters(self):
        for n, length in ((121, 131), (122, 132), (200, 210), (228, 238), (229, 238), (244, 238)):
            with self.subTest(n=n):
                self.s.type("NEW")
                self.s.type('10 PRINT "' + "A" * n + '"')
                self.assertEqual(word(self.m, PRGEND) - 0x0801, length)
        self.s.type("NEW")
        self.s.type('10 PRINT "' + "A" * 245 + '"')
        self.assertEqual(word(self.m, PRGEND) - 0x0801, 2, "the 256th character starts an empty line")


class TestCorpus036Monitor(Entries):
    """basic.corpus.036 answers 7 and 8: the Monitor addresses."""

    def test_fc55_loads_35(self):
        self.m.poke(0x35, [0x28])
        r = self.call("MON_FC55", a=0xFC, x=0x9D, y=0x55)
        self.assertEqual((r.outcome, r.a, r.x, r.y, r.cycles), (RETURNED, 0xFC, 0x9D, 0x28, 15))
        self.setUp()
        self.assertEqual(self.s.out('PRINT "ABOVE"', "CALL -939", 'PRINT "NEXT"'), ["NEXT"])

    def test_fd5c_beeps_then_reads_to_return(self):
        m = self.m
        bells = []
        m.hook(0xFF3A, lambda mm, c: bells.append(1))
        m.bus.type_keys(b"AB\r")
        r = self.call("MON_FD5C", a=0xFD, x=0x9D, y=0x5C, max_cycles=3_000_000)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0x8D, 0xA0, 0x28))
        self.assertEqual(m.peek(0x029E, 3), b"\xC1\xC2\x8D")
        self.assertEqual(len(bells), 1)
        self.setUp()
        m = self.m
        self.s.type("HOME")
        m.bus.type_keys(b'PRINT "PRESS";: CALL -676: PRINT "BACK"\rAB\r')
        self.assertEqual(m.run(10_000_000, stop_when_waiting=True).outcome, WAITING_FOR_KEY)
        scr = self.s.screen()
        self.assertEqual(scr[3:5], ["PRESSAB", "BACK"], scr[:6])     # (the command fills its row)

    def test_fe5e_lists_20_instructions_from_3a(self):
        m = self.m
        m.poke(0x4000, [0xEA] * 0x60)
        self.s.type("HOME")
        self.s.type('POKE 58,0: POKE 59,64: CALL -418: PRINT "BACK"')
        rows = [ln for ln in self.s.screen() if ln.startswith("40")]
        self.assertEqual(len(rows), 20, rows)
        self.assertTrue(rows[0].startswith("4000-") and rows[-1].startswith("4013-"), rows)
        self.assertTrue(rows[-1].endswith("NOPBACK"), rows[-1])
        self.assertEqual(word(m, 0x3A), 0x4014)
        r = self.call("MON_FE5E", x=0x9D, max_cycles=3_000_000)
        self.assertEqual((r.outcome, word(m, 0x3A)), (RETURNED, 0x4028), "it goes on from there")
        # (A $00 and P $37 on return are not matched: docs/sources.md)
        # X = 1: from A1; X = 0: nothing copied; X = $9D: $D9 to $D7
        m.poke(0x3C, [0x00, 0x40])
        self.assertEqual(self.call("MON_FE5E", x=1, max_cycles=3_000_000).outcome, RETURNED)
        self.assertEqual(word(m, 0x3A), 0x4014)
        self.call("MON_FE5E", x=0, max_cycles=3_000_000)
        self.assertEqual(word(m, 0x3A), 0x4028)
        m.poke(0xD7, [0x11, 0x22, 0x33])
        self.call("MON_FE5E", x=0x9D, max_cycles=3_000_000)
        self.assertEqual(m.peek(0xD7, 3), b"\x33\x22\x33")

    def test_fd78_reads_on_from_a_first_key(self):
        m = self.m
        m.bus.type_keys(b"00\r")
        r = self.call("MON_FD78", a=0xB8, x=0, max_cycles=3_000_000)
        self.assertEqual((r.outcome, r.a, r.x, r.y, m.peek(0x0200, 4)), (RETURNED, 0x8D, 3, 0x28, b"\xB8\xB0\xB0\x8D"))
        r = self.call("MON_FD78", a=0x8D, x=5)
        self.assertEqual((r.outcome, r.a, r.x, m.peek(0x0205)[0]), (RETURNED, 0x8D, 5, 0x8D))

    def test_ffc7_clears_the_mode_and_y(self):
        self.m.poke(0x31, [0x55])
        r = self.call("MON_FFC7", a=0x8D, x=3, y=0x28, p=0x35)
        self.assertEqual((r.outcome, r.a, r.x, r.y, self.m.peek(0x31)[0], r.cycles), (RETURNED, 0x8D, 3, 0, 0, 17))
        self.assertEqual((self.flags()["z"], self.flags()["n"], self.flags()["c"]), (True, False, True))

    def test_f94c_prints_a_then_blanks(self):
        for x, n in ((3, 3), (1, 1), (0, 256), (2, 2)):
            out = []
            self.setUp()
            self.m.hook(0xFDF0, lambda mm, c: (out.append(c.a), "rts")[1])
            self.m.poke(0x36, [0xF0, 0xFD])
            r = self.call("MON_F94C", a=0xC1, x=x, y=0x77)
            self.assertEqual((r.outcome, r.a, r.x, r.y, out), (RETURNED, 0xA0, 0, 0x77, [0xC1] + [0xA0] * (n - 1)))
