"""A SuperSlicer default must not reach OrcaSlicer as if someone had chosen it.

The presets were first written for SuperSlicer, so a value that only restates
SuperSlicer's default can be translated into an Orca key whose own default, and
sometimes whose meaning, is different. Orca shipped 80% bridge density that way.
"""
import glob
import json
import os
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
KEYMAP = json.load(open(os.path.join(ROOT, "source", "keymap.json"), encoding="utf-8"))


def processes():
    for sub in ("orca", os.path.join("orca-vendor", "SVZero", "process")):
        for path in sorted(glob.glob(os.path.join(ROOT, "bundles", sub, "*.json"))):
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
            if doc.get("type") == "process" and doc.get("instantiation") == "true":
                yield path, doc


class CarriedDefaults(unittest.TestCase):
    EXPECTED = {
        "bridge_density": "100%",
        "min_width_top_surface": "300%",
        "infill_wall_overlap": "15%",
        "infill_anchor": "400%",
    }

    def test_every_orca_process_states_the_chosen_value(self):
        seen = 0
        for path, doc in processes():
            seen += 1
            for key, want in self.EXPECTED.items():
                self.assertEqual(doc.get(key), want, "%s in %s" % (key, path))
        self.assertGreaterEqual(seen, 56)

    def test_bridge_density_is_not_superslicers_floor(self):
        """bridge_overlap_min is a floor under bridge_overlap, not a density."""
        self.assertNotIn("bridge_overlap_min", KEYMAP["mapped"].values())
        self.assertNotIn("bridge_density", KEYMAP["mapped"])


if __name__ == "__main__":
    unittest.main()
