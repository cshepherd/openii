"""BASIC's tape statements, SAVE, LOAD, STORE, RECALL and SHLOAD (contract
basic.tape.001), in the fast tier.

SAVE's and STORE's records are decoded from the cassette output; LOAD,
RECALL and SHLOAD read signals made here in the measured format
(test_cassette.signal), not from any ROM.  Every READ sends its own tone
first (about 3.5 million cycles), so each signal's tone outlasts it, and the
runs are few: a SAVE or a STORE takes about 22 million cycles.
"""

import unittest

from .test_basic import Session, word
from .test_cassette import TONE, check_byte, decode, signal

TXTTAB, VARTAB, ARYTAB, STREND, FRETOP, MEMSIZ, PRGEND = 0x67, 0x69, 0x6B, 0x6D, 0x6F, 0x73, 0xAF
LINNUM, TEMPPT, RUNFLG, HSHAPE = 0x50, 0x52, 0xD6, 0xE8
LONG_TONE = 7000                # past READ's own tone, the bell and the typing

PROGRAM = [0x08, 0x08, 0x0A, 0x00, 0xBA, 0x31, 0x00, 0x00, 0x00]   # 10 PRINT 1
ELEMENTS = [0x81, 0, 0, 0, 0, 0x82, 0, 0, 0, 0, 0x82, 0x40, 0, 0, 0, 0x83, 0, 0, 0, 0]  # 1, 2, 3, 4


def records(gaps: list[int]) -> list[tuple[int, list[int]]]:
    """(lead and tone gaps before the sync, data bytes with the check) for
    each record in a recording: a record's sync is a gap of about 195 after
    its tone; the gap a bell leaves between records is not counted."""
    out, i = [], 0
    while True:
        s = next((k for k in range(i, len(gaps) - 1) if abs(gaps[k] - 195) <= 6 and gaps[k - 1] > 600), None)
        if s is None:
            return out
        end = s + 2
        while end + 1 < len(gaps) and gaps[end] < 600 and gaps[end + 1] < 600:
            end += 2
        tone = sum(1 for g in gaps[i:s] if 380 < g < 700)
        out.append((tone, decode(gaps[s + 2:end] + [0] * 16)[:(end - s - 2) // 16]))
        i = end


def tape(*recs: list[int], check: list[int | None] | None = None) -> list[int]:
    """A recording of the records in turn, each after a long tone."""
    gaps = [300]
    for k, data in enumerate(recs):
        gaps += signal(data, check=None if check is None else check[k], tone=LONG_TONE)
    return gaps


class TestSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = cls.s = Session()
        s.type("10 PRINT 1")
        m = s.m
        cls.end_byte = m.peek(word(m, PRGEND))[0]
        t0 = m.cpu.cycles
        s.type("SAVE", cycles=40_000_000)
        cls.recs = records(m.bus.cassette_out_gaps(since=t0))
        cls.screen = s.screen()

    def test_first_record_is_the_length_and_55(self):
        # answer 1: $50-$52 = PRGEND - TXTTAB, low first, and $55
        self.assertEqual(self.recs[0][1], [0x09, 0x00, 0x55, check_byte([0x09, 0x00, 0x55])])
        self.assertEqual(self.s.m.peek(LINNUM, 3), b"\x09\x00\x55")

    def test_second_record_is_the_program_and_the_byte_after(self):
        # answer 1: TXTTAB to PRGEND inclusive
        data = PROGRAM + [self.end_byte]
        self.assertEqual(self.recs[1][1], data + [check_byte(data)])

    def test_tones(self):
        # answer 1: X = 5 then 0, the carry set both times: 4 + 16,384 and 255 + 16,384
        self.assertEqual([t for t, _ in self.recs], [4 + 16384, 255 + 16384])

    def test_screen(self):
        # answer 1: ']SAVE', a blank row, ']'
        i = self.screen.index("]SAVE")
        self.assertEqual(self.screen[i + 1:i + 3], ["", "]"])


class TestLoad(unittest.TestCase):
    def load(self, third: int = 0x55, check: list[int | None] | None = None, cycles: int = 30_000_000):
        s = self.s = Session()
        s.type("5 REM X")
        s.m.bus.play_cassette(tape([0x09, 0x00, third], PROGRAM + [0x00], check=check))
        s.type("LOAD", cycles=cycles)
        return s

    def test_load(self):
        s = self.load()
        m = s.m
        # answer 2: the pointers at TXTTAB + the length; the third byte in $D6
        for p in (VARTAB, ARYTAB, STREND, PRGEND):
            self.assertEqual(word(m, p), 0x080A, hex(p))
        self.assertEqual(word(m, TXTTAB), 0x0801)
        self.assertEqual(m.peek(RUNFLG)[0], 0x55)
        self.assertEqual(m.peek(TEMPPT)[0], 0x55)
        scr = s.screen()
        i = scr.index("]LOAD")
        self.assertEqual(scr[i + 1:i + 3], ["", "]"])
        self.assertEqual(s.out("LIST"), ["", " 10  PRINT 1"])
        self.assertEqual(s.out("RUN"), ["1"])

    def test_run_only(self):
        # answer 2: a third byte with bit 7 set runs the program at once, and
        # then at every line typed
        s = self.load(third=0x80)
        self.assertIn("1", s.screen())
        self.assertEqual(s.out("PRINT PEEK (214)"), ["1"])

    def test_bad_check_says_err_and_keeps_what_was_read(self):
        # answer 3: ERR on the row below, then the prompt; no BASIC error
        s = self.load(check=[None, 0x00])
        scr = s.screen()
        i = scr.index("]LOAD")
        self.assertEqual(scr[i + 1:i + 3], ["ERR", "]"])
        self.assertEqual(s.out("LIST"), ["", " 10  PRINT 1"])


class TestStore(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s = cls.s = Session()
        s.type("DIM A(3): FOR I = 0 TO 3: A(I) = I + 1: NEXT")
        m = s.m
        t0 = m.cpu.cycles
        s.type("STORE A", cycles=40_000_000)
        cls.recs = records(m.bus.cassette_out_gaps(since=t0))

    def test_records(self):
        # answer 5: the array's length less one, then the elements alone
        self.assertEqual(self.recs[0][1], [0x1A, 0x00, 0x55, check_byte([0x1A, 0x00, 0x55])])
        self.assertEqual(self.recs[1][1], ELEMENTS + [check_byte(ELEMENTS)])

    def test_tones(self):
        # answer 5: X = 0 both times, the carry set, then clear
        self.assertEqual([t for t, _ in self.recs], [255 + 16384, 255 + 16128])


class TestRecall(unittest.TestCase):
    def recall(self, dim: str, name: str):
        s = Session()
        s.type(dim)
        # the first record lands in $50-$52, and $52 is TEMPPT: a third byte
        # of $00 shows it is put back to $55
        s.m.bus.play_cassette(tape([0x1A, 0x00, 0x00], ELEMENTS))
        out = s.out(f"RECALL {name}")
        return s, out

    def test_recall_into_another_name(self):
        # answer 5: the name is not checked; the array named is the one filled
        s, out = self.recall("DIM A(3), B(3)", "B")
        self.assertEqual(out, [])
        self.assertEqual(s.out("PRINT B(0);B(1);B(2);B(3)"), ["1234"])
        self.assertEqual(s.out("PRINT A(0);A(3)"), ["00"])
        self.assertEqual(s.m.peek(TEMPPT)[0], 0x55)

    def test_recall_into_a_smaller_array(self):
        # answer 5: ?OUT OF MEMORY ERROR after the first record
        s = Session()
        s.type("DIM A(1)")
        s.m.bus.play_cassette(tape([0x1A, 0x00, 0x55]))
        self.assertEqual(s.out("RECALL A")[-1], "?OUT OF MEMORY ERROR")
        self.assertEqual(s.out("PRINT A(0);A(1)"), ["00"])



class TapeUse:
    """Compares equal to [] while the cassette's soft switches stay untouched
    since it was made: output $C020-$C02F, input $C060 and its image $C068
    (TRM87 pp.41-42).  Any WRITE or READ shows there, on any image."""

    def __init__(self, m):
        self.m, self.t0 = m, m.cpu.cycles

    def seen(self):
        return sorted({f"${e.addr:04X}" for e in self.m.bus.events if e.cycle >= self.t0
                       and (0xC020 <= e.addr <= 0xC02F or e.addr in (0xC060, 0xC068))})

    def __eq__(self, other):
        return self.seen() == other

    def __repr__(self):
        return f"tape switches touched: {self.seen()}"


class TestNoSuchArray(unittest.TestCase):
    """basic.tape.002: STORE or RECALL of a name with no array is ?OUT OF
    DATA ERROR (42) at once: no WRITE or READ, nothing made, and ONERR
    takes it like any error."""

    def session(self, *lines):
        s = Session()
        for ln in lines:
            s.type(ln)
        return s, TapeUse(s.m)

    def mem(self, s):
        return [word(s.m, a) for a in (VARTAB, ARYTAB, STREND)]

    def test_store_with_no_array(self):
        # answer 1: the error, nothing made, A1-A2 and $DE untouched
        s, calls = self.session("DIM A(3)")
        before, a1a2, de = self.mem(s), s.m.peek(0x3C, 4), s.m.peek(0xDE)[0]
        t0 = s.m.cpu.cycles
        self.assertEqual(s.out("STORE Z"), ["", "?OUT OF DATA ERROR"])
        self.assertEqual(calls, [])
        self.assertEqual(s.m.bus.cassette_out_gaps(since=t0), [])
        self.assertEqual(self.mem(s), before)
        self.assertEqual(before, [0x0803, 0x0803, 0x081E])
        self.assertEqual(s.m.peek(0x3C, 4), a1a2)
        self.assertEqual(s.m.peek(0xDE)[0], de, "direct mode, no ONERR: $DE not set")

    def test_store_of_a_simple_variable(self):
        # answer 2: a simple Z is not an array
        s, calls = self.session("Z = 5")
        before = self.mem(s)
        self.assertEqual(s.out("STORE Z"), ["", "?OUT OF DATA ERROR"])
        self.assertEqual((calls, self.mem(s)), ([], before))
        self.assertEqual(s.out("PRINT Z"), ["5"])

    def test_recall_with_no_array_never_reads(self):
        # answer 3: the tape is not read and no array is made
        s, calls = self.session("DIM A(3)")
        s.m.bus.play_cassette(tape([0x13, 0x00, 0x55], ELEMENTS))
        before = self.mem(s)
        self.assertEqual(s.out("RECALL Z"), ["", "?OUT OF DATA ERROR"])
        self.assertEqual((calls, self.mem(s)), ([], before))
        self.assertEqual(s.out("PRINT Z(0);Z(3)"), ["00"])

    def test_integer_and_string_names(self):
        # answer 4: the same for Z% and Z$
        for line in ("STORE Z%", "RECALL Z$"):
            with self.subTest(line=line):
                s, calls = self.session("DIM A(3)")
                self.assertEqual(s.out(line), ["", "?OUT OF DATA ERROR"])
                self.assertEqual((calls, self.mem(s)), ([], [0x0803, 0x0803, 0x081E]))

    def test_onerr_takes_it_as_42(self):
        # answers 1-3: ONERR goes to its line, $DE 42, the line in $DA-$DB
        for stmt, made in (("STORE Z", "DIM A(3)"), ("RECALL Z", "DIM A(3)"), ("STORE Z", "Z = 5")):
            with self.subTest(stmt=stmt, made=made):
                s, calls = self.session("10 ONERR GOTO 100", "20 " + made, "30 " + stmt,
                                        "100 PRINT PEEK (222)")
                self.assertEqual(s.out("RUN"), ["42"])
                m = s.m
                self.assertEqual((m.peek(0xDE)[0], word(m, 0xDA), m.peek(0xD8)[0]), (42, 30, 0x80))
                self.assertEqual(calls, [])

class TestShload(unittest.TestCase):
    TABLE = [0x02, 0x00, 0x06, 0x00, 0x0A, 0x00, 0x12, 0x3F, 0x20, 0x00, 0x2D, 0x36, 0x1E, 0x00]

    def test_shload(self):
        # answer 4: the table ends just below HIMEM, which, FRETOP and $E8 then
        # mark its start; nothing through the output hook but the CRs
        s = Session()
        m = s.m
        m.bus.play_cassette(tape([0x0D, 0x00], self.TABLE))
        t0 = m.cpu.cycles
        s.type("SHLOAD")
        self.assertEqual(m.peek(0xBFF2, 14), bytes(self.TABLE))
        for p in (MEMSIZ, FRETOP, HSHAPE):
            self.assertEqual(word(m, p), 0xBFF2, hex(p))
        self.assertFalse(any(e.addr == 0xC030 for e in m.bus.events if e.cycle >= t0), "no bell")
        scr = s.screen()
        i = scr.index("]SHLOAD")
        self.assertEqual(scr[i + 1:i + 3], ["", "]"])


if __name__ == "__main__":
    unittest.main()
