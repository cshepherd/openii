"""The build's checks, proved able to fail.

A checker that passes by finding nothing looks exactly like one that stopped
looking (fgx docs/testing.md).  Each check here is handed a broken input and
must say no.  Every case assembles in its own scratch tree with the real
Merlin32, so these also catch a Merlin32 upgrade that changes its listing or
exit status.
"""

import copy
import json
import shutil
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from tools import build

REPO = Path(__file__).resolve().parents[2]


def have_merlin() -> bool:
    return shutil.which(build.MERLIN) is not None


@unittest.skipUnless(have_merlin(), "merlin32 not installed")
class TestBuildChecksFail(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="openii-build-"))
        shutil.copytree(REPO / "src", self.tmp / "src")
        self.target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        self.entries = json.loads((REPO / "abi/entries.json").read_text())["entries"]
        self._repo = build.REPO
        build.REPO = self.tmp

    def tearDown(self):
        build.REPO = self._repo
        shutil.rmtree(self.tmp)

    def assemble(self, target=None, entries=None):
        target = target or self.target
        entries = entries or self.entries
        asm = self.tmp / "build/asm"
        asm.mkdir(parents=True, exist_ok=True)
        units, image, text = build.layout_and_assemble(target, entries, asm)
        rows = build.listing_mod.parse(text)
        syms = build.pin_symbols(build.listing_mod.symbols(rows), units, entries)
        self.rows, self.syms = rows, syms
        return build.check_image(image, rows, syms, target, entries,
                                 build.declared_low_ram([self.tmp / p for p in target["includes"]])) + \
            build.check_units(rows, syms, units) + \
            build.check_nocross(rows, syms, build.nocross_ranges(self.tmp / "src")) + \
            build.check_directives(self.tmp / "src", target) + \
            build.check_standalone(image, rows, target, entries)

    def edit(self, rel, old, new):
        p = self.tmp / rel
        s = p.read_text()
        self.assertIn(old, s)
        p.write_text(s.replace(old, new, 1))

    def test_clean_tree_passes(self):
        self.assertEqual(self.assemble(), [])

    def test_monitor_naming_basic_code_is_refused(self):
        # reset.f8only.001: $F800-$FFFF and the internal ROM stand alone.
        self.edit("src/monitor/io.s", "BELL_I      LDA   #CHR_BELL\n            JMP   COUT",
                  "BELL_I      LDA   #CHR_BELL\n            JMP   HCOLS")
        self.assertTrue(any("must not depend on" in e and "BELL_I" not in e and "HCOLS" in e
                            for e in self.assemble()), self.assemble())

    def test_monitor_table_naming_basic_code_is_refused(self):
        self.edit("src/monitor/cxcall.s", "DA    CXITEM", "DA    HCOLS")
        self.assertTrue(any("must not depend on" in e for e in self.assemble()))

    def test_internal_rom_naming_basic_code_is_refused(self):
        self.edit("src/monitor/monmsg.s", "XBANNER     JSR   HOME_I", "XBANNER     JSR   HCOLS")
        self.assertTrue(any("must not depend on" in e for e in self.assemble()))

    def test_abi_entries_below_f800_may_be_named(self):
        # ctrl-B's $E000: a public address, whatever BASIC is there
        self.assertEqual([e for e in self.assemble() if "E000" in e], [])

    def test_packed_unit_that_can_run_off_its_end_is_refused(self):
        self.edit("src/reset/reset.s", "            JSR   PRREGS\n            JMP   OLDBELL",
                  "            JSR   PRREGS\n            JSR   OLDBELL")
        self.assertTrue(any("can run on" in e for e in self.assemble()))

    def test_packed_unit_starting_with_a_local_label_is_refused(self):
        self.edit("src/reset/reset.s", "*@unit\n* BRKRPT:", "*@unit\n:orphan      RTS\n* BRKRPT:")
        with self.assertRaisesRegex(build.BuildError, "global label"):
            self.assemble()

    def test_packed_unit_ending_in_a_bare_label_is_refused(self):
        # M5: GOOOOO, a label after a unit's last JMP, named the next unit in
        # source order and a math table once BASIC packed by size.
        self.edit("src/basic/basic.s", "SNERR4      JMP   SNERR\nTRMNO1\n", "SNERR4      JMP   SNERR\nTRMNO1\n*@unit\n")
        with self.assertRaisesRegex(build.BuildError, "bare label 'TRMNO1'"):
            self.assemble()

    def test_packed_unit_too_big_for_every_gap_is_refused(self):
        self.edit("src/reset/reset.s", "*@unit\n* BRKRPT:", "*@unit\nBIGUNIT     DS    600\n            RTS\n*@unit\n* BRKRPT:")
        with self.assertRaisesRegex(build.BuildError, "fits no gap"):
            self.assemble()

    def test_packing_is_deterministic(self):
        a = self.assemble_image()
        self.assertEqual(a, self.assemble_image())

    def assemble_image(self):
        _, image, _ = build.layout_and_assemble(self.target, self.entries, self.tmp / "build/asm")
        return image

    def test_inline_entry_overrunning_the_next_is_an_assembly_error(self):
        # PRBLNK is inline and exactly 2 bytes; PRBL2 follows at +2.
        self.edit("src/entries/PRBLNK.s", "LDX   #3", "NOP\n            LDX   #3")
        with self.assertRaisesRegex(build.BuildError, "negative"):
            self.assemble()

    def test_jump_entry_without_room_needs_its_routine_placed_there(self):
        # $DEBE is two bytes before $DEC0: only SYNCHR's unit, placed with
        # CHKCOM on $DEBE, serves it.  A target that cannot land there leaves
        # a JMP that overruns $DEC0.
        e = json.loads(json.dumps(self.entries))
        next(x for x in e if x["name"] == "BAS_DEBE")["target"] = "CHKOPN"
        with self.assertRaisesRegex(build.BuildError, "negative|DS"):
            self.assemble(entries=e)

    def test_region_overflow_is_an_assembly_error(self):
        t = copy.deepcopy(self.target)
        t["regions"][0]["end"] = "D07F"
        with self.assertRaises(build.BuildError):
            self.assemble(target=t)

    def test_a_branch_across_a_page_inside_a_nocross_range_is_refused(self):
        # The tree's own ranges (the cassette, HFILLC) pass; one put around a
        # branch of the image that does cross a page (code not counted in
        # cycles) must be refused.
        self.assertEqual(self.assemble(), [])
        self.assertTrue(build.nocross_ranges(self.tmp / "src"))
        labels = sorted((a, n) for n, a in self.syms.items()
                        if any(r.label == n and r.type == "Code" for r in self.rows))
        for r in self.rows:
            if r.type == "Code" and r.obj and r.obj[0] in build._BRANCHES:
                nxt = r.addr + 2
                to = nxt + (r.obj[1] - 256 if r.obj[1] > 127 else r.obj[1])
                lo = [n for a, n in labels if a <= r.addr]
                hi = [n for a, n in labels if a > r.addr]
                if to >> 8 != nxt >> 8 and lo and hi:
                    break
        else:
            self.skipTest("no branch of this image crosses a page")
        self.edit("src/defs.s", "*", f"*@nocross {lo[-1]} {hi[0]}\n*")
        errs = self.assemble()
        self.assertTrue(any(f"${r.addr:04X} branches to" in e and "across a page" in e for e in errs), errs)

    def test_a_nocross_range_naming_no_label_is_refused(self):
        self.edit("src/basic/hgrcore.s", "*@nocross HFILLC HSHPC", "*@nocross HFILLC NOSUCH")
        errs = self.assemble()
        self.assertTrue(any("hgrcore.s" in e and "needs two global labels" in e for e in errs), errs)

    def test_samepage_outside_a_pack_is_refused(self):
        # Nothing reads it there: it would keep nothing on one page.
        self.edit("src/basic/hgrcore.s", "*@nocross HFILLC HSHPC", "*@samepage HFILLC HSHPC")
        errs = self.assemble()
        self.assertTrue(any("hgrcore.s" in e and "*@samepage is read only in a pack" in e for e in errs), errs)

    def test_unit_and_at_outside_a_pack_are_refused(self):
        self.edit("src/monitor/cassette.s", "*@nocross CASSW CASSEND", "*@unit\n*@at $C712\n*@nocross CASSW CASSEND")
        errs = build.check_directives(self.tmp / "src", self.target)
        self.assertEqual(sorted(e.split(": ")[1].split()[0] for e in errs), ["*@at", "*@unit"], errs)

    def test_an_unknown_directive_is_refused(self):
        self.edit("src/monitor/lores.s", "*@samepage PREAD_I PREADZ", "*@samepge PREAD_I PREADZ")
        errs = build.check_directives(self.tmp / "src", self.target)
        self.assertTrue(any("lores.s" in e and "*@samepge is not a build directive" in e for e in errs), errs)

    def test_65816_opcode_is_refused(self):
        self.edit("src/text80/text80.s", "PCNONE      RTS", "PCNONE      XBA")              # in place: $C800 has no byte free
        errs = self.assemble()
        self.assertTrue(any("not a 65C02 instruction" in e for e in errs), errs)

    def test_rockwell_bit_opcode_is_refused(self):
        self.edit("src/text80/text80.s", "PCURTOG     LDA   #$10", "PCURTOG     HEX   07\n            LDA   #$10")
        # HEX is Data to the assembler: the check reads Code lines, so emit it as code
        self.edit("src/text80/text80.s", "HEX   07", "SMB0  $10")
        try:
            errs = self.assemble()
        except build.BuildError:
            return  # this Merlin32 refuses SMB0 itself: also a refusal
        self.assertTrue(any("not a 65C02 instruction" in e for e in errs), errs)

    def test_global_label_with_local_operand_is_refused(self):
        # Merlin32 resolves the :local in the previous label's scope, silently.
        self.assertEqual(build.lint_sources(self.tmp / "src"), [])
        self.edit("src/text40/text40.s", "STORECELL   BIT   RD80VID\n            BMI   :wide",
                  "STORECELL   BMI   :wide\n            BIT   RD80VID")
        errs = build.lint_sources(self.tmp / "src")
        self.assertTrue(any("STORECELL" in e and "own line" in e for e in errs), errs)

    def test_local_label_defined_twice_in_one_scope_is_refused(self):
        # Merlin32 takes the first definition for every reference, silently
        # (BRK80's copy loop once branched back to the handler's own :main).
        self.assertEqual(build.lint_sources(self.tmp / "src"), [])
        self.edit("src/text80/c8.s", ":std        LDA   $0100,X", ":copy       LDA   $0100,X")
        errs = build.lint_sources(self.tmp / "src")
        self.assertTrue(any("c8.s" in e and ":copy" in e and "twice" in e for e in errs), errs)

    def test_undeclared_zero_page_is_refused(self):
        self.edit("src/text80/text80.s", "PCURTOG     LDA   #$10", "PCURTOG     STA   $D7")
        errs = self.assemble()
        self.assertTrue(any("$00D7" in e and "does not declare" in e for e in errs), errs)

    def test_undeclared_page3_is_refused(self):
        self.edit("src/text80/text80.s", "PCURTOG     LDA   #$10\n            BIT   M80", "PCURTOG     LDA   #$10\n            STA   $0300")
        errs = self.assemble()
        self.assertTrue(any("$0300" in e for e in errs), errs)

    def test_misplaced_entry_is_refused(self):
        e = copy.deepcopy(self.entries)
        # Point the manifest at a wrong address but assemble the right one:
        # the generator places by manifest, so fake a listing mismatch instead.
        asm = self.tmp / "build/asm"
        asm.mkdir(parents=True, exist_ok=True)
        _, image, text = build.layout_and_assemble(self.target, e, asm)
        rows = build.listing_mod.parse(text)
        syms = build.listing_mod.symbols(rows)
        syms["WAIT"] += 1
        errs = build.check_image(image, rows, syms, self.target, e)
        self.assertTrue(any("WAIT" in x and "declared" in x for x in errs), errs)

    def test_missing_entry_is_refused(self):
        asm = self.tmp / "build/asm"
        asm.mkdir(parents=True, exist_ok=True)
        _, image, text = build.layout_and_assemble(self.target, self.entries, asm)
        rows = build.listing_mod.parse(text)
        syms = build.listing_mod.symbols(rows)
        del syms["CLREOP"]
        errs = build.check_image(image, rows, syms, self.target, self.entries)
        self.assertTrue(any("CLREOP missing" in x for x in errs), errs)

    def test_reference_crc_is_refused(self):
        t = copy.deepcopy(self.target)
        asm = self.tmp / "build/asm"
        asm.mkdir(parents=True, exist_ok=True)
        _, image, text = build.layout_and_assemble(t, self.entries, asm)
        import zlib
        t["reference"]["ef"]["crc32"] = f"{zlib.crc32(image[0x2000:]) & 0xFFFFFFFF:08x}"
        rows = build.listing_mod.parse(text)
        errs = build.check_image(image, rows, build.listing_mod.symbols(rows), t, self.entries)
        self.assertTrue(any("reference ROM's CRC32" in x for x in errs), errs)

    def test_vector_to_non_instruction_is_refused(self):
        t = copy.deepcopy(self.target)
        t["vectors"]["RESET"] = "MSGS"
        errs = self.assemble(target=t)
        self.assertTrue(any("RESET vector" in x for x in errs), errs)

    def test_pending_data_entry_needs_a_placeholder(self):
        e = copy.deepcopy(self.entries)
        for x in e:
            if x["impl"] == "data":
                x["bytes"] = None
                x.pop("placeholder", None)
        with self.assertRaisesRegex(build.BuildError, "placeholder"):
            self.assemble(entries=e)

    def test_data_bytes_need_a_recorded_approval(self):
        e = copy.deepcopy(self.entries)
        for x in e:
            if x["impl"] == "data":
                self.assertIsNotNone(x["bytes"], x["name"])
                x.pop("approved", None)
        with self.assertRaisesRegex(build.BuildError, "no recorded approval"):
            self.assemble(entries=e)

    def test_totals_entries_need_a_recorded_approval(self):
        e = copy.deepcopy(self.entries)
        ts = [x for x in e if x["impl"] == "totals"]
        self.assertEqual(len(ts), 3)
        ts[1].pop("approved")
        with self.assertRaisesRegex(build.BuildError, "totals entry .* no recorded approval"):
            self.assemble(entries=e)

    def test_entry_inside_a_region_is_refused(self):
        t = copy.deepcopy(self.target)
        t["regions"][0]["end"] = "E001"
        with self.assertRaisesRegex(build.BuildError, "inside region"):
            self.assemble(target=t)


@unittest.skipUnless(have_merlin(), "merlin32 not installed")

class TestNoCross(unittest.TestCase):
    """check_nocross on rows made by hand: the cycle is lost when the target
    is on another page than the instruction after the branch."""

    @staticmethod
    def row(addr, obj):
        return build.listing_mod.Row(1, "t.s", 1, "Code", len(obj), addr, obj, None, "BNE", "")

    def errs(self, *rows):
        return build.check_nocross(list(rows), {"A": 0xC4F0, "B": 0xC510}, [("t.s:1", "A", "B")])

    def test_back_across_a_page_is_refused(self):
        self.assertTrue(self.errs(self.row(0xC4FE, [0xD0, 0xF0])))       # next $C500, to $C4F0

    def test_forward_across_a_page_is_refused(self):
        self.assertTrue(self.errs(self.row(0xC4FC, [0xD0, 0x02])))       # next $C4FE, to $C500

    def test_bra_counts_too(self):
        self.assertTrue(self.errs(self.row(0xC4FC, [0x80, 0x02])))

    def test_a_branch_ending_the_page_to_the_next_is_not_a_crossing(self):
        self.assertEqual(self.errs(self.row(0xC4FE, [0xD0, 0x00])), [])  # next and target both $C500

    def test_within_a_page_and_outside_the_range_pass(self):
        self.assertEqual(self.errs(self.row(0xC4F2, [0xD0, 0xFC]), self.row(0xC520, [0xD0, 0x80])), [])

    def test_the_end_label_is_not_inside(self):
        self.assertEqual(self.errs(self.row(0xC510, [0xD0, 0xEE])), [])  # at B: outside

    def test_labels_missing_or_out_of_order_are_refused(self):
        r = build.check_nocross([], {"A": 0xC510, "B": 0xC4F0}, [("t.s:1", "A", "B"), ("t.s:2", "A", "C")])
        self.assertEqual(len(r), 2)
        self.assertTrue(all("needs two global labels" in e for e in r), r)


class TestTotals(unittest.TestCase):
    """apply_totals(): the last step, three unused bytes that give a range
    the totals a title tests (basic.corpus.026)."""

    def entries(self, addrs=("FB3F", "FC65", "FF39"), sums=("3E", "3E", "3E")):
        return [{"name": f"TOTALS_{a}", "addr": a, "impl": "totals", "approved": {"by": "owner"},
                 "totals": {"range": "F800-FFFF", "sum": s, "xor": "36"}} for a, s in zip(addrs, sums)]

    def image(self) -> bytes:
        img = bytearray((i * 29 + 7) & 0xFF for i in range(0x4000))
        for a in (0xFB3F, 0xFC65, 0xFF39):
            img[a - 0xC000] = 0
        return bytes(img)

    def test_the_range_gets_its_totals_from_those_bytes_only(self):
        img = self.image()
        out = build.apply_totals(img, 0xC000, self.entries())
        self.assertEqual(build.range_totals(out, 0xC000, 0xF800, 0x10000), (0x3E, 0x36))
        self.assertEqual([i + 0xC000 for i in range(len(img)) if img[i] != out[i]
                          and i + 0xC000 not in (0xFB3F, 0xFC65, 0xFF39)], [])
        self.assertEqual(build.apply_totals(img, 0xC000, []), img, "no totals entries: unchanged")

    def test_entries_that_disagree_or_are_not_three_are_refused(self):
        img = self.image()
        with self.assertRaisesRegex(build.BuildError, "disagree"):
            build.apply_totals(img, 0xC000, self.entries(sums=("3E", "3E", "3F")))
        with self.assertRaisesRegex(build.BuildError, "three are needed"):
            build.apply_totals(img, 0xC000, self.entries(addrs=("FB3F", "FC65"), sums=("3E", "3E")))

    def test_a_byte_already_used_or_out_of_reach_totals_are_refused(self):
        img = bytearray(self.image())
        img[0xFC65 - 0xC000] = 0x4C
        with self.assertRaisesRegex(build.BuildError, "not \\$00"):
            build.apply_totals(bytes(img), 0xC000, self.entries())
        with self.assertRaisesRegex(build.BuildError, "cannot total"):           # low bits disagree
            build.apply_totals(self.image(), 0xC000, self.entries(sums=("3F", "3F", "3F")))
        img = bytearray(self.image())
        img[0xF7FF - 0xC000] = 0
        with self.assertRaisesRegex(build.BuildError, "inside the range"):
            build.apply_totals(bytes(img), 0xC000, self.entries(addrs=("F7FF", "FC65", "FF39")))


class TestNotice(unittest.TestCase):
    def test_notice_is_checked(self):
        self.assertIn("Microsoft", build.notice_text())
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "NOTICE"
            with self.assertRaises(build.BuildError):
                build.notice_text(f)                                   # missing
            f.write_text((build.REPO / "NOTICE").read_text().replace("Microsoft Corporation", "X"))
            with self.assertRaises(build.BuildError):
                build.notice_text(f)                                   # Microsoft's line gone

    def test_dist_carries_the_notice(self):
        dist = build.REPO / "dist"
        self.assertEqual((dist / "NOTICE").read_text(), (build.REPO / "NOTICE").read_text())
        self.assertIn("  NOTICE\n", (dist / "SHA256SUMS").read_text())


class TestPlacement(unittest.TestCase):
    """The packers on their own: pure functions of sizes and gaps."""

    def units(self, *sizes, pack=0):
        return [build.Unit(f"U{i}", "m.s", Path(f"u{i}.s"), size, pack) for i, size in enumerate(sizes)]

    def test_source_order_keeps_neighbours_together_and_steps_over_an_entry(self):
        # gap $E006-$E10B (262 bytes) then $E10F-$E2F1: a 200-byte unit, then
        # one of 100 that no longer fits before the entry at $E10C.
        placed = build.pack_in_order(self.units(200, 100, 50), [(0xE006, 0xE10B), (0xE10F, 0xE2F1)])
        self.assertEqual({a: [u.name for u in us] for a, us in placed.items()},
                         {0xE006: ["U0"], 0xE10F: ["U1", "U2"]})

    def test_source_order_never_goes_back_to_an_earlier_gap(self):
        # U2 (10 bytes) would fit in the first gap's tail, but must follow U1.
        placed = build.pack_in_order(self.units(90, 50, 10), [(0, 99), (200, 299)])
        self.assertEqual({a: [u.name for u in us] for a, us in placed.items()}, {0: ["U0"], 200: ["U1", "U2"]})

    def test_size_order_fills_small_gaps_first_when_best_fit_strands_a_unit(self):
        # Best fit puts 6 in the 10 (4 left) and the 5s in the 11 (6, 1 left):
        # the last 5 is stranded.  Filling the 10 first: 5+5, then 6+5.
        placed = build.pack(self.units(6, 5, 5, 5), [(0, 9), (100, 110)])
        self.assertEqual({a: [u.name for u in us] for a, us in placed.items()},
                         {0: ["U1", "U2"], 100: ["U0", "U3"]})

    def test_size_order_searches_when_filling_strands_a_unit_too(self):
        # 20 bytes into 6, 7, 8.  Best fit: 5 in the 6, 5 in the 7, 4 in the 8,
        # then 3 in the 8 and the last 3 stranded.  Filling the 6 first takes
        # 3+3 and the 7 then holds only one 5.  The search finds 5 | 4+3 | 5+3.
        units, gaps = self.units(5, 5, 4, 3, 3), [(0, 5), (100, 106), (200, 207)]
        self.assertIsNone(build.pack_fill(units, gaps))
        for search in (build.pack_search, build.pack):
            placed = search(units, gaps)
            self.assertEqual(sorted(sum(u.size for u in us) for us in placed.values()), [5, 7, 8])

    def test_size_order_refuses_room_that_only_adds_up(self):
        # 20 bytes into two gaps of 10, but no two of 7, 7, 6 share one.
        with self.assertRaisesRegex(build.BuildError, "fits no gap"):
            build.pack(self.units(7, 7, 6), [(0, 9), (100, 109)])

    def test_size_order_search_gives_up_after_its_step_limit(self):
        with mock.patch.object(build, "PACK_SEARCH_STEPS", 3), mock.patch.object(build, "PACK_TIER_STEPS", 0), \
                mock.patch.object(build, "PACK_BIN_STEPS", 0):
            with self.assertRaisesRegex(build.BuildError, "fits no gap"):
                build.pack(self.units(5, 5, 4, 3, 3), [(0, 5), (100, 106), (200, 207)])

    # Pack 1 on 2026-12-13, when six entries were added: the gaps between
    # its pinned units and fixed entries in address order, and its other
    # units, largest first.  57 bytes to spare.
    P1_GAPS = [915, 8, 125, 46, 3, 11, 174, 2, 301, 57, 7, 35, 13, 29, 146, 5, 11, 33, 4, 55, 26, 63, 2, 100,
               120, 26, 248, 4, 1, 193, 148, 182, 28, 12, 35, 2, 51, 1, 53, 31, 20, 18, 279, 26, 24, 203, 173,
               123, 9, 11, 266, 6, 60, 13, 60, 217, 130, 13, 79, 134, 1, 43, 3, 135, 19]
    P1_UNITS = [481, 400, 286, 246, 240, 206, 199, 178, 164, 144, 144, 128, 110, 104, 104, 101, 98, 78, 73, 67,
                66, 64, 64, 61, 59, 59, 59, 57, 55, 55, 51, 50, 50, 49, 45, 43, 41, 36, 34, 32, 30, 29, 28, 28,
                28, 25, 25, 25, 24, 24, 24, 24, 23, 22, 20, 20, 19, 18, 17, 17, 17, 17, 16, 16, 15, 15, 14, 13,
                13, 13, 11, 11, 10, 9, 9, 9, 8, 8, 7, 7, 7, 6, 5, 4, 3, 0]

    def p1(self):
        gaps = [(0x1000 * i, 0x1000 * i + size - 1) for i, size in enumerate(self.P1_GAPS)]
        return self.units(*self.P1_UNITS), gaps

    def assert_packed(self, placed, units, gaps):
        self.assertEqual(sorted(u.name for us in placed.values() for u in us), sorted(u.name for u in units))
        room = {lo: hi - lo + 1 for lo, hi in gaps}
        for lo, us in placed.items():
            self.assertLessEqual(sum(u.size for u in us), room[lo], f"gap ${lo:04X}")

    def test_size_order_searches_the_large_units_and_fills_the_rest(self):
        # Filling strands the 206-byte unit, and the search over all 85 in
        # order does not get there (24 s for its two million steps; 20,000
        # here).  The tiers do, in a few dozen fills.
        units, gaps = self.p1()
        self.assertIsNone(build.pack_fill(units, gaps))
        with mock.patch.object(build, "PACK_SEARCH_STEPS", 20_000):
            self.assertIsNone(build.pack_search(units, gaps))
            with mock.patch.object(build, "PACK_TIER_STEPS", 0), mock.patch.object(build, "PACK_BIN_STEPS", 0):
                with self.assertRaisesRegex(build.BuildError, "fits no gap"):
                    build.pack(units, gaps)
            placed = build.pack(units, gaps)
            self.assertEqual(placed, build.pack(units, gaps), "and the same each time")
        self.assert_packed(placed, units, gaps)

    def test_tiers_stop_at_their_budget(self):
        units, gaps = self.p1()
        with mock.patch.object(build, "PACK_TIER_FILLS", 3):
            self.assertIsNone(build.pack_tiers(units, gaps))
        with mock.patch.object(build, "PACK_TIER_STEPS", 5):
            self.assertIsNone(build.pack_tiers(units, gaps))

    def test_tiers_need_room_that_is_there(self):
        # 28 bytes into 10, 10 and 8, but only one 7 has a 3 to fill its 10
        self.assertIsNone(build.pack_tiers(self.units(7, 7, 7, 3, 2, 2), [(0, 9), (100, 109), (200, 207)]))
        units, gaps = self.units(7, 6, 5, 4, 3, 3), [(0, 9), (100, 109), (200, 207)]
        self.assert_packed(build.pack_tiers(units, gaps), units, gaps)

    def test_a_unit_of_no_bytes_is_placed_by_every_fallback(self):
        # (an EQU-only unit; filling once left it over, as it adds to no sum)
        units, gaps = self.units(5, 5, 4, 3, 3, 0), [(0, 5), (100, 106), (200, 207)]
        for fallback in (build.pack_tiers, build.pack_bins, build.pack_search, build.pack):
            with self.subTest(fallback=fallback.__name__):
                self.assert_packed(fallback(units, gaps), units, gaps)
        units, gaps = self.units(6, 5, 5, 5, 0), [(0, 9), (100, 110)]
        self.assert_packed(build.pack_fill(units, gaps), units, gaps)

    # Pack 0 on 2026-12-18, when the mini-assembler's unit lost two bytes:
    # its gaps in address order and its units, largest first.  32 bytes to
    # spare, 19 of them in gaps of 1 and 2 that no unit fits.
    P0_GAPS = [2, 12, 2, 155, 262, 67, 48, 1, 11, 2, 1, 2, 27, 29, 12, 4, 20, 19, 7, 5, 50, 5, 30, 21, 16, 12,
               12, 28, 2, 9, 14, 41, 28, 11, 7, 52]
    P0_UNITS = [75, 61, 56, 52, 51, 47, 46, 41, 40, 37, 37, 31, 30, 27, 27, 27, 22, 22, 20, 19, 19, 17, 17, 15,
                14, 14, 13, 13, 11, 11, 11, 11, 10, 9, 8, 7, 6, 5, 5, 5, 5]

    def p0(self):
        gaps = [(0x1000 * i, 0x1000 * i + size - 1) for i, size in enumerate(self.P0_GAPS)]
        return self.units(*self.P0_UNITS), gaps

    def test_size_order_fills_the_gaps_again_going_back_over_its_choices(self):
        # Filling strands a unit, the tiers spend their budget, and the
        # search over all 41 its own (13 s for two million steps; 20,000
        # here).  pack_bins packs it at once.
        units, gaps = self.p0()
        self.assertIsNone(build.pack_fill(units, gaps))
        self.assertIsNone(build.pack_tiers(units, gaps))
        with mock.patch.object(build, "PACK_SEARCH_STEPS", 20_000):
            self.assertIsNone(build.pack_search(units, gaps))
            with mock.patch.object(build, "PACK_BIN_STEPS", 0):
                with self.assertRaisesRegex(build.BuildError, "fits no gap"):
                    build.pack(units, gaps)
            placed = build.pack(units, gaps)
            self.assertEqual(placed, build.pack(units, gaps), "and the same each time")
        self.assert_packed(placed, units, gaps)
        self.assert_packed(build.pack_bins(units, gaps), units, gaps)

    def test_bins_stop_at_their_budget(self):
        units, gaps = self.p0()
        with mock.patch.object(build, "PACK_BIN_STEPS", 40):
            self.assertIsNone(build.pack_bins(units, gaps))

    def test_bins_need_room_that_is_there(self):
        # 20 bytes into two gaps of 10, but no two of 7, 7, 6 share one
        self.assertIsNone(build.pack_bins(self.units(7, 7, 6), [(0, 9), (100, 109)]))
        # 28 bytes into 10, 10 and 8, but only one 7 has a 3 to fill its 10
        self.assertIsNone(build.pack_bins(self.units(7, 7, 7, 3, 2, 2), [(0, 9), (100, 109), (200, 207)]))
        # more bytes than room
        self.assertIsNone(build.pack_bins(self.units(7, 6), [(0, 9), (100, 101)]))
        # 20 bytes into 6, 7, 8: pack_fill gives the 6 its fullest set, 3+3,
        # and stops with a unit over; here the 6 gets a 5 instead
        units, gaps = self.units(5, 5, 4, 3, 3), [(0, 5), (100, 106), (200, 207)]
        self.assertIsNone(build.pack_fill(units, gaps))
        placed = build.pack_bins(units, gaps)
        self.assert_packed(placed, units, gaps)
        self.assertEqual({lo: [u.size for u in us] for lo, us in placed.items()}, {0: [5], 100: [4, 3], 200: [5, 3]})

    def test_source_order_overflow_is_refused(self):
        with self.assertRaisesRegex(build.BuildError, "fits no gap"):
            build.pack_in_order(self.units(60, 60), [(0, 99)])

    def looped(self, size, start, end):
        u = build.Unit("L", "m.s", Path("l.s"), size, 0, labels={"A": start, "B": end})
        u.samepage = [("A", "B")]
        return u

    def test_a_samepage_pair_is_kept_on_one_page_by_reordering_its_gap(self):
        # At $00F0 after a 10-byte unit the loop's pair (+2, +10) is at
        # $00FC-$0104: two pages.  The first place that keeps it on one is
        # the gap's start: $00F2-$00FA.
        a, b = self.units(10, 20)
        lp = self.looped(12, 2, 10)
        got = build.keep_pages({0xF0: [a, lp, b]})
        self.assertEqual([u.name for u in got[0xF0]], ["L", "U0", "U1"])
        self.assertEqual(build.page_faults(0xF0, got[0xF0]), [])
        self.assertEqual(build.page_faults(0xF0, [a, lp, b]), ["A-B at $00FC-$0104 (m.s)"])

    def test_a_samepage_pair_no_order_can_keep_is_refused(self):
        # alone in its gap, at $00FA: the pair at $00FC-$0104, nowhere else to go
        with self.assertRaisesRegex(build.BuildError, "keeps on one page"):
            build.keep_pages({0xFA: [self.looped(12, 2, 10)]})

    def test_a_samepage_label_must_be_the_units_own(self):
        u = self.looped(12, 2, 10)
        u.samepage = [("A", "C")]
        with self.assertRaisesRegex(build.BuildError, "names C"):
            build.keep_pages({0xF0: [u]})

    def test_spans_are_filled_in_the_order_given(self):
        target = {"regions": [], "pack": [{"order": "source", "modules": [],
                                           "spans": [{"start": "E000", "end": "E0FF"}, {"start": "D000", "end": "D0FF"}]}]}
        placed = build.place_packs(target, self.units(200, 200), set())
        self.assertEqual(sorted(placed), [0xD000, 0xE000])
        self.assertEqual(placed[0xE000][0].name, "U0")

    def test_a_later_pack_uses_what_the_earlier_left(self):
        target = {"regions": [], "pack": [
            {"order": "source", "modules": [], "spans": [{"start": "D000", "end": "D0FF"}]},
            {"order": "source", "modules": [], "spans": [{"start": "D000", "end": "D0FF"}]}]}
        us = self.units(100) + self.units(50, pack=1)
        placed = build.place_packs(target, us, set())
        self.assertEqual(sorted(placed), [0xD000, 0xD064])

    def test_a_span_over_a_region_is_refused(self):
        target = {"regions": [{"name": "c8", "start": "C800", "end": "CFFE"}],
                  "pack": [{"modules": [], "spans": [{"start": "CF00", "end": "D0FF"}]}]}
        with self.assertRaisesRegex(build.BuildError, "overlaps region c8"):
            build.place_packs(target, [], set())

    def test_unknown_order_is_refused(self):
        target = {"regions": [], "pack": [{"order": "random", "modules": [], "spans": []}]}
        with self.assertRaisesRegex(build.BuildError, "unknown order"):
            build.place_packs(target, [], set())

class TestAt(unittest.TestCase):
    """`*@at $ADDR`: a unit at a fixed address that is not an entry (pin_at)."""

    TARGET = {"regions": [], "pack": [{"modules": [], "spans": [{"start": "E000", "end": "E0FF"}]}]}

    def unit(self, at, size=10):
        u = build.Unit("PACK_M_0", "m.s", Path("m_0.s"), size, 0, first="LOOP")
        u.at = at
        return u

    def test_a_unit_goes_to_its_address(self):
        u, occ = self.unit(0xE09A), {0xE000}
        self.assertEqual(build.pin_at(self.TARGET, [u], occ), {0xE09A: [u]})
        self.assertEqual((u.pinned, occ), ("*@at", {0xE000} | set(range(0xE09A, 0xE0A4))))
        # and the packer leaves it out
        self.assertEqual(build.place_packs(self.TARGET, [x for x in [u] if not x.pinned], occ), {})

    def test_an_address_over_taken_bytes_is_refused(self):
        with self.assertRaisesRegex(build.BuildError, r"overlaps \$E0A0, which is taken"):
            build.pin_at(self.TARGET, [self.unit(0xE09A)], {0xE0A0})

    def test_an_address_outside_the_packs_spans_is_refused(self):
        with self.assertRaisesRegex(build.BuildError, "outside its pack's spans"):
            build.pin_at(self.TARGET, [self.unit(0xE0F8)], set())

    def test_a_unit_that_did_not_land_there_is_reported(self):
        u = self.unit(0xE09A)
        self.assertEqual(build.check_units([], {"PACK_M_0": 0xE09A}, [u]), [])
        self.assertEqual(build.check_units([], {"PACK_M_0": 0xE09B}, [u]),
                         ["m.s: unit PACK_M_0 is at $E09B, not its `*@at` $E09A"])

    def test_the_directive_is_read_and_checked(self):
        with tempfile.TemporaryDirectory() as d:
            mod = Path(d) / "m.s"
            target = {"pack": [{"modules": [str(mod)], "spans": [{"start": "E000", "end": "E0FF"}]}]}
            mod.write_text("*@unit\n*@at $E09A\nLOOP        RTS\n")
            self.assertEqual([u.at for u in build.split_units(target, Path(d) / "asm")], [0xE09A])
            mod.write_text("*@unit\n*@at E09A\nLOOP        RTS\n")
            with self.assertRaisesRegex(build.BuildError, r"one `\*@at \$ADDR`"):
                build.split_units(target, Path(d) / "asm")

    def test_the_vline_loop_is_where_f830s_byte_sends_it(self):
        # $F830 is VLINE's offset and ADC abs; from $F833 CLRSCR's bytes read
        # as a jump to F830X, which clears $07F8 (basic.corpus.035 answer 6)
        syms = json.loads((REPO / "dist/openii.sym.json").read_text())["symbols"]
        image = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        at = lambda a, n: image[a - 0xC000:a - 0xC000 + n]
        self.assertEqual(syms["VLLOOP"], "F89E")
        self.assertEqual(at(0xF82F, 2), bytes([0x90, 0x6D]))
        self.assertEqual(at(0xF833, 3), bytes([0x4C, 0xFA, 0xF9]))
        self.assertEqual(syms["F830X"], "F9FA")
        self.assertEqual(at(0xF9FA, 3), bytes([0x9C, 0xF8, 0x07]), "STZ $07F8")


class TestPinning(unittest.TestCase):
    """pin_units: a jump entry's target unit placed so the target is on the entry."""

    TARGET = {"regions": [], "pack": [{"modules": [], "spans": [{"start": "E000", "end": "E0FF"}]}]}

    def unit(self, first, size, labels=None):
        return build.Unit("PACK_M_0", "m.s", Path("m_0.s"), size, 0, first=first, labels=labels)

    def entry(self, addr="E010", target="ROUTINE", name="E"):
        return {"name": name, "addr": addr, "impl": "jump", "target": target}

    def jmps(self, *addrs):
        return {a + k for a in addrs for k in range(3)}

    def test_a_unit_that_fits_replaces_the_jump(self):
        u, occ = self.unit("ROUTINE", 10), {0xE010, 0xE011, 0xE012, 0xE020}
        pinned = build.pin_units(self.TARGET, [self.entry()], [u], occ)
        self.assertEqual(pinned, {"E": u})
        self.assertEqual(u.pinned, "E")
        self.assertEqual(occ, set(range(0xE010, 0xE01A)) | {0xE020})

    def test_a_unit_running_into_occupied_bytes_keeps_the_jump(self):
        u, occ = self.unit("ROUTINE", 17), {0xE010, 0xE011, 0xE012, 0xE020}
        self.assertEqual(build.pin_units(self.TARGET, [self.entry()], [u], occ), {})
        self.assertEqual((u.pinned, occ), ("", {0xE010, 0xE011, 0xE012, 0xE020}))

    def test_a_unit_outside_its_packs_spans_keeps_the_jump(self):
        u = self.unit("ROUTINE", 10)
        self.assertEqual(build.pin_units(self.TARGET, [self.entry("E0F8")], [u], set()), {})

    def test_a_target_inside_a_unit_puts_the_unit_before_the_entry(self):
        u, occ = self.unit("BEFORE", 10, {"BEFORE": 0, "ROUTINE": 4}), self.jmps(0xE010)
        self.assertEqual(build.pin_units(self.TARGET, [self.entry()], [u], occ), {"E": u})
        self.assertEqual((u.base, occ), (0xE00C, set(range(0xE00C, 0xE016))))

    def test_a_target_inside_a_unit_without_room_before_keeps_the_jump(self):
        u, occ = self.unit("BEFORE", 10, {"BEFORE": 0, "ROUTINE": 4}), self.jmps(0xE010) | {0xE00D}
        self.assertEqual(build.pin_units(self.TARGET, [self.entry()], [u], occ), {})
        self.assertEqual(u.pinned, "")

    def test_a_label_not_measured_keeps_the_jump(self):
        u = self.unit("BEFORE", 10, {"BEFORE": 0})
        self.assertEqual(build.pin_units(self.TARGET, [self.entry()], [u], self.jmps(0xE010)), {})

    def test_an_entry_its_target_lands_on_needs_no_jump(self):
        u = self.unit("ROUTINE", 12, {"ROUTINE": 0, "LATER": 6})
        occ = self.jmps(0xE010, 0xE016)
        es = [self.entry(), self.entry("E016", "LATER", "F")]
        self.assertEqual(build.pin_units(self.TARGET, es, [u], occ), {"E": u, "F": u})
        self.assertEqual((u.covers, occ), (["E", "F"], set(range(0xE010, 0xE01C))))

    def test_a_covered_entry_without_room_for_a_jump_frees_nothing(self):
        # F is one byte before G: pass 1 gave it no JMP, so pinning must not
        # take G's JMP out of the occupied bytes
        u = self.unit("ROUTINE", 7, {"ROUTINE": 0, "LAST": 6})
        es = [self.entry(), self.entry("E016", "LAST", "F"), self.entry("E017", "ELSEWHERE", "G")]
        occ = self.jmps(0xE010, 0xE017)
        self.assertEqual(build.pin_units(self.TARGET, es, [u], occ), {"E": u, "F": u})
        self.assertEqual(occ, set(range(0xE010, 0xE017)) | self.jmps(0xE017))

    def test_an_entry_whose_jump_the_unit_would_cover_wrongly_stops_it(self):
        u = self.unit("ROUTINE", 12, {"ROUTINE": 0, "LATER": 6})
        es = [self.entry(), self.entry("E017", "LATER", "F")]      # LATER would be at $E016
        self.assertEqual(build.pin_units(self.TARGET, es, [u], self.jmps(0xE010, 0xE017)), {})

    def test_a_jump_entry_neither_jmp_nor_its_target_is_refused(self):
        syms = json.loads((REPO / "dist/openii.sym.json").read_text())["symbols"]
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        image = bytearray((REPO / "dist/openii-iie-enhanced.rom").read_bytes())
        entries = json.loads((REPO / "abi/entries.json").read_text())["entries"]
        rows = build.listing_mod.parse((REPO / "build/asm/openii.bin_Output.txt").read_text(errors="replace"))
        s = build.pin_symbols(build.listing_mod.symbols(rows), [], entries)
        for e in entries:
            if e["name"] in syms:
                s[e["name"]] = int(syms[e["name"]], 16)
        self.assertEqual([x for x in build.check_image(bytes(image), rows, s, target, entries) if "jump entry" in x], [])
        s["FMULT"] += 1                                  # BAS_E97F is placed `FMULT`
        self.assertIn("jump entry BAS_E97F $E97F is neither JMP FMULT nor that routine",
                      build.check_image(bytes(image), rows, s, target, entries))
        s["FMULT"] -= 1
        image[0xEA39 - 0xC000] ^= 0xFF                   # neither: wrong bytes where JMP would be
        s["MUL10"] = 0xD000
        self.assertIn("jump entry BAS_EA39 $EA39 is neither JMP MUL10 nor that routine",
                      build.check_image(bytes(image), rows, s, target, entries))

    def test_the_built_image_starts_a_routine_at_its_entry(self):
        syms = json.loads((REPO / "dist/openii.sym.json").read_text())["symbols"]
        self.assertEqual(syms["MOVFM"], "EAF9")      # BAS_EAF9: MOVFM placed there


class TestReproducible(unittest.TestCase):
    def test_two_builds_are_identical(self):
        outs = []
        for _ in range(2):
            d = Path(tempfile.mkdtemp(prefix="openii-repro-"))
            try:
                build.build(REPO / "targets/iie-enhanced.json", d / "dist", d / "asm")
                outs.append({p.name: p.read_bytes() for p in (d / "dist").iterdir()})
            finally:
                shutil.rmtree(d)
        self.assertEqual(outs[0].keys(), outs[1].keys())
        for k in outs[0]:
            self.assertEqual(outs[0][k], outs[1][k], f"{k} differs between two builds")

    def test_dist_matches_a_fresh_build(self):
        dist = REPO / "dist/openii-iie-enhanced.rom"
        if not dist.exists():
            self.skipTest("no dist/ yet")
        d = Path(tempfile.mkdtemp(prefix="openii-fresh-"))
        try:
            build.build(REPO / "targets/iie-enhanced.json", d / "dist", d / "asm")
            self.assertEqual((d / "dist/openii-iie-enhanced.rom").read_bytes(), dist.read_bytes(),
                             "dist/ is stale: run tools/build.py")
        finally:
            shutil.rmtree(d)


class TestMemoryLayoutDoc(unittest.TestCase):
    """docs/memory-layout.md is written by tools/layout.py from the build:
    the committed file must be what the tool writes now."""

    def setUp(self):
        from tools import layout
        self.layout = layout
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.target = build.load_json(build.REPO / "targets/iie-enhanced.json")
        e = build.load_json(build.REPO / "abi/entries.json")
        self.entries = e.get("entries", e) if isinstance(e, dict) else e

    def test_committed_layout_is_current(self):
        self.assertEqual(self.layout.DOC.read_text(), self.layout.current(self.tmp / "asm"),
                         "docs/memory-layout.md is stale: python3 tools/layout.py")

    def test_a_moved_module_makes_it_stale(self):
        t = copy.deepcopy(self.target)
        regs = {r["name"]: r for r in t["regions"]}
        regs["c1"]["modules"].remove("src/monitor/search.s")
        regs["c1"]["modules"].insert(0, "src/monitor/search.s")
        text = self.layout.render(t, self.entries, self.tmp / "asm")
        self.assertNotEqual(text, self.layout.DOC.read_text())
        c1 = text[text.index("### `c1`"):text.index("### `c3`")]
        self.assertIn("| `src/monitor/search.s` | $C100", c1)


if __name__ == "__main__":
    unittest.main()
