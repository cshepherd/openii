"""The test harness's own failure modes: each guard is shown to fire."""

import copy
import shutil
import tempfile
import json
import unittest
from unittest import mock
from pathlib import Path

from harness import mame
from harness.machine import TRAP_UNSUPPORTED, Machine
from tools import smoke

REPO = Path(__file__).resolve().parents[2]
SCN = json.loads((REPO / "tests/smoke/boot_prompt.json").read_text())


class TestSmokeLint(unittest.TestCase):
    def test_shipped_manifests_are_clean(self):
        for p in sorted((REPO / "tests/smoke").glob("*.json")):
            self.assertEqual(smoke.lint(json.loads(p.read_text())), [], p.name)

    def test_unknown_expect_key(self):
        s = copy.deepcopy(SCN)
        s["expect"][0]["screen_not_contains"] = ["X"]
        self.assertTrue(any("unknown expect key" in e for e in smoke.lint(s)))

    def test_unknown_top_level_key(self):
        s = copy.deepcopy(SCN)
        s["expcet"] = []
        self.assertTrue(any("unknown key" in e for e in smoke.lint(s)))

    def test_unknown_placeholder_is_refused_and_fill_is_replaced(self):
        s = json.loads(json.dumps(SCN))
        s["steps"].append({"op": "type", "text": "{FILLL}G\n"})
        self.assertTrue(any("unknown placeholder {FILLL}" in e for e in smoke.lint(s)))
        s["steps"][-1]["text"] = "{FILL}G\n"
        self.assertEqual(smoke.lint(s), [])
        rom = smoke.ROM.read_bytes()
        m = Machine()
        out = smoke.substitute(s, rom, m.unused)
        addr = int(out["steps"][-1]["text"][:4], 16)
        self.assertEqual(m.call(addr).outcome, TRAP_UNSUPPORTED)

    def test_the_fill_address_is_the_builds_and_is_checked(self):
        from harness.machine import fill_trap_addr
        rom = bytearray(b"\xEA" * 0x4000)
        for a, n in ((0xC480, 9), (0xD100, 1), (0xD200, 3), (0xE300, 5), (0xF400, 5), (0xFFEE, 6)):
            rom[a - 0xC000:a - 0xC000 + n] = bytes(n)
        runs = [(0xC480, 9), (0xD100, 1), (0xD200, 3), (0xE300, 5), (0xF400, 5), (0xFFEE, 6)]
        # the longest in $D000-$FFEF, the lower of two; not the internal ROM's
        # nine nor the six that reach the vectors
        self.assertEqual(fill_trap_addr(bytes(rom), runs), 0xE300)
        with self.assertRaises(ValueError):            # one byte is not enough
            fill_trap_addr(bytes(rom), [(0xC480, 9), (0xD100, 1), (0xFFEE, 6)])
        rom[0xE302 - 0xC000] = 0x60                    # a record that is not this image's
        with self.assertRaises(ValueError):
            fill_trap_addr(bytes(rom), runs)
        # this build's record: every byte of it is fill, and it is all the fill
        m, image = Machine(), smoke.ROM.read_bytes()
        self.assertTrue(m.unused)
        for a, n in m.unused:
            self.assertEqual(image[a - 0xC000:a - 0xC000 + n], bytes(n), f"${a:04X}")
        manifest = json.loads(smoke.ROM.with_name("build-manifest.json").read_text())
        self.assertEqual(sum(n for _, n in m.unused), manifest["bytes_fill"])

    def test_typed_needle_is_vacuous(self):
        s = copy.deepcopy(SCN)
        s["steps"].insert(1, {"op": "type", "text": s["expect"][0]["screen_contains"][0] + "\n"})
        self.assertTrue(any("typed input" in e for e in smoke.lint(s)))

    def test_expectation_needs_a_positive_needle(self):
        s = copy.deepcopy(SCN)
        s["expect"] = [{"snapshot": "prompt", "screen_lacks": ["X"]}]
        self.assertTrue(any("blank screen" in e for e in smoke.lint(s)))

    def test_expectation_on_untaken_snapshot(self):
        s = copy.deepcopy(SCN)
        s["expect"][0]["snapshot"] = "nope"
        self.assertTrue(any("no step takes" in e for e in smoke.lint(s)))

    def test_retired_set_pc_is_refused_with_the_reason(self):
        s = copy.deepcopy(SCN)
        s["steps"].insert(1, {"op": "set_pc", "pc": "F800"})
        self.assertTrue(any("retired" in e and "mid-instruction" in e for e in smoke.lint(s)))

    def test_machine_must_be_explicit(self):
        s = copy.deepcopy(SCN)
        del s["mame_args"]
        self.assertTrue(any("mame_args" in e for e in smoke.lint(s)))

    def test_control_characters_in_typed_text_are_refused(self):
        # MAME's natural keyboard drops them (M3: a typed ctrl-P never arrived).
        s = copy.deepcopy(SCN)
        s["steps"].insert(1, {"op": "type", "text": "3\x10\n"})
        self.assertTrue(any("control characters" in e for e in smoke.lint(s)))
        s["steps"][1]["text"] = "300.307\r\n"
        self.assertEqual(smoke.lint(s), [])

    def test_cols80_needs_the_ext80_card(self):
        s = copy.deepcopy(SCN)
        s["cols80"] = True
        s["mame_args"] = [a for a in s["mame_args"] if a not in ("-aux", "ext80")]
        self.assertTrue(any("-aux ext80" in e for e in smoke.lint(s)))
        s["mame_args"] += ["-aux", "ext80"]
        self.assertEqual(smoke.lint(s), [])


class TestProbe80(unittest.TestCase):
    def test_80_column_rows_parsed_per_snapshot(self):
        r = mame._parse("SNAP a\nROW 00\nROW80 C1C2\nSNAP b\nNOAUX\nSTATUS DONE\n", "", 0.0)
        self.assertEqual(r.snapshots80, {"a": [b"\xC1\xC2"]})
        self.assertTrue(r.noaux)

    def test_probe_reads_only_the_text_page_of_aux_ram(self):
        lua = (Path(mame.__file__).parent / "lua" / "probe.lua").read_text()
        self.assertIn('assert(a >= 0x0400 and a < 0x0800', lua)


class TestRomReadsParse(unittest.TestCase):
    def test_rom_reads_parsed(self):
        r = mame._parse("ROMREAD 0300 FB09 2 41\nROMREADS_FULL\nSTATUS DONE\n", "", 0.0)
        self.assertEqual(r.rom_reads, [{"pc": 0x0300, "addr": 0xFB09, "n": 2, "frame": 41}])
        self.assertTrue(r.rom_reads_full)

    def test_step_is_known(self):
        self.assertEqual(mame._mame_step({"op": "record_rom_reads"}), {"op": "record_rom_reads"})


class TestScreenWritesParse(unittest.TestCase):
    def test_screen_writes_parsed(self):
        r = mame._parse("SCRWRITE 0305 AF 3 41 0401\nSCRWRITES_FULL\nSTATUS DONE\n", "", 0.0)
        self.assertEqual(r.screen_writes, [{"pc": 0x0305, "data": 0xAF, "n": 3, "frame": 41, "addr": 0x0401}])
        self.assertTrue(r.screen_writes_full)

    def test_step_is_known(self):
        self.assertEqual(mame._mame_step({"op": "record_screen_writes"}), {"op": "record_screen_writes"})


class TestDisplayMode(unittest.TestCase):
    """The probe reports the display switches with each snapshot (bit 7 of
    the IIe's status reads $C01A-$C01F, never $C010, which clears the
    keyboard strobe)."""

    def test_mode_parsed_per_snapshot(self):
        r = mame._parse("SNAP a\nROW 00\nMODE 80 00 00 00 00 00\nSNAP b\nMODE 00 00 80 80 00 00\n"
                        "STATUS DONE\n", "", 0.0)
        self.assertEqual(r.modes["a"], {"text": True, "mixed": False, "page2": False,
                                        "hires": False, "altchar": False, "col80": False})
        self.assertEqual(r.modes["b"], {"text": False, "mixed": False, "page2": True,
                                        "hires": True, "altchar": False, "col80": False})

    def test_mode_names(self):
        from tools import corpus
        m = dict(text=False, mixed=False, page2=False, hires=True, altchar=False, col80=False)
        self.assertEqual(corpus.mode_name(m), "hi-res page 1")
        self.assertEqual(corpus.mode_name({**m, "page2": True, "mixed": True}), "hi-res page 2, mixed")
        self.assertEqual(corpus.mode_name({**m, "hires": False}), "lo-res page 1")
        self.assertEqual(corpus.mode_name({**m, "text": True}), "text page 1")
        self.assertEqual(corpus.mode_name({**m, "text": True, "col80": True}), "text, 80 columns")
        self.assertEqual(corpus.mode_name(None), "")

    def test_a_full_graphics_screen_is_not_a_blank_text_page(self):
        from tools import corpus
        blank = [" " * 40] * 24
        g = dict(text=False, mixed=False, page2=False, hires=True, altchar=False, col80=False)
        self.assertEqual(corpus.outcome(blank, {}, g), ("RUNNING", "(hi-res page 1)"))
        self.assertEqual(corpus.outcome(blank, {}, None), ("RUNNING", "(blank text page)"))
        words = blank[:3] + ["HIDDEN BEHIND THE PICTURE"] + blank[4:22] + ["PRESS ANY KEY", " " * 40]
        self.assertEqual(corpus.outcome(words, {}, g), ("RUNNING", "(hi-res page 1)"))
        mixed = {**g, "mixed": True}
        self.assertEqual(corpus.outcome(words[:20] + ["PRESS ANY KEY"] + blank[21:], {}, mixed),
                         ("RUNNING", "PRESS ANY KEY"), "the text window of a mixed screen")
        self.assertEqual(corpus.outcome(blank, {}, mixed), ("RUNNING", "(hi-res page 1, mixed)"))
        trap = blank[:5] + ["OPENII: UNSUPPORTED ROM ENTRY $F123"] + blank[6:]
        self.assertEqual(corpus.outcome(trap, {}, g)[0], "TRAP", "the firmware's report still wins")

    def test_our_banner_under_a_picture_is_not_a_failed_boot(self):
        from tools import corpus
        banner = ["OPENII ROM 1.0"] + [" " * 40] * 23
        g = dict(text=False, mixed=False, page2=False, hires=True, altchar=False, col80=False)
        self.assertEqual(corpus.outcome(banner, {}, g), ("RUNNING", "(hi-res page 1)"))
        self.assertEqual(corpus.outcome(banner, {}, {**g, "text": True}), ("NO_BOOT", ""))
        self.assertEqual(corpus.outcome(banner, {}, None), ("NO_BOOT", ""))

    def test_a_prompt_under_a_picture_is_not_the_monitor(self):
        from tools import corpus
        star = [" " * 40] * 23 + ["*"]
        g = dict(text=False, mixed=False, page2=False, hires=True, altchar=False, col80=False)
        self.assertEqual(corpus.outcome(star, {}, g), ("RUNNING", "(hi-res page 1)"))
        self.assertEqual(corpus.outcome(star, {}, {**g, "text": True}), ("MONITOR", ""))

    def test_probe_reads_only_the_status_switches(self):
        lua = (Path(mame.__file__).parent / "lua" / "probe.lua").read_text()
        self.assertIn("assert(a >= 0xC01A and a <= 0xC01F", lua)


class TestSimTier(unittest.TestCase):
    def test_wait_text_times_out_rather_than_passing(self):
        s = copy.deepcopy(SCN)
        s["steps"][0] = {"op": "wait_text", "text": "NEVER SHOWN", "timeout_frames": 20}
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        status, snaps, _ = smoke.run_sim(s, rom)
        self.assertEqual(status, "TIMEOUT")
        self.assertTrue(smoke.check(s, snaps))


class TestLuaPlan(unittest.TestCase):
    def test_strings_are_escaped(self):
        plan = mame._lua_plan(Path("/x y/o.txt"), [{"op": "type", "text": 'A"B\\C\n'}], 10)
        self.assertIn(r'text="A\"B\\C\010"', plan)

    def test_fnv_known_value(self):
        self.assertEqual(mame.fnv32(b""), 0x811C9DC5)
        self.assertEqual(mame.fnv32(b"a"), 0xE40C292C)


ok, _ = mame.availability()


@unittest.skipUnless(ok, "MAME tier unavailable")
class TestMameIdentity(unittest.TestCase):
    def test_run_is_refused_when_the_loaded_rom_is_not_the_expected_one(self):
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        other = bytearray(rom)
        other[0x3000] ^= 0xFF
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        r = mame.run(SCN, rom, target, mame.find_mame(), mame.find_roms(), expect_rom=bytes(other))
        self.assertEqual(r.status, "HARNESS_ERROR")
        self.assertIn("does not contain the candidate", r.detail)

    def test_interactive_session_guard_accepts_the_build_and_refuses_another(self):
        from tools import play
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        self.assertEqual(play.session(rom, {}, [], check=True)[1], "CANDIDATE")
        other = bytearray(rom)
        other[0x3000] ^= 0xFF
        verdict = play.session(rom, {}, [], check=True, expect_rom=bytes(other))[1]
        self.assertIn("REFUSED", verdict)


@unittest.skipUnless(ok, "MAME tier unavailable")
class TestMameEntries(unittest.TestCase):
    """record_entries: transfers from RAM into the candidate ROM.  RAM code
    at $0300 reads a ROM byte as data (not an entry), calls HOME (an entry,
    a call from $0303), then puts an RTS in language-card RAM at $D040 and
    calls it (RAM, not ROM: not an entry)."""

    CODE = ("300:AD 09 FB 20 58 FC AD 8B C0 AD 8B C0 A9 60 8D 40 D0 20 40 D0 AD 82 C0 60\r"
            "300G\r")

    def test_ram_to_rom_calls_are_recorded_and_nothing_else(self):
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        self.assertNotEqual(rom[0xD040 - 0xC000], 0x60, "the test needs a ROM byte unlike the RTS it plants")
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        scn = {"mame_args": SCN["mame_args"], "max_frames": 2400, "steps": [
            {"op": "wait_text", "text": "OPENII ROM 1.0", "timeout_frames": 300},
            {"op": "type", "text": "CALL -151\r"},
            {"op": "wait_text", "text": "*", "timeout_frames": 300},
            {"op": "record_entries"},
            {"op": "type", "text": self.CODE},
            {"op": "wait_frames", "n": 900}]}
        r = mame.run(scn, rom, target, mame.find_mame(), mame.find_roms(), wall_timeout_s=240)
        self.assertEqual(r.status, "DONE", r.detail)
        got = {(e["target"], e["caller"], e["kind"]) for e in r.entries}
        self.assertIn((0xFC58, 0x0303, "call"), got)
        self.assertFalse([e for e in r.entries if e["target"] in (0xFB09, 0xD040)], r.entries)
        self.assertFalse([e for e in r.entries if e["caller"] >= 0xC000], "callers are RAM")
        self.assertFalse([e for e in r.entries if e["kind"] == "brk"],
                         "no BRK ran: recording starts inside ROM without a caller")
        self.assertTrue(any(e["kind"] == "return" and e["caller"] == 0x0317 for e in r.entries),
                        "the final RTS back into the Monitor")
        self.assertFalse(r.entries_full)

    def test_code_in_the_language_card_is_not_the_rom(self):
        # $0300: write-enable the card's RAM with the ROM read ($C089 twice),
        # copy the candidate's $F800-$FFFF into it with the Monitor's move,
        # then read the card ($C08B twice), JSR HOME there, ROM back ($C082),
        # JSR HOME in the ROM, RTS.  Only the second HOME is an entry: the
        # first runs the same bytes from RAM (basic.corpus.027 answer 2).
        code = ("300:AD 89 C0 AD 89 C0 60\r300G\rF800<F800.FFFFM\r"
                "310:AD 8B C0 AD 8B C0 20 58 FC AD 82 C0 20 58 FC 60\r310G\r")
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        scn = {"mame_args": SCN["mame_args"], "max_frames": 2400, "steps": [
            {"op": "wait_text", "text": "OPENII ROM 1.0", "timeout_frames": 300},
            {"op": "type", "text": "CALL -151\r"},
            {"op": "wait_text", "text": "*", "timeout_frames": 300},
            {"op": "record_entries"},
            {"op": "type", "text": code},
            {"op": "wait_frames", "n": 900}]}
        r = mame.run(scn, rom, target, mame.find_mame(), mame.find_roms(), wall_timeout_s=240)
        self.assertEqual(r.status, "DONE", r.detail)
        homes = sorted(e["caller"] for e in r.entries if e["target"] == 0xFC58 and e["kind"] == "call")
        self.assertEqual(homes, [0x031C], r.entries)

    def test_basic_call_targets_in_rom_are_recorded(self):
        # BASIC's CALL leaves from the ROM (CALLJ), so the RAM rule misses
        # it; with call_via the ROM target is recorded, kind "basic", caller
        # $0000.  CALL 768 goes to RAM ($0300: RTS): not recorded.  Without
        # call_via nothing of the kind is recorded (the check can fail).
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        syms = json.loads((REPO / "dist/openii.sym.json").read_text())["symbols"]

        def run(**rec):
            scn = {"mame_args": SCN["mame_args"], "max_frames": 2400, "steps": [
                {"op": "wait_text", "text": "OPENII ROM 1.0", "timeout_frames": 300},
                {"op": "wait_frames", "n": 60},
                {"op": "record_entries", **rec},
                {"op": "type", "text": "POKE 768,96: CALL 768: CALL -936: PRINT 6*7\r"},
                {"op": "wait_text", "text": "42", "timeout_frames": 900}]}
            r = mame.run(scn, rom, target, mame.find_mame(), mame.find_roms(), wall_timeout_s=240)
            self.assertEqual(r.status, "DONE", r.detail)
            return [e for e in r.entries if e["kind"] == "basic"]

        got = run(call_via=syms["CALLJ"])
        self.assertEqual([(e["target"], e["caller"], e["n"]) for e in got], [(0xFC58, 0x0000, 1)], got)
        self.assertEqual(run(), [])
        with self.assertRaises(ValueError):
            mame._mame_step({"op": "record_entries", "call_via": "0300"})

    def test_display_mode_follows_hgr_and_text(self):
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        scn = {"mame_args": SCN["mame_args"], "max_frames": 2400, "steps": [
            {"op": "wait_text", "text": "OPENII ROM 1.0", "timeout_frames": 300},
            {"op": "wait_frames", "n": 60},
            {"op": "snapshot", "label": "start"},
            {"op": "type", "text": "HGR\r"},
            {"op": "wait_frames", "n": 240},
            {"op": "snapshot", "label": "hgr"},
            {"op": "type", "text": "TEXT\rPRINT 6*7\r"},
            {"op": "wait_text", "text": "42", "timeout_frames": 600},
            {"op": "snapshot", "label": "text"}]}
        r = mame.run(scn, rom, target, mame.find_mame(), mame.find_roms(), wall_timeout_s=240)
        self.assertEqual(r.status, "DONE", r.detail)
        self.assertTrue(r.modes["start"]["text"])
        self.assertEqual({k: r.modes["hgr"][k] for k in ("text", "mixed", "page2", "hires")},
                         {"text": False, "mixed": True, "page2": False, "hires": True})
        self.assertTrue(r.modes["text"]["text"], "and the keys typed after the reads all arrived")

    def test_rom_reads_from_ram_code_are_recorded_and_nothing_else(self):
        # $0300 LDA $FB09 (a ROM read from RAM), JSR HOME (ROM reading its own
        # bytes: not recorded), language-card RAM on, STA/LDA $D040 (RAM, not
        # ROM), JSR $D040, ROM back on, RTS.
        code = ("300:AD 09 FB 20 58 FC AD 8B C0 AD 8B C0 A9 60 8D 40 D0 AD 40 D0 20 40 D0 AD 82 C0 60\r"
                "300G\r")
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        self.assertNotEqual(rom[0xD040 - 0xC000], 0x60)
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        scn = {"mame_args": SCN["mame_args"], "max_frames": 2400, "steps": [
            {"op": "wait_text", "text": "OPENII ROM 1.0", "timeout_frames": 300},
            {"op": "type", "text": "CALL -151\r"},
            {"op": "wait_text", "text": "*", "timeout_frames": 300},
            {"op": "record_rom_reads"},
            {"op": "type", "text": code},
            {"op": "wait_frames", "n": 900}]}
        r = mame.run(scn, rom, target, mame.find_mame(), mame.find_roms(), wall_timeout_s=240)
        self.assertEqual(r.status, "DONE", r.detail)
        got = {(e["pc"], e["addr"]) for e in r.rom_reads}
        self.assertEqual(got, {(0x0300, 0xFB09)}, r.rom_reads)
        self.assertEqual(r.rom_reads[0]["n"], 1)
        self.assertFalse(r.rom_reads_full)

    def test_screen_writes_name_the_writer(self):
        # $0300 LDA #$C1, STA $0400, LDA #$AF, STA $0401, RTS: two writes from
        # RAM; the Monitor's echo of the typed line is written from the ROM.
        code = "300:A9 C1 8D 00 04 A9 AF 8D 01 04 60\r300G\r"
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        scn = {"mame_args": SCN["mame_args"], "max_frames": 2400, "steps": [
            {"op": "wait_text", "text": "OPENII ROM 1.0", "timeout_frames": 300},
            {"op": "type", "text": "CALL -151\r"},
            {"op": "wait_text", "text": "*", "timeout_frames": 300},
            {"op": "record_screen_writes"},
            {"op": "type", "text": code},
            {"op": "wait_frames", "n": 600}]}
        r = mame.run(scn, rom, target, mame.find_mame(), mame.find_roms(), wall_timeout_s=240)
        self.assertEqual(r.status, "DONE", r.detail)
        ram = sorted((e["data"], e["addr"]) for e in r.screen_writes if e["pc"] < 0xC000)
        self.assertEqual(ram, [(0xAF, 0x0401), (0xC1, 0x0400)], r.screen_writes)
        for e in r.screen_writes:
            if e["pc"] < 0xC000:
                want = 0x0302 if e["data"] == 0xC1 else 0x0307
                self.assertTrue(want <= e["pc"] <= want + 3, hex(e["pc"]))
        self.assertTrue(any(e["pc"] >= 0xC000 for e in r.screen_writes), "the ROM's echo is recorded too")
        self.assertFalse(r.screen_writes_full)

    def test_without_the_step_nothing_is_recorded(self):
        rom = (REPO / "dist/openii-iie-enhanced.rom").read_bytes()
        target = json.loads((REPO / "targets/iie-enhanced.json").read_text())
        r = mame.run(SCN, rom, target, mame.find_mame(), mame.find_roms())
        self.assertEqual((r.status, r.entries), ("DONE", []))


if __name__ == "__main__":
    unittest.main()


class TestPeekIsRamOnly(unittest.TestCase):
    def test_rom_addresses_are_refused(self):
        self.assertEqual(mame._mame_step({"op": "peek", "label": "m", "addr": "BF98", "len": 1})["addr"], 0xBF98)
        for addr, n in (("C000", 1), ("FBB3", 1), ("BFFF", 2), ("D000", 16)):
            with self.assertRaises(ValueError, msg=addr):
                mame._mame_step({"op": "peek", "label": "x", "addr": addr, "len": n})

    def test_probe_refuses_too(self):
        lua = (Path(mame.__file__).parent / "lua" / "probe.lua").read_text()
        self.assertIn("s.addr + s.len > 0xC000", lua)


class TestContractRunner(unittest.TestCase):
    def setUp(self):
        from tools import contracts
        self.contracts = contracts
        self.base = json.loads((REPO / "tests/contracts/monitor.cout.dispatch.001.json").read_text())

    def test_shipped_contract_passes(self):
        self.assertEqual(self.contracts.run_one(self.base)["verdict"], "PASS")

    def test_calls_run_with_the_labs_keyboard_latch(self):
        # $C015's low bits are the latch's, and VTABZ's Z follows them AND Y
        # (open.differences.001 answer 3): with no Return in the latch the
        # measured Z clear of TABV is not met
        c = json.loads((REPO / "tests/contracts/monitor.tabv.entry.001.json").read_text())
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS")
        self.assertEqual(self.contracts.prepare(c).bus.kbd_latch, 0x8D)
        with mock.patch.object(self.contracts, "LAB_LATCH", 0x00):
            self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")

    def test_wrong_property_fails(self):
        c = copy.deepcopy(self.base)
        c["assert"]["hook_a"] = {"0900": "C2"}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")

    def test_reference_mismatch_fails_and_mask_hides_dont_care_bits(self):
        c = copy.deepcopy(self.base)
        got = self.contracts.run_one(c)["measured"]["x"]
        wrong = f"{int(got, 16) ^ 0x01:02X}"
        c["reference"] = {"observed": {"x": wrong}}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")
        c["reference"] = {"observed": {"x": wrong}, "masks": {"x": "FE"}}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS")

    def f8only(self, entry, keys=None, fill="00"):
        c = {"id": "t.f8only", "entry": entry, "status": "property_only", "source": "test",
             "setup": {"lc_f8_only": fill}, "assert": {"same_as_rom": True}}
        if keys is not None:
            c["setup"].update({"text_window": True, "keys": keys})
        return c

    def test_lc_f8_only_maps_a_rom_copy_over_the_fill(self):
        m = self.contracts.prepare(self.f8only("IOSAVE", fill="A5"))
        sw = m.bus.sw
        self.assertTrue(sw.lc_read_ram and sw.lc_bank2 and not sw.lc_write)
        self.assertEqual({m.bus.read(a) for a in range(0xD000, 0xF800)}, {0xA5})
        sw.lc_read_ram = False
        rom = bytes(m.bus.read(a) for a in range(0xF800, 0x10000))
        sw.lc_read_ram, sw.lc_bank2 = True, False
        self.assertEqual({m.bus.read(a) for a in range(0xD000, 0xE000)}, {0xA5}, "bank 1 too")
        self.assertEqual(bytes(m.bus.read(a) for a in range(0xF800, 0x10000)), rom)

    def test_same_as_rom_fails_when_the_run_reads_the_fill(self):
        # The run's own state need not be broken: the trampoline stores
        # $D000 (the fill, not the ROM's byte) where the check compares it.
        c = self.f8only("IOSAVE")
        c["setup"]["mem"] = {"0300": "AD00D08D10036C1203", "0312": "4AFF"}
        c["entry"] = "0300"
        c["assert"]["mem"] = {"0310": "00"}
        r = self.contracts.run_one(c)
        self.assertEqual(r["verdict"], "FAIL")
        self.assertTrue(any("same_as_rom: $0310" in w for w in r["why"]), r["why"])

    def test_same_as_rom_passes_when_nothing_below_f800_is_used(self):
        c = self.f8only("IOSAVE")
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS",
                         self.contracts.run_one(c)["why"])

    def test_same_as_rom_needs_the_setup(self):
        c = self.f8only("IOSAVE")
        del c["setup"]["lc_f8_only"]
        self.assertEqual(self.contracts.run_one(c)["verdict"], "ERROR")

    def test_reference_p_ignores_bits_4_and_5_only(self):
        c = copy.deepcopy(self.base)
        got = int(self.contracts.run_one(c)["measured"]["p"], 16)
        c["reference"] = {"observed": {"p": f"{got ^ 0x30:02X}"}}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS", "bits 4/5 are not flags")
        c["reference"] = {"observed": {"p": f"{got ^ 0x01:02X}"}}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL", "C is a flag")

    def test_register_asserts_fail_on_a_wrong_value(self):
        c = copy.deepcopy(self.base)
        got = self.contracts.run_one(c)["measured"]
        for reg in ("a", "x", "y", "sp"):
            with self.subTest(reg=reg):
                c["assert"][reg] = got[reg]
                self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS")
                c["assert"][reg] = f"{int(got[reg], 16) ^ 0x01:02X}"
                self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")
                c["assert"][reg] = got[reg]

    def test_runs_on_fails_when_the_call_returns(self):
        c = copy.deepcopy(self.base)
        c["assert"] = {"outcome": "runs_on"}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")
        c = json.loads((REPO / "tests/contracts/monitor.read.entry.001.json").read_text())
        self.assertEqual(c["assert"].get("outcome"), "runs_on")
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS", "READ with no signal")

    def test_malformed_contract_is_an_error(self):
        for mutate in (lambda c: c.update(status="done"),
                       lambda c: c["assert"].update(retruns=True),
                       lambda c: c.update(assert_={}) or c.pop("assert"),
                       lambda c: c.update(status="measured", reference=None),
                       lambda c: c["assert"].update(outcome="WAITING_FOR_KEY")):
            c = copy.deepcopy(self.base)
            mutate(c)
            self.assertEqual(self.contracts.run_one(c)["verdict"], "ERROR", c)

    def test_basic_prints_check_fails_on_wrong_text(self):
        c = json.loads((REPO / "tests/contracts/basic.print.number.001.json").read_text())
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS")
        c["assert"]["prints"] = ["1 2 3"]
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")
        c["assert"]["prints"] = ["123 -12-3 1E+09 9", "", ""]
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")

    def test_lab_request_names_every_pending_contract_and_nothing_measured(self):
        cs = [json.loads(f.read_text()) for f in sorted((REPO / "tests/contracts").glob("*.json"))]
        text = self.contracts.lab_request(cs)
        for c in cs:
            pending = c["status"] == "pending_reference_measurement"
            self.assertEqual(f"## {c['id']}\n" in text, pending, c["id"])
        self.assertIn("contracts await a reference measurement", text)
        self.assertEqual((REPO / "docs/lab-request.md").read_text(), text,
                         "docs/lab-request.md is stale: python3 tools/contracts.py --questions docs/lab-request.md")
        self.assertNotIn("measured", "".join(ln for ln in text.splitlines() if ln.startswith("## ")))

    TICKET = {"id": "basic.logic.001", "reference": "MAME 0.284 apple2ee, reference CD/EF by CRC32",
              "observed": {"prints": ["1 1 1", ""]}, "answers": {"1": "true is 1 and the AND of 5 and 3 is 1"},
              "reviewer": "owner", "date": "2026-12-10"}

    def test_clean_ticket_imports_and_its_reference_is_checked(self):
        known = {"basic.logic.001"}
        self.assertEqual(self.contracts.ticket_problems(self.TICKET, known), [])
        with tempfile.TemporaryDirectory() as d:
            shutil.copy(REPO / "tests/contracts/basic.logic.001.json", d)
            c = self.contracts.import_ticket(self.TICKET, Path(d))
        self.assertEqual(c["status"], "measured")
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS")
        self.assertTrue(self.contracts.run_one(c)["reference_checked"])
        c["reference"]["observed"]["prints"] = ["-1 -1 1", ""]
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")
        c["reference"]["observed"] = {"mem": {"0067": "0108"}}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "PASS")
        c["reference"]["observed"] = {"mem": {"0067": "0109"}}
        self.assertEqual(self.contracts.run_one(c)["verdict"], "FAIL")

    def test_ticket_carrying_rom_content_is_refused(self):
        known = {"basic.logic.001"}
        for change, why in (
                ({"answers": {"1": "it does LDA #$00 then RTS"}}, "instruction text"),
                ({"answers": {"1": "JSR $FDED prints it"}}, "instruction text"),
                ({"notes": "F800: 4A 08 20 47 F8 28"}, "listing line"),
                ({"notes": "bytes A9 00 85 30 60 EA EA EA EA EA"}, "run of hex bytes"),
                ({"observed": {"mem": {"F800": "4A"}}}, "only RAM"),
                ({"observed": {"mem": {"BFFF": "0000"}}}, "only RAM"),
                ({"observed": {"mem": {"0800": "00" * 65}}}, "at most"),
                ({"observed": {"trace": []}}, "unknown observation"),
                ({"reviewer": ""}, "no reviewer"),
                ({"id": "no.such.001"}, "no contract"),
                ({"listing": "x"}, "unknown key")):
            t = dict(self.TICKET, **change)
            errs = self.contracts.ticket_problems(t, known)
            self.assertTrue(any(why in e for e in errs), (change, errs))

    def test_basic_mode_without_lines_is_an_error(self):
        c = json.loads((REPO / "tests/contracts/basic.print.number.001.json").read_text())
        del c["setup"]["lines"]
        self.assertEqual(self.contracts.run_one(c)["verdict"], "ERROR")

    def test_contract_runs_start_from_the_reference_ram(self):
        # basic.hcolor.e4.001 answer 4: $00 at even addresses, $FF at odd.
        m = self.contracts.prepare({"id": "t", "setup": {}})
        self.assertEqual((m.peek(0xE4, 2), m.peek(0x2000, 4)), (b"\x00\xff", b"\x00\xff\x00\xff"))
        plain = self.contracts.Machine()
        self.assertNotEqual(bytes(plain.bus.main[0x2000:0x2100]), b"\x00\xff" * 128, "other runs stay random")

    def test_warm_reset_runs_the_reset_code_again_with_memory_kept(self):
        def reset_entries(setup):
            m = self.contracts.prepare({"id": "t", "setup": setup})
            seen, line = [], m.bus.reset
            m.bus.reset = lambda: (seen.append(1), line())
            r, _, _ = self.contracts.execute(m, {"mode": "boot", "setup": setup,
                                                 "assert": {"outcome": "waits_for_key"}})
            return r.outcome, len(seen), m
        self.assertEqual(reset_entries({"keys": "10 PRINT 1\r"})[:2], (self.contracts.WAITING_FOR_KEY, 1))
        outcome, n, m = reset_entries({"keys": "10 PRINT 1\r", "warm_reset": True})
        self.assertEqual((outcome, n), (self.contracts.WAITING_FOR_KEY, 2))
        self.assertEqual(m.peek(0x0801, 4)[2:], b"\x0a\x00", "line 10 kept through the reset")

    def test_stub_entry_is_unsupported_not_pass(self):
        from tests.firmware.test_firmware import fill_trap_addr   # traps as a stub does
        c = copy.deepcopy(self.base)
        c["entry"] = f"${fill_trap_addr(self.contracts.Machine()):04X}"
        self.assertEqual(self.contracts.run_one(c)["verdict"], "UNSUPPORTED")


class TestGateLock(unittest.TestCase):
    def test_held_lock_exits_75_and_says_skipped(self):
        import os
        import subprocess
        import sys
        import tempfile
        held = Path(tempfile.mkdtemp(prefix="openii-lock-"))
        try:
            p = subprocess.run([sys.executable, str(REPO / "tools/gate.py")], cwd=REPO,
                               capture_output=True, text=True,
                               env=dict(os.environ, OPENII_GATE_LOCK=str(held)))
            self.assertEqual(p.returncode, 75)
            self.assertIn("SKIPPED", p.stdout)
            self.assertTrue(held.exists(), "a skipped gate must not release someone else's lock")
        finally:
            held.rmdir()
