#!/usr/bin/env python3
"""The first layer as volumetric rates (source/model.json first_layer).

Operator, 2026-12-26: walls 4.6 and infill 9.6 mm3/s on a 0.50 x 0.25 bead on
the 0.4 (125% of every nozzle), as flow targets the generator turns into each
preset's speeds, and the purge ring at the first layer's wall rate.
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
RATE = re.compile(r"PURGE_LINE RATE=(\{[^}]*\})")


def ps_presets():
    ps = G.parse_ini(ROOT / "bundles/SVZero_PrusaSlicer.ini")
    for name in ps:
        m = PRESET.match(name)
        if m:
            yield name, float(m.group(1)), m.group(3), G.flatten(ps, name)


def evaluate(expr, nozzle):
    """The slicer's value of a RATE expression on one nozzle."""
    body = expr.strip("{}").replace("nozzle_diameter[0]", repr(nozzle))
    return eval(body, {"__builtins__": {}}, {"min": min})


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
                # The reference bead's speeds, never faster.
                self.assertLessEqual(wall, round(FL["wall_flow"] / a_ref, 1))
                self.assertLessEqual(infill, round(FL["infill_flow"] / a_ref, 1))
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

    def test_purge_rate_is_the_first_layer_wall_rate(self):
        ss = G.parse_ini(ROOT / "bundles/SVZero_SuperSlicer.ini")
        walls = {}
        for name, noz, tier, ps in ps_presets():
            a = G.bead_section(float(ps["first_layer_extrusion_width"]), float(ps["first_layer_height"]))
            printer = G.printer_for(MODEL, PRESET.match(name).group(1), tier)
            walls.setdefault(printer, set()).add(round(float(ps["first_layer_speed"]) * a, 1))
        for printer, flows in sorted(walls.items()):
            g = G.flatten(ss, "printer:" + printer)["start_gcode"]
            rates = RATE.findall(g)
            noz = float(re.search(r"(\d\.\d+)n$", printer).group(1))
            with self.subTest(printer=printer):
                self.assertEqual(len(rates), 1)
                # The ring is per printer: the fastest first-layer walls of its
                # tiers. A tier whose own outer wall is slower lays its first-
                # layer walls under it (the 1.0's Fine and Strength).
                rate, wall = evaluate(rates[0], noz), max(flows)
                if noz >= 0.4:
                    self.assertAlmostEqual(rate, wall, delta=0.1)
                else:
                    # Their first layer runs at 80% of the bore; the ring
                    # scales by area and stays under the walls.
                    self.assertLessEqual(rate, wall + 0.05)
                    self.assertGreaterEqual(rate, 0.75 * wall)

    def test_every_start_gcode_passes_rate_and_no_slot_survives(self):
        paths = [ROOT / "bundles/SVZero_SuperSlicer.ini", ROOT / "bundles/SVZero_PrusaSlicer.ini"]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/orca-vendor/SVZero/machine/*.json"))]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/ps-presets/printer/*.ini"))]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/ss-presets/printer/*.ini"))]
        paths += [Path(p) for p in glob.glob(str(ROOT / "bundles/ps-vendor/**/*.ini"), recursive=True)]
        seen = 0
        for path in paths:
            text = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertNotIn(G.PURGE_RATE_SLOT, text)
                # The command at a line start, not ";---Purge. PURGE_LINE owns ...".
                for m in re.finditer(r"(?:^|\n|\\n)PURGE_LINE (\S+)", text):
                    self.assertTrue(m.group(1).startswith("RATE={min("), m.group(0))
                    seen += 1
        self.assertGreater(seen, 10)


if __name__ == "__main__":
    unittest.main()
