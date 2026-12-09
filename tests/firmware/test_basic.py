"""M4: BASIC, in the fast tier.

Expected text comes from the Applesoft BASIC Programming Reference Manual
(docs/sources.md: AS), pages cited per test; where the manual is silent the
behaviour is OpenII's choice and carries a basic.* contract.
"""

import unittest

from harness.machine import RETURNED, WAITING_FOR_KEY, Machine

from .test_firmware import CV, row_base

TXTTAB, VARTAB, MEMSIZ, PRGEND = 0x67, 0x69, 0x73, 0xAF
ERRFLG, ERRLIN, ERRNUM = 0xD8, 0xDA, 0xDE


def basic() -> Machine:
    m = Machine()
    r = m.boot(stop_when_waiting=True)
    assert r.outcome == WAITING_FOR_KEY, r.outcome
    m.bus.type_keys(b"\x02\r")                       # Monitor ctrl-B: BASIC cold
    r = m.run(5_000_000, stop_when_waiting=True)
    assert r.outcome == WAITING_FOR_KEY, (r.outcome, r.detail)
    return m


def word(m: Machine, a: int) -> int:
    lo, hi = m.peek(a, 2)
    return lo | hi << 8


class Session:
    """Lines typed at the prompt; the text printed after each."""

    def __init__(self, m: Machine | None = None):
        self.m = m or basic()

    def type(self, line: str, cycles: int = 30_000_000):
        self.m.bus.type_keys(line.encode() + b"\r")
        r = self.m.run(cycles, stop_when_waiting=True)
        assert r.outcome == WAITING_FOR_KEY, (line, r.outcome, r.detail, self.screen())
        return r

    def screen(self) -> list[str]:
        return [ln.rstrip() for ln in self.m.screen()]

    def out(self, *lines: str) -> list[str]:
        """Type the lines; return what the last one printed, up to the prompt."""
        for ln in lines[:-1]:
            self.type(ln)
        self.type(lines[-1])
        scr = self.screen()
        cv = self.m.peek(CV)[0]
        # the typed line may wrap: find where it starts
        flat = "]" + lines[-1]
        n = (len(flat) + 39) // 40
        start = max(i for i in range(cv) if scr[i].startswith("]") and "".join(scr[i:i + n]) == flat)
        return scr[start + n:cv]


class TestStart(unittest.TestCase):
    def test_cold_start_shows_the_prompt_alone(self):
        m = basic()
        cv = m.peek(CV)[0]
        self.assertEqual(m.screen()[cv].rstrip(), "]")            # AS p.35: "]"

    def test_cold_start_memory(self):
        m = basic()
        self.assertEqual(word(m, TXTTAB), 0x0801)                 # AS p.140
        self.assertEqual(word(m, MEMSIZ), 0xC000)                 # top of RAM (p.43)
        self.assertEqual(word(m, VARTAB), 0x0803)
        self.assertEqual(word(m, PRGEND), 0x0803)
        self.assertEqual(m.peek(0x0800, 3), bytes(3))
        self.assertEqual(m.peek(ERRFLG)[0], 0)
        self.assertEqual(m.peek(0x0A)[0], 0x4C)                   # USR's JMP (p.45)
        self.assertEqual(m.peek(0x03F5)[0], 0x4C)                 # & (p.122)

    def test_warm_start_keeps_the_program(self):
        s = Session()
        s.type("10 PRINT 7")
        s.type("CALL -151")                                       # to the Monitor
        s.m.bus.type_keys(b"\x03\r")                              # ctrl-C: BASIC warm
        s.m.run(5_000_000, stop_when_waiting=True)
        self.assertEqual(s.out("RUN"), ["7"])


class TestPrintFormat(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Session()

    def test_numbers_have_no_spaces(self):
        self.assertEqual(self.s.out("PRINT 1;2;3"), ["123"])     # AS p.2
        self.assertEqual(self.s.out("PRINT -1;2;-3"), ["-12-3"])  # p.6

    def test_fractions_and_exponents(self):
        self.assertEqual(self.s.out("PRINT 1/2"), [".5"])         # p.2
        self.assertEqual(self.s.out("PRINT 1000000000"), ["1E+09"])          # p.4
        self.assertEqual(self.s.out("PRINT 1.23456787654321"), ["1.23456788"])  # p.4
        self.assertEqual(self.s.out("PRINT 45.72E5"), ["4572000"])           # p.4
        self.assertEqual(self.s.out("PRINT STR$(100000000000)"), ["1E+11"])  # p.59

    def test_str_has_no_sign_space(self):
        self.assertEqual(self.s.out("PRINT LEN(STR$(33333.157))"), ["9"])    # p.22

    def test_comma_fields(self):
        # AS p.70: fields at positions 1, 17, 33; the third only before 24.
        self.assertEqual(self.s.out('PRINT "A","B","C","D"'),
                         ["A               B               C", "D"])
        self.assertEqual(self.s.out('PRINT "123456789012345678901234","X"'),
                         ["123456789012345678901234", "X"])

    def test_tab_and_pos(self):
        self.assertEqual(self.s.out("PRINT TAB(23);POS(0)"), [" " * 22 + "22"])   # p.51
        self.assertEqual(self.s.out("PRINT SPC(23);POS(0)"), [" " * 23 + "23"])

    def test_int(self):
        self.assertEqual(self.s.out("PRINT INT(-45.123345);\" \";INT(2.389)"), ["-46 2"])  # p.154

    def test_fre_above_32767_is_negative(self):
        # AS p.53: more than 32767 bytes free reads as negative.
        self.assertEqual(self.s.out('IF FRE(0) < 0 THEN PRINT "NEG"'), ["NEG"])


class TestErrors(unittest.TestCase):
    def test_immediate_and_deferred_forms(self):
        s = Session()
        self.assertEqual(s.out("FOO"), ["?SYNTAX ERROR"])                    # AS p.115
        self.assertEqual(s.out("10 GOTO 50", "RUN"), ["?UNDEF'D STATEMENT ERROR IN 10"])

    def test_error_codes_are_the_documented_offsets(self):
        s = Session()
        s.type("10 ONERR GOTO 100")
        s.type("20 X = 1/Y")
        s.type("30 END")
        s.type("100 PRINT PEEK(222);\" \";PEEK(218)+PEEK(219)*256: Y=4: RESUME")
        self.assertEqual(s.out("RUN"), ["133 20"])                            # AS p.81
        self.assertEqual(s.m.peek(ERRNUM)[0], 133)
        self.assertEqual(word(s.m, ERRLIN), 20)

    def test_stop_and_break(self):
        s = Session()
        self.assertEqual(s.out("10 PRINT 1: STOP: PRINT 2", "RUN"), ["1", "BREAK IN 10"])  # p.39
        self.assertEqual(s.out("CONT"), ["2"])

    def test_unsupported_statements_say_so(self):
        s = Session()
        for st in ("HGR", "HGR2", "HPLOT 1,1", "DRAW 1", "SHLOAD", "STORE A", "RECALL A", "LOAD", "SAVE"):
            self.assertEqual(s.out(st), ["?UNSUPPORTED ERROR"], st)

    def test_ctrl_c_under_onerr_is_code_255(self):
        s = Session()
        s.type("10 ONERR GOTO 100")
        s.type("20 GOTO 20")
        s.type("100 PRINT PEEK(222): END")
        s.m.bus.type_keys(b"RUN\r")
        s.m.run(2_000_000)
        s.m.bus.type_keys(b"\x03")
        r = s.m.run(5_000_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertIn("255", s.screen())                                      # AS p.81


class TestInput(unittest.TestCase):
    def test_prompt_string_replaces_the_question_mark(self):
        s = Session()
        s.type('10 INPUT "N? ";N: PRINT N*2')
        s.m.bus.type_keys(b"RUN\r21\r")
        s.m.run(10_000_000, stop_when_waiting=True)
        s.m.run(10_000_000, stop_when_waiting=True)
        scr = s.screen()
        self.assertIn("N? 21", scr)                                           # AS p.66
        self.assertIn("42", scr)

    def test_reenter_and_double_question(self):
        s = Session()
        s.type("10 INPUT A,B: PRINT A+B")
        for keys in (b"RUN\r", b"X\r", b"1\r", b"2\r"):
            s.m.bus.type_keys(keys)
            s.m.run(10_000_000, stop_when_waiting=True)
        scr = s.screen()
        cv = s.m.peek(CV)[0]
        self.assertEqual(scr[cv - 5:cv], ["?X", "?REENTER", "?1", "??2", "3"])   # AS pp.66-67

    def test_extra_ignored(self):
        s = Session()
        s.type("10 INPUT A: PRINT A")
        for keys in (b"RUN\r", b"4,5\r"):
            s.m.bus.type_keys(keys)
            s.m.run(10_000_000, stop_when_waiting=True)
        self.assertIn("?EXTRA IGNORED", s.screen())                           # AS p.67


class TestProgram(unittest.TestCase):
    def test_list_spacing(self):
        s = Session()
        s.type("10 C=+5/-6:B=-5")
        self.assertEqual(s.out("LIST"), ["10 C = + 5 / - 6:B = - 5"])          # AS p.48

    def test_list_ranges(self):
        s = Session()
        for n in (10, 20, 30, 40):
            s.type(f"{n} REM")
        self.assertEqual(s.out("LIST 20,30"), ["20 REM", "30 REM"])
        self.assertEqual(s.out("LIST 25-"), ["30 REM", "40 REM"])
        self.assertEqual(s.out("LIST ,10"), ["10 REM"])

    def test_spaces_are_dropped_and_at_splits_as_documented(self):
        s = Session()
        s.type("10 G O T O 20")
        s.type("20 PRINT ATN(1)")
        s.type("30 FOR I=A TO 1: NEXT")
        self.assertEqual(s.out("LIST"), ["10 GOTO 20", "20 PRINT ATN (1)", "30 FOR I = A TO 1: NEXT"])
        s.type("NEW")
        s.type("10 IF BETA THEN 20")                                          # AS p.77
        self.assertEqual(s.out("LIST"), ["10 IF BET AT HEN20"])

    def test_tokens_are_the_documented_values(self):
        s = Session()
        s.type("10 END:NEW:MID$")
        self.assertEqual(s.m.peek(0x0805, 5), bytes([128, 0x3A, 191, 0x3A, 234]))   # AS App. F

    def test_gosub_pop_del(self):
        s = Session()
        s.type('10 PRINT "X";: GOSUB 100: END')
        s.type('100 PRINT "S";: POP: GOTO 200')
        s.type('200 PRINT "P"')
        self.assertEqual(s.out("RUN"), ["XSP"])                               # AS p.80
        s.type("DEL 100,200")                                                 # AS p.49
        self.assertEqual(s.out("LIST"), ['10 PRINT "X";: GOSUB 100: END'])
        self.assertEqual(word(s.m, PRGEND), word(s.m, VARTAB))

    def test_trace(self):
        s = Session()
        s.type("10 X=1: Y=2")
        s.type("20 END")
        self.assertEqual(s.out("TRACE: RUN"), ["#10 #10 #20"])
        s.type("NOTRACE")

    def test_himem_and_lomem(self):
        s = Session()
        s.type("HIMEM: 32768")
        self.assertEqual(word(s.m, MEMSIZ), 32768)                            # AS p.44: 115-116
        self.assertEqual(s.out("HIMEM: 2048"), ["?OUT OF MEMORY ERROR"])
        s.type("LOMEM: 16384")
        self.assertEqual(word(s.m, VARTAB), 16384)                            # p.44: 105-106
        self.assertEqual(s.out("LOMEM: 8192"), ["?OUT OF MEMORY ERROR"])

    def test_negative_addresses(self):
        s = Session()
        s.type("POKE -49152,42")                                              # AS p.41: 16384
        self.assertEqual(s.m.peek(0x4000)[0], 42)
        self.assertEqual(s.out("PRINT PEEK(16384)"), ["42"])

    def test_usr(self):
        # AS p.45: $0A-$0C a JMP to the routine, FAC in, FAC out.
        s = Session()
        s.type("POKE 10,76: POKE 11,0: POKE 12,3: POKE 768,96")
        self.assertEqual(s.out("PRINT USR(8)*3"), ["24"])


class TestLoresAndText(unittest.TestCase):
    def test_gr_plot_and_scrn(self):
        s = Session()
        s.type("GR: COLOR=13: PLOT 5,5: HLIN 0,39 AT 10: VLIN 0,39 AT 20")
        m = s.m
        self.assertEqual(m.peek(row_base(2) + 5)[0] >> 4, 13)               # row 5: line 2, bottom
        self.assertEqual(m.peek(0x22)[0], 20)                                 # four text lines
        self.assertEqual(s.out("PRINT SCRN(5,5);SCRN(20,30);SCRN(1,1)"), ["13130"])
        self.assertEqual(s.out("PLOT 40,0"), ["?ILLEGAL QUANTITY ERROR"])     # AS p.85
        s.type("TEXT")
        self.assertEqual((m.peek(0x22)[0], m.peek(CV)[0]), (0, 23))           # AS p.84

    def test_htab_vtab(self):
        s = Session()
        s.type('HOME: HTAB 10: VTAB 5: PRINT "Z";POS(0)')
        self.assertEqual(s.screen()[4], "         Z10")                       # AS p.50
        self.assertEqual(s.out("VTAB 25"), ["?ILLEGAL QUANTITY ERROR"])

    def test_inverse_and_normal(self):
        s = Session()
        s.type('INVERSE: PRINT "A": NORMAL')
        self.assertIn(0x01, s.m.peek(0x0400, 0x400))                          # an inverse "A"


if __name__ == "__main__":
    unittest.main()
