# PrusaSlicer 3.0 schemas and data model

## `preset-schema.json`, `vendor-schema.json`

Copied verbatim from [`prusa3d/PrusaSlicer`](https://github.com/prusa3d/PrusaSlicer)
at tag `version_3.0.0-alpha11` (published 2026-09-01), path `specs/presets/`.
PrusaSlicer is AGPLv3; these are its schema files, unmodified. Both are
blob-identical at `version_3.0.0-alpha12` and `version_3.0.0-alpha13`
(checked 2026-11-02) and at `version_3.0.0-beta1` (checked 2026-12-25), so
they are current.

They are here for two reasons:

1. **`tools/generate.py` validates `source/presets.json` against
   `preset-schema.json` on every run.** Our master is authored in PrusaSlicer
   3.0's own fragment shape, so the schema is the contract, not a resemblance.
2. **Schema churn is the cheap trigger.** Two small files, diffable against the
   next tag. See `docs/PIPELINE.md` § New triggers.

Refresh with:

    curl -sSO https://raw.githubusercontent.com/prusa3d/PrusaSlicer/<tag>/specs/presets/preset-schema.json

They are looser than the loader in one place and stricter in another.
`vendor-schema.json` makes feeder `model` optional and the loader requires it;
it gives `printer_config` no `features`, and Prusa's own alpha13 bundle sets
them (`xl-2t` and three more). `tools/emit_ps3.py` lists each such difference
where it writes the key.

## `config-schema.json`

The application's own data model: every option, by preset kind, with its type,
enum values, limits, default and the locations that may override it. Written
by `slic3r-app-launcher --export-config-schema` from the flathub-beta flatpak
`com.prusa3d.PrusaSlicer//beta`, Release 3.0.0-beta1 (`b6d95f3df679`), on
2026-12-25, and committed byte for byte as exported. It replaced alpha13's
export (2026-11-03). Against alpha13's it removes the print options
`max_print_speed` and `max_volumetric_speed` and their tool overrides, so
`tools/emit_ps3.py` no longer writes them; beta1 logged an `Invalid key` error
for each. Neither was renamed: the first only capped autospeed, for a feature
at 0 speed, which PrusaSlicer 3 no longer allows; the second was a volumetric
cap beside `filament_max_volumetric_speed`, which is now the only one. It adds
`internal_bridge_flow_ratio`, `thick_internal_bridges`,
`over_support_interface_speed`, `over_support_interface_acceleration`,
`wipe_into_infill` and `wipe_into_objects` (print), filament overrides of
`bridge_flow_ratio` and `internal_bridge_flow_ratio`, and raises
`bridge_flow_ratio`'s minimum to 0.01. The new bridge options default to what
earlier builds did. alpha11's export (2026-09-05) came before alpha13's.
Against alpha12's, alpha13's added three options
(`used_filament_compensation`, `wipe_tower_max_purge_speed`,
`wipe_tower_deretraction_spread_ratio`), raised `layer_height`'s minimum to 0.01,
and added the print-mode override locations `MacroOverrides` and
`MacroSlotOverrides` to 266 options.

Refresh with:

    flatpak run --branch=beta --command=slic3r-app-launcher com.prusa3d.PrusaSlicer \
        --export-config-schema source/ps3/config-schema.json

## `ps3-known-options.json`

Not a Prusa file. The option and override names of each preset kind, derived
from `config-schema.json`: `items` are the names in a kind's `items`, in order,
and `overrides` the names in its `overrides`. Regenerate it whenever
`config-schema.json` changes; the derivation reproduces the alpha11 file
exactly from alpha11's export.
