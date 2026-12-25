#!/usr/bin/env python3
"""The PrusaSlicer 3 bundle, held to what alpha12 and alpha13 actually load.

Each test pins a failure the binary showed, not a property of the schema. The
bundle is the generated one in bundles/ps3; verify.py's clean rebuild proves it
matches the generator.
"""
import collections
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import unittest
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("emit_ps3", ROOT / "tools/emit_ps3.py")
E = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(E)

BUNDLE = ROOT / "bundles/ps3/SVZero"
SCHEMA = E.Schema(ROOT / "source/ps3/config-schema.json")


def docs(name):
    return [d for d in yaml.safe_load_all((BUNDLE / name).read_text(encoding="utf-8")) if d]


def leaves(node, inherited=None):
    """(values, path of conditions) for every leaf of a fragment tree."""
    values = dict(inherited or {}, **node.get("values", {}))
    if not node.get("variants"):
        yield values, node
        return
    for child in node["variants"]:
        yield from leaves(child, values)


def walk_strings(node):
    if isinstance(node, dict):
        for v in node.values():
            yield from walk_strings(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk_strings(v)
    elif isinstance(node, str):
        yield node


def ps2_prints():
    """{(display name, nozzle, precision)} from the flattened PrusaSlicer 2 presets."""
    found = set()
    for path in (ROOT / "bundles/ps-presets/print").glob("*.ini"):
        m = re.fullmatch(r"SV Zero (\d+(?:\.\d+)?)n - (.+)", path.stem)
        compat = next(line.split(" = ", 1)[1] for line in path.read_text().splitlines()
                      if line.startswith("compatible_printers ="))
        found.add((m.group(2), float(m.group(1)), "Precision" in compat))
    return found


class Ps3BundleTests(unittest.TestCase):
    def test_every_preset_kind_alpha12_needs_is_present(self):
        # Without a tool_print, or without a filament, alpha12 aborted in
        # PresetEvaluator::evaluate (exit 134) on any query.
        kinds = collections.Counter(d["kind"] for f in BUNDLE.glob("preset-*.yaml") for d in docs(f.name))
        for kind in ("printer", "print", "tool_print", "filament"):
            self.assertGreater(kinds[kind], 0, kind)

    def test_strings_are_real_text(self):
        # The first emitter wrote INI escapes into YAML; the start G-code
        # reached alpha12 as one line with literal backslash-n in it.
        for f in BUNDLE.glob("*.yaml"):
            for s in walk_strings(docs(f.name)):
                self.assertNotIn("\\n", s, f.name)
        (printer,) = docs("preset-printer-svzero.yaml")
        starts = [v["values"]["start_gcode"] for v in printer["variants"]]
        self.assertTrue(all("\nSTART_PRINT\n" in s for s in starts))

    def test_vectors_are_lists(self):
        (printer,) = docs("preset-printer-svzero.yaml")
        for values, _ in leaves(printer):
            for key, value in values.items():
                defn = SCHEMA.items["printer"].get(key)
                if defn and defn["type"] == "Array":
                    self.assertIsInstance(value, list, key)

    def test_every_print_has_the_retraction_ps3_moved_out_of_the_printer(self):
        # retract_* is print scope in PS3. The first emitter dropped all of it.
        for doc in docs("preset-print-svzero.yaml"):
            for values, _ in leaves(doc):
                for key in ("retract_length", "retract_lift", "retract_speed", "min_layer_height"):
                    self.assertIn(key, values, doc["name"])

    def test_tool_overridable_options_are_indexed_in_expressions(self):
        # alpha12 failed the whole start G-code, "(38, [start_gcode])", on a
        # bare first_layer_extrusion_width inside {}; PS2 needs it bare.
        (printer,) = docs("preset-printer-svzero.yaml")
        for variant in printer["variants"]:
            for expr in re.findall(r"\{[^{}]*\}", variant["values"]["start_gcode"]):
                for name in SCHEMA.tool_vectors:
                    self.assertIsNone(re.search(r"\b%s\b(?!\[)" % name, expr), expr)
        self.assertEqual(E.ps3_gcode("C={a + first_layer_extrusion_width + 2} [first_layer_extrusion_width]",
                                     SCHEMA),
                         "C={a + first_layer_extrusion_width[initial_tool] + 2} [first_layer_extrusion_width]")

    def test_ps2_gcode_names_no_per_tool_option_in_expressions(self):
        # PS3 opens a 2.x project and keeps its G-code as it is. Bare, such an
        # option failed that export on alpha15 (2026-12-13); indexed, it fails
        # in 2.9. So PS2's expressions must not name one at all.
        files = [ROOT / "bundles/SVZero_PrusaSlicer.ini", ROOT / "bundles/ps-vendor/SVZero.ini",
                 *(ROOT / "bundles/ps-presets").glob("*/*.ini")]
        seen = 0
        for path in files:
            for line in path.read_text(encoding="utf-8").splitlines():
                if not re.match(r"\w*gcode = ", line):
                    continue
                for expr in re.findall(r"\{[^{}]*\}", line):
                    seen += 1
                    for name in SCHEMA.tool_vectors:
                        self.assertIsNone(re.search(r"\b%s\b" % name, expr),
                                          "%s: %s" % (path.name, expr))
        self.assertGreater(seen, 0)

    def test_ps2_clear_width_is_the_presets_own(self):
        # PS2's CLEAR stands in nozzle_diameter times a fraction for the
        # first-layer width. It must be the fraction every print preset uses.
        (frac,) = {float(m) for path in (ROOT / "bundles/ps-presets/printer").glob("*.ini")
                   for m in re.findall(r"CLEAR=\{[^}]*skirts \* ([\d.]+) \* nozzle_diameter\[initial_tool\]",
                                       path.read_text(encoding="utf-8"))}
        for path in (ROOT / "bundles/ps-presets/print").glob("*.ini"):
            noz = float(re.match(r"SV Zero (\d+(?:\.\d+)?)n", path.stem).group(1))
            width = float(re.search(r"^first_layer_extrusion_width = (.+)$",
                                    path.read_text(encoding="utf-8"), re.M).group(1))
            self.assertAlmostEqual(width, frac * noz, places=6, msg=path.name)

    def test_every_ps2_print_preset_has_its_ps3_counterpart(self):
        ps3 = set()
        for doc in docs("preset-print-svzero.yaml"):
            precision = not doc["condition"].startswith("!")
            for noz in re.findall(r"tool\.nozzle_diameter == ([\d.]+)", doc["condition"]):
                ps3.add((doc["name"], float(noz), precision))
        self.assertEqual(ps3, ps2_prints())

    def test_precision_is_a_second_printer_model(self):
        # One model with two configs named both "SV Zero 0.4", and the CLI,
        # which selects by that name, only ever found one of them.
        vendor = docs("vendor.yaml")
        printers = {d["id"]: d for d in vendor if d["kind"] == "printer"}
        configs = [d for d in vendor if d["kind"] == "printer_config"]
        self.assertEqual(sorted(printers), ["svzero", "svzero-precision"])
        self.assertEqual({p["model"]["base_model"] for p in printers.values()}, {E.MODEL_ID})
        self.assertTrue(printers["svzero-precision"]["features"]["precision"]["default"])
        self.assertEqual(len({p["name"] for p in printers.values()}), 2)
        self.assertEqual(sorted(c["printer"] for c in configs), sorted(printers))
        # And it offers only the nozzles PS2 has Precision presets for.
        expected = {"supports_%s_nozzle" % E._nozzle_key(E._g(n)) for _, n, p in ps2_prints() if p}
        supported = {k for k in printers["svzero-precision"]["features"]
                     if k.startswith("supports_") and k.endswith("_nozzle")}
        self.assertEqual(supported, expected)

    def test_each_printer_config_claims_its_own_ps2_printer_model(self):
        # PS3 opens a 2.x project as the first printer config whose
        # legacy_printer_model names the project's printer_model. Both claimed
        # "SV Zero" until 2026-12-13, so on alpha15 a Precision project opened
        # as the standard printer.
        configs = {d["id"]: set(d["legacy_printer_model"])
                   for d in docs("vendor.yaml") if d["kind"] == "printer_config"}
        ps2 = collections.defaultdict(set)
        for path in (ROOT / "bundles/ps-presets/printer").glob("*.ini"):
            model = re.search(r"^printer_model = (.*)$", path.read_text(encoding="utf-8"), re.M).group(1)
            ps2["svzero-precision" if " Precision " in path.stem else "svzero"].add(model)
        self.assertEqual(configs, dict(ps2))
        self.assertFalse(configs["svzero"] & configs["svzero-precision"])

    def test_values_sit_under_the_named_printer_variants(self):
        # A named variant is the preset; values in an unnamed sibling are not
        # merged in. Laid out that way, alpha13 sliced with its own default
        # start G-code and machine limits.
        (printer,) = docs("preset-printer-svzero.yaml")
        named = {v["name"]: v for v in printer["variants"]}
        self.assertEqual(set(named), {"SV Zero", "SV Zero Precision"})
        self.assertTrue(all("name" in v for v in printer["variants"]))
        self.assertIn("MODE=standard", named["SV Zero"]["values"]["start_gcode"])
        self.assertIn("MODE=precision", named["SV Zero Precision"]["values"]["start_gcode"])

    def test_local_source_zip_is_the_bundle(self):
        version = (ROOT / "VERSION").read_text().strip()
        (vendor,) = [d for d in docs("vendor.yaml") if d["kind"] == "vendor"]
        self.assertEqual(vendor["version"], version)
        with zipfile.ZipFile(ROOT / "bundles/SVZero_PrusaSlicer3.zip") as z:
            names = set(z.namelist())
            files = sorted(p.relative_to(BUNDLE).as_posix() for p in BUNDLE.rglob("*")
                           if p.is_file())
            self.assertIn("assets/svzero_bed.stl", files)
            self.assertEqual(names, {"manifest.json", "vendor_indices.zip",
                                     "SVZero/%s/manifest.json" % version}
                             | {"SVZero/%s/%s" % (version, f) for f in files})
            manifest = json.loads(z.read("SVZero/%s/manifest.json" % version))
            for entry in manifest:
                data = z.read("SVZero/%s/%s" % (version, entry["filename"]))
                self.assertEqual(data, (BUNDLE / entry["filename"]).read_bytes())
                self.assertEqual(entry["filehash"], hashlib.sha256(data).hexdigest())
            with zipfile.ZipFile(io.BytesIO(z.read("vendor_indices.zip"))) as idx:
                self.assertEqual(idx.read("SVZero.idx"),
                                 (ROOT / "bundles/ps3/SVZero.idx").read_bytes())
            self.assertEqual(json.loads(z.read("manifest.json"))["id"], "svzero-fff")

    def test_each_printer_model_has_its_pictures_and_their_credits(self):
        # beta1 serves visual files from <vendor>/assets/ and loads PNG, JPG
        # and SVG. The bed is PS2's own; each file ships with its credits.
        ps2 = (ROOT / "bundles/ps-presets/printer/SV Zero 0.4n.ini").read_text().splitlines()
        bed = dict(line.split(" = ", 1) for line in ps2 if line.startswith("bed_custom_"))
        printers = [d for d in docs("vendor.yaml") if d["kind"] == "printer"]
        self.assertEqual({p["id"] for p in printers}, set(E.THUMBNAILS))
        for p in printers:
            v = p["visual"]
            self.assertEqual((v["bed_model"], v["bed_texture"]),
                             (bed["bed_custom_model"], bed["bed_custom_texture"]))
            self.assertEqual(v["thumbnail"], E.THUMBNAILS[p["id"]])
            for f in v.values():
                self.assertRegex(f, r"\.(png|jpg|jpeg|svg|stl)$")
                self.assertEqual((BUNDLE / "assets" / f).read_bytes(),
                                 (ROOT / "assets" / f).read_bytes())
                self.assertTrue((BUNDLE / "assets" / E.ASSET_CREDITS[f]).is_file())

    def test_brass_and_steel_are_one_filament_chosen_by_the_tool(self):
        # The nozzle's material is a tool, as Prusa's high-flow nozzle is; the
        # steel values hang off it, and nothing else differs.
        def ini(path):
            return dict(l.split(" = ", 1) for l in path.read_text().splitlines() if " = " in l)
        ps2 = {p.stem for p in (ROOT / "bundles/ps-presets/filament").glob("*.ini")}
        pairs = sorted(n[:-len(E.BRASS)] for n in ps2
                       if n.endswith(E.BRASS) and n[:-len(E.BRASS)] + E.STEEL in ps2)
        self.assertTrue(pairs)
        filaments = {d["name"]: d for d in docs("preset-filament-svzero.yaml")}
        self.assertFalse({n for n in filaments if n.endswith((E.BRASS, E.STEEL))})
        for base in pairs:
            (variant,) = filaments[base]["variants"]
            self.assertEqual(variant["condition"], "tool.%s" % E.HARDENED)
            self.assertNotIn("name", variant)  # one name on both nozzles (operator, 2026-12-25)
            brass = ini(ROOT / "bundles/ps-presets/filament" / (base + E.BRASS + ".ini"))
            steel = ini(ROOT / "bundles/ps-presets/filament" / (base + E.STEEL + ".ini"))
            differ = {k for k in steel if brass.get(k) != steel[k]} - {"filament_settings_id"}
            self.assertEqual(set(variant["values"]), differ)
        tools = [d for d in docs("vendor.yaml") if d["kind"] == "tool"]
        brass_tools = {t["features"]["nozzle_diameter"]["default"]: t for t in tools
                       if E.HARDENED not in t["features"]}
        steel_tools = {t["features"]["nozzle_diameter"]["default"]: t for t in tools
                       if t["features"].get(E.HARDENED, {}).get("default")}
        self.assertEqual(set(steel_tools), set(brass_tools))
        for noz, t in steel_tools.items():
            self.assertEqual(t["condition"], brass_tools[noz]["condition"])
            self.assertEqual(t["name"], "%s Steel" % brass_tools[noz]["name"])
            self.assertLess(brass_tools[noz]["id"], t["id"])  # 2.x projects get brass

    def test_colour_change_names_the_colour_and_needs_beta1(self):
        # {color_change_color} exists from beta1 only, and the placeholder
        # language cannot ask whether a variable exists, so the bundle must
        # decline older builds rather than fail their export.
        (printer,) = docs("preset-printer-svzero.yaml")
        gcode = printer["values"]["color_change_gcode"]
        self.assertTrue(gcode.startswith('{if color_change_color != ""}'))
        self.assertIn("M117 Load {color_change_color}\n", gcode)
        self.assertIn("{endif}M600\nM117", gcode)
        self.assertNotIn("M600 ", gcode)  # Klipper would read COLOR=... as single letters
        idx = (ROOT / "bundles/ps3/SVZero.idx").read_text().splitlines()
        self.assertEqual(idx[0], "min_slic3r_version = 3.0.0-beta1")

    def test_local_source_zip_is_stored(self):
        # Deflate's bytes differ between zlib builds; stored members rebuild alike.
        with zipfile.ZipFile(ROOT / "bundles/SVZero_PrusaSlicer3.zip") as z:
            self.assertEqual({i.compress_type for i in z.infolist()}, {zipfile.ZIP_STORED})
            with zipfile.ZipFile(io.BytesIO(z.read("vendor_indices.zip"))) as idx:
                self.assertEqual({i.compress_type for i in idx.infolist()}, {zipfile.ZIP_STORED})


class ConversionTests(unittest.TestCase):
    def test_values_take_their_schema_type(self):
        p = SCHEMA.items["printer"]
        f = SCHEMA.items["filament"]
        self.assertEqual(E.convert(p["machine_max_acceleration_x"], "", "40000,1000"),
                         ([40000.0, 1000.0], None))
        self.assertEqual(E.convert(p["bed_shape"], "", "0x0,152.4x0"), (["0x0", "152.4x0"], None))
        self.assertEqual(E.convert(f["filament_shrinkage_compensation_xy"], "", "0.3%"), ("0.3%", None))
        self.assertEqual(E.convert(SCHEMA.items["print"]["support_material"], "support_material", "1"),
                         ("everywhere", None))
        self.assertIsNotNone(E.convert(SCHEMA.items["print"]["bridge_flow_ratio"], "", "95%")[1])

    def test_strings_decode_as_ini_strings_writes_them(self):
        self.assertEqual(E.decode_string("a\\nb"), "a\nb")
        self.assertEqual(E.decode_string('"; Filament gcode\\nM117"'), "; Filament gcode\nM117")

    def test_keys_move_to_the_kind_ps3_keeps_them_in(self):
        report = collections.defaultdict(set)
        out = E.typed("filament", {"filament_retract_length": "0.4", "temperature": "230"},
                      SCHEMA, report)
        self.assertEqual(out["print"], {"retract_length": 0.4})
        self.assertEqual(out["filament"], {"temperature": 230})
        out = E.typed("print", {"first_layer_infill_speed": "0"}, SCHEMA, report)
        self.assertEqual(out["print"], {"first_layer_solid_infill_speed": 0.0})


if __name__ == "__main__":
    unittest.main()
