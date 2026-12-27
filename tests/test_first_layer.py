#!/usr/bin/env python3
"""The first layer as volumetric rates (source/model.json first_layer).

Operator, 2026-12-26: walls 4.6 and infill 9.6 mm3/s on a 0.50 x 0.25 bead on
the 0.4 (125% of every nozzle), as flow targets the generator turns into each
preset's speeds, and the purge ring at the first layer's wall rate. Then:
"accelerations - and flows - should still be proportional to profile quality",
so the rates are Standard's and the other tiers scale by flow_utilisation, and
the first-layer acceleration follows each tier's outer wall.
"""
import glob
import importlib.util
import json
import re
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("generate", ROOT / "tools/generate.py")
G = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(G)

MODEL = G.load("model.json")
FL = MODEL["first_layer"]
PRESET = re.compile(r"print:SV Zero (\d\.\d+)n - ([\d.]+)mm \((\w+)\)")
UTIL = MODEL["flow_model"]["flow_utilisation"]


def ps_presets():
    ps = G.parse_ini(ROOT / "bundles/SVZero_PrusaSlicer.ini")
    for name in ps:
        m = PRESET.match(name)
        if m:
            yield name, float(m.group(1)), m.group(3), G.flatten(ps, name)


def share(tier):
    """A tier's first-layer rates over the anchor tier's."""
    return UTIL.get(tier, 1.0) / UTIL[FL["anchor_tier"]]


def macro_rate(speed, width, height, nozzle):
    """PURGE_LINE's first-layer rate from FL_SPEED, FL_W and FL_H as the slicer
    prints them, the arithmetic of purge_line.cfg; None where it falls back."""
    if speed.endswith("%"):
        return None
    w = float(width[:-1]) / 100 * nozzle if width.endswith("%") else float(width)
    h = float(height[:-1]) / 100 * nozzle if height.endswith("%") else float(height)
    return float(speed) * G.bead_section(w, h)


class FirstLayerTests(unittest.TestCase):
    def test_the_04_runs_the_operators_rates_on_its_bead(self):
        ps = G.flatten(G.parse_ini(ROOT / "bundles/SVZero_PrusaSlicer.ini"),
                       "print:SV Zero 0.4n - 0.20mm (Standard)")
        self.assertEqual(ps["first_layer_extrusion_width"], "0.5")
        self.assertEqual(ps["first_layer_height"], "0.25")
        self.assertEqual(ps["first_layer_speed"], "41.2")
        self.assertEqual(ps["first_layer_infill_speed"], "86.0")
        orca = json.loads((ROOT / "bundles/orca-vendor/SVZero/process"
                           / "0.20mm Standard @SV Zero 0.4 nozzle.json").read_text())
        self.assertEqual(orca["initial_layer_line_width"], "0.5")
        self.assertEqual(orca["initial_layer_speed"], "41.2")
        self.assertEqual(orca["initial_layer_infill_speed"], "86.0")

    def test_every_dialect_emits_the_same_first_layer(self):
        ss = G.parse_ini(ROOT / "bundles/SVZero_SuperSlicer.ini")
        orca = {json.loads(Path(f).read_text())["name"]: json.loads(Path(f).read_text())
                for f in glob.glob(str(ROOT / "bundles/orca-vendor/SVZero/process/* @SV Zero *.json"))}
        n = 0
        for name, noz, tier, ps in ps_presets():
            native = G.flatten(ss, name)
            lh = PRESET.match(name).group(2)
            machine = G.printer_for(MODEL, "%g" % noz if noz != 1.0 else "1.0", tier, orca=True)
            o = orca["%smm %s @%s" % (lh, tier, machine)]
            with self.subTest(preset=name):
                self.assertEqual(native["first_layer_speed"], ps["first_layer_speed"])
                self.assertEqual(native["first_layer_infill_speed"], ps["first_layer_infill_speed"])
                self.assertEqual(o["initial_layer_speed"], ps["first_layer_speed"])
                self.assertEqual(o["initial_layer_infill_speed"], ps["first_layer_infill_speed"])
                # Orca's skirt is a first-layer line too; its own default is 50.
                self.assertEqual(o["skirt_speed"], ps["first_layer_speed"])
                self.assertEqual(native["brim_speed"], ps["first_layer_speed"])
                self.assertEqual(native["first_layer_extrusion_width"], FL["width"])
                self.assertAlmostEqual(float(ps["first_layer_extrusion_width"]), 1.25 * noz, places=4)
            n += 1
        self.assertEqual(n, len(G.expected_presets(MODEL)))

    def test_flows_are_the_reference_rates_until_the_tier_flow_caps_them(self):
        rb = FL["reference_bead"]
        a_ref = G.bead_section(rb["width"], rb["height"])
        for name, noz, tier, ps in ps_presets():
            a = G.bead_section(float(ps["first_layer_extrusion_width"]), float(ps["first_layer_height"]))
            wall, infill = float(ps["first_layer_speed"]), float(ps["first_layer_infill_speed"])
            budget = G.tier_flow(MODEL, tier, noz)
            with self.subTest(preset=name):
                # The reference bead's speeds scaled for the tier, never faster.
                self.assertLessEqual(wall, round(share(tier) * FL["wall_flow"] / a_ref, 1) + 0.05)
                self.assertLessEqual(infill, round(share(tier) * FL["infill_flow"] / a_ref, 1) + 0.05)
                # The tier's flow is the ceiling, within the tenths rounding.
                self.assertLessEqual(infill * a, budget + 0.05 * a + 1e-9)
                # Never faster than the same feature on other layers.
                ext, perim = float(ps["external_perimeter_speed"]), float(ps["perimeter_speed"])
                solid = float(ps["solid_infill_speed"])
                self.assertLessEqual(wall, min(ext, perim) + 0.05)
                self.assertLessEqual(infill, solid + 0.05)
                # Walls and infill keep their ratio where only the flow cap binds.
                if wall < min(ext, perim) - 0.05 and infill < solid - 0.05:
                    self.assertAlmostEqual(infill / wall, FL["infill_flow"] / FL["wall_flow"], delta=0.03)
                # Orca refuses a first-layer speed under 1 mm/s.
                self.assertGreaterEqual(wall, 1.0)

    def test_first_layer_flows_follow_the_tier(self):
        # On the 0.4 no cap binds below Strength: Fine runs half of Standard,
        # Optimal and Strength 0.7, Draft the same as Standard.
        flows = {}
        for name, noz, tier, ps in ps_presets():
            if noz == 0.4:
                a = G.bead_section(float(ps["first_layer_extrusion_width"]), float(ps["first_layer_height"]))
                flows.setdefault(tier, set()).add(round(float(ps["first_layer_speed"]) * a, 1))
        self.assertEqual(flows["Standard"], {4.6})
        self.assertEqual(flows["Draft"], {4.6})
        self.assertEqual(flows["Optimal"], {3.2})
        self.assertEqual(flows["Fine"], {2.3})
        self.assertTrue(all(f <= 3.25 for f in flows["Strength"]))

    def test_first_layer_acceleration_follows_the_outer_wall(self):
        ps = G.parse_ini(ROOT / "bundles/SVZero_PrusaSlicer.ini")
        want = {"Fine": 348, "Optimal": 907, "Strength": 907, "Standard": 1000,
                "Draft": 4000, "Precision": 333}
        for name, noz, tier, flat in ps_presets():
            with self.subTest(preset=name):
                got = float(flat["first_layer_acceleration"])
                ratio = got / float(flat["external_perimeter_acceleration"])
                if tier == "Precision":
                    # Prusa's Core One 0.25 DETAIL proportions, every nozzle.
                    self.assertAlmostEqual(ratio, 333 / 533, delta=0.002)
                elif noz >= 0.4:
                    self.assertEqual(got, want[tier])
                    self.assertAlmostEqual(ratio, 1000 / 2875, delta=0.002)
                else:
                    # The small nozzles keep the SV08 0.2 anchor's 3000 of 8000.
                    self.assertAlmostEqual(ratio, 0.375, delta=0.002)

    def test_big_nozzles_no_longer_crawl(self):
        # The 10.5% multiplier ran the 1.4's outer wall at 1.1 mm/s.
        for name, noz, tier, ps in ps_presets():
            if noz >= 0.8:
                with self.subTest(preset=name):
                    self.assertGreaterEqual(float(ps["first_layer_speed"]), 7.0)

    def test_no_preset_keeps_a_first_layer_percentage(self):
        for path in [ROOT / "bundles/SVZero_SuperSlicer.ini", ROOT / "bundles/SVZero_PrusaSlicer.ini"]:
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith(("first_layer_speed =", "first_layer_infill_speed =")):
                    with self.subTest(path=path.name, line=line):
                        self.assertNotIn("%", line)

    def test_the_ring_reads_each_presets_own_first_layer(self):
        # What PURGE_LINE computes from the values each dialect prints equals
        # that preset's first-layer wall flow: SuperSlicer prints the width as
        # 125%, PrusaSlicer and Orca in mm.
        ss = G.parse_ini(ROOT / "bundles/SVZero_SuperSlicer.ini")
        orca = {json.loads(Path(f).read_text())["name"]: json.loads(Path(f).read_text())
                for f in glob.glob(str(ROOT / "bundles/orca-vendor/SVZero/process/* @SV Zero *.json"))}
        for name, noz, tier, ps in ps_presets():
            a = G.bead_section(float(ps["first_layer_extrusion_width"]), float(ps["first_layer_height"]))
            wall = float(ps["first_layer_speed"]) * a
            native = G.flatten(ss, name)
            lh = PRESET.match(name).group(2)
            machine = G.printer_for(MODEL, "%g" % noz if noz != 1.0 else "1.0", tier, orca=True)
            o = orca["%smm %s @%s" % (lh, tier, machine)]
            with self.subTest(preset=name):
                # PrusaSlicer 2's start G-code reads the speed from here.
                self.assertEqual(ps["first_layer_speed_over_raft"], ps["first_layer_speed"])
                for got in (
                        macro_rate(ps["first_layer_speed_over_raft"], ps["first_layer_extrusion_width"],
                                   ps["first_layer_height"], noz),
                        macro_rate(native["first_layer_speed"], native["first_layer_extrusion_width"],
                                   native["first_layer_height"], noz),
                        macro_rate(o["initial_layer_speed"], o["initial_layer_line_width"],
                                   o["initial_layer_print_height"], noz)):
                    self.assertIsNotNone(got)
                    self.assertAlmostEqual(got, wall, delta=0.01)

    def test_every_start_gcode_passes_the_first_layer(self):
        paths = [ROOT / "bundles/SVZero_SuperSlicer.ini", ROOT / "bundles/SVZero_PrusaSlicer.ini"]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/orca-vendor/SVZero/machine/*.json"))]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/ps-presets/printer/*.ini"))]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/ss-presets/printer/*.ini"))]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/ps-vendor/**/*.ini"), recursive=True)]
        # PrusaSlicer 2 reads the speed through first_layer_speed_over_raft,
        # which a migrated project resolves in PrusaSlicer 3 (generate.py
        # PS2_FL_SPEED); SuperSlicer reads first_layer_speed itself.
        ss_args = "FL_SPEED=[first_layer_speed] FL_W=[first_layer_extrusion_width] FL_H=[first_layer_height] "
        ps_args = ss_args.replace("[first_layer_speed]", "[first_layer_speed_over_raft]")
        orca_args = ("FL_SPEED=[initial_layer_speed] FL_W=[initial_layer_line_width]"
                     " FL_H=[initial_layer_print_height] ")
        seen = 0
        for path in paths:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertNotIn("@@PURGE_RATE@@", text)
                # The command at a line start, not ";---Purge. PURGE_LINE owns ...".
                for m in re.finditer(r"(?:^|\n|\\n)PURGE_LINE ([^\n\\]*)", text):
                    args = m.group(1)
                    self.assertNotIn("RATE=", args)
                    want = (orca_args if path.suffix == ".json" else
                            ss_args if "SuperSlicer" in path.name or "ss-presets" in str(path) else ps_args)
                    self.assertTrue(args.startswith(want), (path.name, args))
                    seen += 1
        self.assertGreater(seen, 10)


if __name__ == "__main__":
    unittest.main()
