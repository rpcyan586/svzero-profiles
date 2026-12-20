#!/usr/bin/env python3
"""The 1.3.7 Z reference refine is wired in once, in the right place.

z_reference.cfg (operator, 2026-12-06): after G28 Z and the mesh, the tare-tap
(4 touches at 0.5 mm/s) against the eddy at Sovol's tap point, Z moved by
(R - E) - C with C learned over the first prints. Its branches are rendered by
tools/check-macros.py; these tests pin the structure that rendering can't see:
which bundle carries it, where START_PRINT calls it, and the calibration and
brush taps it relies on.
"""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).parents[1]
B137 = (ROOT / "bundles/klipper/svzero-1.3.7.cfg").read_text(encoding="utf-8")
B14 = (ROOT / "bundles/klipper/svzero-1.4.x.cfg").read_text(encoding="utf-8")
START = (ROOT / "klipper/config/start_print.cfg").read_text(encoding="utf-8")
ZREF = (ROOT / "klipper/config/z_reference.cfg").read_text(encoding="utf-8")


def code(text):
    """Lines that are not comments."""
    return "\n".join(ln for ln in text.splitlines() if not ln.lstrip().startswith("#"))


class ZReference(unittest.TestCase):
    def test_bundles(self):
        self.assertIn("[gcode_macro _SVZERO_ZREF]", B137)
        # 1.4.x carries START_PRINT's guarded call, never the macros.
        self.assertNotIn("[gcode_macro _SVZERO_ZREF", B14)

    def test_start_print_order(self):
        body = code(START)
        cal = body.index("Z_OFFSET_CALIBRATION METHOD=force_overlay BED_TEMP")
        mesh = body.index("BED_MESH_CALIBRATE", cal)
        ref = body.index("_SVZERO_ZREF", mesh)
        self.assertLess(cal, mesh)
        self.assertLess(mesh, ref)
        # Nothing after the refine re-homes Z or sets an absolute offset.
        tail = body[ref:]
        self.assertNotRegex(tail, r"\bG28\b")
        self.assertNotRegex(tail, r"SET_GCODE_OFFSET Z=")

    def test_calibration_one_touch_on_the_tap(self):
        line = next(ln for ln in code(START).splitlines()
                    if "Z_OFFSET_CALIBRATION METHOD=force_overlay" in ln)
        self.assertIn("SAMPLES=1", line)
        eddy = next(ln for ln in code(START).splitlines()
                    if "Z_OFFSET_CALIBRATION" in ln and "force_overlay" not in ln)
        self.assertNotIn("SAMPLES", eddy)

    def test_adjust_after_restore(self):
        body = code(ZREF)
        main = body.split("[gcode_macro _SVZERO_ZREF]")[1].split("[gcode_macro")[0]
        self.assertLess(main.index("RESTORE_GCODE_STATE NAME=svzero_zref"),
                        main.index("\n    _SVZERO_ZREF_APPLY"))
        self.assertEqual(len(re.findall(r"SET_GCODE_OFFSET", body)), 2)  # the command and its RESPOND
        # Travel limits raised on entry, restored before the adjustment.
        self.assertLess(main.index("SET_VELOCITY_LIMIT VELOCITY={pr.max_velocity}"), main.index("G1 Z5"))
        self.assertLess(main.index("RESTORE_GCODE_STATE NAME=svzero_zref"),
                        main.index("SET_VELOCITY_LIMIT VELOCITY={th.max_velocity}"))
        self.assertNotIn("F9000", body)
        self.assertNotIn("SET_GCODE_OFFSET Z=", body)

    def test_brush_final_tap(self):
        self.assertIn('variable_probe_final_args: "SAMPLES=1 PROBE_SPEED=3"', B137)
        self.assertIn('variable_probe_final_args: ""', B14)
        self.assertIn("{b.probe} {b.probe_final_args}", B137)


if __name__ == "__main__":
    unittest.main()
