#!/usr/bin/env python3
"""COOLDOWN_ARM follows START_PRINT in every slicer's start G-code.

START_PRINT runs _CHAMBER_AUTOSTART, which runs COOLDOWN_ABORT to kill a ramp
the previous job may still be walking, and with no ramp running COOLDOWN_ABORT
clears the cooldown policy as well (klipper/config/cooldown.cfg). An arm
emitted before START_PRINT is therefore erased on every print: until
2026-12-26 the material came back only through the spool lookup, and an
explicit BED_RATE, CHAMBER_RATE or FINAL never reached END_PRINT. These tests
read the generated bundles, so a dialect that arms too early fails here.
"""

import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).parents[1]
_spec = importlib.util.spec_from_file_location("nozzle_growth_tests",
                                               ROOT / "tests/test_nozzle_growth.py")
_ng = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ng)
start_gcodes = _ng.start_gcodes
FAMILIES = _ng.FAMILIES


class CooldownArmTest(unittest.TestCase):
    def test_every_slicer_arms_once_after_start_print(self):
        found = start_gcodes()
        seen = {part for path in found for part in path.parts}
        self.assertEqual(FAMILIES - seen, set())
        for path, values in found.items():
            for g in values:
                with self.subTest(path=str(path)):
                    lines = [line.strip() for line in g.split("\n")]
                    arms = [i for i, line in enumerate(lines) if line.startswith("COOLDOWN_ARM")]
                    self.assertEqual(len(arms), 1, "one COOLDOWN_ARM line")
                    self.assertIn("START_PRINT", lines)
                    self.assertGreater(arms[0], lines.index("START_PRINT"),
                                       "COOLDOWN_ARM must follow START_PRINT")

    def test_the_authored_master_arms_after_start_print(self):
        # The source every emitter starts from, and what slice-harness.py's
        # SuperSlicer master pass slices without the emitters' insertions.
        import json
        doc = json.loads((ROOT / "source/presets.json").read_text(encoding="utf-8"))
        g = doc["fragments"][0]["values"]["start_gcode"]
        lines = [line.strip() for line in g.split("\\n")]
        arms = [i for i, line in enumerate(lines) if line.startswith("COOLDOWN_ARM")]
        self.assertEqual(len(arms), 1)
        self.assertGreater(arms[0], lines.index("START_PRINT"))

    def test_the_macro_says_why(self):
        text = (ROOT / "klipper/config/cooldown.cfg").read_text(encoding="utf-8")
        head = text.split("[gcode_macro COOLDOWN_ARM]", 1)[1].split("gcode:", 1)[0]
        self.assertIn("AFTER the START_PRINT line", head)


if __name__ == "__main__":
    unittest.main()
