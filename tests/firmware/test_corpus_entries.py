"""BASIC's internal addresses that programs in the owner's corpus call
(contract basic.corpus.001, measured by the lab: answers 1 and 2).  Each
test states the reference's interface as the ticket gives it; nothing here
comes from the programs' code.  Calls go from a trampoline at $0300, since
$0800 is the program's own page."""

import unittest

from harness.machine import RETURNED, WAITING_FOR_KEY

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
        if r.outcome == RETURNED and name != "BAS_D64B":   # $D64B resets S (TestScratch)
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

    def test_too_large(self):
        self.error(self.convert(65536), "?ILLEGAL QUANTITY ERROR")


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


if __name__ == "__main__":
    unittest.main()
