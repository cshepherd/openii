"""M2 harness pieces: corpus manifest/classification, disposable media, the
generated test disk, and the boot-card stand-in.  Each guard is shown to fire."""

import copy
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from harness import bootdisk, mame
from harness.machine import Machine, WAITING_FOR_KEY
from tools import bytesweep, corpus, smoke, totalsweep

REPO = Path(__file__).resolve().parents[2]
DISK_SCN = json.loads((REPO / "tests/smoke/disk_boot.json").read_text())
SECTORS = [0x0, 0xE, 0xD, 0xC, 0xB, 0xA, 0x9, 0x8, 0x7, 0x6, 0x5, 0x4, 0x3, 0x2, 0x1, 0xF]


def dos33_image(boot: bool = True) -> bytearray:
    d = bytearray(143360)
    d[0] = 0x01 if boot else 0x00
    vtoc = (17 * 16) * 256
    d[vtoc + 1], d[vtoc + 0x27], d[vtoc + 0x34], d[vtoc + 0x35] = 17, 122, 35, 16
    return d


def prodos_image(files: list[tuple[str, int]], dos_order: bool) -> bytearray:
    blk = bytearray(512)
    blk[4] = 0xF0 | 4
    blk[5:9] = b"TEST"
    blk[0x23], blk[0x24] = 0x27, 0x0D
    for i, (name, ftype) in enumerate(files, start=1):
        o = 4 + i * 0x27
        blk[o] = 0x10 | len(name)
        blk[o + 1:o + 1 + len(name)] = name.encode()
        blk[o + 0x10] = ftype
    d = bytearray(143360)
    d[0] = 0x01
    if dos_order:
        a, b = corpus._BLOCK_SECTORS[2]
        d[a * 256:(a + 1) * 256], d[b * 256:(b + 1) * 256] = blk[:256], blk[256:]
    else:
        d[1024:1536] = blk
    return d


class TestClassify(unittest.TestCase):
    def test_dos33(self):
        i = corpus.classify(Path("x.dsk"), bytes(dos33_image()))
        self.assertEqual((i["fs"], i["media"], i["bootable"], i["runnable"]), ("dos33", "5.25", True, True))

    def test_prodos_boot_disk_and_data_disk(self):
        for order, ext in ((True, ".dsk"), (False, ".po")):
            boot = corpus.classify(Path("b" + ext), bytes(prodos_image([("PRODOS", 0xFF)], order)))
            self.assertEqual((boot["fs"], boot["volume"], boot["bootable"]), ("prodos", "/TEST", True), ext)
            data = corpus.classify(Path("d" + ext), bytes(prodos_image([("PIC", 0x06)], order)))
            self.assertIs(data["bootable"], False)
            self.assertIn("data disk", data["why"])

    def test_misordered_image_is_not_runnable(self):
        i = corpus.classify(Path("x.dsk"), bytes(prodos_image([("PRODOS", 0xFF)], dos_order=False)))
        self.assertFalse(i["runnable"])
        self.assertIn("sector order", i["why"])

    def test_800k_needs_another_controller(self):
        i = corpus.classify(Path("x.po"), bytes(819200))
        self.assertEqual(i["media"], "3.5")
        self.assertFalse(i["runnable"])

    def test_report_separates_failures_the_reference_shares(self):
        ref = {"aaaaaaaaaaaaaaaa": {"title": "A", "reference": "same"},
               "bbbbbbbbbbbbbbbb": {"title": "B", "reference": "further"}}
        rs = [{"sha256": "a" * 64, "title": "A", "outcome": "BREAK", "where": "0803"},
              {"sha256": "b" * 64, "title": "B", "outcome": "BREAK", "where": "4002"},
              {"sha256": "c" * 64, "title": "C", "outcome": "NO_BOOT", "where": ""},
              {"sha256": "d" * 64, "title": "D", "outcome": "RUNNING", "where": "HELLO"},
              {"sha256": "e" * 64, "title": "E", "outcome": "RUNNING", "where": "?SYNTAX ERROR"}]
        last = corpus.report(rs, ref)[-1]
        self.assertIn("4 failing", last)
        self.assertIn("1 fail the same way on the reference", last)
        self.assertIn("1 where the reference gets further", last)
        self.assertIn("2 not compared", last)

    def test_nibble_image_must_be_35_tracks(self):
        self.assertTrue(corpus.classify(Path("x.nib"), bytes(232960))["runnable"])
        for n in (196608, 366080):
            i = corpus.classify(Path("x.nib"), bytes(n))
            self.assertFalse(i["runnable"], n)
            self.assertIn("6656", i["why"])

    def test_scan_dedupes_by_hash(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "a.dsk").write_bytes(dos33_image())
            (d / "b.dsk").write_bytes(dos33_image())
            (d / "._a.dsk").write_bytes(b"\0" * 4096)          # AppleDouble sidecar
            man = corpus.scan([d])
            self.assertEqual(man["counts"]["images"], 1)
            self.assertEqual(man["counts"]["duplicate_files"], 1)
        finally:
            shutil.rmtree(d)



class TestArchives(unittest.TestCase):
    """Images inside .gz and .zip are scanned and run unpacked; nothing but
    disk images is read from an archive, and the archive is never written."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d)

    def test_gzip_and_zip_images_are_found_and_deduped(self):
        import gzip, zipfile
        img = bytes(dos33_image())
        (self.d / "Game One.dsk.gz").write_bytes(gzip.compress(img))
        with zipfile.ZipFile(self.d / "pack.zip", "w") as z:
            z.writestr("disks/Game Two.do", bytes(dos33_image(boot=False)))
            z.writestr("disks/copy.dsk", img)                 # same bytes as the .gz
            z.writestr("src/notes.asm", "never read")
        (self.d / "set.shk").write_bytes(b"NuFile")
        man = corpus.scan([self.d])
        self.assertEqual(man["counts"]["images"], 2)
        self.assertEqual(man["counts"]["duplicate_files"], 1)
        self.assertEqual(man["counts"]["skipped"], {"ShrinkIt archive (not read)": 1})
        by = {i["title"]: i for i in man["images"]}
        self.assertEqual(set(by), {"Game One", "Game Two"})
        self.assertEqual(by["Game One"]["packed"], "gz")
        self.assertEqual((by["Game Two"]["packed"], by["Game Two"]["member"]), ("zip", "disks/Game Two.do"))
        for i in man["images"]:
            self.assertEqual(corpus.hashlib.sha256(corpus.image_bytes(i)).hexdigest(), i["sha256"])

    def test_only_disk_names_are_opened(self):
        import zipfile
        opened = []
        real = zipfile.ZipFile.read
        with zipfile.ZipFile(self.d / "a.zip", "w") as z:
            z.writestr("x.asm", "source")
            z.writestr("readme.txt", "text")
            z.writestr("y.dsk", bytes(dos33_image()))
        def spy(zf, m, *a, **k):
            opened.append(m.filename if hasattr(m, "filename") else m)
            return real(zf, m, *a, **k)
        from unittest import mock
        with mock.patch.object(zipfile.ZipFile, "read", spy):
            corpus.scan([self.d])
        self.assertEqual(opened, ["y.dsk"])

    def test_a_gz_name_is_read_by_its_first_bytes(self):
        import zipfile
        img = bytes(dos33_image())
        (self.d / "raw.dsk.gz").write_bytes(img)                   # the image itself
        with zipfile.ZipFile(self.d / "inzip.dsk.gz", "w") as z:   # a zip
            z.writestr("Other.dsk", bytes(dos33_image(boot=False)))
        (self.d / ".AppleDouble").mkdir()
        (self.d / ".AppleDouble" / "raw.dsk.gz").write_bytes(b"\x00\x05\x16\x07" + bytes(60))
        man = corpus.scan([self.d])
        self.assertEqual(man["counts"]["skipped"], {})
        by = {i["title"]: i for i in man["images"]}
        self.assertEqual((by["raw"]["packed"], by["Other"]["packed"]), ("renamed", "zip"))
        self.assertEqual(corpus.image_bytes(by["raw"]), img)

    def test_a_broken_archive_is_counted_not_fatal(self):
        (self.d / "bad.zip").write_bytes(b"PK not really")
        (self.d / "bad.dsk.gz").write_bytes(b"\x1f\x8b not really gzip")
        man = corpus.scan([self.d])
        self.assertEqual(man["counts"]["skipped"], {"unreadable archive": 2})


class TestByteSweep(unittest.TestCase):
    """tools/bytesweep.py: a title run on variants of the candidate that
    differ in one byte (basic.corpus.023)."""

    def test_a_variant_differs_in_one_byte(self):
        rom = bytes(range(256)) * 64
        v = bytesweep.variant(rom, 0xE005, 0xD4)
        self.assertEqual([i for i in range(len(rom)) if rom[i] != v[i]], [0x2005])
        self.assertEqual((v[0x2005], len(v)), (0xD4, len(rom)))
        self.assertEqual(bytesweep.variant(rom, 0xE005, rom[0x2005]), rom)

    def test_an_address_outside_the_image_or_a_value_that_is_no_byte_is_refused(self):
        rom = bytes(0x4000)
        for addr in (0xBFFF, 0x10000, 0x0300):
            with self.subTest(addr=addr), self.assertRaises(ValueError):
                bytesweep.variant(rom, addr, 0)
        with self.assertRaises(ValueError):
            bytesweep.variant(rom, 0xE005, 0x100)

    def test_a_held_out_title_is_not_swept(self):
        held = next(f"t{i}" for i in range(100) if corpus.partition(f"t{i}") == "held_out")
        dev = next(f"t{i}" for i in range(100) if corpus.partition(f"t{i}") == "dev")
        man = {"images": [{"sha256": "aa11", "title": held, "runnable": True, "partition": "held_out"},
                          {"sha256": "bb22", "title": dev, "runnable": True, "partition": "dev"}]}
        self.assertEqual(bytesweep.pick(man, "bb")["title"], dev)
        for prefix in ("aa", "cc"):
            with self.subTest(prefix=prefix), self.assertRaises(ValueError):
                bytesweep.pick(man, prefix)

    def test_the_outcome_names_the_watched_addresses_entered_from_ram(self):
        entries = [{"target": 0xD683, "caller": 0x13B2, "kind": "jump", "n": 1, "frame": 386},
                   {"target": 0xFC22, "caller": 0x0920, "kind": "call", "n": 1, "frame": 430},
                   {"target": 0xFC22, "caller": 0x0914, "kind": "call", "n": 6, "frame": 418},
                   {"target": 0xE5AD, "caller": 200, "kind": "return", "n": 1, "frame": 2}]
        self.assertEqual(bytesweep.outcome(entries, [0xD683, 0xE5AD]), "$D683 from $13B2")
        self.assertEqual(bytesweep.outcome(entries, [0xE5AD]), "none of them", "a return is not an entry")
        self.assertEqual(bytesweep.outcome(entries, [0xFC22, 0xD683]), "$FC22 from $0914, $D683 from $13B2")

    def test_the_summary_lists_the_values_when_they_are_few(self):
        res = {v: "$E5AD from $139F" for v in range(256)}
        res[0xD4] = "$D683 from $13B2"
        self.assertEqual(bytesweep.summarise(res), ["  1 value(s) -> $D683 from $13B2: $D4",
                                                    "255 value(s) -> $E5AD from $139F"])


class TestTotalSweep(unittest.TestCase):
    """tools/totalsweep.py: variants of the candidate whose $F800-$FFFF
    totals take chosen values, through three spare bytes (basic.corpus.026)."""

    SPARE = [0xFE25, 0xFE26, 0xFE27]

    def rom(self) -> bytes:
        return bytes((i * 37 + (i >> 8)) & 0xFF if i < 0x3E25 or i > 0x3E27 else 0 for i in range(0x4000))

    def test_the_totals_are_the_sum_and_the_exclusive_or(self):
        rom = bytearray(0x4000)
        rom[0x3800], rom[0x3801], rom[0x3FFF], rom[0x37FF] = 0x81, 0x83, 0x01, 0x55   # $37FF is $F7FF: out
        self.assertEqual(totalsweep.totals(bytes(rom)), (0x05, 0x03))
        self.assertEqual(totalsweep.totals(bytes(rom), skip=(0xF801,)), (0x82, 0x80))

    def test_a_solution_changes_only_the_spare_bytes_and_gives_the_totals(self):
        rom = self.rom()
        for s, x in ((0x00, 0x00), (0x5D, 0xA3), (0xFF, 0x01), (0x80, 0x7E)):
            with self.subTest(s=s, x=x):
                v = totalsweep.solve(rom, self.SPARE, s, x)
                self.assertEqual(totalsweep.totals(v), (s, x))
                self.assertEqual([i + 0xC000 for i in range(len(rom)) if rom[i] != v[i]
                                  and i + 0xC000 not in self.SPARE], [])

    def test_every_total_whose_low_bits_agree_is_reached_and_no_other(self):
        rom = self.rom()
        for s in (0x00, 0x37, 0xC2):
            for x in range(256):
                v = totalsweep.solve(rom, self.SPARE, s, x)
                if (s ^ x) & 1:
                    self.assertIsNone(v, (s, x))
                else:
                    self.assertEqual(totalsweep.totals(v), (s, x))

    def test_spare_bytes_must_be_three_different_ones_in_the_range(self):
        for spare in ([0xFE25, 0xFE26], [0xFE25, 0xFE25, 0xFE26], [0xF7FF, 0xFE25, 0xFE26]):
            with self.subTest(spare=spare), self.assertRaises(ValueError):
                totalsweep.solve(self.rom(), spare, 0, 0)

    def test_signs_say_zero_or_non_zero_only(self):
        peeks = {"p0054": bytes([0x7B]), "p005D": bytes([0x00])}
        self.assertEqual(totalsweep.signs(peeks, [0x54, 0x5D]), "$54 non-zero, $5D zero")


class TestPartition(unittest.TestCase):
    """spec 9: a held-out partition, by title, kept out of ordinary runs."""

    def test_a_titles_disks_and_versions_stay_together(self):
        names = ["Zork I (Side A)", "zork_i", "Zork I - Disk 2", "ZORK I [cracked]"]
        self.assertEqual(len({corpus.title_key(n) for n in names}), 1)
        self.assertEqual(len({corpus.partition(n) for n in names}), 1)

    def test_about_one_title_in_five_is_held_out(self):
        share = sum(corpus.partition(f"title {i}") == "held_out" for i in range(4000)) / 4000
        self.assertAlmostEqual(share, 0.2, delta=0.02)

    def test_runs_take_one_partition(self):
        held = next(f"t{i}" for i in range(100) if corpus.partition(f"t{i}") == "held_out")
        dev = next(f"t{i}" for i in range(100) if corpus.partition(f"t{i}") == "dev")
        man = {"images": [{"sha256": "aa" + n, "title": n, "runnable": True, "partition": corpus.partition(n)}
                          for n in (held, dev)] + [{"sha256": "bb", "title": dev, "runnable": False, "partition": "dev"}]}
        self.assertEqual([i["title"] for i in corpus.select(man, [], held_out=False)], [dev])
        self.assertEqual([i["title"] for i in corpus.select(man, [], held_out=True)], [held])

    def test_a_held_out_title_that_was_looked_into_runs_with_dev(self):
        self.assertTrue(corpus.SEEN)
        for key, why in corpus.SEEN.items():
            self.assertEqual(corpus.title_key(key), key, "SEEN is keyed by title_key")
            self.assertTrue(corpus.held_out_by_hash(key), f"{key} was never held out: it has no place in SEEN")
            self.assertRegex(why, r"^\d{4}-\d\d-\d\d: \S", "the date and the reason")
            for name in (key, key.upper() + " (Side A)", key + ".disk 2"):
                self.assertEqual(corpus.partition(name), "dev", name)
        self.assertEqual(corpus.partition("HealthTest"), "dev")
        unseen = next(f"t{i}" for i in range(100) if corpus.held_out_by_hash(f"t{i}"))
        self.assertEqual(corpus.partition(unseen), "held_out", "the rest of the partition stays")

    def test_a_manifest_scanned_before_a_title_was_seen_is_read_by_the_rule_as_it_stands(self):
        held = next(f"t{i}" for i in range(100) if corpus.partition(f"t{i}") == "held_out")
        seen = next(iter(corpus.SEEN))
        d = Path(tempfile.mkdtemp())
        try:
            (d / "manifest.json").write_text(json.dumps({"images": [
                {"sha256": "aa", "title": seen, "runnable": True, "partition": "held_out"},
                {"sha256": "bb", "title": held, "runnable": True, "partition": "held_out"}]}))
            man = corpus.load_manifest(d / "manifest.json")
            self.assertEqual([i["title"] for i in corpus.select(man, [], held_out=False)], [seen])
            self.assertEqual([i["title"] for i in corpus.select(man, [], held_out=True)], [held])
        finally:
            shutil.rmtree(d)

    def test_scan_records_the_partition(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "Some Game.dsk").write_bytes(dos33_image())
            img = corpus.scan([d])["images"][0]
            self.assertEqual(img["partition"], corpus.partition("Some Game"))
        finally:
            shutil.rmtree(d)

    def test_a_run_is_looked_at_when_it_ends(self):
        # a 30 s run once stopped at 15: its end was not among the times
        for seconds, times in ((15, [5, 15]), (60, [5, 15, 60]), (30, [5, 15, 30]), (5, [5]), (3, [3]),
                               (20, [5, 15, 20]), (90, [5, 15, 60, 90])):
            with self.subTest(seconds=seconds):
                self.assertEqual(corpus.snapshot_times(seconds), times)

    def test_resume_skips_only_finished_runs_of_this_rom(self):
        d = Path(tempfile.mkdtemp())
        try:
            j = d / "corpus.jsonl"
            rows = [{"sha256": "a", "rom_sha256": "R", "seconds": 15, "outcome": "RUNNING"},
                    {"sha256": "b", "rom_sha256": "OLD", "seconds": 15, "outcome": "RUNNING"},
                    {"sha256": "c", "rom_sha256": "R", "seconds": 5, "outcome": "RUNNING"},
                    {"sha256": "e", "rom_sha256": "R", "seconds": 15, "outcome": "HARNESS_ERROR"}]
            j.write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n")
            self.assertEqual(corpus.done_before(j, "R", 15), {"a"})
            self.assertEqual(corpus.done_before(j, "R", 15, entries=True), set(), "no run recorded entries")
        finally:
            shutil.rmtree(d)


class TestEntryReport(unittest.TestCase):
    def test_failed_reruns_take_the_latest_result_of_this_rom(self):
        d = Path(tempfile.mkdtemp())
        try:
            j = d / "c.jsonl"
            rows = [{"sha256": "a", "rom_sha256": "R", "seconds": 15, "outcome": "TRAP", "where": "$E752"},
                    {"sha256": "a", "rom_sha256": "R", "seconds": 15, "outcome": "RUNNING", "where": "GAME"},
                    {"sha256": "b", "rom_sha256": "R", "seconds": 15, "outcome": "RUNNING", "where": "?OVERFLOW ERROR"},
                    {"sha256": "c", "rom_sha256": "R", "seconds": 15, "outcome": "NO_BOOT", "where": ""},
                    {"sha256": "d", "rom_sha256": "OLD", "seconds": 15, "outcome": "BREAK", "where": "0803"}]
            j.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
            self.assertEqual(corpus.failed_before(j, "R", 15), {"b", "c"})
        finally:
            shutil.rmtree(d)

    def test_undocumented_calls_and_jumps_ranked_by_titles(self):
        res = [{"title": "One", "entries": [{"target": 0xE752, "caller": 0x0803, "kind": "call"},
                                             {"target": 0xFC58, "caller": 0x0900, "kind": "call"},
                                             {"target": 0xE000, "caller": 0x0900, "kind": "return"},
                                             {"target": 0xC340, "caller": 0x0801, "kind": "brk"}]},
               {"title": "Two", "entries": [{"target": 0xE752, "caller": 0x4000, "kind": "jump"},
                                             {"target": 0xD123, "caller": 0x4000, "kind": "call"},
                                             {"target": 0xF64C, "caller": 0x0090, "kind": "jump"},
                                             {"target": 0xFEB9, "caller": 0x0000, "kind": "basic"}]}]
        rep = corpus.entry_report(res, {0xFC58: "HOME"}, {"FOO": 0xE740, "BAR": 0xD123})
        self.assertEqual(len(rep), 4, rep)
        self.assertIn("2 title(s)  $E752  call/jump", rep[1])
        self.assertIn("(OpenII: FOO+18)", rep[1])
        self.assertIn("$D123", rep[2])
        self.assertIn("(OpenII: BAR)", rep[2])
        self.assertNotIn("FC58", "\n".join(rep), "documented entries are not questions")
        self.assertNotIn("E000", "\n".join(rep), "returns are not entries")
        self.assertNotIn("C340", "\n".join(rep), "a BRK enters through the vector")
        self.assertNotIn("F64C", "\n".join(rep), "BASIC's function dispatch is the ROM's own")
        self.assertIn("$FEB9  basic", rep[3], "a BASIC CALL is a question")


class TestOutcome(unittest.TestCase):
    names = {0xE000: "BASIC_COLD"}

    def screen(self, *rows):
        return list(rows) + [""] * (24 - len(rows))

    def test_firmware_report_beats_everything(self):
        s = self.screen("GAME TITLE", "OPENII: UNSUPPORTED ROM ENTRY $E000", "*")
        self.assertEqual(corpus.outcome(s, self.names), ("TRAP", "BASIC_COLD"))

    def test_unnamed_trap_keeps_the_address(self):
        s = self.screen("OPENII: UNSUPPORTED ROM ENTRY $F123")
        self.assertEqual(corpus.outcome(s, self.names), ("TRAP", "$F123"))

    def test_break_monitor_noboot_running(self):
        self.assertEqual(corpus.outcome(self.screen("0306-  A=42 X=17 Y=05 P=30 S=FB", "*"), {})[0], "BREAK")
        # the line as the reference and builds since 2785d5d print it: four blanks
        self.assertEqual(corpus.outcome(self.screen("B9E0-    A=8D X=00 Y=00 P=B4 S=F7", "*"), {}), ("BREAK", "B9E0"))
        self.assertEqual(corpus.outcome(self.screen("B9E0-   A=8D X=00 Y=00 P=B4 S=F7", "*"), {})[0], "MONITOR")
        self.assertEqual(corpus.outcome(self.screen("OPENII ROM - M2", "*"), {})[0], "MONITOR")
        self.assertEqual(corpus.outcome(self.screen("OPENII ROM - M2"), {})[0], "NO_BOOT")
        self.assertEqual(corpus.outcome(self.screen("             OPENII ROM 1.0"), {})[0], "NO_BOOT")
        self.assertEqual(corpus.outcome(self.screen("", "  LOADING..."), {}), ("RUNNING", "  LOADING..."))

    def test_report_never_claims_a_verdict(self):
        rep = corpus.report([{"outcome": "RUNNING", "where": "X", "title": "t"}])
        self.assertIn("denominator 0", "\n".join(rep))
        self.assertNotIn("PASS", "\n".join(rep))

    def test_no_manifest_is_not_run(self):
        saved = corpus.MANIFEST
        corpus.MANIFEST = Path(tempfile.mkdtemp()) / "none.json"
        try:
            import sys
            argv, sys.argv = sys.argv, ["corpus.py", "run"]
            try:
                self.assertEqual(corpus.main(), 2)
            finally:
                sys.argv = argv
        finally:
            corpus.MANIFEST = saved


class TestMedia(unittest.TestCase):
    def test_original_is_copied_not_mounted(self):
        d = Path(tempfile.mkdtemp())
        try:
            orig = d / "orig.dsk"
            orig.write_bytes(b"\x01" * 16)
            work = d / "work"
            work.mkdir()
            args, digests = mame.stage_media({"flop1": orig}, work)
            self.assertEqual(args[0], "-flop1")
            self.assertNotEqual(Path(args[1]).resolve(), orig.resolve())
            self.assertEqual(mame.originals_unchanged(digests), [])
            orig.write_bytes(b"\x02" * 16)                      # a write to the original is caught
            self.assertEqual(mame.originals_unchanged(digests), [str(orig)])
            with self.assertRaises(ValueError):
                mame.stage_media({"cass": orig}, work)
        finally:
            shutil.rmtree(d)

    def test_committed_scenarios_use_generated_media_only(self):
        s = copy.deepcopy(DISK_SCN)
        self.assertEqual(smoke.lint(s), [])
        s["media"]["flop1"] = "/Users/someone/game.dsk"
        self.assertTrue(any("generated media" in e for e in smoke.lint(s)))
        with self.assertRaises(ValueError):
            bootdisk.generate("/Users/someone/game.dsk")

    def test_media_needs_a_controller(self):
        s = copy.deepcopy(DISK_SCN)
        s["mame_args"] = [a if a != "diskiing" else "" for a in s["mame_args"]]
        self.assertTrue(any("no disk controller" in e for e in smoke.lint(s)))

    def test_generated_disk(self):
        img = bootdisk.image()
        self.assertEqual(len(img), 143360)
        self.assertEqual(img[0], 0x01, "one sector to load")


class TestBootCard(unittest.TestCase):
    def boot(self, rom=None, slot=6):
        m = Machine(rom=rom)
        m.install_boot_card(slot, bootdisk.boot_sector())
        return m, m.boot(max_cycles=5_000_000, stop_when_waiting=True, trap_rom_brk=False)

    def test_boots_the_test_disk(self):
        m, r = self.boot()
        self.assertEqual(r.outcome, WAITING_FOR_KEY)
        self.assertEqual(m.screen()[1].rstrip(), "OPENII TEST DISK BOOTED FROM SLOT 6")

    def test_other_slot(self):
        m, r = self.boot(slot=4)
        self.assertEqual(m.screen()[1].rstrip(), "OPENII TEST DISK BOOTED FROM SLOT 4")

    def test_card_relies_on_iorts(self):
        # An IORTS that is not an RTS: the card cannot find its slot, nothing boots.
        rom = bytearray((REPO / "dist/openii-iie-enhanced.rom").read_bytes())
        rom[0xFF58 - 0xC000] = 0xEA
        m, r = self.boot(rom=bytes(rom))
        self.assertNotIn("BOOTED", "\n".join(m.screen()))


if __name__ == "__main__":
    unittest.main()
