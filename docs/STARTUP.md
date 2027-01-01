# Startup sequence

The released OrcaSlicer, PrusaSlicer and SuperSlicer profiles share startup
work with the installed printer macros. Reading `START_PRINT` alone omits the
early temperature commands and the final hotend heat/purge.

## Installation levels

| Installed components | Startup behavior |
|---|---|
| Profiles on stock Sovol 1.3.7 or 1.4.x | Slicer bed/nozzle waits plus stock cleaning, calibration and mesh. Missing optional commands warn and continue. The minimum skirt provides fallback priming. |
| Profiles plus the firmware-matched macro pack | The sequence below, including material-aware cleaning, native rear-sensor chamber wait and positioned purge. |
| Pack plus optional host helpers | `chamber_preheat` can qualify the unheated, stirred nozzle as an air observer, predict readiness, and run bed boost, which is on by default. Spool checks and camera tuning are separate optional integrations. |

See [Installation](../INSTALL.md) for setup, brush-geometry checks and fallback
limits. These are source behaviors, not a statement about a particular printer's
installed version or measured performance.

## Profiles plus macro pack

| Owner | Step |
|---|---|
| Slicer | Identify the profile version and invoke preflight before heating. |
| Slicer / chamber macros | Set the bed target and apply the slicer's chamber policy. Native `M191 S` waits for a rear-sensor minimum; `M141` sets a separate cooling ceiling. The optional Python helper uses its qualified observation/prediction instead. |
| Slicer | `SET_CLEAN_TEMP MATERIAL=…` selects the cleaning temperature **and starts nozzle heating**; arm material-dependent cooldown. |
| Slicer | Wait for the bed with `M190`, then call `START_PRINT`. This early wait preserves compatibility with stock Sovol macros. A first-layer bed under 20 °C means unheated: the bed is set to 0 and nothing waits on it, because Orca cannot express 0 and `M190 S1` never settles. |
| `START_PRINT` → `CLEAN_NOZZLE` | Home if needed, park over the pad and wait for cleaning temperature. Retract, scrub through cooldown using the taught pad height, wait at probe temperature over the pad, then one touch at 3 mm/s on the plate margin to squash any ooze, and lift. The scrub's depth is the taught pad height; there is no initial brush-datum tap. |
| `START_PRINT` | Run optional camera tuning, recheck the bed target with `M190`, clear the G-code Z offset and invoke firmware-specific Z calibration, then record the nozzle temperature that Z reference was taken at. Rehome Z and mesh the whole bed (`mesh_area: "full"`, 13 s; `"adaptive"` meshes only the objects, through Sovol's wrapper). On 1.3.7, refine the Z reference (below). Heater targets remain active through this sequence. |
| `START_PRINT` | Release any remaining chamber-helper bed carry, park over the pad and return to the slicer. |
| Slicer | PrusaSlicer/SuperSlicer send the print tier's square corner velocity (`SET_VELOCITY_LIMIT SQUARE_CORNER_VELOCITY`, from the print preset's Notes); OrcaSlicer sends it with its first printed feature, from its jerk fields. `END_PRINT` and `CANCEL_PRINT` restore `printer.cfg`'s value. |
| Slicer | All three send the print tier's X/Y and Z stepper currents from the print preset's Notes: `SVZERO_XY_CURRENT CURRENT=2.4` and `SVZERO_Z_CURRENT CURRENT=1` on Fine to Strength, 3.5 and 1.2 on Draft, Z 0.7 on Precision, whose X/Y current is its mode file's. The pack only lowers the configured current. `END_PRINT` and `CANCEL_PRINT` restore it. |
| Slicer | All three send `SVZERO_NOZZLE_GROWTH TEMP=` with the first-layer temperature. On 1.3.7 it offsets Z for the nozzle being hotter than at the Z reference, with the pack's coefficient unless the machine has stored its own or 0. On 1.4.x it applies nothing. See [below](#nozzle-growth-compensation). |
| Slicer | Lift to Z5, heat/wait for printing temperature, then call `PURGE_LINE` with nozzle/filament dimensions, the first layer's speed, width and height (the ring runs at their wall rate), the filament's flow limit and skirt clearance. |
| `PURGE_LINE` | Place rings or an edge line and return recorded cleaning/end-retract debt at the deposition position before purging. |
| Slicer | Continue the print; the public skirt remains enabled even with the pack installed. |

If no purge geometry fits, `PURGE_LINE` reports that no purge was placed and
returns the debt without a placed purge. The skirt remains a subsequent priming
opportunity. `_BRUSH_PRIME` is a compatibility stub; it no longer primes.

The early `M190` means the released path does not rely on overlapping cleaning
with the bed's final settling time. Removing that wait requires reviewing both
stock compatibility and the cleaner's final probe. Optional chamber prediction
and early handover do not turn the nozzle into an air observer once nozzle
heating has started.

Parking before the cleaner's `M109` controls ooze during that wait. It does not
mean all heating begins over the pad: `SET_CLEAN_TEMP` already sent `M104`.

## Firmware-specific reference work

The 1.3.7 pack uses `RUN_PROBE_PRESSURE` for the cleaner's final probe.
`START_PRINT` then calls `Z_OFFSET_CALIBRATION METHOD=force_overlay` when the
`probe_pressure` object exists. In the preserved vendor implementation, the
non-default method bypasses the already-calibrated skip and performs tare-tap
reference work (the tare-tap is Sovol's `probe_pressure`, a tared pressure
sensor under the bed) and eddy calibration, not just a scalar G-code offset update.

The 1.4.x pack selects `RUN_PROBE_VIR_CONTACT` at X30/Y30 for the cleaner.
Without `probe_pressure`, `START_PRINT` leaves the calibrator's method at its
default, allowing it to skip work when eddy calibration data already exist.
This is a firmware/configuration distinction; the tare-tap's pressure sensor
may still be fitted. Both paths pass the brush's probe temperature explicitly, currently
150°C, rather than silently taking the calibrator's 130°C default.

### After changing the build sheet

The eddy's saved `calibrate` table belongs to the sheet it was made on. On
1.4.x the pack's `START_PRINT` keeps using it, so after a sheet change save a
new one, with the bed at its usual print temperature:

    Z_OFFSET_CALIBRATION METHOD=force_overlay BED_TEMP=100 EXTRUDER_TEMP=150
    SAVE_CONFIG

(Run on 1.3.7 only so far; on 1.4.x it is Sovol's own forced path, the one
its `BED_MESH_CALIBRATE` takes when the flag is unset.)

On 1.3.7 every pack print already recalibrates in memory (`force_overlay`
above), so prints are fine; the saved table still serves `G28 Z` and any mesh
taken outside a print, so save a new one there too. Clean the nozzle first:
the calibration's Z reference is its last tare-tap touch, so a blob on the
nozzle moves it.

Measured on a 1.3.7 Zero, 2026-12-05: a table made on the stock PEI, used on an
Excite3D sheet, read 1.78 mm for 2.00 mm of Z travel between 1 and 3 mm, so a
mesh at `horizontal_move_z: 2.0` showed about 11% less relief than the plate
had. The table saved as above read 2.02. Sovol's firmware sets the LDC1612's
input divider itself; mainline's `max_sensor_hz` has no counterpart there.

## Z reference refine (1.3.7)

Sovol's `Z_OFFSET_CALIBRATION` anchors the eddy's table to where its last
tare-tap touch stopped, not to the median of its samples, so one touch at
3 mm/s sets every print's Z: about 9 µm of scatter, measured over twelve
repeats on a 1.3.7 Zero. The pack calls it with `SAMPLES=1` (the same Z on
average, about 7 s instead of 22), then, after `G28 Z` and the mesh, reads the
plate at Sovol's tap point twice in the frame the print uses: the eddy with its
coil over the point (E), and the tare-tap: one touch thrown away, then three
at 0.25 mm/s averaged (R), with the travels at the printer's configured maximum speed and
acceleration. The Z reference moves by `(R - E) - C`.

- **Why both.** R alone also moves with the plate's tilt, bow and temperature,
  which the mesh already follows. The eddy sees the same plate at the same
  point through the same table, so `R - E` keeps only the table's anchoring
  error.
- **C is learned once.** The first three prints after installing learn
  `C`, the mean of `R - E`, and are not adjusted, so they sit where prints
  always did and no tuned offset moves. Every print after that is moved by its
  own `(R - E) - C`. `SVZERO_ZREF_RESET` relearns it; that is only needed if
  the tare-tap or eddy probe speeds, or Sovol's calibration, change.
- **Guards.** An adjustment over 0.05 mm is skipped with a warning; so is the
  whole refine if the eddy reads the plate outside -1..2 mm at that point.
- **Accounting.** The only absolute offset is `START_PRINT`'s
  `SET_GCODE_OFFSET Z=0`, before calibration. The refine, the slicer's
  per-profile `Z_ADJUST` and nozzle growth are all relative, and both refine
  taps run at `probe_temp`, so growth's reference stays right. Nothing re-homes
  Z after the refine.
- **Speed.** At 0.5 mm/s the first touch after the tare read 4-10 µm high;
  at 0.25 mm/s it still read 5-8 µm high in the start sequence, so it is
  thrown away. Each counted touch scatters about 0.6 µm.
- **Cost.** About 7-8 s, for an expected 1 µm or so instead of about 9.

## Nozzle growth compensation

A hotter nozzle reaches further down. Every print's Z reference is taken with
the nozzle at one temperature and the first layer is printed at another, so the
first layer sits closer to the plate than calibrated. The pack models that as
linear in the temperature difference:

    dz = k × (first-layer temperature − reference temperature)

`SVZERO_NOZZLE_GROWTH TEMP=<first-layer temperature>` applies
`SET_GCODE_OFFSET Z_ADJUST=dz MOVE=1`, where + is farther from the plate, and
reports k, both temperatures and the result. The source is
[nozzle_growth.cfg](../klipper/config/nozzle_growth.cfg).

**On as published on 1.3.7, off on 1.4.x.** The pack's k,
`variable_mm_per_c` in `_NOZZLE_GROWTH`, was measured with the tare-tap on the
operator's Zero2, runs 12 and 13 below. On the 1.3.7 tare-tap path, against the
150 °C probe temperature, it moves the first layer farther from the plate by:

| First layer | Presets | Offset |
|---|---|---|
| 195 °C | PHA | +0.05 mm |
| 223 °C | PLA - Brass | +0.08 mm |
| 237 °C | PLA - Steel, PLA Silk | +0.10 mm |
| 242 °C | TPU | +0.11 mm |
| 257 °C | PETG | +0.12 mm |
| 260 °C | PCTG | +0.13 mm |
| 271 °C | ABS, PC | +0.14 mm |

These are the profiles' temperatures as rebased for the pack's PT1000 sensor
reading (`hotend_pt1000.cfg`); each is what the nozzle reached at the old set
point (230, 245, 250, 265 and 280 °C) on Sovol's sensor curve. PCTG and PHA
are not rebased.

k belongs to one machine's nozzle, heater block and probe, so on any other Zero
it is an estimate. Turn it off on a machine, or use that machine's own k, with
a saved variable:

    SAVE_VARIABLE VARIABLE=nozzle_growth_mm_per_c VALUE=0

**Off on 1.4.x, stock behaviour**, the operator's decision of 2026-10-18.
On eddy-only firmware nothing is applied, whatever k is saved, and there is
no opt-in. k was measured with the 1.3.7 tare-tap; the eddy path has a term
of its own, the coil's drift under [Limits](#limits), and has not been
measured, so the tap's k is not carried over to it. Each print's console says
so.

**What has been measured.** On one Zero (1.3.7, 0.4 nozzle) the tare-tap read
40–45 µm higher from 150 to 190 °C while the eddy, which sees the plate and not
the nozzle, rose 10 µm: net, about 0.75–0.9 µm/°C. That is one clean step.
Above 190 °C plastic on the tip spoiled the run. A later run on the same
machine, 150 to 280 °C and back, fit 0.8–1.1 µm/°C with residue on the tip
still in play. Run 10, with the tip cleaned by hand and nothing loaded,
tapped 8 untouched plate spots once at 150 °C and once at 280 °C, half of
them hot first so a slow drift cancels: 0.67 µm/°C.

Those spots turned out to be far from the tare-tap's sensor. In Sovol's CAD
it sits under the hotbed's front-left corner screw, near X23 Y24, and a tap
far from it needs more force before it triggers. Two later runs worked close
to it:
- **Run 12** repeated run 10 on the plate's front margin, just outside the
  print area beside the sensor: 1.13 µm/°C, standard error 0.13.
- **Run 13** checked the result rather than the probe. Four single-layer
  squares were printed with the first layer lifted for k = 0.67, 1.0, 1.3 and
  1.6, and the plate and each square were tapped cold at the same points.
  - The 0.67 and 1.0 squares came out over-squished, with raised edges and
    stripes.
  - The 1.3 square was flat at 0.273 mm for a 0.25 mm layer: 0.147 mm of
    growth from 150 to 280 °C, 1.13 µm/°C.
  - The 1.6 square was barely thicker, its bead no longer reaching the
    nozzle.

The published k was 1.1 µm/°C, per degree on Sovol's sensor curve, on which
every rate here was measured. The pack now reads the hotend as a PT1000, so k
is that 1.1 rescaled to real degrees: the runs' 150 and 280 °C set points were
146.6 and 270.9 °C at the nozzle, and 1.1 × 130 / 124.3 = 1.15 µm/°C. At that
rate an ABS first layer at 271 °C (280 on Sovol's curve) against a 150 °C
reference sits about 0.14 mm closer than calibrated.

**How it compares.** Other hotends measure less:
- **garethky**, a Klipper load-cell developer, on his own printer (a load cell
  in the toolhead, a clean nozzle, a bare plate):
  - 0.67 µm/°C from 150 to 260 °C;
  - 0.51 from 260 back to 150;
  - he uses 0.59, his average over heating and cooling
    ([Klipper forum, 2023](https://klipper.discourse.group/t/2134/307)).
- **RatOS** measures k on each machine with Beacon contact at 150 and 250 °C,
  defaults to 0.60 µm/°C, and warns outside 0.5–1.0
  ([util.cfg](https://github.com/Rat-OS/RatOS-configurator/blob/v2.1.x/configuration/macros/util.cfg)).
- **Models built into firmware run lower.**
  - Prusa's XL firmware assumes brass over 21 mm, 0.41 µm/°C, from 170 °C
    ([source](https://github.com/prusa3d/Prusa-Firmware-Buddy/blob/master/src/feature/nozzle_thermal_compensation/nozzle_thermal_compensation.hpp)).
  - Creality's K2 config reaches 0.05 mm at 260 °C
    ([printer.cfg](https://github.com/CrealityOfficial/K2_Series_Klipper/blob/main/config/F021_CR0CN200400C10/printer.cfg)).
- **Fixed offsets elsewhere** are 0.05–0.09 mm on the Creality K1 family and
  0.06 mm in Beacon's example start macro
  ([docs](https://docs.beacon3d.com/contact/)).
- **The Zero's hotend is held rigidly only at its lower screw**, with the top
  left free to slide as the heat sink grows; one owner measured the heat sink
  at 72–73 °C after half an hour of ABS at 270 °C
  ([Sovol forum, 2026](https://forum.sovol3d.com/t/10399)). More of the hot
  assembly than the nozzle may lengthen, which would explain a higher k. Run 13
  does not depend on that: it measured the printed first layer itself.

| Firmware | Z reference | Compensation |
|---|---|---|
| 1.3.7, tare-tap (`probe_pressure`) | `Z_OFFSET_CALIBRATION METHOD=force_overlay` taps every print; `G28 Z` and the mesh follow | On, from `_BRUSH` `probe_temp`, 150 °C, every job |
| 1.4.x, eddy only | `Z_OFFSET_CALIBRATION` returns at once when eddy data exist, so the reference is the stored calibration | Off, stock behaviour: nothing applied, with or without eddy data, whatever k is saved |

When nothing is applied, on 1.4.x or with no reference this job, the console
says why.

### Measuring k

On 1.3.7, with the tare-tap. On 1.4.x a stored k is not applied.

1. Unload the filament and clean the tip. Plastic on the tip is what spoiled
   the measurement above.
2. Heat the bed to a usual printing temperature and let it settle until repeat
   taps at one nozzle temperature agree.
3. Home once, and do not home again: every reading must be in one Z frame.
4. Step the nozzle through several temperatures, for example 150, 190, 230 and
   270 °C, then back down. At each, wait a few minutes after it arrives, tap one
   fixed point with the contact probe several times and keep the median Z. The
   point and probe `CLEAN_NOZZLE` uses for its final tap will do.
5. k is the slope of tap Z against nozzle temperature, in mm per °C, net of
   any movement of the plate itself over the same time. The way down should
   repeat the way up; if it does not, something besides the nozzle moved.

Store it in place of the pack's, or store 0 to turn the compensation off:

    SAVE_VARIABLE VARIABLE=nozzle_growth_mm_per_c VALUE=0.0008

The saved variable takes precedence over the macro's default, so it survives
pack updates.

### Limits

- **Per-material offsets become residuals on 1.3.7.** Each filament's
  `SET_GCODE_OFFSET Z_ADJUST` runs after this and adds to it. An offset tuned
  without the compensation, with an earlier pack or with k saved as 0, already
  holds the nozzle's growth for that material and is now counted twice: return
  those offsets to 0 and tune them again.
- **Why 1.4.x is off: eddy coil drift.** The coil sits beside the nozzle. In
  the same run the eddy rose 56 µm while the nozzle heated from 48 to 150 °C,
  which may be the coil warming rather than the plate moving. Stock
  `printer.cfg` configures no coil temperature sensor for Klipper's drift
  compensation. It is a second term on the 1.4.x path, not yet separated or
  measured, and not modelled. Nor has 1.4.x's virtual contact, itself an eddy
  measurement, been checked as an instrument for step 4. Until both are, the
  tare-tap's k is not applied to an eddy reference.
- **Bounded.** An adjustment over 0.35 mm is refused with an error line, and
  nothing is applied. The hotend's whole range, 130 to 344 °C at the highest
  single-spot rate measured, 1.41 µm/°C on Sovol's curve and 1.47 rescaled,
  is 0.32 mm, so a larger value is a
  mistyped k or a wrong reference rather than growth. `variable_max_adjust` in `_NOZZLE_GROWTH` sets the bound.
- **First layer only.** Later layers keep the first layer's offset; a 10 °C
  difference between them is 11.5 µm at 1.15 µm/°C. A second call in the same job
  applies only the difference from the first.

## Sources

- Generated slicer entry points: [Orca source](../tools/start_gcode.py),
  [PrusaSlicer bundle](../bundles/SVZero_PrusaSlicer.ini),
  [SuperSlicer bundle](../bundles/SVZero_SuperSlicer.ini).
- Macro implementations: [start](../klipper/config/start_print.cfg),
  [cleaner](../klipper/config/nozzle_brush.cfg),
  [purge](../klipper/config/purge_line.cfg),
  [chamber](../klipper/config/chamber_fan.cfg),
  [nozzle growth](../klipper/config/nozzle_growth.cfg).
- Firmware includes: [1.3.7](../klipper/config/svzero-1.3.7.cfg),
  [1.4.x](../klipper/config/svzero-1.4.x.cfg).
