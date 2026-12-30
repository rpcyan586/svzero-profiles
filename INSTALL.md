# Installation and upgrades

This is the full guide for a **Git checkout**. Slicer ZIPs carry their own
README and a shorter `INSTALL.md` for the consolidated macro pack.
Use the paths in your download when installing from a ZIP. Clone the repository
for individual feature configurations, development tools or fan/camera extras.

**Install the slicer profiles with the macro pack for your firmware.** The
profiles' temperatures are set for its PT1000 reading of the hotend. They also
print on stock Sovol Zero 1.3.7 or 1.4.x without it, with the nozzle 5–9 °C
cold, and no Python modules are required either way. Here “stock” means Sovol's shipped Klipper configuration and macros, including `START_PRINT`
and `END_PRINT`; this is not a universal profile for a bare upstream Klipper
installation or another printer.

## What each installation gives you

The same slicer profiles serve all three levels. There is no separate Stock or
Macro pack preset to maintain.

| Install | What you gain | What happens without it |
|---|---|---|
| Slicer profiles only | Nozzle-scaled widths and tiers, material settings, configured supports, bed/nozzle waits and a priming skirt | Stock Sovol cleaning, calibration, mesh and end-of-print behavior. No pack chamber soak, spool check, positioned purge or controlled cooldown |
| Firmware-matched `.cfg` macro pack | Chamber exhaust regulation, a basic rear-sensor chamber wait, material-aware wiping, positioned/flow-limited purge, corrected retract bookkeeping, safer cancellation, a bed cooldown ramp and a 5–133 Hz input-shaper test | The profiles still print using the stock path above, with the nozzle 5–9 °C below their temperatures: Sovol's sensor reading runs it cold |
| `chamber_preheat.py` + `moonraker.py`, enabled by `chamber_preheat.cfg` | Qualifies the stirred, unheated nozzle as a chamber-air observer; can use recent temperature history and predict readiness. Adds bed boost, on by default (`M191 ... BOOST=0` turns it off for one wait), and bounded early handover | `M191` waits on the rear chamber sensor using native `TEMPERATURE_WAIT`. No nozzle qualification, boost or early handover. `M191 R` above its target is refused, because waiting for it to cool needs the helper |
| `spool_guard.py` + `moonraker.py`, enabled by `spool_guard.cfg` | Checks the active Spoolman spool's remaining mass and material before heating; supplies material information to other macros | No automatic spool validation. A missing Spoolman integration is skipped with a notice |
| `svzero-mode-precision.cfg.off` in the pack directory | Precision mode on the 0.4, 0.3, 0.25 and 0.2 nozzles: 64 microsteps, 1.8 A, a 300 mm/s ceiling, and its own printer profile with layers from 0.04 mm. Switched by renaming the file and restarting Klipper ([docs/PRECISION.md](docs/PRECISION.md)) | Standard mode only. A job sliced for precision is refused before heating, with the file to rename |
| `svzero_mode_switch.py` as a Moonraker component | A job sliced for the other mode switches the printer itself: refused, Klipper restarted once idle and cold, the same file started again | Switching is a rename and a restart by hand |
| `camera_auto.py`, enabled by `camera_auto.cfg`, on a stock crowsnest camera | The stock camera's exposure follows the room: corrected in the background while the bed heats, refined on the finished part after each print, and kept in `crowsnest.conf` for restarts | The camera keeps whatever crowsnest and its own auto-exposure give it |
| `camera_tune.py` + `moonraker.py`, enabled by `camera_tune.cfg`, plus the separately configured local camera service and lighting macros | Optional bounded exposure/lighting tuning during startup | Printing continues with existing camera settings; this is not a basic profile requirement |

The macro pack changes printer behavior, not MCU firmware. None of these
steps require a firmware flash, OTA or Klipper update.

**What each part needs.** Every printer-side part builds on the macro pack in
section 2. Only the rows that name Python need section 3.

| To use | You need | You do not need |
|---|---|---|
| The slicer profiles | Section 1 | Anything on the printer |
| The macro pack | Section 2: one firmware file, its include, and on 1.4.x the exhaust-fan edit | Python, precision mode |
| Precision mode | The macro pack, the mode file beside it, a Klipper restart after each rename, and the precision printer in the slicer: section 4 | Python, the Moonraker component |
| Automatic mode switching | Everything precision mode needs, plus the Moonraker component in section 4 | Python |
| Adaptive preheat, the Spoolman check | The macro pack, plus section 3 | Precision mode |

A job sliced with a precision printer is a precision print only when the
printer is in precision mode. Without the macro pack nothing checks:
`SVZERO_REQUIRE` is an unknown command, and the job prints at precision speeds
on the stock 16-microstep configuration. With the pack in standard mode the job
is refused before heating.

**Check what is active** by typing `SVZERO_MODE` in the console after each
restart:

| Reply | Means |
|---|---|
| `Unknown command:"SVZERO_MODE"` | The macro pack is not loaded: check its include in `printer.cfg` |
| `machine mode standard, automatic switching off` | The pack is loaded, in standard mode, with no Moonraker component |
| `machine mode precision, …` | Precision mode is active |
| `…, automatic switching on` | The Moonraker component is loaded and has seen Klipper start |

The Python helpers have loaded when `HELP` lists `CHAMBER_PREHEAT_WAIT` and
`SPOOL_GUARD`.

## 1. Import the slicer profiles

- **OrcaSlicer:** with Orca closed, copy `bundles/orca-vendor/SVZero.json` and
  `bundles/orca-vendor/SVZero/` into the `system/` folder of Orca's
  configuration directory. **Help → Show Configuration Folder** in Orca opens
  that directory. It is `%APPDATA%\OrcaSlicer` on Windows
  (`C:\Users\<you>\AppData\Roaming\OrcaSlicer`, hidden in File Explorer),
  `~/Library/Application Support/OrcaSlicer` on macOS and `~/.config/OrcaSlicer`
  on Linux (`~/.var/app/com.orcaslicer.OrcaSlicer/config/OrcaSlicer` for the
  Flatpak).
- **PrusaSlicer / SuperSlicer:** File → Import → Import Config Bundle, choosing
  the corresponding generated INI under `bundles/`.
- Select the nozzle that is physically installed. The pack covers
  0.2/0.4/0.5/0.6/0.8/1.0/1.2/1.4 mm; a preset does not establish that a
  particular replacement nozzle fits or has been calibrated.
- Add your own printer connection. PrusaSlicer/SuperSlicer use `moonraker`;
  Orca uses `octoprint` against Moonraker. Public profiles contain no host address.
- If needed, select `assets/svzero_bed.stl` and `assets/svzero_bed.svg` for the
  schematic bed preview.

Public startup sets the bed target, makes the optional pack calls, waits for the
bed with `M190` **before** `START_PRINT`, then waits for nozzle temperature before
purging/printing. The early bed wait is deliberate: stock `START_PRINT` does not
promise the replacement macro's settle-before-calibration sequence. It also
means public profiles do not depend on overlapping the nozzle wipe with the
bed's final settling time.

See [Startup sequence](docs/STARTUP.md) for the complete order, the optional
installation levels, and the division of work between slicer and macros.

**Public profiles retain `PURGE_LINE`.** On stock Klipper an unknown ordinary
command produces a console warning and execution continues. A minimum one-loop
skirt, extended to extrude at least **8 mm of filament** (not 8 mm of path),
provides baseline priming when that macro is absent. With the pack installed,
you get the positioned purge **and** the skirt. Skirts occupy build-plate space;
leave room in the arrangement and inspect the preview. Disabling them on stock
firmware removes this fallback unless you provide another priming sequence.

The other optional calls (`SVZERO_REQUIRE`, `_PREFLIGHT`, `M141`/`M191`,
`SET_CLEAN_TEMP`, `COOLDOWN_ARM`, `SVZERO_XY_CURRENT`, `SVZERO_Z_CURRENT`,
`SVZERO_NOZZLE_GROWTH`) likewise do not require stub macros on stock Sovol
firmware. Expect several unknown-command messages, not one combined warning.
Unknown commands being harmless does **not** make errors in an installed macro
harmless; nor does it apply to commands such as `SET_GCODE_VARIABLE` naming a
nonexistent target.

**With the pack installed, `SVZERO_REQUIRE` checks two things.**
- **A different pack version** prints one warning and the job continues.
- **A different machine mode** refuses the job before any heater is commanded.
  A mode is a machine configuration selected by an include and a Klipper
  restart. The pack ships one, `standard`.
- **Older profiles** name no mode, and their jobs run as standard.

**With the pack installed, `_PREFLIGHT` refuses a job started with no
filament** at the runout sensor, before any heater is commanded. Klipper's own
runout handling acts only when filament runs out during a print, so without
this a job started empty heats, soaks, cleans, calibrates and meshes, then
prints with nothing loaded. A sensor switched off with `SET_FILAMENT_SENSOR
SENSOR=filament_sensor ENABLE=0`, or absent, is not checked.
- **In any mode other than standard**, a job that never identifies itself is
  refused when it reaches `START_PRINT`.

For an isolated trial, use the public installer with a new data directory;
see [the quick start](README.md#try-the-profiles). The public installer
keeps skirts enabled. Configure printer connections in your slicer.

## 2. The macro pack, without Python

Back up the current configuration. Copy **one file** from `bundles/klipper/`
into `~/printer_data/config/svzero/` on the printer:

| Installed firmware | File to copy |
|---|---|
| 1.3.7 | `svzero-1.3.7.cfg` |
| 1.4.x (checked against 1.4.7) | `svzero-1.4.x.cfg` |

These are self-contained generated files. The separate `.cfg` files under
`klipper/config/` remain available for development; they are not additional install
steps. Do not load both layouts, both firmware files, or someone else's
`svzero-personal.cfg`.

Near the bottom of `printer.cfg`, after Sovol's `[include Macro.cfg]` **and after
all stock fan/sensor definitions**, but **before the `SAVE_CONFIG` block**, add
exactly one firmware-matched include:

```ini
# Stock firmware 1.3.7:
[include svzero/svzero-1.3.7.cfg]
```

or:

```ini
# Stock firmware 1.4.x (checked against 1.4.7):
[include svzero/svzero-1.4.x.cfg]
```

These contain the native macros and hardware configuration only. No added
Python modules are required. The builder includes the pressure-probe sampling
override from `probe_pressure_1.3.7.cfg` only in the 1.3.7 file.
The 1.4.x include instead selects `RUN_PROBE_VIR_CONTACT` at Sovol's stock
X30/Y30 plate-contact location; 1.3.7 keeps its tare-tap command and location
(`RUN_PROBE_PRESSURE`: Sovol's `probe_pressure`, a tared pressure sensor under the bed).

### Required 1.4.x edit

Back up and comment out the **entire** stock `[temperature_fan exhaust_fan]`
section, including all its options. The pack replaces it with a generic exhaust
fan on PB0 and a chamber sensor on PC4. Keeping both definitions prevents
Klipper from starting because the pins are claimed twice. Do not remove
`[fan_generic fan3]`: on 1.4.x that is different hardware.

No such removal is needed on 1.3.7: the pack merges overrides into the existing
`fan_generic fan3` and uses the existing `temperature_sensor chamber_temp`.

Restart only while the printer is idle; restarting aborts a print. Validate changed macros
with `tools/check-macros.py` in the target's Jinja environment before deployment.

Review the brush geometry before using the replacement wipe. `klipper/config/nozzle_brush.cfg`
contains pad bounds measured on the author's machine; use `_BRUSH_STATUS` and the
file's documented `_BRUSH_TEACH` / dry-run procedure to check your own machine.
Adding the pack is not a substitute for checking physical clearances.

### If you have a chamber heater

**The pack doesn't run a chamber heater yet, and with it installed Sovol's
heating module stays off.** The pack's `M141` and `M191` replace the ones in
Sovol's `chamber_hot.cfg`: they set the exhaust fan's limit and soak the chamber
with the bed. Support is planned.

Until then, turn the heater on yourself, from the console or in the slicer's
start G-code ahead of `M191`:

```
SET_HEATER_TEMPERATURE HEATER=chamber_heater TARGET=50
```

Keep the target at least 5 °C below the filament's chamber temperature, or the
exhaust fan runs against the heater. Cancelling a print turns it off. So does
the end of a print, up to 10 minutes later when the cooldown ramp begins. Leave
`[include chamber_hot.cfg]` where Sovol has it, above the pack's include. This
comes from reading the macros; it hasn't been run on a printer with the module.

### Native fallback and its limits

Without `[chamber_preheat]`, `M191` parks/stirs and waits for the requested
minimum on the **rear chamber thermistor**. The fan command is flushed before
the blocking wait. The bed stays at the print target; there is no bed boost or early
handover and the macro does not label the nozzle as a qualified air sensor.

`M191` reads `S` and `R` as Marlin does. `S<t>` sets the chamber target and
waits only while the chamber is below it. `R<t>` sets it and waits whichever way
the chamber has to go. When cooling, it gives up and carries on if the chamber
falls less than 1.5 °C in 2 minutes. With both, `S` wins. A cooling `R` wait
needs `[chamber_preheat]`. Without it, an `R` that would have to cool is refused
before anything changes: the only waits a macro can do are one that may never end
and none at all, and starting anyway would print in a warmer chamber than asked.
An `R` below its target still waits on the rear sensor, as `S` does.
The rear sensor is a less representative observation of air at the part than
the qualified nozzle method. An unattainable chamber minimum still needs to be
changed or the job cancelled; missing Python is not permission to ignore the
requested minimum.

The native cooldown ramps the **bed target** down at 2 °C/min to 35 °C (30 °C
for PLA), with one console line per degree; the public chamber-rate settings
are zero on a heaterless Zero. When the bed falls behind the schedule, the
exhaust fan helps it down. Once the exhaust is at full, the curtain fan (`fan2`)
takes over part of the load and then adds to it, weighted by how hard each fan
was measured to cool the plate at its present height.
`variable_curtain_enable: 0` in `_COOLDOWN_ASSIST_CFG` leaves the exhaust on its
own. These policies and rates are starting points, not measured guarantees
against warping. `_COOLDOWN_CONFIG ENABLE=0` disables the ramp;
`_COOLDOWN_STATUS` reports it. `COOLDOWN_ABORT` stops the ramp without turning
heaters off; use `CANCEL_PRINT` for shutdown and cancellation.

Macros whose names start with `_` are left out of Mainsail's macro panel. Type
them in the console as usual.

With another slicer's profile, missing material information falls back to the
spool, remembered temperature or configured default where supported. That is
not a guarantee that arbitrary start G-code is compatible: it still needs bed
and nozzle waits and sufficient priming, especially with the pack's wipe and
end-retract bookkeeping.

### Hotend sensor: PT1000

Both firmware files read the hotend with Klipper's own `sensor_type: PT1000`
on a 10 kΩ pull-up, in place of Sovol's three-point table on 11 500 Ω, which
ran the nozzle cold: 5.1 °C at a 200 °C set point, 7.8 at 250, 9.8 at 300.
`hotend_pt1000.cfg` explains it and `source/hotend-sensor.json` has the method
and the measurements.

- **The pack's profiles are rebased to match.** Every Sovol-derived nozzle and
  first-layer temperature is now what the nozzle reached at the old set point,
  so a print reaches the temperature it did before. PCTG and PHA are not
  rebased.
- **Profiles from elsewhere print hotter.** Sovol's stock filaments, or your
  own, now print 5–11 °C hotter at the same number. Lower them by the table in
  `hotend_pt1000.cfg` to keep their result.
- **`max_temp` is 344**, the stock 355 rebased the same way, so the hottest
  the nozzle can be set to has not moved.
- **An OTA or `factory_resets.sh` copies Sovol's `printer.cfg` over yours**
  and drops the pack's include with it. The nozzle then runs cold by that
  table, not hot. Add the include back.
- **To use Sovol's curve instead**, restore its three values in your own file
  included after the pack: `sensor_type: my_thermistor_e`,
  `pullup_resistor: 11500` and `max_temp: 355` under `[extruder]`. The pack's
  profiles then print 5–11 °C cold.

### Nozzle growth compensation

`SVZERO_NOZZLE_GROWTH`, sent by the slicer after `START_PRINT`, offsets the
first layer for the nozzle being hotter than when the Z reference was taken.
On 1.3.7 it ships **on**, with a coefficient k measured with the tare-tap on
the operator's Zero2: 1.1 µm/°C per degree on Sovol's sensor curve, 1.15 per
real degree with the PT1000 reading above. The first layer moves farther from
the bed by k × (first-layer temperature − the 150 °C probe temperature): about
+0.08 mm at Brass PLA's 223 °C, +0.11 mm at TPU's 242 °C, +0.12 mm at PETG's
257 °C and +0.14 mm at ABS's 271 °C. Each print logs one line with k, both
temperatures and the offset.

- **Turn it off** on a machine with
  `SAVE_VARIABLE VARIABLE=nozzle_growth_mm_per_c VALUE=0`.
- **Use your own k** by measuring it and storing it the same way, in mm per °C.
  A saved value takes precedence over the pack's and survives updates.
- **Per-filament `Z_ADJUST` values become residuals.** One tuned with an
  earlier pack already holds your machine's growth for that material and is
  now counted twice: return it to 0 and tune it again.

**On 1.4.x it is off**, stock behaviour: nothing is applied, whatever k is
saved, and the console says so on each print. k was measured with the 1.3.7
tare-tap, and the eddy path has not been measured.

Method and limits:
[Nozzle growth compensation](docs/STARTUP.md#nozzle-growth-compensation).

### Input shaping

Sovol's resonance test sweeps 35–45 Hz. On a Zero the X axis resonates near
61 Hz, outside that window, so the stock test returns about 40 Hz for X and
shapes where there is almost no resonance. The macro pack widens the test to
5–133 Hz (`[resonance_tester]`), which also fixes the front screen's
**Setup → Resonances**. It sets the shaper's damping to 0.1, the value the fit
assumes, in place of Sovol's 0.001. On 1.3.7 it also corrects the
accelerometer's axis mapping, which Sovol fixed in 1.3.8.

- `SVZERO_SHAPER_CALIBRATE` homes if needed, sweeps X then Y (or `AXIS=X`),
  applies the result and reminds you to `SAVE_CONFIG`. About two minutes per
  axis. It is refused in precision mode and during a job.
- `SVZERO_SHAPER_TYPICAL` applies typical measured Zero values (X mzv 62.5 Hz,
  Y mzv 46.5 Hz) until Klipper restarts, for a printer that has not been
  calibrated yet.

The pack does not set a shaper type or frequency itself. `SAVE_CONFIG` refuses
to save a value that an include also sets, and an included value would hide
your own calibration, so your printer.cfg keeps what you measure.

## 3. Optional Python enhancements

Install only the helpers you want. For adaptive preheat **and** Spoolman:

1. Copy `chamber_preheat.py`, `spool_guard.py` and `moonraker.py` from the pack's
   `klipper/` directory into `~/klipper/klippy/extras/` on the printer. Back up
   any existing files with those names before replacing them.
2. Copy the single generated `bundles/klipper/svzero-python.cfg` into
   `~/printer_data/config/svzero/`.
3. Add this include **after** the firmware-matched include and before
   `SAVE_CONFIG`:

```ini
[include svzero/svzero-python.cfg]
```

For just one feature, copy `chamber_preheat.cfg` or `spool_guard.cfg` from `klipper/config/`
into the printer's `svzero/` directory and include that file instead. Copy that
feature's module plus `moonraker.py` into `klippy/extras/`. Do not also include `svzero-python.cfg`. Apply your own personal
settings last, after any sections they override.

Once the files and includes are ready and the printer is demonstrably idle,
restart the **Klipper service** to load new Python code. `RESTART` and
`FIRMWARE_RESTART` do not reload an already-imported module. Check that no job is active immediately before restarting the service.

**Klipper cannot conditionally ignore a missing configured Python module.**
If you enable `[chamber_preheat]` or `[spool_guard]` without installing its
module/dependencies, configuration fails before macros can run. The fallback
works by leaving those optional includes disabled, not by disguising a broken
installation. To remove Python, remove its include first and restart while idle.
The native macro path then takes over.

### Camera exposure: `camera_auto`

For the stock camera under stock crowsnest. It uses only what the stock image
ships: `v4l2-ctl`, `ffmpeg`, crowsnest's snapshot and NumPy in klippy-env.

<p><img src="docs/images/camera-before-after.png" alt="A Zero's stock camera with a yellow Voron cube on the plate and the toolhead at five places. Under the camera's own auto exposure the cube's face is 71 to 76% white at every position. Under camera_auto, at the exposure its last end chose by judging the part, it is 1 to 62% white and the cube's logo reads. At the front right the toolhead covers the lens: stock brightens the frame and the cube stays white, while under camera_auto the frame goes dark and the cube reads best"></p>

1. Copy `camera_auto.py` into `~/klipper/klippy/extras/` and `camera_auto.cfg`
   into `~/printer_data/config/svzero/`.
2. Add `[include svzero/camera_auto.cfg]` after the pack's includes and restart
   the Klipper service while idle.
3. Check what it measures. Open `http://<printer>:8080/?action=snapshot`: the
   frame is upside down, as the camera is. `roi` in `camera_auto.cfg` is a crop
   of that frame, as fractions. It is not the plate, which moves with the bed's
   Z. The default keeps the central 80%; crop further to drop anything outside
   the machine that is still in your view.

What it does, once installed:

- **At print start**, from `_PREFLIGHT`, it corrects the stored exposure for
  the room's light, in the background, while the bed heats. The correction is
  bounded to a factor of `start_max_step`. The very first run meters the plate
  toward `target_median`.
- **At print end**, it tries three exposures on the finished part. It keeps the
  sharpest one that clips nothing and leaves the plate inside its brightness
  band, and writes it into `crowsnest.conf`'s `v4l2ctl` line. Crowsnest applies
  that on every start, so a restart begins there too. The original file is
  kept once as `crowsnest.conf.camera-auto-orig`.
- **It sets the stream to 672×456**, written into `crowsnest.conf`'s
  `resolution` at the next start or end where it differs. Crowsnest picks it up
  the next time it starts: restart crowsnest from Mainsail's power menu, under
  services, or reboot. camera_auto never restarts it, so a print's stream is
  not cut. The camera does the scaling and cropping itself and crowsnest passes
  it through, so it costs no CPU.

<p><img src="docs/images/camera-framing.png" alt="The stock camera's native 1280 by 720 frame on a Zero, with what each size keeps, widest first, and the paths of the build area's front-left and rear-right corners as the bed drops from the first layer to Z 100: 800 by 480, what stock gets, loses about 40 px on each side; 672 by 456, the default, keeps both corners at every height, the rear-right within about 20 px of its edge at the first layer, drops most of the room seen through the door, and its right edge runs along the right leadscrew; 640 by 480 is 4:3 and clears the right leadscrew area, where Obico is prone to false positives, but loses the rear-right corner until the bed is about 50 mm down"></p>

To pick another size, uncomment `resolution:` in `camera_auto.cfg` and set it
to one of the camera's own:

| `resolution` | What it keeps | Frame |
|---|---|---|
| `1280x720` | native, the whole sensor: barely sharper, less noisy once a viewer shrinks it | 100–170 KB |
| `800x480` | what a stock image gets: Sovol asks for 720×540, which the camera does not offer | 39–46 KB |
| `672x456` | the default: the whole plate, without most of the room seen through the door; the right edge runs along the front-right leadscrew | 34–44 KB |
| `640x480` | 4:3, about 50 px more off each side: clears the front-right leadscrew area, where Obico is prone to false positives, but loses the build area's rear-right corner until the bed is about 50 mm down | about 34 KB |
| `keep` | leaves crowsnest's resolution as it is | |

Then restart the Klipper service while idle, run `CAMERA_AUTO PHASE=start` (or
print once), and restart crowsnest. The file's comments give the measurements.

It moves, heats and lights nothing, and runs no G-code.

It also turns the camera's automatic white balance on and keeps it on, in
`crowsnest.conf` too. A fixed white balance is where the stock camera's green
cast comes from: under the stock LED bar no manual temperature is neutral. The
camera's own AWB makes the dark-grey interior neutral within a couple of
seconds. Each result line reports the interior's colour as a check, and
`white_balance_temperature` in `camera_auto.cfg` pins a manual value if you
prefer one.

On a machine whose crowsnest camera is `/dev/null`, such as one running go2rtc,
it reports that and does nothing.

A Sovol OTA or factory reset replaces `printer.cfg`, so add the include back
afterwards. Neither touches `camera_auto.py`, its state file or
`crowsnest.conf`, so the camera keeps its last settings meanwhile.

`CAMERA_AUTO_RESET` forgets the learned reference. To remove the extra, remove
its include, put back `crowsnest.conf.camera-auto-orig` if you want crowsnest's
old line, and restart while idle.

### Orbiting stir: `chamber_orbit.cfg` (shelved)

Git only: it is in neither the bundles nor the downloads. During `M191`'s wait
it sweeps the toolhead in a spiral over the plate instead of parking it, so the
part fan does not chill one spot that the nozzle then reads as the chamber. It
is shelved on the Zero, where a 152 mm plate gives it little to gain, and kept
for larger machines.

It needs the adaptive preheat above, then two switches, in `printer.cfg` after
the pack's includes:

```ini
[include svzero/chamber_orbit.cfg]

[chamber_preheat]
orbit: True
```

Copy `klipper/config/chamber_orbit.cfg` into `svzero/` first. With the flag and
no include, `M191` refuses before anything moves. The file's own comments give
the geometry and the parameters a larger plate would change.

### What Python improves, and what still fails deliberately

- **Adaptive preheat:** qualifies a previously hot nozzle before trusting it as
  an air sensor. Moonraker temperature history can shorten that qualification;
  if history is absent or unavailable it takes fresh samples instead. Bed boost
  is on by default: the plate runs above its print target while the chamber
  climbs, bounded by the configured bed ceiling (120 °C in the public config),
  and is back at its target before printing. `M191 ... BOOST=0` turns it off for
  one wait. Timeouts, invalid parameters or a failed qualification remain errors;
  the macro must not pretend the requested chamber condition was reached.
- **Spool guard:** a 404 specifically on Moonraker's Spoolman endpoint means
  “not configured” and skips the check with one notice per session. A configured
  integration with no active spool, missing metadata, insufficient filament or
  a material mismatch refuses before heating. Server failures/timeouts also
  refuse. The configured one-shot retry override is described in
  `spool_guard.cfg`; it is an explicit override, not automatic success.
- **Camera tuning:** the local camera service and lighting macros are separate
  dependencies, not included by the basic macro pack. Service failure is caught
  and printing continues with current/default camera settings. Configure this
  only if that camera/lighting setup exists on your machine.

## 4. Optional precision mode

Needs the macro pack from section 2; it does not need Python. Copy
`klipper/modes/svzero-mode-precision.cfg` into the pack's `svzero/` directory,
beside the firmware file, as `svzero-mode-precision.cfg.off`; the printer stays
in standard mode. The firmware file includes `svzero-mode-*.cfg` from its own
directory, so a mode file anywhere else is never read. Rename it without the
`.off` and restart Klipper to enter precision mode; rename it back and restart
to leave. A rename without a restart changes nothing. Slice with the
`SV Zero Precision` printer.

Automatic switching needs that file in place, `.off` or not, because the
Moonraker component switches modes by renaming it. Install
`moonraker/svzero_mode_switch.py` as a Moonraker component; `SVZERO_MODE` then
ends `automatic switching on`. Install steps, what changes, what refuses and the
limits are in [docs/PRECISION.md](docs/PRECISION.md).

## Updating and rebuilding the macro bundle

Update the generated firmware file in place; the include in `printer.cfg` stays
the same. On 1.4.x the stock exhaust section must remain disabled. Keep a backup
of the previous file for rollback. Keep your own tuning overrides in a separate
file included last, before `SAVE_CONFIG`, so an update does not replace them.

**A Sovol OTA or factory reset undoes part of the install.** Both copy Sovol's
stock `printer.cfg` and `saved_variables.cfg` over yours. The first drops the
pack's include, and the second drops every learned value: the chamber loop's
`ch_*`, the preheat's fall rate, release climb and ETA profile, and a saved
nozzle-growth k.
Add the include back. The learned values rebuild over the next prints, and a k
you measured has to be saved again.

An existing modular install can switch by replacing its firmware entry file
with the generated file of the same name. Previously copied source files become
unused unless you still include them explicitly. Remove those duplicate includes.

The individual sources remain under `klipper/config/` for reading and editing. Rebuild with
Python 3 (standard library only), from the Git checkout:

```sh
python3 tools/build-macros.py
python3 tools/build-macros.py --check
```

The builder writes `bundles/klipper/`, preserves the explicit include order and
records source/output checksums in `manifest.json`. It does not connect to a
printer. Edit source files and regenerate, or apply machine-specific settings
in your separate override file; changes made only to generated files are lost
at the next build. The source files and builder accompany distribution builds.

## Removing or downgrading

- **Python → macros only:** remove `svzero-python.cfg` (or the individual
  feature includes) and any personal sections that declare those extras.
- **Macros → stock:** remove the firmware-matched include and all optional
  feature/personal includes. On **1.4.x restore the complete original
  `[temperature_fan exhaust_fan]` section** from the backup. Merely deleting the
  include would leave stock exhaust control missing.
- Restart only while idle. Copied files can remain unused on disk. Restore any
  pre-existing extras you replaced from your backup if they were used elsewhere.
- Keep the public skirt settings when returning to stock. Re-slice old projects
  that retained earlier startup or skirt settings.

## Validation boundary

The 2026-09-18 compatibility repair was checked offline against preserved Sovol
1.3.7 and 1.4.7 sources: unknown-command dispatch, include dependencies, macro
rendering with Jinja 2.11.3, generated bundles, actual slicing, and optional
service failure tests. This is not a fresh physical print test on untouched
stock hardware. No live printer configuration or Python module was changed by
that review.
