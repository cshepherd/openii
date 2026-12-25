"""M4: BASIC, in the fast tier.

Expected text comes from the Applesoft BASIC Programming Reference Manual
(docs/sources.md: AS), pages cited per test; where the manual is silent the
behaviour is OpenII's choice and carries a basic.* contract.
"""

import json
import math
import re
import unittest
from pathlib import Path

from harness.conformance import openii_only
from harness.iie import REFERENCE_RAM
from harness.machine import RETURNED, TIMEOUT, WAITING_FOR_KEY, Machine

from .test_firmware import CV, row_base

TXTTAB, VARTAB, MEMSIZ, PRGEND = 0x67, 0x69, 0x73, 0xAF
ERRFLG, ERRLIN, ERRNUM = 0xD8, 0xDA, 0xDE


def basic() -> Machine:
    m = Machine()
    r = m.boot(stop_when_waiting=True)      # no bootable card: BASIC's prompt
    assert r.outcome == WAITING_FOR_KEY, r.outcome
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
        return [ln.rstrip() for ln in self.m.screen(hide_cursor=True)]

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
        rows = scr[start + n:cv]
        # The CR before every prompt leaves a blank row after output that
        # ended its own line (reference: basic.crunch.001); tested on its own.
        return rows[:-1] if rows and rows[-1] == "" else rows


class TestStart(unittest.TestCase):
    def test_cold_start_shows_the_prompt_alone(self):
        m = basic()
        cv = m.peek(CV)[0]
        self.assertEqual(m.screen(hide_cursor=True)[cv].rstrip(), "]")   # AS p.35: "]"

    def test_cold_start_memory(self):
        m = basic()
        self.assertEqual(word(m, TXTTAB), 0x0801)                 # AS p.140
        self.assertEqual(word(m, MEMSIZ), 0xC000)                 # top of RAM (p.43)
        self.assertEqual(word(m, VARTAB), 0x0803)
        self.assertEqual(word(m, PRGEND), 0x0803)
        self.assertEqual(m.peek(0x0800, 3), bytes(3))
        self.assertEqual(m.peek(ERRFLG)[0], 0)
        self.assertEqual(m.peek(0x0A)[0], 0x4C)                   # USR's JMP (p.45)
        self.assertEqual(m.peek(0x00, 3), bytes([0x4C, 0x3C, 0xD4]))   # the prompt, and
        self.assertEqual(m.peek(0x03, 3), bytes([0x4C, 0x3A, 0xDB]))   # string output (basic.start.001 answer 4)

    def test_cold_start_leaves_the_ampersand_jump_alone(self):
        # basic.start.001 answer 3: $3F5-$3F7 are not written (DOS sets them).
        s = Session()
        s.m.poke(0x03F5, [0xAA] * 3)
        s.m.bus.type_keys(b"CALL 57344\r")
        s.m.run(5_000_000, stop_when_waiting=True)
        self.assertEqual(s.m.peek(0x03F5, 3), bytes([0xAA] * 3))
        self.assertEqual(s.out("PRINT 1"), ["1"])

    def test_cold_start_sends_a_cr_before_the_prompts_own(self):
        # basic.start.002: typed at column 0, CALL 57344 gives two blank rows.
        s = Session()
        s.m.bus.type_keys(b"CALL 57344\r")
        s.m.run(5_000_000, stop_when_waiting=True)
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv - 3:cv + 1], ["]CALL 57344", "", "", "]"])

    def test_warm_start_keeps_the_program(self):
        s = Session()
        s.type("10 PRINT 7")
        s.type("CALL -151")                                       # to the Monitor
        s.m.bus.type_keys(b"\x03\r")                              # ctrl-C: BASIC warm
        s.m.run(5_000_000, stop_when_waiting=True)
        self.assertEqual(s.out("RUN"), ["7"])


class TestPrompt(unittest.TestCase):
    def test_a_cr_comes_before_every_prompt_after_a_command(self):
        # Reference-measured (basic.crunch.001 notes): even at column 0.
        s = Session()
        s.type("PRINT 7")
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv - 3:cv + 1], ["]PRINT 7", "7", "", "]"])
        s.type('PRINT "A";')
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv - 2:cv + 1], [']PRINT "A";', "A", "]"])
        s.type("FOO")
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv - 3:cv + 1], ["]FOO", "", "?SYNTAX ERROR", "]"])
        s.type("10 PRINT 1")                       # answer 8: after line entry too
        s.type("X=1")
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv - 4:cv + 1], ["]10 PRINT 1", "", "]X=1", "", "]"])

    def test_list_starts_with_a_cr_and_a_space_before_each_number(self):
        s = Session()
        s.type("10 PRINT 1")
        s.type("20 END")
        s.type("LIST")
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv - 5:cv + 1], ["]LIST", "", " 10  PRINT 1", " 20  END", "", "]"])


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

    def test_a_str_result_outlives_the_number_buffer(self):
        # The lab's report of 2026-12-14 (midway_campaign prints 0000 for
        # 1200): a positive number's text stayed in the buffer FOUT writes,
        # where the next number overwrote it.  AS p.59: STR$ gives a string.
        for line, want in (('PRINT STR$(12)+STR$(34)', "1234"),
                           ('A$=STR$(12):B$=STR$(34):PRINT A$+B$;A$', "123412"),
                           ('PRINT STR$(1200)+STR$(0)', "12000"),
                           ('PRINT STR$(-12)+STR$(34)+STR$(-5)', "-1234-5"),
                           ('A$=STR$(7):PRINT 123456;A$', "1234567"),
                           ('PRINT RIGHT$("000"+MID$(STR$(1200),2),4)', "0200"),
                           ('PRINT STR$(1E10)+STR$(.5)', "1E+10.5")):
            with self.subTest(line=line):
                self.assertEqual(Session().out(line), [want])

    def test_str_uses_string_space_and_print_does_not(self):
        s = Session()
        top = word(s.m, MEMSIZ)
        s.out("PRINT 12345;-6.5")
        self.assertEqual(word(s.m, 0x6F), top)                    # FRETOP: nothing taken
        s.out('A$=STR$(12345)')
        self.assertEqual(word(s.m, 0x6F), top - 5)                # five characters, no more
        v = word(s.m, VARTAB)                                     # A$: name, length, address
        self.assertEqual((s.m.peek(v + 2)[0], word(s.m, v + 3)), (5, top - 5))
        self.assertEqual(s.m.peek(top - 5, 5), b"12345")
        s.out('B$=STR$(-6.5)')
        self.assertEqual((word(s.m, 0x6F), s.m.peek(top - 9, 4)), (top - 9, b"-6.5"))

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
        self.assertEqual(s.out("FOO"), ["", "?SYNTAX ERROR"])                    # AS p.115
        self.assertEqual(s.out("10 GOTO 50", "RUN"), ["", "?UNDEF'D STATEMENT ERROR IN 10"])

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


    def test_stop_and_end_take_nothing_after_them(self):
        # AS pp.38-39 give neither a parameter: what follows is a syntax
        # error at that statement, and the program does not stop quietly
        for word_ in ("STOP", "END"):
            with self.subTest(word=word_):
                s = Session()
                self.assertEqual(s.out(f"10 PRINT 1: {word_} 5: PRINT 2", "RUN"), ["1", "", "?SYNTAX ERROR IN 10"])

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
        self.assertEqual(scr[cv - 6:cv], ["?X", "?REENTER", "?1", "??2", "3", ""])   # AS pp.66-67

    def test_input_sends_question_mark_then_prompts_with_80(self):  # basic.input.prefix.001
        s = Session()
        s.type("10 INPUT A$")
        m = s.m
        m.poke(0x0300, [0x4C, 0xF0, 0xFD])                       # CSW, KSW: through RAM
        m.poke(0x0310, [0x4C, 0x1B, 0xFD])
        log = []
        m.hook(0x0300, lambda mm, c: log.append(("out", c.a)))
        m.hook(0x0310, lambda mm, c: log.append(("in", c.a)))
        s.type("POKE 54,0: POKE 55,3: POKE 56,16: POKE 57,3: RUN")
        self.assertEqual(log[:3], [("out", 0xBF), ("out", 0x80), ("in", 0xA0)])   # answer 2
        self.assertEqual(m.peek(0x33)[0], 0x80)                                    # answer 3
        self.assertIn("?", s.screen())

    def test_direct_input_shows_question_mark_then_the_error(self):  # stand-in observation
        self.assertEqual(Session().out("INPUT A$")[:2], ["?", "?ILLEGAL DIRECT ERROR"])

    def test_extra_ignored(self):
        s = Session()
        s.type("10 INPUT A: PRINT A")
        for keys in (b"RUN\r", b"4,5\r"):
            s.m.bus.type_keys(keys)
            s.m.run(10_000_000, stop_when_waiting=True)
        self.assertIn("?EXTRA IGNORED", s.screen())                           # AS p.67


class TestEditListedLine(unittest.TestCase):
    """Issue #1, as monitor.getln.pick.001 answer 4 measured it: LIST, two ESC
    D moves up to the listed row, Ctrl-U across it (16 presses from column
    1) and Return.  No error, line 10 unchanged, and the row's cells keep
    their normal video throughout."""

    def edit(self, moves: bytes):
        s = Session()
        s.type("10 PRINT 12345")
        s.type("LIST")
        row = s.m.peek(CV)[0] - 2
        base = 0x0400 + (row & 7) * 0x80 + (row >> 3) * 0x28
        s.m.bus.type_keys(moves)
        s.m.run(30_000_000, stop_when_waiting=True)
        s.m.bus.type_keys(b"\x15" * 16)
        s.m.run(30_000_000, stop_when_waiting=True)
        cells = s.m.peek(base, 17)
        s.type("")
        return s, cells

    def test_escape_d_and_right_arrow_reenter_the_line(self):
        for moves in (b"\x1bD\x1bD", b"\x1bII "):            # once-only moves; I, then a key
            with self.subTest(moves=moves):
                s, cells = self.edit(moves)
                normal = bytes(c | 0x80 for c in b" 10  PRINT 12345 ")
                self.assertEqual(cells, normal, cells.hex(" "))
                scr = s.screen()
                self.assertFalse(any("ERROR" in ln for ln in scr), scr)
                self.assertEqual(s.out("LIST"), ["", " 10  PRINT 12345"])
                self.assertEqual(s.out("RUN"), ["12345"])


class TestProgram(unittest.TestCase):
    def test_list_spacing(self):
        s = Session()
        s.type("10 C=+5/-6:B=-5")
        # AS p.48; the leading space and blank row are reference-measured
        # (basic.crunch.001); spacing between adjacent keywords awaits
        # basic.list.spacing.001.
        self.assertEqual(s.out("LIST"), ["", " 10 C =  + 5 /  - 6:B =  - 5"])

    def test_list_ranges(self):
        s = Session()
        for n in (10, 20, 30, 40):
            s.type(f"{n} REM")
        # Stopping at a line past the range gives one CR more than running off
        # the end (basic.corpus.025 answer 6, measured in a program; OpenII's
        # LIST is one path for both, so a direct LIST shows it too)
        self.assertEqual(s.out("LIST 20,30"), ["", " 20  REM", " 30  REM", ""])
        self.assertEqual(s.out("LIST 25-"), ["", " 30  REM", " 40  REM"])
        self.assertEqual(s.out("LIST ,10"), ["", " 10  REM", ""])

    def test_spaces_are_dropped_and_at_splits_as_documented(self):
        s = Session()
        s.type("10 G O T O 20")
        s.type("20 PRINT ATN(1)")
        s.type("30 FOR I=A TO 1: NEXT")
        self.assertEqual(s.out("LIST"), ["", " 10  GOTO 20", " 20  PRINT  ATN (1)", " 30  FOR I = A TO 1: NEXT"])
        s.type("NEW")
        s.type("10 IF BETA THEN 20")                                          # AS p.77
        self.assertEqual(s.out("LIST"), ["", " 10  IF BET AT HEN20"])           # basic.crunch.001

    def test_at_atn_and_to_split_as_the_reference_does(self):
        # Reference-measured, contract basic.crunch.001 answer 1: keywords
        # match across spaces; after AT, N gives ATN, O gives A then TO,
        # anything else (a space too) gives AT.  Spacing compared collapsed.
        s = Session()
        for typed, listed in (("A TN(1)", "ATN (1)"), ("DRAW 1A T1,2", "DRAW 1 AT 1,2"),
                              ("ATO", "A TO"), ("A TO9", "A TO 9"), ("AT N(1)", "AT N(1)"),
                              ("A T N(1)", "AT N(1)"), ("AT O 9", "AT O9"), ("A T O 9", "AT O9"),
                              ("BATN", "B ATN"), ("BAT", "B AT"), ("CATON", "CA TO N"),
                              ("ATAN", "AT AN")):
            with self.subTest(typed=typed):
                s.type("NEW")
                s.type("10 " + typed)
                got = " ".join(" ".join(s.out("LIST")).split())
                self.assertEqual(got, "10 " + " ".join(listed.split()))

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
        self.assertEqual(s.out("LIST"), ["", ' 10  PRINT "X";: GOSUB 100: END'])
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
        self.assertEqual(s.out("HIMEM: 2048"), ["", "?OUT OF MEMORY ERROR"])
        s.type("LOMEM: 16384")
        self.assertEqual(word(s.m, VARTAB), 16384)                            # p.44: 105-106
        self.assertEqual(s.out("LOMEM: 8192"), ["", "?OUT OF MEMORY ERROR"])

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
        self.assertEqual(s.out("PLOT 40,0"), ["", "?ILLEGAL QUANTITY ERROR"])     # AS p.85
        s.type("TEXT")
        self.assertEqual((m.peek(0x22)[0], m.peek(CV)[0]), (0, 23))           # AS p.84

    def test_htab_vtab(self):
        s = Session()
        s.type('HOME: HTAB 10: VTAB 5: PRINT "Z";POS(0)')
        self.assertEqual(s.screen()[4], "         Z10")                       # AS p.50
        self.assertEqual(s.out("VTAB 25"), ["", "?ILLEGAL QUANTITY ERROR"])

    def test_inverse_and_normal(self):
        s = Session()
        s.type('INVERSE: PRINT "A": NORMAL')
        self.assertIn(0x01, s.m.peek(0x0400, 0x400))                          # an inverse "A"


if __name__ == "__main__":
    unittest.main()


# ---- high-resolution graphics (AS pp.87-99; TRM87 pp.23-37) ----------------

def hrow(y: int, page: int = 0x20) -> int:
    """TRM87 pp.31-32 / Figure 2-9: the address of row y's first byte."""
    return (page << 8) + 0x400 * (y % 8) + 0x80 * ((y // 8) % 8) + 0x28 * (y // 64)


def lit(m: Machine, page: int = 0x20) -> set:
    """Every lit dot (bits 0-6, bit 0 leftmost: TRM87 p.23)."""
    out = set()
    for y in range(192):
        row = m.peek(hrow(y, page), 40)
        for c, b in enumerate(row):
            for bit in range(7):
                if b >> bit & 1:
                    out.add((c * 7 + bit, y))
    return out


# AS p.96, Figure 5: a table of one shape at $1DFC.
SHAPE_TABLE = bytes.fromhex("01 00 04 00 12 3F 20 64 2D 15 36 1E 07 00")


# 256 x sin(n x 5.625 degrees), rounded, 256 kept as 255: OpenII's table
# (the lab's dot lists bound each value, basic.hires.rot.001 answers 1-4).
SIN64 = [min(255, round(256 * math.sin(n * math.pi / 32))) for n in range(17)]


def shape_dots(code: bytes, x: int, y: int, rot: int = 0, scale: int = 1, order: bool = False):
    """The shape's dots by AS p.92's rules, turned by ROT as basic.hires.rot.001
    measured it: per unit of SCALE a fraction gains the cosine and another the
    sine, both from one half and reset each section; a carry moves one dot,
    along the quarter turn first, then a quarter further clockwise, plotting
    first.  The screen wraps at 280 columns and 192 rows (basic.hires.001
    answer 6).  order: the dots as a list in drawing order."""
    dots = []
    step = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for b in code:
        if b == 0:
            break
        secs = [(b & 7, True), (b >> 3 & 7, True), (b >> 6 & 3, False)]
        for i, (s, has_p) in enumerate(secs):
            if b >> (3 * i) == 0:
                break                       # this and every later section zero
            a = (rot + 16 * (s & 3)) & 63
            q, r = a >> 4, a & 15
            moves = [(256 if r == 0 else SIN64[16 - r], step[q]), (SIN64[r], step[(q + 1) & 3])]
            frac = [128, 128]
            for _ in range(scale or 256):
                for k, (m, (dx, dy)) in enumerate(moves):
                    frac[k] += m
                    if frac[k] >= 256:
                        frac[k] -= 256
                        if has_p and s & 4:
                            dots.append((x % 280, y % 192))
                        x, y = x + dx, y + dy
    return dots if order else set(dots)


def line_dots(x0: int, y0: int, x1: int, y1: int) -> set:
    """A line as basic.hires.001 answer 1 measured it: every step across or
    down, never both; across while (i+1)|dy| <= (j+1)|dx| (the rule OpenII
    chose to fit the measured rows)."""
    a, b = abs(x1 - x0), abs(y1 - y0)
    sx, sy = (1 if x1 >= x0 else -1), (1 if y1 >= y0 else -1)
    i = j = 0
    dots = {(x0, y0)}
    for _ in range(a + b):
        if (i + 1) * b <= (j + 1) * a:
            i += 1
        else:
            j += 1
        dots.add((x0 + sx * i, y0 + sy * j))
    return dots


class TestLowerCase(unittest.TestCase):
    # basic.lowercase.001: lower case reads as capitals outside strings,
    # REM and DATA; keywords, variable names and LIST as for capitals.
    def test_keywords_variables_and_what_is_kept(self):
        s = Session()
        self.assertEqual(s.out("print 1+2"), ["3"])
        s.type('10 print "hi":a=1:PRINT A')
        s.type("20 data hello, World")
        s.type("30 rem lower Case")
        self.assertEqual(s.out("LIST"), ["", ' 10  PRINT "hi":A = 1: PRINT A', " 20  DATA  hello, World",
                                         " 30  REM  lower Case"])
        self.assertEqual(s.out("a=7:print A;a"), ["77"])
        self.assertEqual(s.out("read x$,y$:print x$;y$"), ["helloWorld"])


class TestHires(unittest.TestCase):
    def setUp(self):
        self.s = Session()
        self.m = self.s.m

    def test_hgr_shows_page_1_mixed_and_clears_it(self):
        self.m.poke(0x2000, [0x55] * 0x2000)
        self.m.poke(0x4000, [0x55] * 16)
        self.s.type("HGR")
        sw = self.m.bus.sw
        self.assertEqual((sw.text, sw.mixed, sw.hires, sw.page2), (False, True, True, False))  # AS p.87
        self.assertEqual(self.m.peek(0x2000, 0x2000), bytes(0x2000))
        self.assertEqual(self.m.peek(0x4000, 16), bytes([0x55] * 16))
        self.assertFalse(sw.intcxrom)                                        # put back

    def test_hgr2_is_page_2_full_screen_and_text_returns(self):
        self.m.poke(0x4000, [0x55] * 0x2000)
        self.m.poke(0x2000, [0x55] * 16)
        self.s.type("HGR2")
        sw = self.m.bus.sw
        self.assertEqual((sw.text, sw.mixed, sw.hires, sw.page2), (False, False, True, True))  # AS p.88
        self.assertEqual(self.m.peek(0x4000, 0x2000), bytes(0x2000))
        self.assertEqual(self.m.peek(0x2000, 16), bytes([0x55] * 16))
        self.s.type("TEXT")
        self.assertEqual((sw.text, sw.page2), (True, False))

    def test_hplot_corners_follow_the_display_map(self):
        self.s.type("HGR: HCOLOR=3: HPLOT 0,0: HPLOT 279,191: HPLOT 8,65")
        self.assertEqual(lit(self.m), {(0, 0), (279, 191), (8, 65)})
        self.assertEqual(self.m.peek(0x3FF7)[0], 0x40)                       # row 191 at $3FD0
        self.s.type("HGR2: HPLOT 1,1")
        self.assertEqual(lit(self.m, 0x40), {(1, 1)})

    def test_colours_pick_even_or_odd_dots_and_bit_7(self):
        # TRM87 p.24: odd dots green/orange, even dots purple/blue; bit 7 the group.
        self.s.type("HGR: HCOLOR=1: HPLOT 0,0 TO 13,0")
        self.assertEqual(lit(self.m), {(x, 0) for x in range(1, 14, 2)})
        self.assertEqual(self.m.peek(0x2000, 2), bytes([0x2A, 0x55]))
        self.s.type("HGR: HCOLOR=6: HPLOT 0,0 TO 13,0")
        self.assertEqual(lit(self.m), {(x, 0) for x in range(0, 14, 2)})
        self.assertEqual(self.m.peek(0x2000, 2), bytes([0xD5, 0xAA]))
        self.s.type("HGR: HCOLOR=3: HPLOT 0,0 TO 279,0: HCOLOR=0: HPLOT 7,0")
        self.assertEqual(self.m.peek(0x2000, 2), bytes([0x7F, 0x7E]))

    def test_lines(self):
        self.s.type("HGR: HCOLOR=3: HPLOT 0,10 TO 279,10")
        self.assertEqual(self.m.peek(hrow(10), 40), bytes([0x7F] * 40))
        self.s.type("HGR: HPLOT 5,191 TO 5,0")
        self.assertEqual(lit(self.m), {(5, y) for y in range(192)})
        self.s.type("HGR: HPLOT 0,0 TO 279,191")                         # basic.hires.001 answer 1
        dots = lit(self.m)
        self.assertEqual(len(dots), 279 + 191 + 1)
        self.assertEqual(sorted(x for x, y in dots if y == 2), [2, 3, 4])
        self.assertEqual(sorted(x for x, y in dots if y == 191), [279])
        self.assertEqual(dots, line_dots(0, 0, 279, 191))
        self.s.type("HGR: HPLOT 0,0 TO 191,191")
        self.assertEqual(lit(self.m), line_dots(0, 0, 191, 191))
        self.s.type("HGR: HPLOT 279,0 TO 0,191")
        self.assertEqual(lit(self.m), line_dots(279, 0, 0, 191))

    def test_hplot_to_continues_in_the_last_dots_colour(self):
        self.s.type("HGR: HCOLOR=3: HPLOT 0,0: HCOLOR=0: HPLOT TO 10,0 TO 10,5")
        self.assertEqual(lit(self.m), {(x, 0) for x in range(11)} | {(10, y) for y in range(6)})  # AS p.89

    def test_ranges(self):
        self.s.type("HGR")
        for st in ("HPLOT 280,0", "HPLOT 0,192", "HPLOT -1,0", "HCOLOR=8", "HPLOT 0,0 TO 0,200"):
            self.assertEqual(self.s.out(st), ["", "?ILLEGAL QUANTITY ERROR"], st)  # AS pp.89-90
        self.assertFalse(self.m.bus.sw.intcxrom)

    def test_internal_rom_setting_is_kept(self):
        self.s.type("HGR: POKE -16377,0: HPLOT 3,3")                         # $C007: INTCXROM on
        self.assertTrue(self.m.bus.sw.intcxrom)
        self.s.type("POKE -16378,0")
        self.assertEqual(lit(self.m), {(3, 3)})

    def put_shapes(self):
        self.m.poke(0x1DFC, SHAPE_TABLE)
        self.s.type("POKE 232,252: POKE 233,29")                             # AS p.96

    def test_draw_follows_the_manuals_shape_rules(self):
        self.put_shapes()
        code = SHAPE_TABLE[4:]
        for rot, scale in ((0, 1), (16, 1), (32, 2), (48, 3), (20, 1)):
            self.s.type(f"HGR: HCOLOR=3: ROT={rot}: SCALE={scale}: DRAW 1 AT 140,80")
            self.assertEqual(lit(self.m), shape_dots(code, 140, 80, rot, scale), (rot, scale))

    # basic.hires.rot.001: the measured turns.
    ROT = json.loads((Path(__file__).parents[1] / "contracts" / "basic.hires.rot.001.json").read_text())["reference"]
    ROT2 = json.loads((Path(__file__).parents[1] / "contracts" / "basic.hires.rot.002.json").read_text())["reference"]

    @staticmethod
    def dot_lists(text):
        """'ROT n: x,y x,y ...' runs in an answer, as {n: [(x, y), ...]}."""
        return {int(n): [tuple(map(int, p.split(","))) for p in run.split()]
                for n, run in re.findall(r"ROT (\d+): ([-\d, ]+?)(?=;|\.(?:\s|$)|$)", text)}

    @staticmethod
    def step_runs(text):
        """'ROT n (k dots): U2 R1 ...' in an answer (basic.hires.rot.002: from
        0,0, every position passed, in drawing order), as {n: [(x, y), ...]}."""
        runs = {}
        for n, k, steps in re.findall(r"ROT (\d+) \((\d+) dots\): ([UR\d ]+?)(?=;|\.(?:\s|$))", text):
            x = y = 0
            dots = [(0, 0)]
            for run in steps.split():
                for _ in range(int(run[1:])):
                    x, y = (x, y - 1) if run[0] == "U" else (x + 1, y)
                    dots.append((x, y))
            assert len(dots) == int(k), (n, len(dots), k)
            runs[int(n)] = dots
        return runs

    def drawn(self, code, rot, scale, at=(140, 80)):
        self.m.poke(0x1DFC, bytes([1, 0, 4, 0]) + bytes(code))
        self.s.type(f"POKE 232,252: POKE 233,29: HGR: HCOLOR=3: ROT={rot}: SCALE={scale}: DRAW 1 AT {at[0]},{at[1]}")
        return {(x - at[0], y - at[1]) for x, y in lit(self.m)}

    @staticmethod
    def model(code, rot, scale):
        """shape_dots' drawing order, relative to 140,80."""
        return [(x - 140, y - 80) for x, y in shape_dots(code, 140, 80, rot, scale, order=True)]

    def test_rot_turns_the_manuals_shape_as_measured(self):
        a1 = self.ROT["answers"]["1"]
        for rot, n in ((8, 24), (4, 36)):
            run = re.search(rf"ROT={rot}: (.*?) \({n}", a1).group(1)
            want = [tuple(map(int, p.split(","))) for p in run.split()]
            self.assertEqual(self.drawn(SHAPE_TABLE[4:], rot, 2), set(want), rot)
            self.assertEqual(self.model(SHAPE_TABLE[4:], rot, 2), want, rot)

    def test_rot_turns_one_move_as_measured(self):
        a2, notes = self.ROT["answers"]["2"], self.ROT["notes"]
        lists = {4: a2[a2.index("SCALE=4:"):a2.index("SCALE=8:")], 8: a2[a2.index("SCALE=8:"):a2.index("Not a")],
                 2: notes[notes.index("SCALE=2:"):notes.index("SCALE=16:")], 16: notes[notes.index("SCALE=16:"):]}
        for scale, text in lists.items():
            runs = self.dot_lists(text)
            self.assertEqual(sorted(runs), list(range(17)), scale)
            for rot, want in runs.items():
                self.assertEqual(self.drawn([0x04, 0], rot, scale), set(want), (scale, rot))
                self.assertEqual(self.model(bytes([0x04]), rot, scale), want, (scale, rot))

    def test_rot_at_scale_64_and_255_as_measured(self):
        # basic.hires.rot.002 answers 1, 2: one move up, every ROT 0-16 at
        # SCALE 64 and 8-16 at 255 (from 10,185).  These fix the fractions'
        # start (one half) and each step of the turn: no other start, and no
        # other value of any one of them, gives all 26 lists.
        for scale, key, at in ((64, "1", (140, 80)), (255, "2", (10, 185))):
            runs = self.step_runs(self.ROT2["answers"][key])
            self.assertEqual(sorted(runs), list(range(17)) if scale == 64 else list(range(8, 17)), scale)
            for rot, want in runs.items():
                with self.subTest(scale=scale, rot=rot):
                    got = shape_dots(bytes([0x04]), *at, rot, scale, order=True)
                    self.assertEqual([(x - at[0], y - at[1]) for x, y in got], want, "the model")
                    self.assertEqual(self.drawn([0x04, 0], rot, scale, at), set(want))

    def test_rot_at_scale_1_takes_the_measured_bands(self):
        # answer 3: two vectors, each plot and move up.  Straight bands light
        # the start and one step; a diagonal is two steps, the quarter turn's
        # first (up-right: 0,0 0,-1 1,-1 1,-2), so 4 dots.
        up, right, down, left = (0, -1), (1, 0), (0, 1), (-1, 0)
        straight = {up: [*range(59, 64), *range(0, 6)], right: range(11, 22), down: range(27, 38), left: range(43, 54)}
        diagonal = {(up, right): range(6, 11), (right, down): range(22, 27),
                    (down, left): range(38, 43), (left, up): range(54, 59)}
        for (dx, dy), rots in straight.items():
            for rot in rots:
                self.assertEqual(self.drawn([0x24, 0], rot, 1), {(0, 0), (dx, dy)}, rot)
        for ((px, py), (sx, sy)), rots in diagonal.items():
            want = {(0, 0), (px, py), (px + sx, py + sy), (2 * px + sx, 2 * py + sy)}
            for rot in rots:
                self.assertEqual(self.drawn([0x24, 0], rot, 1), want, rot)
        for rot, same in ((64, 0), (128, 0), (65, 1), (72, 8), (136, 8), (200, 8)):    # answer 5
            self.assertEqual(self.drawn([0x04, 0], rot, 8), self.drawn([0x04, 0], same, 8), rot)

    def test_draw_without_at_uses_the_pen_and_xdraw_erases(self):
        self.put_shapes()
        self.s.type("HGR: HCOLOR=3: ROT=0: SCALE=1: HPLOT 100,100: DRAW 1")
        self.assertEqual(lit(self.m), shape_dots(SHAPE_TABLE[4:], 100, 100) | {(100, 100)})
        # a DRAW without AT goes on from where the last shape ended: the
        # manual's ring ends 2 rows below its start (basic.hires.pen.001 answers 1, 3)
        s1, s2 = shape_dots(SHAPE_TABLE[4:], 50, 50), shape_dots(SHAPE_TABLE[4:], 50, 52)
        self.s.type("HGR: DRAW 1 AT 50,50: DRAW 1")
        self.assertEqual(lit(self.m), s1 | s2)
        self.assertEqual(self.m.peek(0xE0, 3), bytes([50, 0, 50]), "$E0-$E2 keep the AT point")
        self.s.type("XDRAW 1 AT 50,50: XDRAW 1")                             # AS p.98: XDRAW erases
        self.assertEqual(lit(self.m), s1 & s2)
        self.s.type("DRAW 1 AT 50,50")
        self.assertEqual(self.s.out("DRAW 1 AT 50,50: PRINT PEEK(234)"), [str(len(shape_dots(SHAPE_TABLE[4:], 50, 50)))])

    def test_hplot_to_after_draw_starts_at_the_shape_end(self):
        # basic.hires.pen.001 answer 4: from the position, with the deltas
        # from $E0-$E2; every dot moved by (0, +2), rows past 191 wrapping
        self.put_shapes()
        self.s.type("HGR: HCOLOR=3: ROT=0: SCALE=1: DRAW 1 AT 140,100: HGR: HPLOT TO 0,0")
        self.assertEqual(lit(self.m), {(x, y + 2) for x, y in line_dots(140, 100, 0, 0)})
        self.assertEqual(self.m.peek(0xE0, 3), bytes([0, 0, 0]), "$E0-$E2 := the target")
        self.s.type("HGR: HPLOT 140,100: DRAW 1: HGR: HPLOT TO 279,191")
        self.assertEqual(lit(self.m), {(x, (y + 2) % 192) for x, y in line_dots(140, 100, 279, 191)})

    def test_xdraw_counts_the_dots_that_were_not_lit(self):
        # basic.hires.001 answer 4: XDRAW's $EA counts the other way from DRAW's
        self.put_shapes()
        n = len(shape_dots(SHAPE_TABLE[4:], 50, 50))
        self.s.type("HGR: ROT=0: SCALE=1")
        self.assertEqual(self.s.out("XDRAW 1 AT 50,50: PRINT PEEK(234)"), [str(n)])
        self.assertEqual(self.s.out("XDRAW 1 AT 50,50: PRINT PEEK(234)"), ["0"])
        self.assertEqual(lit(self.m), set())

    def test_shape_number_and_position_ranges(self):
        self.put_shapes()
        self.s.type("HGR")
        for st in ("DRAW 0 AT 1,1", "DRAW 2 AT 1,1", "XDRAW 1 AT 280,0", "DRAW 1 AT 0,192"):
            self.assertEqual(self.s.out(st), ["", "?ILLEGAL QUANTITY ERROR"], st)  # AS p.98

    def test_shapes_off_the_edge_wrap(self):
        self.put_shapes()
        self.s.type("HGR: HCOLOR=3: ROT=0: SCALE=9: DRAW 1 AT 1,1")
        self.assertEqual(lit(self.m), shape_dots(SHAPE_TABLE[4:], 1, 1, 0, 9))


class TestSavedProgram(unittest.TestCase):
    """A program as stored (spec 6.E): lines of link, number, tokens, 0 at
    $0801 (Microsoft's layout, which the port keeps), ending in a zero link;
    tokens from AS App. F.  Built here, not by OpenII's own tokenizer."""

    PRINT, GOTO, END = 0xBA, 0xAB, 0x80

    def image(self, lines, base=0x0801):
        out, addr = bytearray(), base
        for num, body in lines:
            nxt = addr + 4 + len(body) + 1
            out += bytes([nxt & 0xFF, nxt >> 8, num & 0xFF, num >> 8]) + body + b"\0"
            addr = nxt
        return bytes(out + b"\0\0")

    def test_loaded_program_lists_and_runs(self):
        s = Session()
        prog = self.image([(10, bytes([self.PRINT]) + b'"HI";'),
                           (20, bytes([self.GOTO]) + b"40"),
                           (30, bytes([self.PRINT]) + b'"NO"'),
                           (40, bytes([self.PRINT]) + b"7:" + bytes([self.END]))])
        s.m.poke(0x0801, prog)
        end = 0x0801 + len(prog)
        s.m.poke(VARTAB, [end & 0xFF, end >> 8])                     # as a loader leaves them
        s.m.poke(PRGEND, [end & 0xFF, end >> 8])
        self.assertEqual(s.out("LIST"), ["", ' 10  PRINT "HI";', " 20  GOTO 40", ' 30  PRINT "NO"', " 40  PRINT 7: END"])
        self.assertEqual(s.out("RUN"), ["HI7"])

    def test_typed_program_is_stored_in_the_same_layout(self):
        s = Session()
        s.type('10 PRINT "HI";')
        s.type("20 GOTO 40")
        want = self.image([(10, bytes([self.PRINT]) + b'"HI";'), (20, bytes([self.GOTO]) + b"40")])
        self.assertEqual(s.m.peek(0x0801, len(want)), want)
        self.assertEqual(word(s.m, VARTAB), 0x0801 + len(want))

    def test_typed_lines_of_every_length_are_stored(self):
        # Saved Applesoft programs hold lines of up to 237 stored bytes, link
        # to end (809 lines over 129, in 123 programs of the PDSOF disks).
        for n in (1, 100, 121, 122, 123, 124, 125, 126, 200, 226):
            with self.subTest(n=n):
                s = Session()
                text = bytes(65 + i % 26 for i in range(n))
                s.type("5 REM")
                s.type("20 END")
                s.type('10 PRINT "' + text.decode() + '"')
                want = self.image([(5, b"\xb2"), (10, bytes([self.PRINT]) + b'"' + text + b'"'), (20, b"\x80")])
                self.assertEqual(s.m.peek(0x0801, len(want)), want)
                s.type("10")                                 # and deleted again
                want = self.image([(5, b"\xb2"), (20, b"\x80")])
                self.assertEqual(s.m.peek(0x0801, len(want)), want)


class TestCompiledPrograms(unittest.TestCase):
    @openii_only("where OpenII keeps its 1.0; not measured on the reference")
    def test_the_constant_one_is_at_e913(self):
        # mastertype2 (ff6001ec7af7), a compiled program, takes its loops'
        # step from $E913; OpenII had 1.0 there to v1.0.5, by its layout.
        m = basic()
        self.assertEqual(m.call("BAS_EAF9", a=0x13, y=0xE9).outcome, RETURNED)
        self.assertEqual(m.peek(0x9D, 6), bytes([0x81, 0x80, 0, 0, 0, 0]))     # FAC (AS App. L)


class TestManualExamples(unittest.TestCase):
    """Printed results the Applesoft manual gives (page cited per case)."""

    @classmethod
    def setUpClass(cls):
        cls.s = Session()

    def check(self, cases):
        for line, want in cases:
            with self.subTest(line=line):
                if not isinstance(want, list):     # an error message starts with a CR,
                    want = ([""] if want.startswith("?") else []) + [want]   # basic.errors.001
                self.assertEqual(self.s.out(line), want)

    def test_arithmetic_and_number_format(self):
        self.check([("PRINT 10-4", "6"),                                       # p.2
                    ("PRINT -23.460", "-23.46"), ("PRINT 6523", "6523"),          # p.4
                    ("PRINT 999999999", "999999999"),
                    ("PRINT 99999999.9", "99999999.9"),                         # p.32
                    ("PRINT 99999999.99", "100000000"),
                    ("PRINT 11.1111114519", "11.1111114"),
                    ("PRINT ABS(-3.451)", "3.451"),                             # p.150
                    ("PRINT COS(2)", "-.416146836"),                            # p.151 (OCR: .415)
                    ("PRINT EXP(2)", "7.3890561"),                              # p.152
                    ("PRINT INT(2.389)", "2")])                                 # p.154

    def test_rounding_of_a_tenth_digit_five(self):
        # AS p.32 prints 11.1111115; the reference prints 11.1111114 and stores
        # $84 $31 $C7 $1C $CD for both inputs (basic.print.number.001).
        self.check([("PRINT 11.11111145", "11.1111114"),
                    ("PRINT 11.1111114519", "11.1111114")])
        for typed in ("X=11.11111145", "X=11.1111114519"):
            self.s.type("CLEAR")
            self.s.type(typed)
            self.assertEqual(self.s.m.peek(word(self.s.m, VARTAB) + 2, 5), bytes([0x84, 0x31, 0xC7, 0x1C, 0xCD]))

    def test_integer_variables(self):
        self.check([("A%=1.7: PRINT A%", "1"), ("A%=.999: PRINT A%", "0"),      # p.18
                    ("A%=-.01: PRINT A%", "-1"),
                    ("A%=123.999999959999: PRINT A%", "123"),                   # p.31
                    ("B%=123.99999996: PRINT B%", "124"),
                    ("C%=12345.999995999: PRINT C%", "12345"),
                    ("D%=12345.999996: PRINT D%", "12346")])

    def test_strings(self):
        self.check([('PRINT LEFT$("APPLESOFT",5)', "APPLE"),                    # p.60
                    ('PRINT RIGHT$("APPLESOFT"+"WARE",8)', "SOFTWARE"),         # p.61
                    ('PRINT MID$("APPLESOFT",3)', "PLESOFT"),
                    ('PRINT MID$("APPLESOFT",3,5)', "PLESO"),
                    ('PRINT LEFT$("AB",9);RIGHT$("AB",9);"/";MID$("AB",5);"/"', "ABAB//"),
                    ('PRINT LEN("AN APPLE A DAY")', "14"),                      # p.155
                    ('PRINT ASC("Q")', "81"), ("PRINT CHR$(65)", "A"),          # p.150
                    ('S$="567.8": PRINT VAL(S$)', "567.8"),                     # p.21
                    ('PRINT VAL("12AB")', "12"),                                # p.59
                    ('PRINT LEN(Q$);Q$;3', "03"),                               # p.19
                    ('PRINT STR$(100000000000)', "1E+11")])                     # p.59

    def test_string_errors(self):
        self.check([('PRINT LEFT$("A",0)', "?ILLEGAL QUANTITY ERROR"),          # p.60
                    ('PRINT MID$("A",256)', "?ILLEGAL QUANTITY ERROR"),         # p.61
                    ('PRINT RIGHT$("A",0)', "?ILLEGAL QUANTITY ERROR"),
                    ('PRINT MID$("AB",1,256)', "?ILLEGAL QUANTITY ERROR"),     # (a length of 0 is
                    ('PRINT MID$("AB",0)', "?ILLEGAL QUANTITY ERROR"),         #   not: basic.corpus.025)
                    ('PRINT ASC("")', "?ILLEGAL QUANTITY ERROR"),               # p.60
                    ("PRINT CHR$(256)", "?ILLEGAL QUANTITY ERROR"),
                    ('A$="X": FOR I=1 TO 8: A$=A$+A$: NEXT', "?STRING TOO LONG ERROR"),  # p.19
                    ('PRINT "A"+1', "?TYPE MISMATCH ERROR")])                   # p.72

    def test_numeric_errors(self):
        self.check([("PRINT 1/0", "?DIVISION BY ZERO ERROR"),                  # p.115
                    ("PRINT SQR(-1)", "?ILLEGAL QUANTITY ERROR"),
                    ("PRINT LOG(0)", "?ILLEGAL QUANTITY ERROR"),
                    ("PRINT 1E38*10", "?OVERFLOW ERROR"),                       # p.31
                    ("PRINT 1E-38/1E10", "0")])                                 # p.116: underflow is 0

    def test_arrays(self):
        self.check([("X(10)=3: PRINT X(10)", "3"),                              # p.58: 0-10
                    ("Y(11)=1", "?BAD SUBSCRIPT ERROR"),
                    ("DIM V(3): U(1)=1: T(1)=2: PRINT V(4)", "?BAD SUBSCRIPT ERROR"),
                    ("Z(1)=1: DIM Z(100)", "?REDIM'D ARRAY ERROR"),
                    ("DIM W(2,2): W(1,1,1)=1", "?BAD SUBSCRIPT ERROR"),
                    ("V(-1)=1", "?ILLEGAL QUANTITY ERROR")])                    # p.115

    def test_functions_and_loops(self):
        s = Session()
        s.type("100 DEF FN A(W)=2*W+W")
        s.type("110 PRINT FN A(23)")
        self.assertEqual(s.out("RUN"), ["69"])                                  # p.73
        self.assertEqual(s.out("PRINT FN Q(1)"), ["", "?UNDEF'D FUNCTION ERROR"])  # p.74
        self.assertEqual(s.out("NEXT"), ["", "?NEXT WITHOUT FOR ERROR"])            # p.79
        self.assertEqual(s.out("FOR I=1 TO 0: PRINT \"X\";: NEXT: PRINT"), ["X"])  # p.78: once
        self.assertEqual(s.out("FOR I=1 TO 2: FOR J=1 TO 2: PRINT I;J;\" \";: NEXT J,I: PRINT"),
                         ["11 12 21 22"])                                       # p.79
        self.assertEqual(s.out("FOR I=3 TO 1 STEP -1: PRINT I;: NEXT: PRINT"), ["321"])  # p.13
        self.assertEqual(s.out("RETURN"), ["", "?RETURN WITHOUT GOSUB ERROR"])     # p.80

    def test_on_goto_falls_through_and_range(self):
        s = Session()
        s.type('10 ON X GOTO 100,200: PRINT "FELL";')
        s.type("20 END")
        s.type('100 PRINT "ONE": END')
        s.type('200 PRINT "TWO": END')
        self.assertEqual(s.out("X=0: RUN 10"), ["FELL"])                        # p.81
        self.assertEqual(s.out("RUN"), ["FELL"])
        s.type("5 X=3")
        self.assertEqual(s.out("RUN"), ["FELL"])
        s.type("5 X=2")
        self.assertEqual(s.out("RUN"), ["TWO"])
        s.type("5 X=256")
        self.assertEqual(s.out("RUN"), ["", "?ILLEGAL QUANTITY ERROR IN 10"])

    def test_rnd(self):
        s = Session()
        self.assertEqual(s.out("A=RND(-3): B=RND(1): A=RND(-3): C=RND(1): PRINT B=C"), ["-1" if False else s.out("PRINT 1=1")[0]])  # p.102
        self.assertEqual(s.out("A=RND(1): PRINT A=RND(0)"), s.out("PRINT 1=1"))
        self.assertEqual(s.out("A=RND(1): PRINT A<1 AND A>=0"), s.out("PRINT 1=1"))

    def test_get_and_illegal_direct(self):
        s = Session()
        self.assertEqual(s.out("GET A$"), ["", "?ILLEGAL DIRECT ERROR"])             # p.67
        s.type('10 GET A$: PRINT "[";A$;"]"')
        s.m.bus.type_keys(b"RUN\r")
        s.m.run(5_000_000, stop_when_waiting=True)
        s.m.bus.type_keys(b"Z")
        s.m.run(5_000_000, stop_when_waiting=True)
        self.assertIn("[Z]", s.screen())                                         # no echo, no RETURN

    def test_cant_continue(self):
        s = Session()
        self.assertEqual(s.out("CONT"), ["", "?CAN'T CONTINUE ERROR"])              # p.39


def cout_text(r) -> str:
    """The characters a run sent through COUT, bit 7 stripped."""
    return "".join(chr(c.a & 0x7F) for c in r.hook_calls.get(0xFDED, []))


class TestReferenceMeasured(unittest.TestCase):
    """Behaviour measured on the reference (lab tickets, tests/contracts/*:
    reference), beyond what each contract's own run checks."""

    def setUp(self):
        self.s = Session()

    def test_relations_and_logic_give_1_for_true(self):           # basic.logic.001
        for line, want in (("PRINT 3>2;NOT 0;5 AND 3;4 OR 1", "1111"),
                           ("PRINT 3<2;NOT 5;-1 AND 0;2.5 AND .1", "0001"),
                           ('PRINT "A"<"B";0 OR 0', "10")):
            with self.subTest(line=line):
                self.assertEqual(self.s.out(line), [want])

    def test_fre_is_negative_with_no_program(self):                # basic.logic.001 answer 2
        self.assertEqual(self.s.out("PRINT FRE(0)"), ["-18435"])   # 49152 - 2051 - 65536

    def test_comma_fields_follow_the_width(self):                  # basic.print.comma.001
        for htab, want in ((17, 32), (25, 0), (1, 16)):          # HTAB counts from 1
            with self.subTest(width=40, htab=htab):
                self.s.type(f"HTAB {htab}: PRINT ,;: P=POS(0): PRINT")
                self.assertEqual(self.s.out("PRINT P"), [str(want)])
        self.s.type("PR#3")                                         # column from $057B
        for n, want in ((63, 64), (64, 0), (41, 48)):
            with self.subTest(width=80, column=n):
                self.s.type(f'PRINT "{"X" * n}",;: POKE 768,PEEK(1403): PRINT')
                self.assertEqual(self.s.m.peek(0x0300)[0], want)

    def test_80_column_edge_cases(self):                           # text80.cursor.002
        self.s.type("PR#3")
        m = self.s.m
        row = lambda r: m.bus.text_lines(cols80=True)[r].rstrip()
        # CLREOL / CLREOP / HOME called directly clear from $057B (answer 1)
        for call, rest in (("-868", ""), ("-958", "")):
            self.s.type("HOME: VTAB 5: PRINT \"" + "Z" * 30 + "\": PRINT \"" + "Y" * 20 + "\"")
            self.s.type(f'VTAB 5: PRINT "ABCDEFG";: CALL {call}: POKE 768,PEEK(36): POKE 769,PEEK(1403): POKE 770,PEEK(37)')
            self.assertEqual(tuple(m.peek(0x0300, 3)), (0, 7, 4), call)
            self.assertEqual(row(4), "ABCDEFG", call)
            self.assertEqual(row(5)[2:], "Y" * 18 if call == "-868" else "", call)  # (the prompt is at its left)
        self.s.type('PRINT "ABC";: CALL -936: POKE 768,PEEK(36): POKE 769,PEEK(1403): POKE 770,PEEK(37)')
        self.assertEqual(tuple(m.peek(0x0300, 3)), (0, 0, 0))
        # a comma or TAB( straight after HTAB starts from $057B (answer 3)
        self.s.type('HOME: VTAB 10: HTAB 64: PRINT ,;"X";')
        self.assertEqual(row(9), " " * 79 + "X")                       # X at column 79
        self.s.type('HOME: VTAB 10: HTAB 20: PRINT TAB(30);"X";: POKE 768,PEEK(1403)')
        self.assertEqual(m.peek(0x0300)[0], 49)                       # X at column 48
        # POKE 1403 past the width: column 0 of the same row (answer 4)
        self.s.type('HOME: VTAB 10: PRINT "ABC";: POKE 1403,90: PRINT "X";: POKE 768,PEEK(1403): POKE 769,PEEK(37)')
        self.assertEqual(tuple(m.peek(0x0300, 2)), (1, 9))
        self.assertEqual(row(9), "XBC")

    def test_80_column_line_input_edits_at_1403(self):             # text80.cursor.001 answer 2
        self.s.type("PR#3")
        self.s.m.bus.type_keys(b'A$="ABCDEFGH' + b"\x08" * 3 + b"\x15" * 2 + b'"\r')
        self.s.m.run(30_000_000, stop_when_waiting=True)
        self.s.type('POKE 768,LEN(A$): POKE 769,ASC(RIGHT$(A$,1)): POKE 770,PEEK(36)')
        self.assertEqual(tuple(self.s.m.peek(0x0300, 3)), (7, ord("G"), 0))

    def test_80_column_cursor_lives_in_1403(self):                 # text80.cursor.001
        self.s.type("PR#3")
        for line, want in (('PRINT "ABC";: POKE 768,POS(0): POKE 769,PEEK(36)', (0, 0)),
                           ('PRINT "ABCDEFG";: POKE 36,20: PRINT "X";: POKE 768,PEEK(1403)', (21,)),
                           ('PRINT "ABCDEFG";: POKE 36,20: POKE 1147,20: PRINT "X";: POKE 768,PEEK(1403)', (8,)),
                           ('PRINT "ABCDEFG";: POKE 1147,5: PRINT "X";: POKE 768,PEEK(1403)', (1,)),
                           ('PRINT "ABCDEFG";: HTAB 1: PRINT "X";: POKE 768,PEEK(1403)', (8,)),
                           ('PRINT "ABCDEFG";: HTAB 3: PRINT "X";: POKE 768,PEEK(1403)', (3,)),
                           ('HTAB 30: POKE 768,PEEK(36): POKE 769,PEEK(1403): POKE 770,POS(0)', (29, 0, 29)),
                           ('POKE 1403,60: PRINT "X";: POKE 768,PEEK(1403)', (61,)),
                           ('PRINT "ABCDEFGHIJ";TAB(40);"X";: POKE 768,PEEK(1403)', (40,)),
                           ('PRINT SPC(10);: POKE 768,PEEK(1403): POKE 769,PEEK(36)', (10, 0)),
                           ('VTAB 5: PRINT "S";: POKE 768,PEEK(37): POKE 769,PEEK(1531)', (4, 4))):
            with self.subTest(line=line):
                self.s.type(line)
                self.assertEqual(tuple(self.s.m.peek(0x0300, len(want))), want)

    def test_list_spaces_every_keyword(self):                      # basic.list.spacing.001
        # (answer 1's SCRN( 1,2) example runs past column 33 unbroken, which
        # answer 2's rule would break: asked of the lab, left out here.)
        for typed, listed in (("10 PRINT TAB(5);SPC(2)", " 10  PRINT  TAB( 5); SPC( 2)"),
                              ("10 REM X", " 10  REM  X"), ("10 REMX", " 10  REM X"),
                              ("10 REM  Y", " 10  REM   Y"),
                              ("40 DATA  A B ,  C D  ,E", " 40  DATA   A B ,  C D  ,E")):
            with self.subTest(typed=typed):
                self.s.type("NEW")
                self.s.type(typed)
                self.assertEqual(self.s.out("LIST"), ["", listed])

    def test_data_keeps_inner_and_trailing_spaces(self):           # basic.crunch.001 answer 2
        self.s.type("40 DATA  A B ,  C D  ,E")
        self.s.type('50 READ A$,B$: PRINT "[";A$;"][";B$;"]"')
        self.assertEqual(self.s.out("RUN"), ["[A B ][C D  ]"])

    def test_list_breaks_lines_at_column_33_to_column_5(self):     # basic.list.spacing.001 answer 2
        self.s.type('10 PRINT "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"')
        self.assertEqual(self.s.out("LIST"), ["", ' 10  PRINT "ABCDEFGHIJKLMNOPQRSTU', '     VWXYZ0123456789"'])

    def test_list_breaks_at_column_73_in_80_columns(self):         # basic.list.wrap.001 answer 2
        text = "".join(chr(65 + i % 26) for i in range(70))
        self.s.type(f'10 PRINT "{text}"')
        self.s.type("PR#3")
        self.s.m.hook(0xFDED, lambda m, c: None)
        out = cout_text(self.s.type("LIST"))
        self.assertIn(f' 10  PRINT "{text[:61]}\r{text[61:]}"\r', out)
        self.s.type("POKE 33,60")                                      # the window does not move it
        out = cout_text(self.s.type("LIST"))
        self.assertIn(f' 10  PRINT "{text}"\r', out)

    def test_error_and_break_ring_the_bell_before_the_line(self):  # basic.errors.001 answer 2
        self.s.m.hook(0xFDED, lambda m, c: None)
        self.s.type("10 GOTO 50")
        self.assertIn("ERROR\x07 IN 10", cout_text(self.s.type("RUN")))
        self.assertTrue(cout_text(self.s.type("FOO")).endswith("SYNTAX ERROR\x07\r]"))
        self.s.type("10 STOP")
        self.assertIn("BREAK\x07 IN 10", cout_text(self.s.type("RUN")))

    def test_flash_inverse_normal_values(self):                    # basic.text.001 answer 2
        self.assertEqual(self.s.m.peek(0xF3)[0], 0x00)              # cold start (basic.dos.003)
        for st, want, mask in (("FLASH", 0x7F, 0x40), ("INVERSE", 0x3F, 0x00),
                               ("FLASH", 0x7F, 0x40), ("NORMAL", 0xFF, 0x00)):
            self.s.type(st)
            self.assertEqual((self.s.m.peek(0x32)[0], self.s.m.peek(0xF3)[0]), (want, mask), st)

    def test_zero_page_seen_by_called_code(self):                  # basic.zp.002 answer 1
        # CALL's code finds its own address in $50-$51, $11 = 0, and the
        # bytes POKEd for it on the way still there.
        self.s.m.poke(0x0300, [x for a, i in ((0x50, 0), (0x51, 1), (0x11, 2), (0x0E, 3), (0x0F, 4),
                                              (0x12, 5), (0x13, 6), (0x17, 7))
                               for x in (0xA5, a, 0x8D, 0x80 + i, 0x03)] + [0x60])
        self.s.type("POKE 14,0: POKE 15,150: POKE 18,7: POKE 19,8: POKE 23,96: CALL 768")
        self.assertEqual(self.s.m.peek(0x0380, 8), bytes([0x00, 0x03, 0x00, 0, 150, 7, 8, 96]))
        self.assertEqual(self.s.out("POKE 14,206: POKE 18,1: IF PEEK(14) = 206 AND PEEK(18) > 0 THEN PRINT 1"),
                         ["1"])

    def test_string_literal_descriptor_points_into_the_program(self):  # basic.zp.002 answer 1
        self.s.type('10 GOSUB 30: RESTORE: S = PEEK(86) + PEEK(87) * 256')
        self.s.type('20 PRINT PEEK(S);" ";PEEK(S + 1);" ";PEEK(S + 2): END')
        self.s.type('30 SR$ = "ABC": RETURN')
        self.assertEqual(self.s.out("RUN"), ["65 66 67"])
        self.assertEqual(self.s.out('SR$ = "ABC": PRINT PEEK(85)'), ["3"])

    def test_resting_zero_page_values(self):                       # basic.zp.002 answer 1
        self.assertEqual(self.s.out("PRINT PEEK(82);\" \";PEEK(143);\" \";PEEK(144)"), ["85 3 76"])

    def test_23_is_never_written_and_does_not_suppress_output(self):  # basic.zp.002 answer 1
        for v in (255, 128, 96):
            self.s.type(f"POKE 23,{v}")
            self.assertEqual(self.s.out('PRINT "X"'), ["X"])
            self.s.type("FOO")                                         # an error
            self.assertEqual(self.s.m.peek(0x17)[0], v)

    def test_trace_hash_reaches_cout_with_basic_systems_stack(self):  # basic.trace.002 answer 2
        # BASIC.SYSTEM tells the trace's '#' from other output by the return
        # addresses $DB66 (S+1/S+2) and $D812 (S+3/S+4) at COUT, and resets S
        # from $F8, which must be S as the statement started (S+4 here).
        seen = []

        def hook(mm, c):
            if c.a == 0xA3 and not seen:
                sp = mm.cpu.sp
                seen.append((bytes(mm.bus.main[0x101 + sp:0x105 + sp]), mm.peek(0xF8)[0], sp + 4))
        self.s.m.hook(0xFDED, hook)
        self.s.type('10 PRINT "A": PRINT "B"')
        self.s.type("TRACE")
        self.assertEqual(self.s.out("RUN"), ["#10 A", "#10 B"])
        stack, f8, top = seen[0]
        self.assertEqual(stack, bytes([0x66, 0xDB, 0x12, 0xD8]))
        self.assertEqual(f8, top)

    def test_f8_holds_s_before_each_statement(self):              # basic.trace.002 answer 3
        self.s.type("POKE 248,0")
        self.s.type('10 PRINT "A": POKE 768,PEEK(248)')
        self.s.type("RUN")
        self.assertEqual(self.s.m.peek(0x0300)[0], 0xF8)
        self.s.type("POKE 248,0: POKE 769,PEEK(248)")
        self.assertEqual(self.s.m.peek(0x0301)[0], 0xF8, "direct mode stores too")

    def test_trace_and_notrace_shift_f2(self):                     # basic.dos.004 answer 1
        for start, cmd, want in ((0x80, "NOTRACE", 0x40), (0xA0, "NOTRACE", 0x50),
                                 (0x40, "TRACE", 0xA0), (0xA5, "TRACE", 0xD2)):
            with self.subTest(start=start, cmd=cmd):
                self.s.type(f"POKE 242,{start}: {cmd}")
                self.assertEqual(self.s.m.peek(0xF2)[0], want)
        self.s.type("NOTRACE: NOTRACE")
        for v, traced in ((128, True), (165, True), (0, False), (64, False), (1, False)):
            with self.subTest(poke=v):
                self.s.type("NEW")
                self.s.type(f"10 POKE 242,{v}")
                self.s.type('20 PRINT "A"')
                self.s.type("30 POKE 242,0")
                self.assertEqual(self.s.out("RUN"), ["#20 A", "#30"] if traced else ["A"])

    def test_hplot_leaves_f3_alone(self):                          # basic.dos.003 answer 2
        self.s.type("FLASH: HGR: HPLOT 10,10 TO 20,20: TEXT")
        self.assertEqual(self.s.m.peek(0xF3)[0], 0x40)

    def test_speed_is_kept_as_256_minus_speed(self):               # basic.text.001 answer 3
        self.assertEqual(self.s.m.peek(0xF1)[0], 1)                # cold start: SPEED=255
        for n, want in ((100, 156), (255, 1), (0, 0)):
            self.s.type(f"SPEED={n}")
            self.assertEqual(self.s.m.peek(0xF1)[0], want, n)

    def test_speed_delay_matches_the_reference_cycle_counts(self):  # basic.text.001 answer 3
        # Reference: cycles from one character of a PRINTed string to the
        # next, less the SPEED=255 gap.
        ref = {254: 21, 253: 47, 250: 155, 240: 840, 200: 8580, 128: 42672, 64: 94736, 0: 167270}
        self.s.m.hook(0xFDED, lambda m, c: None)

        def gap(n):
            r = self.s.type(f'SPEED={n}: PRINT "ABCD": SPEED=255', cycles=60_000_000)
            calls = r.hook_calls[0xFDED]
            echo = [c.a for c in calls].index(0x8D)                # after the typed line
            t = [c.cycle for c in calls[echo:] if c.a in (0xC2, 0xC3)]
            return t[1] - t[0]
        base = gap(255)
        for n, want in ref.items():
            with self.subTest(speed=n):
                self.assertAlmostEqual(gap(n) - base, want, delta=max(5, want // 100))

    def test_onerr_records_its_line_and_handler_and_skips_the_rest(self):  # basic.onerr.001
        s = self.s
        s.type('10 ONERR GOTO 100: PRINT "AFTER"')
        s.type("20 X=1/0")
        s.type("100 PRINT PEEK(222)")
        self.assertEqual(s.out("RUN"), ["133"])
        self.assertEqual(word(s.m, 0xF6), 10)                      # the ONERR's line
        self.assertEqual(s.m.peek(word(s.m, 0xF4), 3), b"100")     # n's digits in the text
        self.assertEqual(word(s.m, ERRLIN), 20)
        self.assertEqual(s.out("PRINT PEEK(216) > 127"), ["0"])    # a typed line ends ONERR

    @openii_only("the reference hung on this line (basic.onerr.001 answer 3); OpenII reports the error")
    def test_forced_onerr_in_direct_mode_goes_to_the_handler(self):
        # open.differences.001 answer 7 (basic.onerr.001 answer 3): forced
        # on in the typed line, the error goes to ONERR's GOTO as $F4-$F5
        # left it.  (b) a program's ONERR GOTO 100 has run: line 100 runs,
        # then the prompt; (d) the POKE on a line of its own: a typed line
        # turns the flag off, so the plain message
        s = self.s
        for ln in ("10 ONERR GOTO 100", "20 END", '100 PRINT "HANDLER ";PEEK(222): END', "RUN"):
            s.type(ln)
        self.assertEqual(s.out("POKE 216,128: X=1/0"), ["HANDLER 133"])
        self.assertEqual(list(s.m.peek(ERRLIN, 2)), [0x14, 0xFF], "line 20's low byte, a typed line's $FF")
        s.type("POKE 216,128")
        self.assertEqual(s.out("X=1/0"), ["", "?DIVISION BY ZERO ERROR"])

    def test_onerr_goto_searches_from_the_onerr_line(self):
        # open.differences.002 answer 2: the handler takes CURLIN from
        # $F6-$F7, ONERR's own line, so GOTO 500 from line 1000 searches
        # from the start; from the erring line 10 it would search on from
        # line 1000 and never find 500.  $DA-$DB still say 10
        s = self.s
        for ln in ("5 GOTO 1000", "10 X = 1/0", "20 END",
                   '500 PRINT "HANDLED ";PEEK(222);" ";PEEK(218)+256*PEEK(219): END',
                   "1000 ONERR GOTO 500", "1010 GOTO 10"):
            s.type(ln)
        self.assertEqual(s.out("RUN"), ["HANDLED 133 10"])

    def test_forced_onerr_after_a_cold_start_hangs(self):
        # answer 7 (a): no ONERR statement has run; $F4-$F5 hold the
        # power-on $FF00, so the handler takes ROM as program text, errs
        # with UNDEF'D STATEMENT and goes round: no message, no prompt
        m = Machine(ram_fill=REFERENCE_RAM)
        self.assertEqual(m.boot(max_cycles=3_000_000, stop_when_waiting=True).outcome, WAITING_FOR_KEY)
        m.bus.type_keys(b"POKE 216,128: X=1/0\r")
        self.assertEqual(m.run(20_000_000, stop_when_waiting=True).outcome, TIMEOUT)
        self.assertEqual(list(m.peek(0xF4, 2)), [0x00, 0xFF])
        self.assertEqual(m.peek(ERRNUM)[0], 90, "UNDEF'D STATEMENT")
        # open.differences.002 answer 2(c): $DA-$DB and CURLIN are $F6-$F7's
        # power-on $FF00, CURLIN's line being ONERR's
        self.assertEqual((list(m.peek(ERRLIN, 2)), list(m.peek(0x75, 2))), ([0x00, 0xFF], [0x00, 0xFF]))
        self.assertNotIn("ERROR", "".join(m.screen()))

    def test_cold_start_jumps_in_page_zero(self):                  # basic.start.001 answers 4-5
        s = self.s
        s.type("10 PRINT 5")
        self.assertEqual(s.out("CALL 0"), [])                      # the prompt, program kept
        self.assertEqual(s.out("RUN"), ["5"])
        self.assertEqual(s.out("PRINT USR(1)"), ["", "?ILLEGAL QUANTITY ERROR"])
        self.assertEqual(bytes(s.m.peek(0x0A, 3)), b"\x4C\x99\xE1", "USR's jump goes to $E199 (answer 5)")
        self.assertEqual(s.out("CALL 57753"), ["", "?ILLEGAL QUANTITY ERROR"], "and $E199 is that error")

    def test_a_cold_start_writes_usrs_jump_again(self):            # basic.start.001 answer 5
        s = self.s
        s.type("POKE 10,96: POKE 11,0: POKE 12,0")
        s.m.bus.type_keys(b"CALL -151\r")
        s.m.run(5_000_000, stop_when_waiting=True)
        s.m.bus.type_keys(b"\x02\r")                              # ctrl-B: the cold start
        s.m.run(30_000_000, stop_when_waiting=True)
        self.assertEqual(bytes(s.m.peek(0x0A, 3)), b"\x4C\x99\xE1")


class TestDosEntries(unittest.TestCase):
    """The BASIC addresses DOS 3.3 uses, as the lab measured them
    (contract basic.dos.001)."""

    def program(self):
        s = Session()
        s.type("10 PRINT 7")
        s.type("20 PRINT 8")
        s.type('30 A=1: B$="XY"+"Z": DIM C(3)')
        s.type("RUN")
        return s

    def test_d665_resets_the_run_state_and_returns_a_zero(self):
        s = self.program()
        m = s.m
        m.poke(0xD8, 0x80)
        cur = m.peek(0x75, 2)
        r = m.call("BAS_D665", a=0x55, sp=0xF0)
        self.assertEqual((r.outcome, r.a), (RETURNED, 0))
        self.assertEqual((r.x, r.sp), (0xF8, 0xF8))                        # basic.dos.002
        vt = word(m, VARTAB)
        self.assertEqual((word(m, 0x6B), word(m, 0x6D)), (vt, vt))         # ARYTAB, STREND
        self.assertEqual(word(m, 0x6F), word(m, MEMSIZ))                   # FRETOP
        self.assertEqual(word(m, 0xB8), word(m, TXTTAB) - 1)               # TXTPTR
        self.assertEqual(word(m, 0x7D), word(m, TXTTAB) - 1)               # DATPTR
        self.assertEqual(m.peek(0x7A)[0], 0)                               # no CONT
        self.assertEqual((m.peek(0x75, 2), m.peek(0xD8)[0]), (cur, 0x80))  # kept

    def run_from(self, s, txtptr=None):
        m = s.m
        # JSR $D665: JMP $D7D2, as DOS runs a program; TXTPTR moved between
        m.poke(0x0300, [0x20, 0x65, 0xD6] +
               ([0xA9, txtptr & 0xFF, 0x85, 0xB8, 0xA9, txtptr >> 8, 0x85, 0xB9] if txtptr else []) +
               [0x4C, 0xD2, 0xD7])
        return s.out("CALL 768")

    def test_d7d2_runs_from_txtptr(self):
        s = self.program()
        self.assertEqual(self.run_from(s), ["7", "8"])
        end10 = word(s.m, TXTTAB) + 6                                      # line 10's final zero
        self.assertEqual(s.m.peek(end10)[0], 0)
        self.assertEqual(self.run_from(s, end10), ["8"])

    def test_d865_hands_dos_errors_to_onerr_or_stops(self):
        s = Session()
        s.m.poke(0x0300, [0xA2, 0x06, 0xA9, 0x03, 0x4C, 0x65, 0xD8])     # X=6 A=3: JMP $D865
        s.m.poke(0x0310, [0xA2, 0x06, 0xA9, 0x00, 0x4C, 0x65, 0xD8])     # A=0
        s.type("10 ONERR GOTO 100")
        s.type("20 CALL 768")
        s.type("30 END")
        s.type("100 PRINT PEEK(222);PEEK(218)")
        self.assertEqual(s.out("RUN"), ["620"])
        s.type("10 REM")
        self.assertEqual(s.out("RUN"), ["BREAK IN 20"])
        self.assertEqual(s.out("CONT"), [])                                # line 30: END
        s.type('20 CALL 784: PRINT "BACK"')
        self.assertEqual(s.out("RUN"), ["BACK"])

    def test_d4f2_relinks_and_reaches_the_prompts_cr_above_dos_stack(self):
        s = self.program()
        m = s.m
        t = word(m, TXTTAB)
        links = []
        a = t
        while word(m, a):
            links.append(word(m, a))
            m.poke(a, [0xFF, 0xFF])                                        # break every link
            a = links[-1]
        m.poke(PRGEND, [0, 0])
        m.poke(0x01F1, [0xAB, 0xCD])                                       # DOS's return address
        m.poke(0x36, [0x00, 0x03])                                         # CSW: a hook at $0300
        m.hook(0x0300, lambda mm, c: "stop")
        r = m.call("BAS_D4F2", sp=0xF0)
        self.assertEqual(r.outcome, "HOOK_STOP")
        call = r.hook_calls[0x0300][0]
        self.assertEqual(call.a, 0x8D)                                     # the prompt's CR first
        self.assertEqual(m.peek(0x01F1, 2), bytes([0xAB, 0xCD]))
        self.assertGreaterEqual(call.sp, 0xF2)
        a, got = t, []
        while word(m, a):
            got.append(word(m, a))
            a = got[-1]
        self.assertEqual(got, links)
        self.assertEqual(word(m, PRGEND), word(m, VARTAB))

    def test_d43f_is_the_prompt_without_its_cr(self):              # basic.dos.002 answer 3
        s = Session()
        s.m.poke(0x0300, [0x4C, 0x3F, 0xD4])
        s.m.poke(0x0310, [0x4C, 0x3C, 0xD4])
        s.type("10 A=7")
        s.type('PRINT "ABC";: CALL 768')
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv], "ABC]")
        s.type('PRINT "ABC";: CALL 784')
        cv = s.m.peek(CV)[0]
        self.assertEqual(s.screen()[cv - 1:cv + 1], ["ABC", "]"])
        self.assertEqual(s.out("LIST"), ["", " 10 A = 7"])            # program kept

    def stmt_stub(self, s, line_addr, z=False):
        # TXTPTR on line 20's first statement, CURLIN 20, A = its first byte
        # with C set and Z clear (or set): JMP $D820.
        m = s.m
        tp = line_addr + 4
        tok = m.peek(tp)[0]
        m.poke(0x0300, [0xA9, tp & 0xFF, 0x85, 0xB8, 0xA9, tp >> 8, 0x85, 0xB9,
                        0xA9, 20, 0x85, 0x75, 0xA9, 0, 0x85, 0x76,
                        0xA9, tok, 0x38] + ([0xA2, 0x00] if z else []) + [0x4C, 0x20, 0xD8])

    def test_d820_runs_one_statement_and_carries_on(self):        # basic.dos.002 answer 3
        s = Session()
        s.type('10 PRINT "A"')
        s.type('20 PRINT "B": PRINT "C"')
        s.type('30 PRINT "D": END')
        s.type('40 PRINT "E"')
        line20 = word(s.m, word(s.m, TXTTAB))                            # line 10's link
        self.stmt_stub(s, line20)
        self.assertEqual(s.out("CALL 768"), ["B", "C", "D"])
        self.stmt_stub(s, line20, z=True)
        self.assertEqual(s.out("CALL 768"), ["", "?SYNTAX ERROR IN 20"])

    def stub_at(self, s, tp, z):
        # TXTPTR = tp, CURLIN 20, A = the byte there, C set, Z as given: JMP $D820.
        tok = s.m.peek(tp)[0]
        s.m.poke(0x0300, [0xA9, tp & 0xFF, 0x85, 0xB8, 0xA9, tp >> 8, 0x85, 0xB9,
                          0xA9, 20, 0x85, 0x75, 0xA9, 0, 0x85, 0x76,
                          0xA9, tok, 0x38] + ([0xA2, 0x00] if z else [0xA2, 0x01]) + [0x4C, 0x20, 0xD8])

    def test_d820_with_z_set_on_a_statement_end_goes_on(self):    # basic.dos.007 answer 1
        # Z set (as CHRGET leaves it on a ':' or a line's end byte) resumes
        # as BASIC's loop does from TXTPTR; BASIC.SYSTEM enters so after a
        # line's last ':' (answer 2). Z clear there is ?SYNTAX ERROR.
        s = Session()
        s.type('10 PRINT "A"')
        s.type('20 PRINT "B":PRINT "C":')
        s.type('30 PRINT "D"')
        line20 = word(s.m, word(s.m, TXTTAB))
        line30 = word(s.m, line20)
        self.assertEqual(s.m.peek(line30 - 2, 2), bytes([0x3A, 0x00]), "line 20 ends ':' then its end byte")
        self.stub_at(s, line30 - 1, z=True)                               # on the end byte
        self.assertEqual(s.out("CALL 768"), ["D"])
        colon = line20 + 4 + 4                                            # PRINT "B" is 4 bytes
        self.assertEqual(s.m.peek(colon)[0], 0x3A)
        self.stub_at(s, colon, z=True)                                    # on the first ':'
        self.assertEqual(s.out("CALL 768"), ["C", "D"])
        self.stub_at(s, line30 - 2, z=True)                               # on the last ':'
        self.assertEqual(s.out("CALL 768"), ["D"])
        for tp in (line30 - 1, colon, line30 - 2):                        # Z clear: an error,
            with self.subTest(tp=tp):                                     # nothing printed
                self.stub_at(s, tp, z=False)
                self.assertEqual(s.out("CALL 768"), ["", "?SYNTAX ERROR IN 20"])

    def test_f273_sets_normal_text(self):                          # basic.dos.002 answer 3
        m = basic()
        m.poke(0x32, [0x3F])
        m.poke(0xF3, [0x80])
        zp = bytearray(m.peek(0, 256))
        r = m.call("BAS_F273", a=0x12, x=0x55, y=0x33, trampoline=0x0300)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0xFF, 0x00, 0x33))
        zp[0x32], zp[0xF3] = 0xFF, 0x00
        self.assertEqual(m.peek(0, 256), bytes(zp))                    # nothing else in zero page

    def test_d820_under_trace_and_onerr(self):                     # basic.dos.003 answer 1
        s = Session()
        s.type("5 TRACE")
        s.type("10 ONERR GOTO 100: D = 0")
        s.type("15 CALL 768")
        s.type('20 X = 1 / D: PRINT "X=";X')
        s.type("30 END")
        s.type('100 PRINT "ERR";PEEK(222);" L";PEEK(218)+PEEK(219)*256: D = 1: RESUME')
        a = word(s.m, TXTTAB)
        while word(s.m, a + 2) != 20:
            a = word(s.m, a)
        self.stmt_stub(s, a)
        self.assertEqual(s.out("RUN")[:3], ["#10 #15 #100 ERR133 L20", "#100 #100 #15 #20 X=1", "#30"])

    def test_dafb_starts_a_new_line(self):                          # basic.hires.002 answer 6
        m = basic()
        m.hook(0xFDED, lambda mm, c: None)
        r = m.call("BAS_DAFB", x=0x12, y=0x34, trampoline=0x0300)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0xF2, 0x12, 0x34))
        self.assertEqual([c.a for c in r.hook_calls[0xFDED]], [0x8D])

    def test_ed34_text_starts_at_0100(self):                       # basic.bas_ed34.entry.001 answers 1-3
        # FAC: exponent $9D, mantissa $9E-$A1, sign $A2.
        for fac, text in (([0x88, 0xC8, 0, 0, 0, 0x00], b"200"),
                          ([0x82, 0xA0, 0, 0, 0, 0xFF], b"-2.5"),
                          ([0xA2, 0x95, 0x02, 0xF9, 0x00, 0x00], b"1E+10")):
            with self.subTest(text=text):
                m = basic()
                m.poke(0x9D, fac)
                r = m.call("BAS_ED34", x=0, trampoline=0x0300)
                self.assertEqual((r.outcome, r.a, r.y, r.p & 0x01), (RETURNED, 0x00, 0x01, 0x01))
                self.assertEqual(m.peek(0x0100, len(text) + 1), text + b"\x00")

    def test_print_and_str_after_the_ed34_change(self):
        s = Session()
        self.assertEqual(s.out("PRINT 200;-2.5;1E10")[0], "200-2.51E+10")
        self.assertEqual(s.out("PRINT LEN(STR$(200));STR$(-2.5)")[0], "3-2.5")

    def test_make402s_percentage_through_the_entries(self):         # basic.hires.002 answer 5
        # 2 and 13 to the FAC, 2/13, times 10 twice, the integer part, back
        # to a number, to text, printed: "15".
        m = basic()
        m.hook(0xFDED, lambda mm, c: None)
        call = lambda name, **kw: m.call(name, trampoline=0x0300, **kw)
        self.assertEqual(call("USR_GIVAYF", a=0x00, y=0x02).outcome, RETURNED)
        self.assertEqual(m.peek(0x11)[0], 0x00, "numeric")
        self.assertEqual(call("BAS_EB63").outcome, RETURNED)            # ARG := 2
        r = call("USR_GIVAYF", a=0x00, y=0x0D)                           # FAC := 13
        m.poke(0xAB, 0x00)                                               # same signs
        r = call("BAS_EA69", a=m.peek(0x9D)[0])                          # FAC := 2 / 13
        self.assertEqual((r.outcome, m.peek(0x9D)[0]), (RETURNED, 0x7E))
        for _ in range(2):
            self.assertEqual(call("BAS_EA39").outcome, RETURNED)         # * 10
        r = call("BAS_E6FB")
        self.assertEqual((r.outcome, r.x), (RETURNED, 15))
        self.assertEqual(call("BAS_E301", y=15).outcome, RETURNED)
        r = call("BAS_ED34")
        self.assertEqual(r.outcome, RETURNED)
        text_at = r.y * 256 + r.a
        r = call("BAS_DB3A", a=text_at & 0xFF, y=text_at >> 8)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0x35, 0, 2))
        self.assertEqual(cout_text(r), "15")

    def test_hires_entries_for_machine_code(self):                 # basic.disks.001 answers 2, 4
        m = basic()
        m.poke(0xE6, 0x20)
        r = m.call("BAS_F6EC", x=6, y=0x34, trampoline=0x0300)
        self.assertEqual((r.outcome, r.a, r.x, r.y, m.peek(0xE4)[0]), (RETURNED, 0xD5, 6, 0x34, 0xD5))
        self.assertNotEqual(m.call("BAS_F6EC", x=8, trampoline=0x0300, max_cycles=200_000).outcome, RETURNED,
                            "8 is ?ILLEGAL QUANTITY")
        m = basic()
        m.poke(0xE6, 0x20)
        m.poke(0xE4, 0x7F)
        r = m.call("BAS_F411", a=80, x=279 & 0xFF, y=1, trampoline=0x0300)
        # A the pattern, X $F9 + x mod 7 (basic.hires.f411.x.001 answers 1, 2)
        self.assertEqual((r.outcome, r.a, r.x, r.y, r.p & 0x83), (RETURNED, 0x7F, 0xFF, 39, 0x00))
        self.assertEqual((m.peek(0x26, 2), m.peek(0xE5)[0], m.peek(0x30)[0]),
                         (bytes([0x28, 0x21]), 39, 0xC0))
        self.assertEqual((m.peek(0xE0, 3), m.peek(0x1C)[0]), (bytes([0x17, 0x01, 80]), 0x7F))
        for (h, v), addr, byte in (((5, 10), 0x2880, 0x20), ((256, 0), 0x2024, 0x10)):
            with self.subTest(h=h, v=v):
                m.poke(addr, 0)
                r = m.call("BAS_F457", a=v, x=h & 0xFF, y=h >> 8, trampoline=0x0300)
                self.assertEqual((r.outcome, m.peek(addr)[0], r.a, r.x), (RETURNED, byte, byte, 0xF9 + h % 7))
        m.poke(0x1C, 0x55)
        r = m.call("BAS_F3F6", a=0x99, x=0x12, trampoline=0x0300, max_cycles=3_000_000)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0x00, 0x12, 0x00))
        self.assertEqual((m.peek(0x2000, 4), m.peek(0x3FFE, 2)), (bytes([0x55, 0x2A] * 2), bytes([0x55, 0x2A])))

    def test_ed24_prints_a_x_in_decimal(self):                     # basic.trace.003 answer 1
        for a, x, text, last in ((0x00, 0x14, "20", 0x30), (0x30, 0x39, "12345", 0x35),
                                 (0x00, 0x00, "0", 0x30), (0xFF, 0xFF, "65535", 0x35)):
            with self.subTest(n=a * 256 + x):
                m = basic()
                m.hook(0xFDED, lambda mm, c: None)
                r = m.call("BAS_ED24", a=a, x=x, y=0x77, trampoline=0x0300)
                self.assertEqual(cout_text(r), text)
                self.assertEqual((r.outcome, r.a, r.x, r.y, r.p & 0x03),
                                 (RETURNED, last, 0, len(text), 0x03))

    def test_db5c_prints_and_returns_the_character(self):          # basic.dos.004 answer 1
        for a, shown in ((0xC1, "A"), (0x41, "A"), (0x61, "a")):
            with self.subTest(a=a):
                m = basic()
                m.hook(0xFDED, lambda mm, c: None)
                r = m.call("BAS_DB5C", a=a, x=0x12, y=0x34, sp=0xF0, trampoline=0x0300)
                self.assertEqual((r.outcome, r.a, r.x, r.y, r.sp), (RETURNED, a & 0x7F, 0x12, 0x34, 0xF0))
                self.assertEqual(cout_text(r), shown)
        r = basic().call("BAS_DB5C", a=0x8D, trampoline=0x0300)
        self.assertEqual((r.outcome, r.a), (RETURNED, 0x0D))

    def test_fd10_reads_through_ksw_keeping_x_and_y(self):         # basic.dos.002 answer 3
        m = basic()
        m.poke(0x0310, [0xA9, 0xD1, 0x60])                             # KSW: LDA #'Q'; RTS
        m.poke(0x38, [0x10, 0x03])
        r = m.call("MON_FD10", x=0x12, y=0x34, trampoline=0x0300)
        self.assertEqual((r.outcome, r.a, r.x, r.y), (RETURNED, 0xD1, 0x12, 0x34))


class TestHiresLineEntry(unittest.TestCase):
    """$F53A, the hi-res line entry, as the lab measured it (contract
    basic.hires.f53a.001): A/X = end x, Y = end y, from the plotting
    position, the same dots as HPLOT TO there."""

    def line(self, setup: str, a: int, x: int, y: int):
        s = Session()
        s.type(setup)
        m = s.m
        before = lit(m)
        r = m.call("BAS_F53A", a=a, x=x, y=y, sp=0xF0, max_cycles=5_000_000)
        self.assertEqual(r.outcome, RETURNED)
        return m, r, before

    def hplot_to(self, setup: str, to: str) -> set:
        s = Session()
        s.type(setup + ": HPLOT TO " + to)
        return lit(s.m)

    def test_end_points(self):
        # answer 1: from 10,10 in white, first and last dots turned on
        for (a, x, y), first, last in [((0x64, 0, 0x32), (11, 10), (100, 50)),
                                       ((0x0E, 1, 0x0A), (11, 10), (270, 10)),
                                       ((0x00, 1, 0xBF), (11, 10), (256, 191)),
                                       ((0x17, 1, 0xBF), (11, 10), (279, 191)),
                                       ((0x00, 0, 0x00), (9, 10), (0, 0))]:
            with self.subTest(end=(a + 256 * x, y)):
                m, r, before = self.line("HGR: HCOLOR=3: HPLOT 10,10", a, x, y)
                new = lit(m) - before
                self.assertIn(first, new)
                self.assertIn(last, new)
                self.assertEqual(m.peek(0xE0, 3), bytes([a, x, y]))     # answer 2
                self.assertEqual((r.x, r.y), (0, m.peek(0xE5)[0]))      # answer 5
                self.assertEqual(r.p & 0x82, 0x02)                      # Z set, N clear

    def test_same_dots_as_hplot_to(self):
        # answer 3, with colours and a DRAW before (answer 2)
        for setup, (a, x, y), to in [
                ("HGR: HCOLOR=3: HPLOT 10,10", (0x64, 0, 0x32), "100,50"),
                ("HGR: HCOLOR=1: HPLOT 10,10", (0x64, 0, 0x32), "100,50"),
                ("HGR: HCOLOR=6: HPLOT 20,150", (0x0E, 1, 0x0A), "270,10"),
                ("HGR: HCOLOR=5: HPLOT 3,3: HCOLOR=2", (0x30, 0, 0x90), "48,144")]:
            with self.subTest(setup=setup):
                m, _, _ = self.line(setup, a, x, y)
                self.assertEqual(lit(m), self.hplot_to(setup, to))

    def test_colour_is_the_last_dots(self):
        # answer 4: HCOLOR after the HPLOT does not count
        m, _, before = self.line("HGR: HCOLOR=0: HPLOT 10,10: HCOLOR=3", 0x64, 0, 0x32)
        self.assertEqual(lit(m), before)
        m, _, _ = self.line("HGR: HCOLOR=3: HPLOT 10,10: HCOLOR=1", 0x64, 0, 0x32)
        self.assertEqual(lit(m), self.hplot_to("HGR: HCOLOR=3: HPLOT 10,10", "100,50"))
        self.assertNotEqual(lit(m), self.hplot_to("HGR: HCOLOR=1: HPLOT 10,10", "100,50"))

    def test_x_280_wraps(self):
        # answer 6: no error, the line wraps: 10,10 to x 280, y 50 ends at 0,50
        m, r, before = self.line("HGR: HCOLOR=3: HPLOT 10,10", 0x18, 1, 0x32)
        self.assertIn((0, 50), lit(m) - before)
        self.assertEqual(m.peek(0xE0, 3), bytes([0x18, 1, 0x32]))
