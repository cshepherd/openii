"""tools/answers.py, shown to fail (docs/testing.md).

The tool holds the build to the prose of the per-entry contracts' answers:
bytes written, the cells of text page 1, the stack's working space, S while
a key is waited for, the switches afterwards.  Here its reading of the template is checked, each kind
of difference is produced from a contract that has none by changing what
its answer states, and the recorded list is shown to notice a difference
that comes, goes or changes.
"""

import copy
import json
import unittest

from tools import answers, contracts

CLEAN = "monitor.hline.entry.001"       # zero page, stack and switches stated; no difference on this build


def contract(name: str) -> dict:
    return json.loads((contracts.CONTRACTS / f"{name}.json").read_text())


def restated(name: str, old: str, new: str) -> dict[str, str]:
    """The differences of a contract after one change to its answers' text."""
    c = contract(name)
    ans = c["reference"]["answers"]
    hit = [k for k, a in ans.items() if old in a]
    assert len(hit) == 1, (name, old, hit)
    ans[hit[0]] = ans[hit[0]].replace(old, new)
    st = answers.stated(c)
    return answers.compare(st, answers.run(c, st))


def setUpModule():
    global SURVEY
    SURVEY = answers.survey()


class TestTemplate(unittest.TestCase):
    def test_items_counts_and_none(self):
        text = ("zero page: $24 (CH) $0A>$00, $28 (BASL) $00>$00 (4 writes); page 2/3: $07F8 (screen hole) $00>$C3, "
                "$0200 $8C>$C1; text page 1: row 0 columns 0-2: '>AB' (was $A0); the stack page below the return "
                "address as working space: $01E9-$01EE")
        self.assertEqual(answers.parse_writes(text),
                         {0x24: (0x0A, 0x00), 0x28: (0x00, 0x00), 0x07F8: (0x00, 0xC3), 0x0200: (0x8C, 0xC1)})
        self.assertEqual(answers.parse_writes("zero page: none; text page 1: none"), {})

    def test_prose_is_not_read_as_a_list(self):
        # one item out of form and the whole list is refused: half a list
        # would report every byte it lost as written here only
        self.assertIsNone(answers.parse_writes("zero page: $24 (CH) $0A>$00, $2A as working byte; text page 1: none"))
        self.assertIsNone(answers.parse_writes("Written below $0800: $2E $00 to $81 (5 writes)"))
        st = answers.stated(contract("text80.c3init.entry.001"))
        self.assertEqual((st.writes, st.stack), (None, 10))
        self.assertIn("text80.c3init.entry.001", SURVEY[2])

    def test_cells(self):
        at = answers.AT
        cells = answers.parse_cells(
            "zero page: none; text page 1: row 1 columns 0-11: '0302-33 (55)' (normal video) (was $A0); "
            "row 2 columns 0-1: $AA/$FF (was $A0); row 5 column 5: $AD (was $A0); row 0 columns 10-39: $A0 (was $A0); "
            "the stack page below the return address as working space: $01E9-$01EE")
        self.assertEqual(len(cells), 12 + 2 + 1 + 30)
        self.assertEqual([cells[at[1, c]] for c in range(12)], [ord(ch) | 0x80 for ch in "0302-33 (55)"])
        self.assertEqual((cells[at[2, 0]], cells[at[2, 1]], cells[at[5, 5]], cells[at[0, 10]], cells[at[0, 39]]),
                         (0xAA, 0xFF, 0xAD, 0xA0, 0xA0))
        self.assertEqual((at[0, 0], at[5, 5], at[23, 39]), (0x0400, 0x0685, 0x07F7))
        whole = answers.parse_cells("zero page: none; text page 1: rows 0-19 all 40 columns: $00 (row 0: was $A0, "
                                    "except $C1 at column 0; row 20: was $A0; otherwise was $A0)")
        self.assertEqual((len(whole), set(whole.values()), at[19, 39] in whole, at[20, 0] in whole),
                         (800, {0x00}, True, False))
        self.assertEqual(answers.parse_cells("zero page: none; text page 1: none"), {})

    def test_cells_in_prose_or_miscounted_are_not_read(self):
        for text in ("every visible cell of main and auxiliary page 1 written",
                     "row 0 columns 0-3: 'ERR' (normal video) (was $A0)",      # three characters for four cells
                     "row 2 columns 0-2: $AA/$FF (was $A0)",
                     "row 24 column 0: $A0 (was $A0)",
                     "row 0 columns 0-2: 'ERR' (inverse video) (was $A0)"):
            self.assertIsNone(answers.parse_cells("zero page: none; text page 1: " + text), text)
        self.assertIsNone(answers.stated(contract("text80.c3init.entry.001")).cells)

    def test_what_a_contract_states(self):
        st = answers.stated(contract(CLEAN))
        self.assertEqual((st.writes, st.stack, st.cycles),
                         ({0x27: (0xFF, 0x05), 0x26: (0x00, 0x00), 0x2E: (0x00, 0xF0)}, 6, 468))
        self.assertEqual((st.switches["RDTEXT"], st.switches["RDCXROM"], st.switches["RDLCBNK2"]), (1, 0, 1))
        self.assertEqual(answers.stated(contract("monitor.oldrst.entry.001")).s_waiting, 0xE4)

    def test_contracts_without_the_template_are_left_out(self):
        for name in ("basic.print.comma.001", "reset.warm.basic.001", "monitor.lf.002"):
            self.assertIsNone(answers.stated(contract(name)), name)

    def test_every_switch_named_is_one_the_harness_has(self):
        m = contracts.prepare(contract(CLEAN))
        for name, attr in answers.SWITCHES.items():
            self.assertIsInstance(getattr(m.bus.sw, attr), bool, name)


class TestTheRun(unittest.TestCase):
    def test_entered_as_the_lab_entered_it(self):
        # S $F0, and the lab's value before the call in a byte it lists
        # ($2A held $0A there; this harness's fill leaves $00)
        c = contract("monitor.clreol.entry.001")
        seen = answers.run(c, answers.stated(c))
        self.assertEqual((seen.before[0x2A], seen.s, seen.waiting), (0x0A, 0xF0, False))
        self.assertNotIn("sp", c["setup"], "the contract itself is not changed")

    def test_the_setups_own_bytes_are_not_overwritten(self):
        c = contract("monitor.nextcol.entry.001")                # setup: $30 = $11; the answer: $30 $11>$44
        ans = c["reference"]["answers"]
        key = next(k for k, a in ans.items() if a.startswith("zero page:"))
        ans[key] = ans[key].replace("$11>$44", "$77>$44")
        seen = answers.run(c, answers.stated(c))
        self.assertEqual((seen.before[0x30], seen.after[0x30]), (0x11, 0x44))


class TestEachKindOfDifference(unittest.TestCase):
    def test_a_contract_that_agrees_has_none(self):
        c = contract(CLEAN)
        st = answers.stated(c)
        self.assertEqual(answers.compare(st, answers.run(c, st)), {})
        self.assertNotIn(CLEAN, SURVEY[0])

    def test_value(self):
        self.assertEqual(restated(CLEAN, "$2E (MASK) $00>$F0", "$2E (MASK) $00>$0F"),
                         {"value $002E": "reference $0F, here $F0"})

    def test_extra(self):
        self.assertEqual(restated(CLEAN, ", $2E (MASK) $00>$F0", ""),
                         {"extra $002E": "not written by the reference, here $00>$F0"})

    def test_extra_needs_a_changed_value(self):
        # $26 is written with the value it had: leaving it out of the list is no difference
        self.assertEqual(restated(CLEAN, " $26 (GBASL) $00>$00 (2 writes),", ""), {})

    def test_text(self):
        self.assertEqual(restated(CLEAN, "row 2 columns 2-10: $D0", "row 2 columns 2-10: $D1"),
                         {"text row 2": "columns 2-10: reference 'QQQQQQQQQ', here 'PPPPPPPPP'"})
        self.assertEqual(restated(CLEAN, "row 2 columns 2-10: $D0", "row 2 columns 2-10: $00"),
                         {"text row 2": "columns 2-10: reference " + "/".join(["$00"] * 9) + ", here 'PPPPPPPPP'"})

    def test_extra_text(self):
        self.assertEqual(restated(CLEAN, "row 2 columns 2-10: $D0", "row 2 columns 2-9: $D0"),
                         {"extra text row 2": "columns 10: not written by the reference, here 'P'"})
        self.assertEqual(restated(CLEAN, "row 2 columns 2-10: $D0 (was $A0)", "none"),
                         {"extra text row 2": "columns 2-10: not written by the reference, here 'PPPPPPPPP'"})

    def test_extra_text_needs_a_changed_cell(self):
        # CLREOL writes $A0 over $A0 in row 0: leaving the cells out of the answer is no difference
        got = restated("monitor.clreol.entry.001", "row 0 columns 10-39: $A0 (was $A0)", "none")
        self.assertEqual([k for k in got if "text" in k], [])

    def test_the_screen_of_a_contract_that_waits(self):
        # the BRK report's line was two blanks short until this was compared
        # (monitor.brkdef.entry.001 answer 3): a line one column out is seen
        got = restated("monitor.brkdef.entry.001", "columns 0-32: 'FF00-    A=FF X=00 Y=FF P=00 S=FF'",
                       "columns 0-32: 'FF00-     A=FF X=00 Y=FF P=00 S=F'")
        self.assertEqual(got["text row 1"], "columns 0-32: reference 'FF00-     A=FF X=00 Y=FF P=00 S=F', "
                                            "here 'FF00-    A=FF X=00 Y=FF P=00 S=FF'")

    def test_stack(self):
        self.assertEqual(restated(CLEAN, "$01E9-$01EE", "$01E7-$01EE"), {"stack": "reference 8 bytes, here 6"})

    def test_a_switch(self):
        self.assertEqual(restated(CLEAN, "RDTEXT 1", "RDTEXT 0"), {"RDTEXT": "reference 0, here 1"})

    def test_s_while_a_key_is_waited_for(self):
        name = "monitor.oldrst.entry.001"
        self.assertEqual(SURVEY[0][name]["S"], "reference $E4 when waiting, here $E5")
        self.assertNotIn("S", restated(name, "S $E4 when waiting", "S $E5 when waiting"))

    def test_rnd_and_the_stack_page_are_not_judged(self):
        st = answers.Stated(writes={0x4E: (0x00, 0x99), 0x01E0: (0x00, 0x99)})
        seen = answers.Seen(bytes(0x0800), bytes(0x0800), {0x4F}, 0, False, 0xF0, {}, 0)
        self.assertEqual(answers.compare(st, seen), {})


class TestTheRecordedList(unittest.TestCase):
    def setUp(self):
        self.known = json.loads(answers.KNOWN.read_text())

    def test_the_build_differs_exactly_as_recorded(self):
        # A failure here is news, not a nuisance: a difference that came (a
        # change moved the build away from a measurement), went (a point was
        # matched) or changed.  docs/sources.md, "Measured and not matched",
        # says the same in words: change it, then tools/answers.py --update.
        self.assertEqual(answers.against(self.known, answers.recorded(SURVEY[0])), [])

    def test_one_that_comes_goes_or_changes_is_reported(self):
        # (made-up lists: the recorded one holds only the kinds left by a ruling now)
        known = {"a.entry.001": {"value $002A": "reference $A5, here $0A", "value $0035": "reference $00, here $05"},
                 "c.entry.001": {"text row 1": "columns 0-2: reference 'ERR', here 'ER '"}}
        now = copy.deepcopy(known)
        now["b.entry.001"] = {"value $002E": "reference $F0, here $0F"}
        del now["a.entry.001"]["value $002A"]
        now["a.entry.001"]["value $0035"] = "reference $00, here $06"
        del now["c.entry.001"]
        self.assertEqual(answers.against(known, now), [
            "new: b.entry.001 value $002E: reference $F0, here $0F",
            "gone (matched now?): a.entry.001 value $002A: was reference $A5, here $0A",
            "gone (matched now?): c.entry.001 text row 1: was columns 0-2: reference 'ERR', here 'ER '",
            "changed: a.entry.001 value $0035: was reference $00, here $05; now reference $00, here $06"])
        self.assertEqual(answers.against(known, known), [])

    def test_the_kinds_left_by_a_ruling_are_recorded_without_figures(self):
        # owner, 2026-12-18: stack use, S at the key wait and INTCXROM during
        # it stay as known inconsistencies.  A figure that moves is no report;
        # a contract that starts or stops differing is.
        a = {"x.entry.001": {"stack": "reference 6 bytes, here 7", "value $002A": "reference $A5, here $0A"}}
        b = {"x.entry.001": {"stack": "reference 6 bytes, here 9", "value $002A": "reference $A5, here $0A"}}
        self.assertEqual(answers.recorded(a), answers.recorded(b))
        self.assertEqual(answers.recorded(a)["x.entry.001"],
                         {"stack": answers.LEFT_TEXT, "value $002A": "reference $A5, here $0A"})
        gone = {"x.entry.001": {"value $002A": "reference $A5, here $0A"}}
        self.assertEqual(answers.against(answers.recorded(a), answers.recorded(gone)),
                         [f"gone (matched now?): x.entry.001 stack: was {answers.LEFT_TEXT}"])
        self.assertEqual(answers.against(answers.recorded(gone), answers.recorded(a)),
                         [f"new: x.entry.001 stack: {answers.LEFT_TEXT}"])
        for kind in answers.LEFT:
            self.assertTrue(any(kind in kinds for kinds in SURVEY[0].values()), kind)

    def test_the_list_is_not_empty_by_accident(self):
        # the kinds left by the ruling are there, so a tool that finds nothing fails here
        for kind in answers.LEFT:
            self.assertTrue(any(kind in kinds for kinds in self.known.values()), kind)
        self.assertGreater(len(SURVEY[1]), 40, "cycles are read from the answers too")


if __name__ == "__main__":
    unittest.main()
