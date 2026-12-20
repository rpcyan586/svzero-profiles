#!/usr/bin/env python3
"""Regression checks for incomplete nozzle additions and generated geometry."""
import contextlib
import importlib.util
import io
import json
import re
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("generate", ROOT / "tools/generate.py")
G = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(G)


class ProfileGenerationTests(unittest.TestCase):
    def test_orca_filament_temperatures_sit_inside_their_root_range(self):
        # Orca flags a temperature outside nozzle_temperature_range_low/high.
        # Sovol's roots carried the stock Zero's (PLA 190-210, ABS 235-240)
        # while the presets print up to 245 and 280.
        d = ROOT / "bundles/orca-vendor/SVZero/filament"
        docs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in d.glob("*.json")}

        def resolved(name, key):
            while name:
                if key in docs[name]:
                    return float(docs[name][key][0])
                name = docs[name].get("inherits")
            self.fail("%s: no %s anywhere in its chain" % (name, key))

        m, n = G.ORCA_TEMP_RANGE_MARGIN, 0
        for name, doc in sorted(docs.items()):
            if name.startswith("fdm_"):
                continue
            lo, hi = (resolved(name, k) for k in G.ORCA_TEMP_RANGE)
            for key in G.ORCA_TEMP_KEYS:
                t = resolved(name, key)
                self.assertTrue(lo <= t - m and t + m <= hi,
                                "%s %s %g outside %g-%g by the %d C margin" % (name, key, t, lo, hi, m))
                n += 1
        self.assertGreaterEqual(n, 20)
        # Widened, never narrowed: Sovol's own range stays inside ours.
        for root in G.ORCA_FILAMENT_ROOTS:
            pinned = json.loads((ROOT / "source/vendor-profiles/Sovol/filament" / (root + ".json"))
                                .read_text(encoding="utf-8"))
            if G.ORCA_TEMP_RANGE[0] in pinned:
                lo, hi = (float(docs[root][k][0]) for k in G.ORCA_TEMP_RANGE)
                self.assertLessEqual(lo, float(pinned[G.ORCA_TEMP_RANGE[0]][0]), root)
                self.assertGreaterEqual(hi, float(pinned[G.ORCA_TEMP_RANGE[1]][0]), root)

    def test_superslicer_tool_name_is_a_klipper_extruder(self):
        # SuperSlicer writes SET_PRESSURE_ADVANCE ... EXTRUDER=<tool_name> for
        # any filament with a nonzero PA, and Klipper rejects a name that is
        # not a configured extruder, stopping the print. "brass" shipped from
        # 2.0.1 to 2.1.1. Empty is SuperSlicer's default and writes "extruder".
        # tool_name is a string vector, so the empty element is written quoted,
        # `""`, as SuperSlicer's own escape_strings_cstyle writes it.
        bad = []
        for path in sorted((ROOT / "bundles/ss-presets/printer").glob("*.ini")) + [ROOT / "bundles/SVZero_SuperSlicer.ini"]:
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.startswith("tool_name ="):
                    value = line.split("=", 1)[1].strip()
                    if len(value) >= 2 and value[0] == value[-1] == '"':
                        value = value[1:-1]
                    if value not in ("", "extruder"):
                        bad.append("%s: %s" % (path.name, value))
        self.assertEqual(bad, [])

    def test_speed_chain_rounds_only_after_computation(self):
        source = {"default_speed": "31.1", "perimeter_speed": "68%",
                  "external_perimeter_speed": "83%", "travel_speed": "1000",
                  "first_layer_speed": "10.5%"}
        resolved = G.resolve_speeds(source)
        self.assertEqual(resolved["perimeter_speed"], "21.1")
        # 31.1 * .68 * .83 = 17.55284; rounding the middle value gives 17.5.
        self.assertEqual(resolved["external_perimeter_speed"], "17.6")
        self.assertEqual(resolved["travel_speed"], "1000")
        self.assertEqual(source["perimeter_speed"], "68%")
        ps = dict(source, default_acceleration="26301", perimeter_acceleration="83%")
        G.ps_absolutise_speeds(ps)
        self.assertEqual(ps["external_perimeter_speed"], "17.6")
        self.assertEqual(ps["perimeter_acceleration"], "21829.8")
        self.assertEqual(ps["first_layer_speed"], "10.5%")
        self.assertEqual(G.resolve_speeds({"default_speed": "500", "perimeter_speed": "68%"})
                         ["perimeter_speed"], "340.0")

    def test_orca_first_layer_uses_unrounded_feature_speed(self):
        model = G.load("model.json")
        sections = G.sections_from_tree(G.load("presets.json"), model)
        name = "print:SV Zero 0.4n - 0.20mm (Standard)"
        sections[name].update(default_speed="31.1", perimeter_speed="68%",
                              first_layer_speed="75%", first_layer_infill_speed="0")
        with tempfile.TemporaryDirectory() as tmp:
            G.emit_orca(model, sections, G.load("keymap.json"), tmp)
            preset = json.loads((Path(tmp) / "0.20mm Standard @SV Zero 0.4 nozzle.json").read_text())
        self.assertEqual(preset["inner_wall_speed"], "21.1")
        # 21.148 * .75 = 15.861, rather than 21.1 * .75 = 15.825.
        self.assertEqual(preset["initial_layer_speed"], "15.9")

    def test_motion_rounding_preserves_geometry_and_calibration(self):
        preset = {"first_layer_height": "62.5%", "perimeter_extrusion_width": "112.5%",
                  "bridge_flow_ratio": "95%", "extrusion_multiplier": "0.98",
                  "filament_pressure_advance": "0.036", "filament_diameter": "1.75",
                  "resolution": "0.012", "min_layer_height": "20%", "max_layer_height": "80%"}
        G.ps_percent_to_mm(preset, "SV Zero 0.5n")
        self.assertEqual(preset, {"first_layer_height": "0.3125", "perimeter_extrusion_width": "0.5625",
                                 "bridge_flow_ratio": "0.95", "extrusion_multiplier": "0.98",
                                 "filament_pressure_advance": "0.036", "filament_diameter": "1.75",
                                 "resolution": "0.012", "min_layer_height": "0.1", "max_layer_height": "0.4"})

    def test_emitted_motion_precision_and_native_percentages(self):
        vendor = ROOT / "bundles/orca-vendor/SVZero/process"
        derived = ("inner_wall_speed", "outer_wall_speed", "sparse_infill_speed",
                   "internal_solid_infill_speed", "top_surface_speed", "small_perimeter_speed",
                   "gap_infill_speed", "initial_layer_speed", "initial_layer_infill_speed",
                   "bridge_speed", "outer_wall_acceleration", "top_surface_acceleration")
        presets = [json.loads(p.read_text()) for p in vendor.glob("* @SV Zero *.json")]
        model_ = G.load("model.json")
        self.assertEqual(len(presets), len(G.expected_presets(model_)))
        for preset in presets:
            for key in derived:
                with self.subTest(preset=preset["name"], key=key):
                    self.assertRegex(preset[key], r"^\d+\.\d$")
        ss = G.parse_ini(ROOT / "bundles/SVZero_SuperSlicer.ini")
        ps = G.parse_ini(ROOT / "bundles/SVZero_PrusaSlicer.ini")
        for name in ss:
            if not name.startswith("print:SV Zero "):
                continue
            native = G.flatten(ss, name)
            self.assertEqual(native["perimeter_speed"], "68%")
            # A mode's outer-wall cap writes an absolute speed where it binds.
            unused, mode = G.mode_of(model_, re.search(r"\((\w+)\)$", name).group(1))
            capped = mode and native["external_perimeter_speed"] == G.computed_motion(
                mode["outer_wall_cap"])
            if not capped:
                self.assertEqual(native["external_perimeter_speed"], "83%")
            self.assertEqual(native["first_layer_speed"], "10.5%")
            self.assertRegex(native["default_speed"], r"^\d+\.\d$")
            converted = G.flatten(ps, name)
            self.assertRegex(converted["perimeter_speed"], r"^\d+\.\d$")
            self.assertRegex(converted["external_perimeter_speed"], r"^\d+\.\d$")
            self.assertEqual(converted["first_layer_speed"], "10.5%")

    def test_travel_acceleration_is_5000_or_the_tier_peak_in_every_shipped_process(self):
        model = G.load("model.json")
        expected = len(G.expected_presets(model))

        def travel(name):
            # 5000, or the tier's acceleration peak where that is lower
            # (model.json accel_model: Precision 2000, Fine 4000).
            tier = re.search(r"\(?(\w+)\)? @|\((\w+)\)(?:\.ini)?$", name)
            return min(5000, G.tier_ceiling(model, next(g for g in tier.groups() if g)))
        bundles = ROOT / "bundles"
        for relative in ("SVZero_SuperSlicer.ini", "SVZero_PrusaSlicer.ini", "ps-vendor/SVZero.ini"):
            sections = G.parse_ini(bundles / relative)
            names = [n for n in sections if n.startswith("print:SV Zero ")]
            self.assertEqual(len(names), expected)
            for name in names:
                with self.subTest(bundle=relative, preset=name):
                    self.assertEqual(float(G.flatten(sections, name)["travel_acceleration"]),
                                     travel(name))
                    if relative == "SVZero_SuperSlicer.ini":
                        self.assertEqual(G.flatten(sections, name).get("travel_deceleration_use_target", "1"), "1")
        for relative in ("ps-presets/print", "ss-presets/print"):
            files = list((bundles / relative).glob("*.ini"))
            self.assertEqual(len(files), expected)
            for path in files:
                values = dict(line.split(" = ", 1) for line in path.read_text().splitlines()
                              if " = " in line and not line.startswith("#"))
                self.assertEqual(float(values["travel_acceleration"]), travel(path.name), str(path))
                if relative == "ss-presets/print":
                    self.assertEqual(values.get("travel_deceleration_use_target", "1"), "1")
        for relative in ("orca", "orca-vendor/SVZero/process"):
            processes = [json.loads(p.read_text()) for p in (bundles / relative).glob("*.json")]
            processes = [p for p in processes if "@SV Zero " in p.get("name", "")]
            self.assertEqual(len(processes), expected)
            for process in processes:
                self.assertEqual(float(process["travel_acceleration"]), travel(process["name"]),
                                 process["name"])
        # PS3 has one conditional tree per print name, its nozzles as variants.
        documents = list(yaml.safe_load_all(
            (bundles / "ps3/SVZero/preset-print-svzero.yaml").read_text()))
        self.assertTrue(documents)
        for document in documents:
            def check_tree(node, inherited):
                values = inherited | node.get("values", {})
                if not node.get("variants"):
                    self.assertEqual(float(values["travel_acceleration"]),
                                     travel(document["name"]), document["name"])
                for child in node.get("variants", []):
                    check_tree(child, values)
            check_tree(document, {})

    def test_layer_limits_cover_every_emitted_process_in_all_slicers(self):
        model = G.load("model.json")
        # Read the shipped INIs, not the generator's conversion helper.
        bundles = {s: G.parse_ini(ROOT / "bundles" / f"SVZero_{s}.ini")
                   for s in ("SuperSlicer", "PrusaSlicer")}
        vendor = ROOT / "bundles/orca-vendor/SVZero"
        processes = [json.loads(p.read_text()) for p in (vendor / "process").glob("*.json")]

        def mm(value, nozzle):
            return float(value[:-1]) / 100 * float(nozzle) if value.endswith("%") else float(value)

        # Per PRINTER: a machine mode's printer shares its nozzle with the
        # standard one and has a minimum layer of its own.
        printers = [(f"SV Zero {n}n", f"SV Zero {n} nozzle", n) for n in model["machine"]["nozzles"]]
        printers += [(m["printer"] % n, m["orca_machine"] % n, n)
                     for m in G.modes(model).values() for n in m["nozzles"]]
        for pp_name, orca_name, nozzle in printers:
            machine = json.loads((vendor / "machine" / f"{orca_name}.json").read_text())
            bounds = tuple(float(machine[k][0]) for k in ("min_layer_height", "max_layer_height"))
            # The public product installs the self-contained vendor bundle;
            # host-dependent private loose machine presets are not emitted.
            # Pin both extremes so a shared conversion error cannot pass by agreement.
            if pp_name in ("SV Zero 0.2n", "SV Zero 1.4n"):
                self.assertEqual(bounds, {"0.2": (0.04, 0.16), "1.4": (0.28, 1.12)}[nozzle])
            heights = []
            for slicer, sections in bundles.items():
                printer = G.flatten(sections, f"printer:{pp_name}")
                for i, key in enumerate(("min_layer_height", "max_layer_height")):
                    self.assertAlmostEqual(mm(printer[key], nozzle), bounds[i], msg=(slicer, pp_name, key))
                for name in sections:
                    if name.startswith("print:SV Zero ") and \
                            G.flatten(sections, name).get("compatible_printers") == pp_name:
                        preset = G.flatten(sections, name)
                        for key in ("layer_height", "first_layer_height"):
                            heights.append((slicer, name, key, mm(preset[key], nozzle)))
            for preset in processes:
                if orca_name in preset.get("compatible_printers", []):
                    for key in ("layer_height", "initial_layer_print_height"):
                        heights.append(("Orca", preset["name"], key, float(preset[key])))
            count = sum(n == nozzle and G.printer_for(model, n, t) == pp_name
                        for n, t, _ in G.expected_presets(model))
            self.assertGreater(count, 0, pp_name)
            self.assertEqual(len(heights), count * 3 * 2)
            for slicer, name, key, height in heights:
                with self.subTest(slicer=slicer, preset=name, key=key):
                    self.assertGreaterEqual(height + 1e-9, bounds[0])
                    self.assertLessEqual(height, bounds[1] + 1e-9)

    def test_pause_and_filament_change_reach_every_printer_in_all_slicers(self):
        # Stock Zero firmware (1.3.7 and 1.4.7) has PAUSE, RESUME and M600 and no
        # M601 or Tn. Unset, PrusaSlicer pauses with M601, SuperSlicer and Orca
        # send nothing, and Orca sends a bare Tn for a filament change.
        bundles = ROOT / "bundles"
        for relative in ("SVZero_SuperSlicer.ini", "SVZero_PrusaSlicer.ini", "ps-vendor/SVZero.ini"):
            sections = G.parse_ini(bundles / relative)
            names = [n for n in sections if re.match(r"printer:SV Zero .*\dn$", n)]
            self.assertTrue(names, relative)
            for name in names:
                with self.subTest(bundle=relative, printer=name):
                    flat = G.flatten(sections, name)
                    self.assertEqual(flat["pause_print_gcode"], "PAUSE")
                    self.assertEqual(flat["color_change_gcode"], "M600")
        for path in sorted([*(bundles / "ps-presets/printer").glob("*.ini"),
                            *(bundles / "ss-presets/printer").glob("*.ini")]):
            values = dict(line.split(" = ", 1) for line in path.read_text().splitlines()
                          if " = " in line and not line.startswith("#"))
            with self.subTest(preset="%s/%s" % (path.parent.parent.name, path.name)):
                self.assertEqual(values["pause_print_gcode"], "PAUSE")
                self.assertEqual(values["color_change_gcode"], "M600")
        machines = sorted((bundles / "orca-vendor/SVZero/machine").glob("SV Zero*nozzle.json"))
        self.assertTrue(machines)
        for path in machines:
            machine = json.loads(path.read_text())
            with self.subTest(machine=path.name):
                self.assertEqual(machine["machine_pause_gcode"], "PAUSE")
                self.assertEqual(machine["change_filament_gcode"], "M600")
                # Without it a two-filament job runs M600 before the first layer.
                self.assertEqual(machine["manual_filament_change"], "1")

    def test_invalid_machine_limits_are_rejected(self):
        model = G.load("model.json")
        for low, high in (("0", "80%"), ("80%", "20%"), ("20%", "101%"), ("20%", "nan")):
            with self.subTest(low=low, high=high):
                sections = G.sections_from_tree(G.load("presets.json"), model)
                sections["printer:SV Zero 0.2n"].update(min_layer_height=low, max_layer_height=high)
                errors = G.check_layer_limits(model, sections)
                self.assertTrue(any("0.2 nozzle: invalid layer limits" in e for e in errors), errors)

    def test_invalid_layers_cannot_overwrite_bundles(self):
        for nozzle, key, value in (("0.2", "layer_height", "0.03"),
                                   ("1.4", "layer_height", "1.13"),
                                   ("0.2", "first_layer_height", "0.2"),
                                   ("1.4", "first_layer_height", "81%"),
                                   ("0.2", "first_layer_height", "nan")):
            with self.subTest(nozzle=nozzle, key=key, value=value), tempfile.TemporaryDirectory() as tmp:
                sections = G.sections_from_tree(G.load("presets.json"), G.load("model.json"))
                name = next(n for n in sections if n.startswith(f"print:SV Zero {nozzle}n - "))
                sections[name][key] = value
                sentinel = Path(tmp) / "bundles/SVZero_SuperSlicer.ini"
                sentinel.parent.mkdir()
                sentinel.write_text("previous working bundle\n")
                shutil.copytree(ROOT / "source", Path(tmp) / "source")
                output = io.StringIO()
                with patch.object(G, "sections_from_tree", return_value=sections), \
                        patch.object(G, "ROOT", tmp), \
                        patch.object(sys, "argv", ["generate.py", "--emit", "ss"]), \
                        contextlib.redirect_stdout(output), self.assertRaises(SystemExit) as error:
                    G.main()
                self.assertEqual(error.exception.code, 1)
                self.assertIn(key, output.getvalue())
                self.assertEqual(sentinel.read_text(), "previous working bundle\n")

    def test_incomplete_nozzle_cannot_overwrite_bundles(self):
        source = {p.name: json.loads(p.read_text()) for p in (ROOT / "source").glob("*.json")}
        printers = next(f for f in source["presets.json"]["fragments"] if f["kind"] == "print")
        printers["variants"] = [v for v in printers["variants"]
                                if v.get("condition") != "tool.nozzle_diameter == 0.5"]
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(ROOT / "source", Path(tmp) / "source")
            bundle = Path(tmp) / "bundles/SVZero_SuperSlicer.ini"
            bundle.parent.mkdir()
            bundle.write_text("previous working bundle\n")
            with patch.object(G, "ROOT", tmp), patch.object(G, "load", source.__getitem__), \
                    patch.object(sys, "argv", ["generate.py", "--emit", "ss,ps"]), \
                    contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as error:
                G.main()
            self.assertEqual(error.exception.code, 1)
            self.assertEqual(bundle.read_text(), "previous working bundle\n")
            self.assertEqual(list(bundle.parent.iterdir()), [bundle])

    def test_every_model_pair_has_sliceable_dimensions(self):
        model = G.load("model.json")
        vendor = ROOT / "bundles/orca-vendor/SVZero"
        processes = [json.loads(p.read_text()) for p in (vendor / "process").glob("*.json")]
        for nozzle, tier, height in G.expected_presets(model):
            with self.subTest(nozzle=nozzle, tier=tier, height=height):
                suffix = "mm %s @%s" % (tier, G.printer_for(model, nozzle, tier, orca=True))
                matches = [p for p in processes if p.get("name", "").endswith(suffix)
                           and abs(float(p["layer_height"]) - height) < 1e-9]
                self.assertEqual(len(matches), 1)
                p = matches[0]
                self.assertEqual(float(p["layer_height"]), height)
                self.assertGreaterEqual(float(p["initial_layer_speed"]), 1.0)
                self.assertGreaterEqual(float(p["initial_layer_infill_speed"]), 1.0)
                self.assertAlmostEqual(float(p["outer_wall_line_width"]), float(nozzle))
                self.assertGreaterEqual(float(p["tree_support_tip_diameter"]), float(nozzle))
                self.assertGreaterEqual(float(p["tree_support_branch_diameter_organic"]),
                                        2 * float(nozzle))

    def test_unheated_bed_rule_is_the_same_in_every_slicer(self):
        # 2026-12-20. Under UNHEATED_BED_BELOW the start G-code sets the bed
        # to 0 and never waits on it: Orca cannot say "unheated" (0 means the
        # plate is unsupported), and 1 C passed to M190 hangs the job on the
        # Zero's PID bed and on Sovol's own M190 macro. Orca's text lives in
        # start_gcode.py and PrusaSlicer's/SuperSlicer's in presets.json, so
        # this ties the two to one threshold, in the source and in every
        # shipped artefact.
        import start_gcode
        limit = start_gcode.UNHEATED_BED_BELOW
        ps_set = ("{if first_layer_bed_temperature[0] < %d}M140 S0"
                  "{else}M140 S{first_layer_bed_temperature[0]}{endif}" % limit)
        ps_wait = ("{if first_layer_bed_temperature[0] >= %d}"
                   "M190 S{first_layer_bed_temperature[0]}{endif}" % limit)
        orca_set = ("{if bed_temperature_initial_layer_single < %d}M140 S0"
                    "{else}M140 S{bed_temperature_initial_layer_single}{endif}" % limit)
        presets = json.loads((ROOT / "source/presets.json").read_text(encoding="utf-8"))
        start = presets["fragments"][0]["values"]["start_gcode"]
        self.assertIn(ps_set, start)
        self.assertIn(ps_wait, start)
        # No unconditional bed command is left beside the rule.
        self.assertNotIn("M140 S[first_layer_bed_temperature]", start)
        self.assertNotIn("M190 S[first_layer_bed_temperature]", start)
        self.assertIn(orca_set, start_gcode.ORCA_START_PREAMBLE)
        self.assertIn(start_gcode.ORCA_BED_WAIT, start_gcode.ORCA_START_PREAMBLE)
        self.assertNotIn("M190 S[bed_temperature_initial_layer_single]",
                         start_gcode.ORCA_START_PREAMBLE)
        artefacts = {
            "ps": ROOT / "bundles/SVZero_PrusaSlicer.ini",
            "ss": ROOT / "bundles/SVZero_SuperSlicer.ini",
            "ps-vendor": ROOT / "bundles/ps-vendor/SVZero.ini",
            "ps3": ROOT / "bundles/ps3/SVZero/preset-printer-svzero.yaml",
        }
        for name, path in artefacts.items():
            text = path.read_text(encoding="utf-8")
            with self.subTest(artefact=name):
                self.assertIn(ps_set, text)
                self.assertIn(ps_wait, text)
                self.assertNotIn("M190 S[first_layer_bed_temperature]", text)
        machines = sorted((ROOT / "bundles/orca-vendor/SVZero/machine").glob("SV Zero*.json"))
        self.assertTrue(machines)
        for path in machines:
            doc = json.loads(path.read_text(encoding="utf-8"))
            text = doc.get("machine_start_gcode", "")
            if isinstance(text, list):
                text = text[0]
            if not text:
                continue
            with self.subTest(artefact=path.name):
                self.assertIn(orca_set, text)
                self.assertIn(start_gcode.ORCA_BED_WAIT, text)

    def test_pha_ships_an_unheated_bed_orca_will_accept(self):
        # A plate temperature of 0 makes Orca call the filament unsupported on
        # that plate, so PHA's unheated bed is a nonzero value under the
        # threshold, on all four plates and both layers.
        import start_gcode
        doc = json.loads((ROOT / "bundles/orca-vendor/SVZero/filament/SV Zero PHA.json")
                         .read_text(encoding="utf-8"))
        for plate in ("cool", "eng", "hot", "textured"):
            for suffix in ("", "_initial_layer"):
                key = "%s_plate_temp%s" % (plate, suffix)
                with self.subTest(key=key):
                    value = float(doc[key][0])
                    self.assertGreater(value, 0)
                    self.assertLess(value, start_gcode.UNHEATED_BED_BELOW)
        self.assertEqual(doc["chamber_minimal_temperature"], ["0"])
        self.assertEqual(doc["additional_cooling_fan_speed"], ["100"])
        self.assertEqual(doc["close_fan_the_first_x_layers"], ["0"])


if __name__ == "__main__":
    unittest.main()
