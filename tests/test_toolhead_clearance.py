#!/usr/bin/env python3
"""By-object clearances come from the toolhead measured in Sovol's CAD, per slicer.

source/toolhead-clearance.json holds the Zero's toolhead and gantry, measured from
Sovol's full-printer STEP, and says how each slicer's collision model takes them
(operator, 2026-12-29). tools/generate.py computes every value; these tests hold
the derivation to the geometry it has to cover, and every artefact to the
derivation for its slicer.
"""
import importlib.util
import json
from pathlib import Path
import re
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("generate", ROOT / "tools/generate.py")
G = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(G)

DATA = G.load("toolhead-clearance.json")
GEO = DATA["geometry"]
WANT = G.toolhead_clearances(DATA)
SS_KEYS = ("extruder_clearance_radius", "extruder_clearance_height")


def ini_sections(text):
    out, sec = {}, None
    for line in text.splitlines():
        m = re.match(r"^\[(.+)\]\s*$", line)
        if m:
            sec = out.setdefault(m.group(1), {})
        elif sec is not None and " = " in line:
            k, v = line.split(" = ", 1)
            sec[k.strip()] = v.strip()
    return out


def flat_ini(path):
    kv = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if " = " in line and not line.startswith(("#", ";", "[")):
            k, v = line.split(" = ", 1)
            kv[k.strip()] = v.strip()
    return kv


def yaml_values(text):
    return {k: v for k, v in re.findall(r"(?m)^\s*(extruder_clearance_\w+):\s*(\S+)\s*$", text)}


class DerivationTests(unittest.TestCase):
    def test_superslicer_covers_the_toolhead_below_the_gantry(self):
        ss = WANT["superslicer"]
        self.assertGreaterEqual(float(ss["extruder_clearance_radius"]), GEO["body_reach_below_gantry"])
        self.assertLessEqual(float(ss["extruder_clearance_height"]), GEO["gantry_underside"])

    def test_prusaslicer_square_holds_the_whole_toolhead_and_the_gantry(self):
        ps = WANT["prusaslicer"]
        r = float(ps["extruder_clearance_radius"])
        self.assertGreaterEqual(r, GEO["body_half_width"])
        self.assertGreaterEqual(r, GEO["gantry_far_edge"])
        self.assertLessEqual(float(ps["extruder_clearance_height"]), GEO["gantry_underside"])

    def test_orca_keeps_every_object_but_the_last_under_the_gantry(self):
        o = WANT["orca"]
        self.assertEqual(o["extruder_clearance_height_to_lid"], o["extruder_clearance_height_to_rod"])
        self.assertLessEqual(float(o["extruder_clearance_height_to_rod"]), GEO["gantry_underside"])
        self.assertLessEqual(float(o["nozzle_height"]), GEO["nozzle_cone_top"])
        self.assertGreaterEqual(float(o["extruder_clearance_dist_to_rod"]), GEO["gantry_far_edge"])
        self.assertEqual(o["extruder_clearance_radius"], WANT["superslicer"]["extruder_clearance_radius"])

    def test_the_master_types_no_clearance(self):
        doc = json.loads((ROOT / "source/presets.json").read_text(encoding="utf-8"))
        for frag in doc["fragments"]:
            with self.subTest(fragment=frag.get("id")):
                self.assertFalse(set(frag.get("values", {})) & set(SS_KEYS))


class ArtefactTests(unittest.TestCase):
    def check_ini_bundle(self, path, want):
        secs = ini_sections(path.read_text(encoding="utf-8"))
        self.assertEqual({k: secs["printer:*SV Zero Base*"].get(k) for k in want}, want)
        others = [s for s, kv in secs.items()
                  if s.startswith("printer:") and s != "printer:*SV Zero Base*" and set(kv) & set(want)]
        self.assertEqual(others, [])

    def test_superslicer_bundle_and_presets(self):
        self.check_ini_bundle(ROOT / "bundles/SVZero_SuperSlicer.ini", WANT["superslicer"])
        files = sorted((ROOT / "bundles/ss-presets/printer").glob("SV Zero *.ini"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(preset=f.name):
                kv = flat_ini(f)
                self.assertEqual({k: kv.get(k) for k in SS_KEYS}, WANT["superslicer"])

    def test_prusaslicer_bundles_and_presets(self):
        for path in ("bundles/SVZero_PrusaSlicer.ini", "bundles/ps-vendor/SVZero.ini"):
            with self.subTest(bundle=path):
                self.check_ini_bundle(ROOT / path, WANT["prusaslicer"])
        files = sorted((ROOT / "bundles/ps-presets/printer").glob("SV Zero *.ini"))
        self.assertTrue(files)
        for f in files:
            with self.subTest(preset=f.name):
                kv = flat_ini(f)
                self.assertEqual({k: kv.get(k) for k in SS_KEYS}, WANT["prusaslicer"])

    def test_prusaslicer3_bundle_and_zip(self):
        want = {k: "%.1f" % float(v) for k, v in WANT["prusaslicer"].items()}
        yaml = (ROOT / "bundles/ps3/SVZero/preset-printer-svzero.yaml").read_text(encoding="utf-8")
        self.assertEqual(yaml_values(yaml), want)
        with zipfile.ZipFile(ROOT / "bundles/SVZero_PrusaSlicer3.zip") as z:
            names = [n for n in z.namelist() if n.endswith("preset-printer-svzero.yaml")]
            self.assertEqual(len(names), 1)
            self.assertEqual(yaml_values(z.read(names[0]).decode("utf-8")), want)

    def test_orca_vendor_machines(self):
        files = sorted((ROOT / "bundles/orca-vendor/SVZero/machine").glob("SV Zero*nozzle.json"))
        self.assertEqual(len(files), 14)
        for f in files:
            with self.subTest(machine=f.name):
                m = json.loads(f.read_text(encoding="utf-8"))
                self.assertEqual({k: m.get(k) for k in WANT["orca"]}, WANT["orca"])


if __name__ == "__main__":
    unittest.main()
