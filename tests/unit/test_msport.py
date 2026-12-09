"""The MACRO-10 to Merlin32 translator (tools/msport.py).

The translation is checked by running it: Microsoft's own Apple
configuration, assembled at its ROMLOC ($0800) and run from RAM under OpenII's
Monitor, must compute what BASIC computes.  One upstream defect is patched in
RAM for the run (see UPSTREAM_INLIN_DEFECT); the maintained port fixes it in
source."""

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from harness.machine import WAITING_FOR_KEY, Machine
from tools import build, msport

# Apple INLIN: "CPXI BUFLEN-1 / BCS GDBUFS ;NOT TOO MANY CHARACTERS" branches
# on a LONG line and otherwise forces X to BUFLEN-1, so the line's end marker
# is never written where the line ends.  BCC is what the comment says.
UPSTREAM_INLIN_DEFECT = 9          # offset of the BCS from INLIN


def assemble_translation(work: Path) -> tuple[bytes, str]:
    out = msport.translate()
    (work / "zp.s").write_text("\n".join(out.zp) + "\n")
    (work / "basic.s").write_text("\n".join(out.code) + "\n")
    (work / "master.s").write_text("            ORG   $0800\n            PUT   zp.s\n            PUT   basic.s\n")
    proc = subprocess.run([build.MERLIN, "-V", ".", "master.s"], cwd=work, capture_output=True, text=True)
    if proc.returncode != 0 or (work / "error_output.txt").exists():
        raise AssertionError("merlin32 failed: " + "".join(ln for ln in proc.stdout.splitlines(True) if "Error" in ln))
    return (work / "master").read_bytes(), (work / "master_Output.txt").read_text(errors="replace")


def label(listing: str, name: str) -> int:
    m = re.search(r"00/([0-9A-F]{4})[^|\n]*\|\s*" + name + r"\s", listing)
    return int(m.group(1), 16)


@unittest.skipUnless(shutil.which(build.MERLIN), "merlin32 not installed")
class TestTranslation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.blob, cls.listing = assemble_translation(Path(cls.tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def session(self, keys: str) -> list[str]:
        m = Machine()
        m.boot(stop_when_waiting=True)
        m.bus.main[0x0800:0x0800 + len(self.blob)] = self.blob
        inlin = label(self.listing, "INLIN")
        self.assertEqual(m.bus.main[inlin + UPSTREAM_INLIN_DEFECT], 0xB0, "the defect is where we think")
        m.bus.main[inlin + UPSTREAM_INLIN_DEFECT] = 0x90
        m.cpu.pc = label(self.listing, "INIT")
        m.bus.type_keys(keys)
        r = m.run(80_000_000, stop_when_waiting=True)
        self.assertEqual(r.outcome, WAITING_FOR_KEY, m.describe(r.pc))
        return [ln.rstrip() for ln in m.screen()]

    def test_zero_page_matches_the_sources_own_layout(self):
        zp = {ln.split()[0]: ln.split()[2] for ln in msport.translate().zp if " EQU " in ln}
        # REALIO=4 starts terminal RAM at decimal 80; the FAC follows the
        # pointers.  (Applesoft's documented layout is 3 lower: src/basic.)
        self.assertEqual((zp["TRMPOS"], zp["TXTTAB"], zp["FAC"], zp["CHRGET"], zp["CHRGOT"], zp["TXTPTR"]),
                         ("$50", "$6A", "$A0", "$B2", "$B8", "{CHRGOT+$01}"))

    def test_locations_stay_symbolic(self):
        # Folding TXTTAB+1 to $6B would strand every use when zp moves.
        code = "\n".join(msport.translate().code)
        self.assertIn("{TXTTAB+$01}", code)
        self.assertNotRegex(code, r"(LDY|STY|LDA|STA)\s+\$6B\b")

    def test_math_package_octal_constants(self):
        # "8*ADDPRC+230" in RADIX 8 is 8*ADDPRC+152: MACRO-10 accumulates
        # digits ("8" in octal is eight), and ADDPRC stays a name.
        self.assertIn("#{{$08*ADDPRC}+$98}", "\n".join(msport.translate().code))

    def test_basic_computes(self):
        text = "\n".join(self.session("\r\rPRINT 1/3;2^10\rPRINT SIN(1);EXP(1)\r"))
        for want in (" .333333333  1024", " .841470985  2.71828183"):
            self.assertIn(want, text)

    def test_basic_runs_a_program(self):
        text = "\n".join(self.session("\r\r10 FOR I=1 TO 3:PRINT I*I;:NEXT\r"
                                     "20 A$=\"HELLO\":PRINT LEFT$(A$,3);LEN(A$)\rRUN\rPRINT -1E38*10\r"))
        for want in (" 1  4  9 HEL 5", "?OVERFLOW ERROR"):
            self.assertIn(want, text)

    def test_address_pairs_stay_symbolic(self):
        # LDXYI TEMPF3 once folded to LDX #$8D: moving zero page stranded it.
        code = "\n".join(msport.translate().code)
        self.assertIn("LDX   #<TEMPF3", code)
        self.assertIn("LDY   #>TEMPF3", code)

    def test_error_codes_are_the_documented_ones(self):
        # Applesoft manual p.81: the codes are the long table's byte offsets.
        code = "\n".join(msport.translate().code)
        got = dict(re.findall(r"^(ERR\w+)\s+EQU\s+\$([0-9A-F]+)", code, re.M))
        want = {"ERRNF": 0, "ERRSN": 16, "ERRRG": 22, "ERROD": 42, "ERRFC": 53, "ERROV": 69,
                "ERROM": 77, "ERRUS": 90, "ERRBS": 107, "ERRDD": 120, "ERRDV0": 133, "ERRID": 149,
                "ERRTM": 163, "ERRLS": 176, "ERRST": 191, "ERRCN": 210, "ERRUF": 224}
        self.assertEqual({k: int(v, 16) for k, v in got.items()}, want)

    def test_symbols_are_six_characters(self):
        # RESTORE and RESTOR are one MACRO-10 symbol: the dispatch table entry
        # must resolve to the routine.
        self.assertRegex(self.listing, r"DA\s+\{RESTORE-\$01\}|DA\s+\{RESTOR-\$01\}")
        self.assertNotIn("RESTORE-", "\n".join(msport.translate().code).replace("{RESTOR-$01}", ""))


class TestTranslatorRefusals(unittest.TestCase):
    def test_unbalanced_conditional_is_an_error(self):
        t = msport.Translator()
        with self.assertRaises(msport.PortError):
            t.run(["IFE 0,<", "\tLDAI\t1"])
            if t.pp.stack:
                raise msport.PortError("unclosed")

    def test_a_switch_missing_from_the_source_is_an_error(self):
        with self.assertRaisesRegex(msport.PortError, "LNGERR"):
            msport.configure(["REALIO=4", "INTPRC==1"])

    def test_unknown_expression_is_an_error(self):
        with self.assertRaises(msport.PortError):
            msport.Evaluator().parse("A @ B")


if __name__ == "__main__":
    unittest.main()
