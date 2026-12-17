"""The conformance suite's guards, each shown to fail (docs/testing.md).

What makes the firmware tests a judgment of any image, not only OpenII's:
names resolve to ABI entries alone, this build's labels are reached only
inside a test marked @openii_only, and tools/conformance.py runs the rest
without the build's symbol file, refuses what it must not run, and gives a
verdict that is never a pass by default.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from harness import machine
from harness.conformance import MARK, openii_only
from harness.machine import (CONFORMANCE_ENV, DEFAULT_ROM, IMAGE_ENV, REPO, Machine, NotAnAbiName,
                             abi_symbols)
from tools import conformance, contracts


def conformance_env(**more):
    return mock.patch.dict(os.environ, {CONFORMANCE_ENV: "1", IMAGE_ENV: str(DEFAULT_ROM), **more})


class TestNames(unittest.TestCase):
    def test_abi_names_and_written_addresses_resolve(self):
        m = Machine()
        self.assertEqual((m.addr("COUT1"), m.addr(0x1234), m.addr("$FADD")), (0xFDF0, 0x1234, 0xFADD))

    def test_a_label_of_this_build_is_not_a_name(self):
        m = Machine()
        for name in ("PINIT3", "FADD", "DEF"):            # the last two would read as hex
            self.assertIn(name, m.labels)
            self.assertNotIn(name, m.syms)
            with self.assertRaises(NotAnAbiName):
                m.addr(name)
            with self.assertRaises(NotAnAbiName):
                m.call(name)

    def test_bare_hex_and_unknown_names_are_refused(self):
        m = Machine()
        for name in ("C300", "FDED", "NO_SUCH_ENTRY", ""):
            with self.assertRaises(NotAnAbiName):
                m.addr(name)

    def test_no_abi_name_reads_as_an_address(self):
        # tools/contracts.py takes four hex digits as an address
        for name in abi_symbols():
            self.assertIsNone(re.fullmatch(r"\$?[0-9A-Fa-f]{4}", name), name)

    def test_a_contracts_entry_is_an_abi_name_or_four_hex_digits(self):
        m = Machine()
        self.assertEqual([contracts.entry_addr(m, e) for e in ("COUT1", "C300", "$C300")], [0xFDF0, 0xC300, 0xC300])
        for bad in ("PINIT3", "FADD1", "C30", "$C30", "DEF", "C3000"):
            with self.assertRaises(ValueError):
                contracts.entry_addr(m, bad)
        # and the runner reports such a contract as an ERROR, never a pass
        c = json.loads((contracts.CONTRACTS / "monitor.cout1.print.001.json").read_text())
        self.assertEqual(contracts.run_one(c)["verdict"], "PASS")
        r = contracts.run_one({**c, "entry": "PINIT3"})
        self.assertEqual(r["verdict"], "ERROR")
        self.assertIn("PINIT3", r["why"][0])
        for p in sorted(contracts.CONTRACTS.glob("*.json")):
            c = json.loads(p.read_text())
            if c.get("mode") is None:                    # the others type at a prompt or boot: no entry is called
                contracts.entry_addr(m, c["entry"])

    def test_names_in_messages_still_use_the_builds_labels(self):
        m = Machine()
        self.assertIn("PINIT3", m.describe(m.labels["PINIT3"]))


class TestMarker(unittest.TestCase):
    def test_internal_works_only_inside_a_marked_test(self):
        m = Machine()
        with self.assertRaises(NotAnAbiName):
            m.internal("PINIT3")

        @openii_only("a test of the marker")
        def marked():
            return m.internal("PINIT3")

        self.assertEqual(marked(), m.labels["PINIT3"])
        with self.assertRaises(NotAnAbiName):            # closed again afterwards
            m.internal("PINIT3")

    def test_internal_refuses_a_label_the_build_does_not_have(self):
        m = Machine()

        @openii_only("a test of the marker")
        def marked():
            return m.internal("NO_SUCH_LABEL")

        with self.assertRaises(NotAnAbiName):
            marked()

    def test_the_marker_needs_a_reason_and_a_test(self):
        for bad in ("", "   ", None):
            with self.assertRaises(TypeError):
                openii_only(bad)
        with self.assertRaises(TypeError):
            openii_only("not a TestCase")(type("Plain", (), {}))

    def test_a_marked_class_opens_the_labels_for_its_tests(self):
        seen = []

        @openii_only("a whole class")
        class Marked(unittest.TestCase):
            def test_it(self):
                seen.append(Machine().internal("PINIT3"))

        self.assertEqual(getattr(Marked, MARK), "a whole class")
        r = unittest.TestResult()
        Marked("test_it").run(r)
        self.assertEqual((r.wasSuccessful(), len(seen)), (True, 1), r.errors)


class TestConformanceMode(unittest.TestCase):
    def test_the_builds_symbol_file_is_not_read(self):
        m = Machine()
        self.assertTrue(m.labels and m.unused)
        with conformance_env():
            m = Machine()
            self.assertEqual((m.labels, m.unused), ({}, []))
            self.assertEqual(m.addr("COUT1"), 0xFDF0)

    def test_it_runs_the_image_named_and_no_other(self):
        with tempfile.TemporaryDirectory() as d:
            other = bytearray(DEFAULT_ROM.read_bytes())
            other[0x1234] ^= 0xFF
            p = Path(d) / "other.rom"
            p.write_bytes(other)
            with conformance_env(**{IMAGE_ENV: str(p)}):
                self.assertEqual(bytes(Machine().bus.rom), bytes(other))
            self.assertEqual(bytes(Machine().bus.rom), DEFAULT_ROM.read_bytes())

    def test_it_needs_an_image_named(self):
        with mock.patch.dict(os.environ, {CONFORMANCE_ENV: "1"}):
            os.environ.pop(IMAGE_ENV, None)
            with self.assertRaises(RuntimeError):
                Machine()

    def test_the_image_must_be_16k(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "short.rom"
            p.write_bytes(bytes(0x3FFF))
            with conformance_env(**{IMAGE_ENV: str(p)}):
                with self.assertRaises(ValueError):
                    machine.image_bytes()

    def test_marked_tests_are_left_out_and_the_rest_run(self):
        with conformance_env():
            class Mixed(unittest.TestCase):
                def setUp(self):
                    self.ready = True

                @openii_only("its own")
                def test_marked(self):
                    raise AssertionError("ran")

                def test_plain(self):
                    self.assertTrue(self.ready)

            @openii_only("a whole class")
            class Marked(unittest.TestCase):
                def test_any(self):
                    raise AssertionError("ran")

            out = conformance.run_suite(unittest.TestSuite(
                [Mixed("test_marked"), Mixed("test_plain"), Marked("test_any")]), 60)
        self.assertEqual({k.rsplit(".", 1)[1]: (v["outcome"], v["detail"]) for k, v in out.items()},
                         {"test_marked": ("openii_only", "its own"), "test_plain": ("pass", ""),
                          "test_any": ("openii_only", "a whole class")})

    def test_outside_conformance_mode_a_marked_test_runs(self):
        class Marked(unittest.TestCase):
            @openii_only("its own")
            def test_marked(self):
                raise AssertionError("ran")

        out = conformance.run_suite(unittest.TestSuite([Marked("test_marked")]), 60)
        self.assertEqual([(v["outcome"], v["detail"]) for v in out.values()], [("fail", "AssertionError: ran")])


class TestRecord(unittest.TestCase):
    """Nothing but a clean run of the check is a pass."""

    def test_every_way_of_not_passing(self):
        class Checks(unittest.TestCase):
            def test_pass(self):
                pass

            def test_fail(self):
                self.assertEqual(1, 2)

            def test_error(self):
                raise KeyError("x")

            def test_one_subtest(self):
                for i in range(3):
                    with self.subTest(i=i):
                        self.assertNotEqual(i, 1)

            def test_skip(self):
                self.skipTest("a check that chose not to run")

            @unittest.expectedFailure
            def test_expected_failure(self):
                self.fail()

            @unittest.expectedFailure
            def test_unexpected_success(self):
                pass

            def test_slow(self):
                time.sleep(5)

        names = [n for n in dir(Checks) if n.startswith("test_")]
        t0 = time.time()
        out = conformance.run_suite(unittest.TestSuite(Checks(n) for n in names), 0.3)
        self.assertLess(time.time() - t0, 3, "the limit stopped the slow check")
        self.assertEqual({k.rsplit(".", 1)[1]: v["outcome"] for k, v in out.items()}, {
            "test_pass": "pass", "test_fail": "fail", "test_error": "fail", "test_one_subtest": "fail",
            "test_skip": "not_run", "test_expected_failure": "fail", "test_unexpected_success": "fail",
            "test_slow": "timeout"})
        self.assertIn("i=1", out[[k for k in out if k.endswith("test_one_subtest")][0]]["detail"])

    def test_a_failed_class_fixture_fails_each_of_its_tests(self):
        # so the count of checks is the same for a broken image as for a good one
        with conformance_env():
            class Fixture(unittest.TestCase):
                @classmethod
                def setUpClass(cls):
                    raise RuntimeError("no prompt")

                def test_a(self):
                    pass

                def test_b(self):
                    pass

                @openii_only("its own")
                def test_c(self):
                    pass

            out = conformance.run_suite(unittest.TestSuite(Fixture(n) for n in ("test_a", "test_b", "test_c")), 60)
        self.assertEqual({k.rsplit(".", 1)[1]: v["outcome"] for k, v in out.items()},
                         {"test_a": "fail", "test_b": "fail", "test_c": "openii_only"})
        self.assertTrue(all("setUpClass: RuntimeError: no prompt" in v["detail"]
                            for k, v in out.items() if not k.endswith("test_c")), out)


class TestRefusals(unittest.TestCase):
    def test_this_builds_image_may_run(self):
        self.assertIsNone(conformance.refuse(DEFAULT_ROM))

    def test_a_file_in_the_rom_sets_directory_is_refused_unread(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "roms" / "set" / "image.rom"
            f.parent.mkdir(parents=True)
            f.write_bytes(bytes(0x4000))
            f.chmod(0)                                   # reading it would raise
            try:
                with mock.patch.dict(os.environ, {"OPENII_MAME_ROMS": str(Path(d) / "roms")}):
                    self.assertIn("ROM set", conformance.refuse(f))
                    r = subprocess.run([sys.executable, "tools/conformance.py", "--image", str(f)],
                                       cwd=REPO, capture_output=True, text=True, env=dict(os.environ))
            finally:
                f.chmod(0o600)
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("conformance: REFUSED", r.stdout)
            self.assertNotIn("VERDICT", r.stdout)

    def test_the_default_rom_set_directory_is_refused_by_path_alone(self):
        # no such file need exist, and none is opened
        self.assertIn("ROM set", conformance.refuse(conformance.mame.AMPLE_ROMS / "any" / "image.rom"))

    def test_an_archive_a_wrong_size_and_a_missing_file_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            z = Path(d) / "image.zip"
            z.write_bytes(bytes(0x4000))
            self.assertIn("archive", conformance.refuse(z))
            for n in (0, 0x2000, 0x3FFF, 0x4001, 0x8000):
                p = Path(d) / f"size{n}.rom"
                p.write_bytes(bytes(n))
                self.assertIn(f"{n} bytes", conformance.refuse(p))
            self.assertEqual(conformance.refuse(Path(d) / "none.rom"), "no such file")
            ok = Path(d) / "mine.rom"
            ok.write_bytes(bytes(0x4000))
            self.assertIsNone(conformance.refuse(ok))


class TestRunner(unittest.TestCase):
    ONLY = ("-k", "contract:monitor.cout", "-k", "TestCOUT")

    def tool(self, *args):
        r = subprocess.run([sys.executable, "tools/conformance.py", *args], cwd=REPO, capture_output=True, text=True)
        return r.returncode, r.stdout, (r.stdout.strip().splitlines() or [""])[-1]

    def test_this_builds_image_passes_and_a_damaged_one_fails(self):
        rc, out, last = self.tool(*self.ONLY)
        m = re.match(r"conformance: VERDICT PASS  (\d+) of (\d+) checks pass", last)
        self.assertTrue(m and rc == 0 and m[1] == m[2] and int(m[1]) >= 8, out)
        with tempfile.TemporaryDirectory() as d:
            rom = bytearray(DEFAULT_ROM.read_bytes())
            rom[abi_symbols()["COUT1"] - 0xC000] = 0x60          # COUT1 returns at once
            p = Path(d) / "damaged.rom"
            p.write_bytes(rom)
            report = Path(d) / "report.json"
            rc, out, last = self.tool("--image", str(p), "--json", str(report), *self.ONLY)
            self.assertEqual(rc, 1, out)
            self.assertIn("conformance: VERDICT FAIL", last)
            self.assertIn("FAIL    contract:monitor.cout1.print.001", out)
            self.assertEqual(int(re.search(r"of (\d+) checks", last)[1]), int(m[2]), "the same checks for both")
            rec = json.loads(report.read_text())
            self.assertEqual(rec["verdict"], "FAIL")
            self.assertEqual(rec["checks"]["contract:monitor.cout1.print.001"]["outcome"], "fail")
            self.assertEqual(rec["counts"]["fail"], sum(c["outcome"] != "pass" for c in rec["checks"].values()))

    def test_a_filter_that_matches_nothing_is_not_a_pass(self):
        rc, out, last = self.tool("-k", "no-such-check")
        self.assertEqual(rc, 2, out)
        self.assertIn("VERDICT EMPTY", last)

    def test_the_list_names_each_left_out_check_and_why(self):
        rc, out, last = self.tool("--list")
        self.assertEqual(rc, 0, out)
        self.assertIn("test_firmware.TestReset.test_the_banner_is_openiis\n    OpenII's own name", out)
        m = re.match(r"conformance: (\d+) of \d+ firmware tests .*; (\d+) contracts are not measured yet", last)
        self.assertEqual(out.count("\n    "), int(m[1]) + int(m[2]))
        pending = [p.stem for p in contracts.CONTRACTS.glob("*.json")
                   if json.loads(p.read_text())["status"] == conformance.PENDING]
        self.assertEqual(int(m[2]), len(pending))
        for cid in pending:
            self.assertIn(f"contract:{cid}\n    not measured", out)

    def test_a_contract_not_yet_measured_is_left_out_and_a_measured_one_is_judged(self):
        # a pending contract asserts what OpenII does now, which another image need not do
        c = json.loads((contracts.CONTRACTS / "monitor.cout1.print.001.json").read_text())
        self.assertEqual(c["status"], "measured")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "measured.json").write_text(json.dumps({**c, "id": "measured"}))
            wrong = {**c, "id": "measured_wrong", "assert": {**c["assert"], "a": "00"}}
            (Path(d) / "measured_wrong.json").write_text(json.dumps(wrong))
            pending = {k: v for k, v in wrong.items() if k != "reference"}
            pending.update(id="pending_wrong", status=conformance.PENDING)
            (Path(d) / "pending_wrong.json").write_text(json.dumps(pending))
            with conformance_env(), mock.patch.object(contracts, "CONTRACTS", Path(d)):
                out = conformance.run_contracts(["measured", "measured_wrong", "pending_wrong"], 60)
        self.assertEqual({k: v["outcome"] for k, v in out.items()},
                         {"contract:measured": "pass", "contract:measured_wrong": "fail",
                          "contract:pending_wrong": "openii_only"})
        self.assertIn("not measured", out["contract:pending_wrong"]["detail"])


if __name__ == "__main__":
    unittest.main()
