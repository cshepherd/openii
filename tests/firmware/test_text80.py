"""M3: the 80-column firmware, AUXMOVE/XFER, and interrupts with every memory
configuration, in the fast tier.  Behaviour is the Apple IIe Technical
Reference Manual's (1987); see docs/sources.md.  Choices it leaves open have
pending contracts in tests/contracts/text80.*."""

import unittest

from harness.conformance import openii_only
from harness.machine import RETURNED, WAITING_FOR_KEY, Machine

from .test_firmware import CH, CV, INVFLG, row_base, text_machine

M80, MSLOT = 0x04FB, 0x07F8
CSW, KSW = 0x36, 0x38


def cursor80(m) -> bytes:
    """Column and row on the 80-column display: COL80 ($057B) and CV, with CH
    left 0 (text80.cursor.001)."""
    assert m.peek(CH)[0] == 0, f"CH {m.peek(CH)[0]} on the 80-column display"
    return bytes([m.peek(0x057B)[0], m.peek(CV)[0]])


PASCAL = {"PINIT3": 0xC30D, "PREAD3": 0xC30E, "PWRITE3": 0xC30F, "PSTAT3": 0xC310}


def pascal(m, name):
    """A Pascal 1.1 entry's address, found as Pascal finds it: $C300 plus the
    offset the image publishes at $C30D-$C310 (TRM87 Table 6-7; the lab saw
    both Pascal disks read them: text80.clear.inverse.002 answer 3).  The
    names are only labels for the four bytes."""
    return 0xC300 + m.bus.rom[PASCAL[name] - 0xC000]


def irq_vector(m):
    """Where the CPU's IRQ/BRK vector ($FFFE) points in this image."""
    return m.bus.rom[0xFFFE - 0xC000] | m.bus.rom[0xFFFF - 0xC000] << 8


def activated(keys: bytes = b"") -> Machine:
    """A text machine with the firmware turned on by an output call to $C300."""
    m = text_machine()
    m.bus.type_keys(keys)
    r = m.call("C3INIT", a=0xC1)            # 'A' through PR#3's first call
    assert r.outcome == RETURNED, (r.outcome, r.detail)
    return m


def out(m: Machine, data: bytes | str, **kw):
    data = data.encode() if isinstance(data, str) else data
    for b in data:
        r = m.call("BASICOUT", a=b | 0x80, **kw)
        assert r.outcome == RETURNED, (r.outcome, r.detail, b)
    return r


def screen80(m: Machine) -> list[str]:
    return [ln.rstrip() for ln in m.bus.text_lines(cols80=True)]


class TestC3Page(unittest.TestCase):
    def test_documented_bytes(self):
        m = Machine()
        rom = lambda a: m.bus.rom[a - 0xC000]
        # TRM87 p.149 ($C305/$C307), Tables 3-9 and 6-6 ($C30B/$C30C)
        self.assertEqual([rom(0xC305), rom(0xC307), rom(0xC30B), rom(0xC30C)], [0x38, 0x18, 0x01, 0x88])
        # the four Pascal 1.1 offsets point past the fixed bytes, in the page
        # (TestPascal calls through them)
        for name in PASCAL:
            self.assertTrue(0xC317 <= pascal(m, name) <= 0xC3FF, name)

    @openii_only("where OpenII's labels for the Pascal entries are")
    def test_pascal_offsets_are_the_labels(self):
        m = Machine()
        for name in PASCAL:
            self.assertEqual(pascal(m, name), m.internal(name), name)

    def test_irq_and_nmi_vectors_avoid_language_card_space(self):
        # Programs copy $FFFE into LC RAM (TRM87 p.151): the target must be
        # below $D000, where that RAM never appears.
        m = Machine()
        for v in (0xFFFA, 0xFFFE):
            target = m.bus.rom[v - 0xC000] | m.bus.rom[v - 0xC000 + 1] << 8
            self.assertTrue(0xC100 <= target < 0xD000, f"${v:04X} -> ${target:04X}")

    @openii_only("the layout of OpenII's $C800 code")
    def test_c8_code_ends_before_cfff(self):
        m = Machine()
        for n in ("WRAP80", "IRQ80", "IRQEXIT", "AUXMOVE_I", "XFER_I", "RESTATE", "STDSTATE"):
            self.assertTrue(0xC800 <= m.internal(n) < 0xCFFF, n)
        self.assertEqual(m.bus.rom[0xCFFF - 0xC000], 0x00, "$CFFF is fill: nothing lives there")


class TestActivation(unittest.TestCase):
    def test_pr3_turns_on_80_columns_and_prints(self):
        m = activated()
        sw = m.bus.sw
        self.assertTrue(sw.col80 and sw.store80 and sw.altchar)
        self.assertEqual(m.peek(CSW, 4), bytes([0x07, 0xC3, 0x05, 0xC3]))
        self.assertEqual(m.peek(0x20, 4), bytes([0, 80, 0, 24]))
        self.assertEqual(m.peek(M80)[0], 0x01)                       # text80.holes.001
        self.assertEqual(screen80(m)[0], "A")
        self.assertEqual(m.bus.aux[row_base(0)], 0xC1, "column 0 is in auxiliary memory")

    def test_columns_alternate_aux_and_main(self):
        m = activated()
        out(m, "BCDEFGH")
        self.assertEqual(screen80(m)[0], "ABCDEFGH")
        base = row_base(0)
        self.assertEqual(bytes(m.bus.aux[base:base + 4]), b"\xC1\xC3\xC5\xC7")
        self.assertEqual(bytes(m.bus.main[base:base + 4]), b"\xC2\xC4\xC6\xC8")
        self.assertFalse(m.bus.sw.page2, "PAGE2 left off")

    def test_full_line_wraps_at_80(self):
        m = activated()
        out(m, "x" * 79 + "yz")
        s = screen80(m)
        self.assertEqual(len(s[0]), 80)
        self.assertEqual(s[1], "yz")
        self.assertEqual(cursor80(m), bytes([2, 1]))

    def test_input_call_to_c300(self):
        m = text_machine()
        m.poke(KSW, [0x00, 0xC3])
        m.bus.type_keys(b"Q")
        r = m.call("C3INIT", a=0x00)
        self.assertEqual((r.outcome, r.a), (RETURNED, 0xD1))
        self.assertTrue(m.bus.sw.col80)
        self.assertEqual(m.peek(KSW, 2), b"\x05\xC3")

    def test_c300_is_input_only_for_ksw_c300(self):
        # only KSW = $C300 exactly makes the call input; $C305 (the
        # firmware's own input, already hooked) means output of A
        m = text_machine()
        m.poke(KSW, [0x05, 0xC3])
        r = m.call("C3INIT", a=0xC1, max_cycles=2_000_000)
        self.assertEqual(r.outcome, RETURNED, "no key wait")
        self.assertEqual(screen80(m)[0], "A")

    def test_registers_kept_by_basicout(self):
        m = activated()
        r = m.call("BASICOUT", a=0xC2, x=0x5A, y=0xA5)
        self.assertEqual((r.a, r.x, r.y), (0xC2, 0x5A, 0xA5))
        self.assertEqual(m.peek(MSLOT)[0], 0xC3, "owner of $C800 recorded")


class TestControls(unittest.TestCase):
    @openii_only("the 80-column firmware's ctrl-G is COUT1's bell, BELL1's wait before the tone included: "
                 "the bell's timing was measured through COUT1 and at $FBDD and $FBE2, not here")
    def test_the_bell_is_cout1s(self):
        m = activated()
        m.bus.events.clear()
        c0 = m.cpu.cycles
        out(m, b"\x07")
        at = [e.cycle - c0 for e in m.bus.events if e.addr == 0xC030]
        self.assertEqual((len(at), {b - a for a, b in zip(at, at[1:])}), (192, {546}))
        self.assertGreater(at[0], 11664)
        self.assertEqual((screen80(m)[0], m.peek(0x057B)[0]), ("A", 1), "nothing printed, the cursor where it was")

    def test_clear_home_and_line_controls(self):
        m = activated()
        out(m, "HELLO\rWORLD")
        out(m, b"\x19")                         # ctrl-Y: home, no clear
        self.assertEqual(m.peek(CH, 2), b"\x00\x00")
        self.assertEqual(m.peek(0x057B)[0], 0x00, "the column is $057B's in 80 columns: CH reads 0 anyway")
        self.assertEqual(screen80(m)[:2], ["AHELLO", "WORLD"])
        out(m, "X")                             # and the next character goes there
        self.assertEqual(screen80(m)[:2], ["XHELLO", "WORLD"])
        out(m, b"\x19")
        out(m, b"\x1a")                         # ctrl-Z: clear the line
        self.assertEqual(screen80(m)[:2], ["", "WORLD"])
        out(m, b"\x0c")                         # ctrl-L: clear and home
        self.assertTrue(all(ln == "" for ln in screen80(m)))

    def test_clear_to_end_of_line_and_screen(self):
        m = activated()
        out(m, b"\x0c" + b"0123456789\r" + b"abc\r" + b"\x19\x1c\x1c\x1c")   # home, forward 3
        out(m, b"\x1d")                         # ctrl-]: clear to end of line
        self.assertEqual(screen80(m)[:2], ["012", "abc"])
        out(m, b"\x0b")                         # ctrl-K: clear to end of screen
        self.assertEqual(screen80(m)[:2], ["012", ""])

    def test_scroll_down_and_up_keep_the_cursor(self):
        m = activated()
        out(m, b"\x0c" + b"one\rtwo")
        out(m, b"\x16")                         # ctrl-V: scroll down
        self.assertEqual(screen80(m)[:3], ["", "one", "two"])
        self.assertEqual(cursor80(m), bytes([3, 1]))
        out(m, b"\x17")                         # ctrl-W: scroll up
        self.assertEqual(screen80(m)[:2], ["one", "two"])

    def test_inverse_normal_and_mousetext(self):
        m = activated()
        out(m, b"\x0c\x0fA\x0eA")
        base = row_base(0)
        self.assertEqual(m.bus.aux[base], 0x01, "inverse 'A' is $01, not MouseText")
        self.assertEqual(m.bus.main[base], 0xC1)
        out(m, b"\x1b\x0fA\x18\x0fA")           # MouseText on: $41; off again: $01
        self.assertEqual(m.bus.aux[base + 1], 0x41)
        self.assertEqual(m.bus.main[base + 1], 0x01)
        out(m, b"\x0fa")
        self.assertEqual(m.bus.aux[base + 2], 0x61, "inverse lower case")

    def test_40_80_and_quit(self):
        m = activated()
        out(m, b"\x11")                         # ctrl-Q: 40 columns, still active
        self.assertFalse(m.bus.sw.col80)
        self.assertEqual((m.peek(0x21)[0], m.peek(M80)[0]), (40, 1))
        out(m, "HI")                            # after the 'A' that turned the firmware on:
        self.assertEqual(m.screen()[0][:3], "AHI")     # the column is kept (text80.width.002's note)
        out(m, b"\x12")                         # ctrl-R: 80 again, the text kept (answer 1)
        self.assertTrue(m.bus.sw.col80)
        self.assertEqual((screen80(m)[0], cursor80(m)), ("AHI", bytes([3, 0])))
        out(m, b"\x15")                         # ctrl-U: quit
        sw = m.bus.sw
        self.assertFalse(sw.col80 or sw.altchar or sw.store80)
        self.assertEqual(m.peek(M80)[0], 0xF7)                 # text80.holes.001 answer 1
        self.assertEqual(m.peek(CSW, 4), bytes([m.syms["COUT1"] & 0xFF, m.syms["COUT1"] >> 8,
                                                m.syms["KEYIN"] & 0xFF, m.syms["KEYIN"] >> 8]))

    def test_ctrl_q_keeps_40_columns_of_text_and_the_row(self):
        # text80.width.001 answers 1, 2: not a clear; CV kept, column 0
        m = activated()
        line = "0123456789" * 5
        out(m, b"\x0c\r\r" + line.encode())
        out(m, b"\x11")
        sw = m.bus.sw
        self.assertFalse(sw.col80 or sw.store80)
        self.assertTrue(sw.altchar, "ALTCHAR left on")
        self.assertEqual(m.screen()[2], line[:40])
        self.assertEqual(m.peek(0x20, 4), bytes([0, 40, 0, 24]))
        self.assertEqual((m.peek(CH)[0], m.peek(CV)[0], m.peek(0x057B)[0]), (0, 2, 0))

    def test_monitor_routines_work_in_80_columns(self):
        m = activated()
        out(m, "x" * 160)
        m.poke(CH, [0, 0])
        m.poke(0x057B, 70)                                  # the column (text80.cursor.002)
        m.call("VTAB")
        m.call("CLREOL")
        self.assertEqual(screen80(m)[0], "A" + "x" * 69)
        m.call("HOME")
        self.assertTrue(all(ln == "" for ln in screen80(m)))
        m.call("COUT1", a=0xD8)
        self.assertEqual(screen80(m)[0], "X", "COUT1 prints every column in 80")

    def test_rdkey_on_the_80_column_display(self):                 # text80.cursor.002 answer 2
        # No cursor drawn; A = the main-memory byte at (BASL),CH (column 1
        # here), Y = CH = 0, X kept.
        m = activated()
        out(m, "ABCDEFG")
        before = screen80(m)[0]
        seen = {}
        m.poke(KSW, [0x00, 0x09])
        m.hook(0x0900, lambda mm, c: seen.update(a=c.a, x=c.x, y=c.y, row=screen80(mm)[0]) or "rts")
        r = m.call("RDKEY", x=0x55, y=0x22)
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual(seen, {"a": ord(before[1]) | 0x80, "x": 0x55, "y": 0x00, "row": before})

    def test_80_column_scroll_moves_both_halves(self):
        m = activated()
        out(m, b"\x0c" + b"ab\r" + b"\r" * 23 + b"cd")
        self.assertEqual(screen80(m)[0], "", "row 0 scrolled away")
        self.assertEqual(screen80(m)[23], "cd")
        self.assertEqual(screen80(m)[22], "")


class TestInput(unittest.TestCase):
    def test_cursor_is_inverse_space_and_key_returned(self):
        m = activated()
        out(m, b"\x0c")
        r = m.call("BASICIN", max_cycles=20_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertEqual(m.bus.aux[row_base(0)], 0x20)
        m.bus.type_keys(b"k")
        r = m.run(100_000, sentinel=0x0803)
        self.assertEqual((r.outcome, m.cpu.a), (RETURNED, 0xEB))
        self.assertEqual(m.bus.aux[row_base(0)], 0xA0, "cell restored")

    def test_basicin_returns_esc_itself(self):
        # $C305 runs no escape mode: ESC comes back at once (text80.esc.end.001)
        m = activated()
        m.bus.type_keys(b"\x1bIZk")
        r = m.call("BASICIN", max_cycles=2_000_000)
        self.assertEqual((r.outcome, r.a), (RETURNED, 0x9B))

    def test_escape_mode_shows_the_plus_cursor(self):
        m = activated()
        out(m, b"\x0c")
        m.bus.type_keys(b"\x1b")
        r = m.call("RDCHAR", max_cycles=200_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertEqual(m.bus.aux[row_base(0)], 0x2B, "the inverse '+' of escape mode")

    def test_escape_moves_and_stays(self):
        m = activated()
        out(m, b"\x0c\r\r\r" + b"\x1c" * 10)     # (10, 3)
        # up, left, left, up-arrow, right-arrow, down; 'z' ends escape mode
        # and is consumed.  Escape mode is RDCHAR's, in 80 columns too
        # (text80.esc.end.001 answer 1)
        m.bus.type_keys(b"\x1bIJJ\x0b\x15Mzk")
        r = m.call("RDCHAR", max_cycles=2_000_000)
        self.assertEqual(r.a, 0xEB, "the key after escape mode")
        self.assertEqual(cursor80(m), bytes([9, 2]))

    def test_escape_4_8_and_quit(self):
        m = activated()
        m.bus.type_keys(b"\x1b4z")
        m.call("RDCHAR", max_cycles=2_000_000)
        self.assertFalse(m.bus.sw.col80)
        m.bus.type_keys(b"\x1b8z")
        m.call("RDCHAR", max_cycles=2_000_000)
        self.assertTrue(m.bus.sw.col80)
        m.bus.type_keys(b"\x1b\x11")
        m.call("RDCHAR", max_cycles=2_000_000)
        self.assertFalse(m.bus.sw.col80)
        self.assertEqual(m.peek(M80)[0], 0xFF)                 # text80.holes.002 answer 2

    @openii_only("how ESC ctrl-Q cancels GETLN's line (text80.quit.001 answer 1) is OpenII's: RDCHAR returns ctrl-X")
    def test_escape_ctrl_q_hands_back_ctrl_x(self):
        m = activated()
        m.bus.type_keys(b"\x1b\x11q")
        self.assertEqual(m.call("RDCHAR", max_cycles=2_000_000).a, 0x98)
        self.assertEqual(m.call("RDCHAR", max_cycles=2_000_000).a, 0xF1, "the next key comes through KEYIN")
        m = activated()
        m.bus.type_keys(b"\x1b\x18q")                           # ESC ctrl-X: consumed, as any unknown key
        self.assertEqual(m.call("RDCHAR", max_cycles=2_000_000).a, 0xF1)

    def test_escape_ctrl_d_disables_controls(self):
        m = activated()
        m.bus.type_keys(b"\x1b\x04z")
        m.call("RDCHAR", max_cycles=2_000_000)
        out(m, b"\x0cAB")                       # ctrl-L ignored now
        self.assertEqual(screen80(m)[0], "AAB")
        out(m, b"\r")                           # CR still acts
        self.assertEqual(m.peek(CH, 2), b"\x00\x01")
        m.bus.type_keys(b"\x1b\x05z")
        m.call("RDCHAR", max_cycles=2_000_000)
        out(m, b"\x0c")
        self.assertTrue(all(ln == "" for ln in screen80(m)))

    def test_right_arrow_keeps_each_cells_video(self):
        # monitor.getln.pick.001 answer 5: 'F' 'Y' in auxiliary $0400-$0401,
        # 'X' 'Z' in main, normal video; Ctrl-U Ctrl-U Return through the
        # firmware's hooks stores and echoes $C6 $D8.  After INVERSE the two
        # cells become inverse ($06 $18).
        for invflg, cells in ((0xFF, (0xC6, 0xD8)), (0x3F, (0x06, 0x18))):
            with self.subTest(invflg=invflg):
                m = activated()
                out(m, b"\x0c")
                m.bus.aux[row_base(0)], m.bus.aux[row_base(0) + 1] = 0xC6, 0xD9
                m.poke(row_base(0), [0xD8, 0xDA])
                m.poke(INVFLG, invflg)
                m.bus.type_keys(b"\x15\x15\r")
                r = m.call("GETLN1")
                self.assertEqual((r.outcome, r.a, r.x), (RETURNED, 0x8D, 2))
                self.assertEqual(m.peek(0x0200, 3), b"\xC6\xD8\x8D")
                self.assertEqual((m.bus.aux[row_base(0)], m.peek(row_base(0))[0]), cells)


class TestClearBlank80(unittest.TestCase):
    """text80.clear.inverse.001: in 80 columns every clear writes $20 under
    INVERSE and FLASH, $A0 under NORMAL, in both banks (answers 1-3); $FC9C
    returns Y $28 and P $37 (answer 4); 40 columns keep $A0 (answer 5).
    text80.clear.inverse.002 answer 2: the blank is $A0 when INVFLG's bit 7
    is set and $20 when it is clear; answer 3: the Pascal init clears with
    $A0 whatever INVFLG it finds (UCSD Pascal 1.2_3, Profile1 enter it with
    $00)."""

    def setup80(self, invflg, col, row):
        m = activated()
        out(m, b"\x0c")
        for r in range(24):                         # letters in both banks
            m.poke(row_base(r), [0xC1] * 40)
            for i in range(40):
                m.bus.aux[row_base(r) + i] = 0xC2
        m.poke(INVFLG, invflg)
        m.poke(0x057B, col)
        m.poke(CV, row)
        m.call("VTAB")
        return m

    @staticmethod
    def row80(m, r):
        b = row_base(r)
        return bytes(m.bus.aux[b + i // 2] if i % 2 == 0 else m.peek(b + i // 2)[0] for i in range(80))

    def assert_cleared(self, m, blank, first_row, first_col, last_row):
        for r in range(first_row, last_row + 1):
            lo = first_col if r == first_row else 0
            row = self.row80(m, r)
            self.assertEqual(row[lo:], bytes([blank]) * (80 - lo), f"row {r}")
            self.assertEqual(row[:lo], b"\xC2\xC1" * (lo // 2), f"row {r} before column {lo}")

    def test_each_clear_uses_invflgs_blank(self):
        cases = {
            "FC9C": (lambda m: m.call("CLREOL", x=0x5A, y=0xA5), 5, 10, 5),
            "FC42": (lambda m: m.call("CLREOP"), 5, 10, 23),
            "HOME": (lambda m: m.call("HOME"), 0, 0, 23),
            "ctrl-]": (lambda m: out(m, b"\x1d"), 5, 10, 5),
            "ctrl-K": (lambda m: out(m, b"\x0b"), 5, 10, 23),
            "ctrl-L": (lambda m: out(m, b"\x0c"), 0, 0, 23),
            "GETLN Return": (lambda m: (m.bus.type_keys(b"\r"), m.call("GETLN1")), 5, 10, 5),
        }
        for invflg, blank in ((0x3F, 0x20), (0x7F, 0x20), (0xFF, 0xA0), (0x00, 0x20), (0x40, 0x20),
                              (0x80, 0xA0), (0xC0, 0xA0), (0xBF, 0xA0)):
            for name, (act, row, col, last) in cases.items():
                with self.subTest(invflg=invflg, case=name):
                    m = self.setup80(invflg, 10, 5)
                    act(m)
                    self.assert_cleared(m, blank, row, col, last)
            with self.subTest(invflg=invflg, case="scrolling line feed"):
                m = self.setup80(invflg, 10, 23)
                out(m, b"\x0a")
                self.assertEqual(self.row80(m, 23), bytes([blank]) * 80)

    def test_fc9c_returns_y_28(self):
        for invflg, blank in ((0xFF, 0xA0), (0x3F, 0x20), (0x00, 0x20), (0x80, 0xA0)):
            with self.subTest(invflg=invflg):
                r = self.setup80(invflg, 10, 5).call("CLREOL", x=0x5A, y=0xA5)
                self.assertEqual((r.a, r.x, r.y, r.p & 0xC3), (blank, 0x5A, 0x28, 0x03))

    def test_getln_returns_y_28(self):                 # monitor.getln.edit.001 answer 3(d)
        m = self.setup80(0xFF, 0, 5)
        m.bus.type_keys(b"AB\r")
        self.assertEqual(m.call("GETLN1").y, 0x28)

    def test_pascal_init_clears_with_a0(self):
        # answer 3: entered with INVFLG $00 (A $06, X $C3, Y $30, P $34, S
        # $FB), INVFLG becomes $FF and both banks are all $A0.
        for invflg in (0x00, 0x3F, 0x80, 0xFF):
            with self.subTest(invflg=invflg):
                m = self.setup80(0xFF, 10, 5)
                m.poke(INVFLG, invflg)
                r = m.call(pascal(m, "PINIT3"), a=0x06, x=0xC3, y=0x30, p=0x34, sp=0xFB, max_cycles=2_000_000)
                self.assertEqual(r.outcome, RETURNED)
                self.assertEqual(m.peek(INVFLG)[0], 0xFF)
                for row in range(24):
                    cells = self.row80(m, row)
                    if row == 0:
                        cells = cells[1:]                       # the cursor's cell
                    self.assertEqual(set(cells), {0xA0}, f"row {row}")

    def test_40_columns_keep_a0(self):
        m = text_machine()
        m.poke(INVFLG, 0x3F)
        m.poke(row_base(5), [0xC1] * 40)
        m.poke(CH, [10, 5])
        m.call("VTAB")
        m.call("CLREOL")
        self.assertEqual(m.peek(row_base(5) + 10, 30), b"\xA0" * 30)


class TestHoles(unittest.TestCase):
    # text80.holes.002: what the firmware leaves in the holes software reads.
    HOLES = (0x047B, 0x067B, 0x06FB, 0x077B, 0x07FB)

    def test_basic_calls(self):
        m = activated()
        for h in self.HOLES[1:]:
            m.poke(h, 0xFF)
        out(m, "ABC")
        self.assertEqual([m.peek(h)[0] for h in self.HOLES[1:]], [0xC3, 0xFF, 0xFF, 0xFF],
                         "$067B the last character; $06FB, $077B, $07FB untouched")
        out(m, "\r")
        self.assertEqual(m.peek(0x077B)[0], 0x0D, "a return marks $077B")
        self.assertEqual(m.peek(0x067B)[0], 0x8D)

    def test_04fb_is_09_while_waiting_for_a_key(self):
        m = activated()
        r = m.call("BASICIN", a=0xA0, max_cycles=200_000)
        self.assertNotEqual(r.outcome, RETURNED)
        self.assertEqual(m.peek(M80)[0], 0x09)
        self.assertEqual(m.peek(0x067B)[0], 0xA0, "the caller's A, at entry")
        m = activated()                  # a fresh call: the one above never ended
        m.bus.type_keys(b"q")
        r = m.call("BASICIN", a=0xA0, max_cycles=2_000_000)
        self.assertEqual(r.outcome, RETURNED)
        out(m, "q")                      # read by PEEK, after the echo, it is $01
        self.assertEqual(m.peek(M80)[0], 0x01)

    def test_04fb_after_basic_calls_while_inactive(self):
        # text80.basicin.entry.001: input puts back the value from before ($FF);
        # text80.basicout.entry.001: output clears b3 ($FF -> $F7)
        m = text_machine()
        m.poke(M80, 0xFF)
        m.bus.type_keys(b"q")
        r = m.call("BASICIN", a=0xA0, y=0xA5, max_cycles=2_000_000)
        self.assertEqual((r.outcome, m.peek(M80)[0], r.y, r.p & 0xC3), (RETURNED, 0xFF, 0x00, 0x03))
        r = m.call("BASICOUT", a=0xC1, y=0xA5, max_cycles=200_000)
        self.assertEqual((r.outcome, m.peek(M80)[0], r.y), (RETURNED, 0xF7, 0xA5))

    def test_input_while_inactive_sends_no_column_or_row_out(self):
        # text80.basicin.entry.001 answer 3: with $04FB $FF, $C305 writes
        # $067B, $04FB and $07F8 of the screen holes and no other, so $047B,
        # $057B and $05FB keep their $FF.  text80.basicout.entry.001 answer
        # 3: $C307 does write them ($01, $01, $00).
        seen = (0x047B, 0x057B, 0x05FB, 0x067B, 0x07F8)
        m = text_machine()
        for h in (M80, 0x047B, 0x057B, 0x05FB, 0x067B):
            m.poke(h, 0xFF)
        m.bus.type_keys(b"Q")
        r = m.call("BASICIN", x=0x5A, y=0xA5, max_cycles=2_000_000)
        self.assertEqual((r.outcome, r.a, r.x), (RETURNED, 0xD1, 0x5A))
        self.assertEqual([m.peek(h)[0] for h in seen], [0xFF, 0xFF, 0xFF, 0x00, 0xC3])
        self.assertEqual(m.peek(0x24, 2), bytes([0, 0]), "CH and CV as they came")
        m = text_machine()
        for h in (M80, 0x047B, 0x057B, 0x05FB, 0x067B):
            m.poke(h, 0xFF)
        r = m.call("BASICOUT", a=0xC1, x=0x5A, y=0xA5, max_cycles=200_000)
        self.assertEqual(r.outcome, RETURNED)
        self.assertEqual([m.peek(h)[0] for h in seen], [0x01, 0x01, 0x00, 0xC1, 0xC3])

    @openii_only("the same answer read for other values: CH and the three holes come back as they went in")
    def test_input_while_inactive_with_other_columns(self):
        for ch, seen, col, row in ((5, 5, 9, 3), (7, 2, 0x4F, 0x17), (0, 0, 0, 0)):
            with self.subTest(ch=ch, seen=seen, col=col):
                m = text_machine(ch=ch, cv=2)
                m.poke(M80, 0xFF)
                m.poke(0x047B, seen)
                m.poke(0x057B, col)
                m.poke(0x05FB, row)
                m.bus.type_keys(b"Q")
                r = m.call("BASICIN", max_cycles=2_000_000)
                self.assertEqual((r.outcome, r.a), (RETURNED, 0xD1))
                self.assertEqual((m.peek(0x24)[0], m.peek(0x047B)[0], m.peek(0x057B)[0], m.peek(0x05FB)[0]),
                                 (ch, seen, col, row))

    @openii_only("which bit of $04FB says the firmware is off for input is not measured ($FF and $F7 have both "
                 "bits 7 and 6): bit 7 here, for the hook's return and for the holes alike")
    def test_input_while_inactive_is_bit_7(self):
        for m80, off in ((0x81, True), (0xF7, True), (0x41, False), (0x01, False)):
            with self.subTest(m80=f"{m80:02X}"):
                m = text_machine(ch=5, cv=2)
                m.poke(M80, m80)
                m.poke(0x38, [0x05, 0xC3])
                m.poke(0x047B, 0x55)
                m.poke(0x057B, 0x66)
                m.bus.type_keys(b"Q")
                r = m.call("BASICIN", max_cycles=2_000_000)
                self.assertEqual((r.outcome, r.a), (RETURNED, 0xD1))
                self.assertEqual(m.peek(0x38, 2) == b"\x1B\xFD", off, "the hook back at the Monitor's")
                self.assertEqual((m.peek(0x047B)[0], m.peek(0x057B)[0]) == (0x55, 0x66), off, "the holes left")

    def test_pascal_init_and_write(self):
        m = text_machine()
        for h in self.HOLES:
            m.poke(h, 0xFF)
        r = m.call(pascal(m, "PINIT3"), x=0xC3, y=0x30, max_cycles=2_000_000)
        self.assertEqual(r.outcome, RETURNED)
        want = {0x047B: 0xFF, 0x04FB: 0x81, 0x057B: 0x00, 0x05FB: 0x00, 0x067B: 0xFF,
                0x06FB: 0xFF, 0x077B: 0x00, 0x07FB: 0x04, 0x07F8: 0xC3}
        self.assertEqual({h: m.peek(h)[0] for h in want}, want)
        m.call(pascal(m, "PWRITE3"), a=0xC1, x=0xC3, y=0x30, max_cycles=2_000_000)
        self.assertEqual({h: m.peek(h)[0] for h in want}, {**want, 0x057B: 0x01},
                         "PWRITE changes only the column")


class TestPascal(unittest.TestCase):
    def pcall(self, m, name, a=0):
        return m.call(pascal(m, name), a=a, x=0xC3, y=0x30, max_cycles=2_000_000)

    def test_write_returns_a_zero_with_c_and_z_set(self):
        # basic.corpus.014 answer 7: A $00, X $00, P $37 (N and V clear, C and
        # Z set, D and I as on entry) for every character; P $E7 on entry the same.
        m = text_machine()
        self.pcall(m, "PINIT3")
        for ch in (0x41, 0x61, 0x31, 0x20, 0x7E, 0x7F, 0xC1, 0xE1, 0xB1, 0xFF,
                   0x0D, 0x0A, 0x08, 0x8D, 0x88, 0x19, 0x0B, 0x1D, 0x1F, 0x1C, 0x00, 0x0E, 0x0F):
            m.bus.kbd_latch = 0xD1          # a key with bit 6 set: soft-switch BITs see it
            for p in (0x24, 0xE7):
                with self.subTest(ch=ch, p=p):
                    r = m.call(pascal(m, "PWRITE3"), a=ch, x=0xC3, y=0x30, p=p, max_cycles=2_000_000)
                    self.assertEqual((r.outcome, r.a, r.x), (RETURNED, 0x00, 0x00))
                    self.assertEqual(r.p & 0xC3, 0x03, "N, V clear; Z, C set")
                    self.assertEqual(r.p & 0x0C, p & 0x0C, "D and I as on entry")

    def test_init_and_bad_status_returns(self):
        # basic.corpus.014 answer 7: init returns A $00, X $00, P $37 (also from
        # P $E7); status request 2 returns X $03 with C clear (P $34).
        m = text_machine()
        m.bus.kbd_latch = 0xD1
        for p in (0x24, 0xE7):
            with self.subTest(p=p):
                r = m.call(pascal(m, "PINIT3"), x=0xC3, y=0x30, p=p, max_cycles=2_000_000)
                self.assertEqual((r.outcome, r.a, r.x, r.p & 0xC3), (RETURNED, 0x00, 0x00, 0x03))
        r = self.pcall(m, "PSTAT3", a=2)
        self.assertEqual((r.x, r.p & 0x01), (0x03, 0x00))

    def test_status_request_0_keeps_the_callers_v(self):
        # basic.corpus.014 answer 7: A $00, X $00, C set, P $37; with P $E7 on
        # entry $77 (V kept).  19 cycles from the call to the return.
        m = text_machine()
        self.pcall(m, "PINIT3")
        m.bus.kbd_latch = 0xD1          # a key with bit 6 set, read before: no soft-switch BIT may show in V
        for p, want in ((0x24, 0x37), (0xE7, 0x77)):
            with self.subTest(p=p):
                r = m.call(pascal(m, "PSTAT3"), a=0, x=0xC3, y=0x30, p=p)
                self.assertEqual((r.outcome, r.a, r.x, r.p & 0xCF, r.cycles), (RETURNED, 0x00, 0x00, want & 0xCF, 19))

    def test_status_request_1_gives_the_keys_flags(self):
        # answer 7: no key waiting: A $01, X $00, C clear (P $34), 29 cycles.
        # A key waiting: C set, and N, V and Z as well (P $F7 for 'Z').
        # Request 2: X $03, P $34.
        m = text_machine()
        self.pcall(m, "PINIT3")
        m.bus.kbd_latch = 0x8D          # a Return, read before (the strobe is clear)
        r = m.call(pascal(m, "PSTAT3"), a=1, x=0xC3, y=0x30)
        self.assertEqual((r.outcome, r.a, r.x, r.p & 0xCF, r.cycles), (RETURNED, 0x01, 0x00, 0x34 & 0xCF, 29))
        r = m.call(pascal(m, "PSTAT3"), a=2, x=0xC3, y=0x30)
        self.assertEqual((r.x, r.p & 0xCF), (0x03, 0x34 & 0xCF))
        m.bus.type_keys(b"Z")
        r = m.call(pascal(m, "PSTAT3"), a=1, x=0xC3, y=0x30)
        self.assertEqual((r.x, r.p & 0xCF), (0x00, 0xF7 & 0xCF))
        self.assertTrue(m.bus.kbd_strobe, "the key is still waiting")

    def test_read_keeps_the_callers_v_and_c(self):
        # answer 7: the key with bit 7 clear ('Q' gave $51), X $00, Y unchanged;
        # N and Z clear; V and C as on entry (P $34 from $24, $75 from $E7)
        m = text_machine()
        self.pcall(m, "PINIT3")
        for p, want in ((0x24, 0x34), (0xE7, 0x75)):
            with self.subTest(p=p):
                m.bus.type_keys(b"Q")
                r = m.call(pascal(m, "PREAD3"), x=0xC3, y=0x30, p=p, max_cycles=2_000_000)
                self.assertEqual((r.outcome, r.a, r.x, r.y, r.p & 0xCF), (RETURNED, 0x51, 0x00, 0x30, want & 0xCF))
                self.assertFalse(m.bus.kbd_strobe, "the key is taken")

    @openii_only("with no key waiting, status request 1 returns N, V and Z as a BIT of the keyboard leaves them: OpenII's "
                 "reading of the measured P $34 (which key was read last there is not known; a Return gives $34)")
    def test_status_request_1_with_no_key_shows_the_last_key(self):
        m = text_machine()
        self.pcall(m, "PINIT3")
        m.bus.kbd_latch = 0xD1          # a 'Q' read before: bit 6 set, bit 0 set
        r = m.call(pascal(m, "PSTAT3"), a=1, x=0xC3, y=0x30)
        self.assertEqual((r.a, r.x, r.p & 0xC3), (0x01, 0x00, 0x40))

    @openii_only("Pascal's status and read write no screen hole, $07F8 included, and leave CH: not measured "
                 "(status takes 19 cycles on the reference: there is no time for more)")
    def test_status_and_read_leave_the_holes(self):
        m = text_machine()
        self.pcall(m, "PINIT3")
        holes = (0x047B, 0x04FB, 0x057B, 0x05FB, 0x067B, 0x06FB, 0x077B, 0x07FB, 0x07F8, 0x0024)
        m.poke(0x07F8, 0xC6)            # another card's
        m.poke(0x0024, 0x05)
        was = [m.peek(h)[0] for h in holes]
        self.pcall(m, "PSTAT3", a=0)
        self.pcall(m, "PSTAT3", a=1)
        m.bus.type_keys(b"Q")
        self.assertEqual(self.pcall(m, "PREAD3").a, 0x51)
        self.assertEqual([m.peek(h)[0] for h in holes], was)

    def test_init_write_gotoxy_read_status(self):
        m = text_machine()
        r = self.pcall(m, "PINIT3")
        self.assertEqual((r.outcome, r.x), (RETURNED, 0))
        self.assertTrue(m.bus.sw.col80 and m.bus.sw.store80 and m.bus.sw.altchar)
        for b in b"\x06HI\x1e" + bytes([32 + 10, 32 + 5]) + b"Z":   # cursor off, GOTOXY(10,5)
            r = self.pcall(m, "PWRITE3", a=b)
            self.assertEqual(r.x, 0)
        s = screen80(m)
        self.assertEqual(s[0], "HI")
        self.assertEqual(s[5], " " * 10 + "Z")
        self.assertTrue(self.pcall(m, "PSTAT3", a=0).p & 1, "always ready for output")
        self.assertFalse(self.pcall(m, "PSTAT3", a=1).p & 1, "no key waiting")
        self.assertEqual(self.pcall(m, "PSTAT3", a=7).x, 3)
        m.bus.type_keys(b"q")
        self.assertTrue(self.pcall(m, "PSTAT3", a=1).p & 1)
        r = self.pcall(m, "PREAD3")
        self.assertEqual((r.a, r.x), (0x71, 0))

    def put(self, m, col, row, text):
        for ch in bytes([0x1E, 32 + col, 32 + row]) + text.encode():
            self.pcall(m, "PWRITE3", a=ch)

    def test_a_write_in_the_last_cell_scrolls(self):
        # basic.corpus.014 answer 7: a printable character at row 23, column
        # 79 costs a scroll on the reference (the lab's "wrap and scroll")
        m = text_machine()
        self.pcall(m, "PINIT3")
        self.pcall(m, "PWRITE3", a=0x06)
        self.put(m, 0, 0, "TOP")
        self.put(m, 0, 1, "SECOND")
        self.put(m, 76, 23, "LAS")
        self.assertEqual((screen80(m)[0], screen80(m)[23]), ("TOP", " " * 76 + "LAS"))
        self.pcall(m, "PWRITE3", a=ord("T"))
        s = screen80(m)
        self.assertEqual((s[0], s[22], s[23]), ("SECOND", " " * 76 + "LAST", ""))

    @openii_only("where the cursor is after a write in column 79: the lab's answer gives the scroll at row 23, not the cursor")
    def test_the_cursor_after_the_last_column(self):
        m = text_machine()
        self.pcall(m, "PINIT3")
        self.pcall(m, "PWRITE3", a=0x06)
        for _ in range(81):
            self.pcall(m, "PWRITE3", a=ord("w"))
        self.assertEqual(cursor80(m), bytes([1, 1]))             # column 0 of the next line, then on
        self.assertEqual(screen80(m)[:2], ["w" * 80, "w"])
        self.put(m, 76, 23, "LAST")
        self.assertEqual(cursor80(m), bytes([0, 23]))

    def test_cursor_toggle_undoes_itself(self):
        # The Pascal cursor flips the cell between normal and inverse forms;
        # hiding it must give back exactly the byte that was there.
        for cell in (0xA0, 0xC1, 0xE1, 0x01, 0x21, 0x41, 0x61, 0x81):
            with self.subTest(cell=cell):
                m = text_machine()
                self.pcall(m, "PINIT3")
                self.pcall(m, "PWRITE3", a=0x06)                 # ctrl-F: cursor off
                self.assertEqual(m.bus.aux[row_base(0)], 0xA0)
                m.bus.aux[row_base(0)] = cell                    # column 0
                self.pcall(m, "PWRITE3", a=0x05)                 # ctrl-E: shown on it
                self.assertNotEqual(m.bus.aux[row_base(0)], cell)
                self.pcall(m, "PWRITE3", a=0x06)
                self.assertEqual(m.bus.aux[row_base(0)], cell)

    def test_pascal_controls_are_its_own(self):
        # TRM87 Table 3-10: ctrl-V scrolls up, ctrl-W down (the BASIC rules'
        # other way round); the BASIC-only controls (ctrl-Q, R, U) do
        # nothing here (ctrl-X and ctrl-[ do: basic.corpus.015 answer 3,
        # TestPascalInverse).  They share one table with BASIC's (text80.s).
        m = text_machine()
        self.pcall(m, "PINIT3")
        for b in b"\x06\x1e" + bytes([32 + 3, 32 + 5]) + b"X":   # cursor off, X at (3,5)
            self.pcall(m, "PWRITE3", a=b)
        self.assertEqual(screen80(m)[5], "   X")
        self.pcall(m, "PWRITE3", a=0x17)                          # ctrl-W
        self.assertEqual(screen80(m)[6], "   X", "ctrl-W scrolls down")
        self.pcall(m, "PWRITE3", a=0x16)
        self.pcall(m, "PWRITE3", a=0x16)                          # ctrl-V twice
        self.assertEqual(screen80(m)[4], "   X", "ctrl-V scrolls up")
        before = (screen80(m), m.peek(0x04FB)[0], m.peek(0x32)[0], m.peek(0x21)[0])
        for b in (0x11, 0x12, 0x15):
            self.pcall(m, "PWRITE3", a=b)
            self.assertTrue(m.bus.sw.col80, f"${b:02X}: still 80 columns")
            self.assertEqual((screen80(m), m.peek(0x04FB)[0], m.peek(0x32)[0], m.peek(0x21)[0]),
                             before, f"${b:02X} does nothing under Pascal")

    def test_cursor_shown_between_writes(self):
        m = text_machine()
        self.pcall(m, "PINIT3")
        self.pcall(m, "PWRITE3", a=ord("A"))
        self.assertEqual(m.bus.main[row_base(0)], 0x20, "inverse space at column 1")
        self.pcall(m, "PWRITE3", a=ord("B"))
        self.assertEqual(screen80(m)[0], "AB")


class TestLanguageCardSafety(unittest.TestCase):
    def test_basicout_with_lc_ram_read(self):
        m = activated()
        for bank2 in (True, False):
            m.bus.lc1_main[:] = bytes(len(m.bus.lc1_main))     # zeros: BRK everywhere
            m.bus.main[0xD000:0x10000] = bytes(0x3000)
            sw = m.bus.sw
            sw.lc_read_ram, sw.lc_bank2, sw.lc_write = True, bank2, True
            r = m.call("BASICOUT", a=0xDA)
            self.assertEqual(r.outcome, RETURNED, r.detail)
            self.assertTrue(sw.lc_read_ram and sw.lc_write)
            self.assertEqual(sw.lc_bank2, bank2)
        self.assertEqual(screen80(m)[0], "AZZ")

    def card_copy(self, m: Machine, bank2: bool) -> None:
        """open.differences.003 answer 4's setup: this ROM's $F800-$FFFF
        copied into the card, the rest of it zeros, and the card switched
        to read RAM, write-protected, in the bank given."""
        bus, sw = m.bus, m.bus.sw
        monitor = bytes(bus.read(a) for a in range(0xF800, 0x10000))
        bus.main[0xD000:0x10000] = bytes(0x2800) + monitor
        bus.lc1_main[:] = bytes(len(bus.lc1_main))
        sw.lc_read_ram, sw.lc_bank2, sw.lc_write = True, bank2, False

    def test_rdkey_through_a_card_copy_switches_nothing(self):
        # open.differences.003 answer 4: RDKEY entered in the card's copy of
        # the Monitor, the firmware's input on: no access to $C080-$C08F,
        # A = the key, the card as it was (bank 2, and bank 1 for (a))
        for bank2 in (True, False):
            with self.subTest(bank2=bank2):
                m = activated()
                self.assertEqual(m.peek(0x38, 2), b"\x05\xC3", "KSW $C305")
                self.card_copy(m, bank2)
                m.bus.type_keys(b"Z")
                m.bus.events.clear()
                r = m.call("RDKEY")
                self.assertEqual((r.outcome, r.a), (RETURNED, 0xDA), r.detail)
                card = [hex(e.addr) for e in m.bus.events if 0xC080 <= e.addr <= 0xC08F]
                self.assertEqual(card, [])
                sw = m.bus.sw
                self.assertEqual((sw.lc_read_ram, sw.lc_bank2, sw.lc_write), (True, bank2, False))

    def test_output_through_a_card_copy_switches_nothing(self):
        # the same for the firmware's output, which takes the same path in
        m = activated()
        self.card_copy(m, True)
        m.bus.events.clear()
        r = m.call("BASICOUT", a=0xDA)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual([hex(e.addr) for e in m.bus.events if 0xC080 <= e.addr <= 0xC08F], [])
        self.assertEqual(screen80(m)[0], "AZ")

    def test_basicout_with_the_firmware_off_reads_c01f_twice(self):
        # text80.basicout.entry.001 answer 4: "$C01F read x2", and no other
        # switch: the language card's state is not read with the ROM in
        m = text_machine()
        m.bus.events.clear()
        r = m.call("BASICOUT", a=0xC1)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        self.assertEqual([(e.kind, e.addr) for e in m.bus.events if 0xC000 <= e.addr < 0xC100],
                         [("r", 0xC01F), ("r", 0xC01F)])


class TestAuxMemory(unittest.TestCase):
    def test_auxmove_both_ways(self):
        m = text_machine()
        m.poke(0x2000, b"hello")
        main_before = m.peek(0x3000, 5)
        m.poke(0x3C, [0x00, 0x20, 0x04, 0x20, 0, 0, 0x00, 0x30])
        r = m.call("AUXMOVE", a=0x11, x=0x22, y=0x33, p=0x25)
        self.assertEqual((r.a, r.x, r.y), (0x11, 0x22, 0x33))
        self.assertEqual(bytes(m.bus.aux[0x3000:0x3005]), b"hello")
        self.assertEqual(m.peek(0x3000, 5), main_before, "main untouched")
        m.bus.aux[0x4000:0x4003] = b"aux"
        m.poke(0x3C, [0x00, 0x40, 0x02, 0x40, 0, 0, 0x00, 0x50])
        m.call("AUXMOVE", p=0x24)
        self.assertEqual(m.peek(0x5000, 3), b"aux")
        self.assertFalse(m.bus.sw.ramrd or m.bus.sw.ramwrt)

    def test_xfer_to_aux_with_aux_zero_page(self):
        m = text_machine()
        # Program in aux RAM at $6000: stores A, X, Y at $10-$12 (aux zero page), then stops.
        m.bus.aux[0x6000:0x6007] = bytes([0x85, 0x10, 0x86, 0x11, 0x84, 0x12, 0x00])
        m.poke(0x03ED, [0x00, 0x60])
        m.hook(0x6006, lambda mm, c: "stop")
        m.poke(0x0900, [0x4C, m.syms["XFER"] & 0xFF, m.syms["XFER"] >> 8])   # JMP XFER
        m.cpu.a, m.cpu.x, m.cpu.y, m.cpu.p, m.cpu.sp, m.cpu.pc = 0x41, 0x42, 0x43, 0x24 | 0x41, 0xF0, 0x0900
        r = m.run(10_000)
        self.assertEqual(r.outcome, "HOOK_STOP")
        sw = m.bus.sw
        self.assertTrue(sw.ramrd and sw.ramwrt and sw.altzp)
        self.assertEqual(bytes(m.bus.aux[0x10:0x13]), b"\x41\x42\x43")


class TestInterrupts(unittest.TestCase):
    """A hardware IRQ taken in each memory configuration: the user's handler
    (at IRQLOC, in main RAM) must see the standard state (TRM87 pp.152-153),
    and the interrupted program everything as it was."""

    LOOP = 0x0A00

    def machine(self):
        m = text_machine()
        irq = irq_vector(m)
        for bank in (m.bus.main, m.bus.aux):                 # LC RAM copies of the vector (p.151)
            bank[0xFFFE:0x10000] = bytes([irq & 0xFF, irq >> 8])
        m.bus.lc1_main[:] = bytes(len(m.bus.lc1_main))
        for mem in (m.bus.main, m.bus.aux):                  # the interrupted program, in both banks
            mem[self.LOOP:self.LOOP + 3] = bytes([0x80, 0xFE, 0xEA])   # BRA *
        m.poke(0x0300, [0x40])                               # the user's handler: RTI
        m.poke(0x03FE, [0x00, 0x03])
        self.seen = []
        m.hook(0x0300, lambda mm, c: self.seen.append(
            (mm.bus.sw.altzp, mm.bus.sw.ramrd, mm.bus.sw.ramwrt, mm.bus.sw.lc_read_ram,
             mm.bus.sw.page2, mm.bus.sw.intcxrom, mm.cpu.sp)))
        return m

    def take_irq(self, m, **state):
        sw = m.bus.sw
        for k, v in state.items():
            setattr(sw, k, v)
        before = {k: getattr(sw, k) for k in ("altzp", "ramrd", "ramwrt", "lc_read_ram", "lc_bank2",
                                             "store80", "page2", "intcxrom")}
        cpu = m.cpu
        cpu.pc, cpu.a, cpu.x, cpu.y, cpu.p = self.LOOP, 0x11, 0x22, 0x33, 0x20 | 0x01
        sp0 = cpu.sp
        self.assertTrue(cpu.irq())
        r = m.run(20_000, stop_at={self.LOOP})
        self.assertEqual(r.outcome, "STOPPED_AT", (r.outcome, r.detail, m.describe(r.pc)))
        after = {k: getattr(sw, k) for k in before}
        return before, after, sp0

    def test_every_configuration(self):
        cases = [
            {},
            {"ramrd": True}, {"ramwrt": True}, {"ramrd": True, "ramwrt": True},
            {"lc_read_ram": True, "lc_bank2": True, "lc_write": True},
            {"lc_read_ram": True, "lc_bank2": False, "lc_write": True},
            {"store80": True, "page2": True},
            {"intcxrom": True},
        ]
        for state in cases:
            with self.subTest(state=state):
                m = self.machine()
                before, after, sp0 = self.take_irq(m, **state)
                self.assertEqual(after, before)
                self.assertEqual((m.cpu.a, m.cpu.x, m.cpu.y, m.cpu.sp), (0x11, 0x22, 0x33, sp0))
                altzp, ramrd, ramwrt, lcram, page2, cx, _ = self.seen[0]
                self.assertEqual((altzp, ramrd, ramwrt, lcram, page2, cx),
                                 (False, False, False, False, False, False), "standard state")

    def test_aux_stack_protocol(self):
        m = self.machine()
        m.bus.aux[0x0100] = 0xE0                            # main SP, kept by the program
        m.cpu.sp = 0xC0                                      # running on the aux stack
        before, after, sp0 = self.take_irq(m, altzp=True)
        self.assertEqual(after, before)
        self.assertEqual(m.cpu.sp, 0xC0)
        self.assertEqual(self.seen[0][-1] < 0xE0, True, "the handler ran on the main stack")
        self.assertEqual(m.bus.aux[0x0101], 0xC0 - 6, "aux pointer kept at aux $0101 during it")

    def test_brk_saves_state_registers_and_address(self):
        m = self.machine()
        m.poke(0x03F0, [0x00, 0x03])                         # BRKV -> the RTI-less hook
        m.poke(0x0B00, [0x00, 0x00])                         # BRK at $0B00
        sw = m.bus.sw
        sw.ramwrt = True
        m.bus.aux[0x0B00:0x0B02] = bytes(2)
        cpu = m.cpu
        cpu.pc, cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 0x0B00, 0x44, 0x55, 0x66, 0x30, 0xF0
        m.hook(0x0300, lambda mm, c: "stop")
        r = m.run(20_000)
        self.assertEqual(r.outcome, "HOOK_STOP")
        self.assertEqual(m.peek(0x3A, 2), b"\x02\x0B", "BRK + 2 (reset.brk.save.001 answer 1)")
        # S: after the BRK's three pushes, less one (answer 2)
        self.assertEqual(m.peek(0x44, 6), bytes([0x10, 0x44, 0x55, 0x66, 0x30 | 0x10 | 0x20 & 0xFF, 0xEC]))
        self.assertFalse(sw.ramwrt, "standard state for the BRK handler")

    @openii_only("a BRK taken on the auxiliary stack: the manual gives the stack protocol for interrupts "
                 "(TRM87 pp.152-153); what a BRK saves from there is not measured")
    def test_brk_on_the_auxiliary_stack(self):
        m = self.machine()
        m.poke(0x03F0, [0x00, 0x03])                         # BRKV -> the hook
        m.poke(0x0B00, [0x00, 0x00])                         # BRK at $0B00
        m.bus.main[0x0044:0x004A] = bytes(6)
        m.bus.aux[0x0100] = 0xE0                             # main SP, kept by the program
        sw, cpu = m.bus.sw, m.cpu
        sw.altzp = True
        cpu.pc, cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 0x0B00, 0x44, 0x55, 0x66, 0x30, 0xC0
        m.hook(0x0300, lambda mm, c: "stop")
        r = m.run(20_000)
        self.assertEqual(r.outcome, "HOOK_STOP")
        self.assertFalse(sw.altzp, "the main zero page and stack for the BRK handler")
        # in the main zero page: the address + 2, the state (bit 7: the auxiliary
        # stack), A X Y P from the auxiliary stack, S after the BRK's pushes less one
        self.assertEqual(bytes(m.bus.main[0x003A:0x003C]), b"\x02\x0B")
        self.assertEqual(bytes(m.bus.main[0x0044:0x004A]), bytes([0x80, 0x44, 0x55, 0x66, 0x30, 0xBC]))
        self.assertEqual((cpu.a, cpu.x, cpu.y), (0x44, 0x55, 0x66))
        self.assertEqual((m.bus.aux[0x0101], cpu.sp), (0xC0 - 6, 0xE0), "the stack pointers, as for an interrupt")

    def test_brk_from_language_card_ram_goes_to_rom_bank_2(self):
        # reset.brk.state.001 answers 2, 4: bank 1 read is $0C, bank 2 $0A;
        # either way the handler goes on with ROM read and bank 2 selected
        for bank2, code in ((False, 0x0C), (True, 0x0A)):
            with self.subTest(bank2=bank2):
                m = self.machine()
                bus, sw = m.bus, m.bus.sw
                rom = bytes(bus.read(a) for a in range(0xD000, 0x10000))
                bus.lc1_main[:] = rom[:0x1000]                   # the vectors and
                bus.main[0xD000:0x10000] = rom                   #   handler, as the lab did
                m.poke(0x03F0, [0x00, 0x03])
                m.poke(0x0B00, [0x00, 0x00])
                sw.lc_read_ram, sw.lc_bank2, sw.lc_write = True, bank2, True
                m.cpu.pc, m.cpu.sp = 0x0B00, 0xF0
                m.hook(0x0300, lambda mm, c: "stop")
                r = m.run(20_000)
                self.assertEqual(r.outcome, "HOOK_STOP")
                self.assertEqual(m.peek(0x44, 1)[0], code)
                self.assertEqual((sw.lc_read_ram, sw.lc_bank2), (False, True))


class TestReset(unittest.TestCase):
    def test_documented_reset_details(self):
        m = Machine()
        m.poke(M80, 0x12)
        r = m.boot(stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        sw = m.bus.sw
        self.assertEqual(sw.an, [False, False, True, True], "AN0/1 off, AN2/3 on (TRM87 p.93)")
        self.assertEqual(m.peek(M80)[0], 0xFF, "$04FB set to $FF (p.136)")
        self.assertFalse(sw.lc_read_ram)
        self.assertTrue(sw.lc_write and sw.lc_bank2, "ROM read, RAM write, bank 2 (p.93)")
        self.assertTrue(any(e.addr == 0xC030 for e in m.bus.events), "beeps")


class TestMonitorIn80(unittest.TestCase):
    def test_pr3_from_the_monitor(self):
        m = Machine()
        m.boot(stop_when_waiting=True)
        m.bus.type_keys(b"CALL -151\r")
        m.run(5_000_000, stop_when_waiting=True)
        m.poke(0x0300, list(range(8)))
        m.bus.type_keys(b"3\x10\r")
        m.run(5_000_000, stop_when_waiting=True)
        self.assertTrue(m.bus.sw.col80)
        m.bus.type_keys(b"300.307\r")
        m.run(5_000_000, stop_when_waiting=True)
        s = screen80(m)
        self.assertIn("0300- 00 01 02 03 04 05 06 07", s)
        self.assertIn("*300.307", s)

    def getln(self, m, line: bytes, cv: int):
        m.poke(CV, [cv])
        m.bus.type_keys(line + b"\r")
        r = m.call("GETLN", max_cycles=6_000_000)
        self.assertEqual(r.outcome, RETURNED, r.detail)
        return r

    def test_getln_returns_the_carriage_returns_flags(self):
        # open.differences.001 answer 2: A $8D, X the line's length.  Under
        # the firmware Y $28 and P $B4: N and Z as A ($8D) gives them, the
        # firmware's output returning them so; with the window narrowed to
        # 40, Y $14.  On the 40-column display Y $28, P $34, and $35 where
        # the carriage return scrolled (row 23)
        for line in (b"", b"A", b"ABCDEFG", b"X" * 39, b"X" * 41, b"ABC\x08\x08"):
            with self.subTest(line=line, display=80):
                r = self.getln(activated(), line, 5)
                self.assertEqual((r.a, r.x, r.y, r.p | 0x10), (0x8D, len(line.rstrip(b"\x08")) - line.count(b"\x08"), 0x28, 0xB4))
            for cv, p in ((5, 0x34), (23, 0x35)):
                with self.subTest(line=line, display=40, cv=cv):
                    m = text_machine()
                    r = self.getln(m, line, cv)
                    self.assertEqual((r.a, r.y, r.p | 0x10), (0x8D, 0x28, p))
        m = activated()
        m.poke(0x21, [40])
        self.assertEqual((lambda r: (r.y, r.p | 0x10))(self.getln(m, b"AB", 5)), (0x14, 0xB4))


if __name__ == "__main__":
    unittest.main()


class TestPascalInverse(unittest.TestCase):
    """basic.corpus.015: the Pascal write's normal/inverse state is bit 2 of
    $04FB; write sets $32 to $FF or $7F on every call; $32 and the rest of
    zero page make no difference."""

    def pcall(self, m, name, a=0):
        return m.call(pascal(m, name), a=a, x=0xC3, y=0x30, max_cycles=2_000_000)

    def cell(self, m, row, col):
        """The byte at an 80-column cell: even columns aux, odd main."""
        a = row_base(row) + col // 2
        return m.bus.aux[a] if col % 2 == 0 else m.bus.main[a]

    def write_at(self, m, row, col, chars):
        self.pcall(m, "PWRITE3", a=0x1E)
        self.pcall(m, "PWRITE3", a=0x20 + col)
        self.pcall(m, "PWRITE3", a=0x20 + row)
        for ch in chars:
            self.pcall(m, "PWRITE3", a=ch)

    def test_zero_page_32_makes_no_difference(self):
        # answer 1: 'o' $EF, 'A' $C1, '1' $B1, $EF $EF whatever $32 held; $32 := $FF
        for inv in (0x00, 0x3F, 0x7F, 0xDA, 0xFF):
            with self.subTest(inv=inv):
                m = text_machine()
                self.pcall(m, "PINIT3")
                self.pcall(m, "PWRITE3", a=0x06)                 # cursor off: cells stay put
                for k, ch in enumerate((0x6F, 0x41, 0x31, 0xEF)):
                    m.poke(INVFLG, [inv])
                    self.write_at(m, 3, 10 + k, [ch])
                    self.assertEqual(m.peek(INVFLG)[0], 0xFF)
                self.assertEqual([self.cell(m, 3, 10 + k) for k in range(4)], [0xEF, 0xC1, 0xB1, 0xEF])

    def test_ctrl_o_and_ctrl_n(self):
        # answer 3: $0F sets bit 2 ($81 -> $85) and $32 $7F; inverse stores
        # $40-$5F as $00-$1F and the rest with bit 7 clear; $0E undoes it.
        m = text_machine()
        self.pcall(m, "PINIT3")
        self.pcall(m, "PWRITE3", a=0x06)
        self.assertEqual(m.peek(0x04FB)[0], 0x91)               # $06: bit 4 alone
        self.pcall(m, "PWRITE3", a=0x0F)
        self.assertEqual((m.peek(0x04FB)[0] & 0x05, m.peek(INVFLG)[0]), (0x05, 0x7F))
        chars = [0x41, 0x61, 0x40, 0x60, 0x31, 0x5F, 0x7F, 0xC1, 0xE1]
        want = [0x01, 0x61, 0x00, 0x60, 0x31, 0x1F, 0x7F, 0x01, 0x61]
        m.poke(INVFLG, [0xFF])
        self.write_at(m, 4, 0, chars)
        self.assertEqual([self.cell(m, 4, k) for k in range(9)], want)
        self.pcall(m, "PWRITE3", a=0x0E)
        self.assertEqual((m.peek(0x04FB)[0] & 0x05, m.peek(INVFLG)[0]), (0x01, 0xFF))
        m.poke(INVFLG, [0x00])
        self.write_at(m, 5, 0, [0x41, 0x61, 0x40, 0x5F])
        self.assertEqual([self.cell(m, 5, k) for k in range(4)], [0xC1, 0xE1, 0xC0, 0xDF])

    def test_mousetext_and_cursor_bits(self):
        # answer 3: $1B clears bit 0 ($40-$5F then stay in inverse), $18 sets
        # it; $06 sets bit 4, $05 clears it.
        m = text_machine()
        self.pcall(m, "PINIT3")
        self.pcall(m, "PWRITE3", a=0x06)
        self.assertTrue(m.peek(0x04FB)[0] & 0x10)
        self.pcall(m, "PWRITE3", a=0x1B)
        self.assertFalse(m.peek(0x04FB)[0] & 0x01)
        self.pcall(m, "PWRITE3", a=0x0F)
        self.write_at(m, 6, 0, [0x41, 0x5F])
        self.assertEqual([self.cell(m, 6, 0), self.cell(m, 6, 1)], [0x41, 0x5F])
        self.pcall(m, "PWRITE3", a=0x18)
        self.assertTrue(m.peek(0x04FB)[0] & 0x01)
        self.pcall(m, "PWRITE3", a=0x05)
        self.assertFalse(m.peek(0x04FB)[0] & 0x10)

    def test_cursor_follows_bit_4(self):
        # between writes the cursor (an inverse cell) is on the screen exactly
        # while bit 4 is clear: $06 takes it off, $05 puts it back, a write
        # with it off leaves no inverse cell, init shows it.
        m = text_machine()
        self.pcall(m, "PINIT3")
        self.assertEqual(self.cell(m, 0, 0), 0x20, "init: cursor at (0,0)")
        self.pcall(m, "PWRITE3", a=0x06)
        self.assertEqual(self.cell(m, 0, 0), 0xA0, "$06: the cell back to normal")
        self.pcall(m, "PWRITE3", a=ord("A"))
        self.assertEqual([self.cell(m, 0, 0), self.cell(m, 0, 1)], [0xC1, 0xA0])
        self.pcall(m, "PWRITE3", a=0x05)
        self.assertEqual(self.cell(m, 0, 1), 0x20, "$05: cursor shown at (0,1)")
        self.assertEqual(m.peek(0x04FB)[0], 0x81)
        self.pcall(m, "PWRITE3", a=ord("B"))
        self.assertEqual([self.cell(m, 0, 1), self.cell(m, 0, 2)], [0xC2, 0x20])
        self.pcall(m, "PWRITE3", a=0x06)
        self.pcall(m, "PWRITE3", a=0x06)                          # twice: no toggle
        self.pcall(m, "PINIT3")
        self.assertEqual([self.cell(m, 0, 0), self.cell(m, 0, 2)], [0x20, 0xA0])
        self.assertEqual(m.peek(0x04FB)[0], 0x81)

    def test_init_resets_the_state(self):
        # answer 3: after $0F, $1B and $06, init leaves $04FB $81, $32 $FF, 'A' $C1
        m = text_machine()
        self.pcall(m, "PINIT3")
        for c in (0x0F, 0x1B, 0x06):
            self.pcall(m, "PWRITE3", a=c)
        m.poke(INVFLG, [0x12])
        self.pcall(m, "PINIT3")
        self.assertEqual((m.peek(0x04FB)[0], m.peek(INVFLG)[0]), (0x81, 0xFF))
        self.pcall(m, "PWRITE3", a=0x06)
        self.write_at(m, 7, 3, [0x41])
        self.assertEqual(self.cell(m, 7, 3), 0xC1)
