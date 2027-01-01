# Changelog

## Unreleased

### Fixed: OrcaSlicer's bridges ran at 80% density

- **It's 100% now, Orca's own default.** Every Orca profile had 80%, so the
  lines on the underside of a bridge were spaced a quarter further apart.
- **Nobody chose 80%.** It's the lowest density SuperSlicer may drop to, and
  the conversion wrote it into Orca as the density itself.
- **Only external bridges are affected.** Bridges hidden inside a part have
  their own setting, which was already 100%. PrusaSlicer and SuperSlicer don't
  change.
- A Benchy takes 5 seconds longer. This is from slices, and hasn't been
  printed yet.

### Changed: three more OrcaSlicer values go back to Orca's defaults

- They restated SuperSlicer's defaults and nobody had chosen them for Orca.
  Orca's default and Sovol's own profile for the Zero agree on all three:
  - **One wall threshold: 300%, was 100%.** How wide a strip of top surface
    has to be before it drops to one wall.
  - **Infill/wall overlap: 15%, was 25%.** How far infill runs into the walls.
  - **Infill anchor length: 400%, was 600%.**
- On a Benchy they move the time by 18 seconds or less and the filament by
  0.04 g or less, each on its own. This is from slices, and hasn't been
  printed yet.
- PrusaSlicer and SuperSlicer keep the values they had, which are their own
  defaults.

### Changed: the first layer is set by flow, on a wider line

- **Rates, not a share of the tier's speeds.** Walls, brim and skirt run at
  4.6 mm³/s and first-layer infill at 9.6 mm³/s on the 0.4. It was 10.5% of
  each feature's own speed: 13.8 mm/s on the 0.4's outer wall and 1.1 mm/s on
  the 1.4's.
- **The first-layer line is 125% of the nozzle, up from 105%.** It's
  0.50 × 0.25 mm on the 0.4, with the height unchanged.
- **On the 0.4 Standard** the first layer runs walls at 41.2 mm/s and infill
  at 86.0 mm/s. In ABS at 271 °C a patch test showed no gaps, curl or change
  in release anywhere from 1.5 to 14 mm³/s, and sharp-cornered ABS parts with
  no brim didn't lift.
- **The other tiers keep their proportion.** Their rates scale by the same
  share of flow each tier uses for its other features: Fine 0.5, Optimal and
  Strength 0.7, Draft 1.0. On the 0.4 that's walls at 20.6 mm/s on Fine,
  28.9 on Optimal and 41.2 on Draft. Precision stays under its own 2 mm³/s.
- **Other nozzles get the same speeds on their own line**, so the flow grows
  with the nozzle. Two caps apply:
  - the tier's reference flow (21 mm³/s; Precision's 2, scaled with the
    nozzle). Walls and infill are scaled down together when infill would
    pass it.
  - each feature's own speed on the other layers. No first-layer feature runs
    faster than it does elsewhere. This binds from the 0.6 up.
- **The 0.8–1.4 no longer crawl.** The 1.4's first-layer walls run 7.4 mm/s,
  up from 1.1.
- **Absolute speeds read the same in all four slicers.** PrusaSlicer 2 and 3,
  SuperSlicer and OrcaSlicer were sliced and lay the same first layer.
  OrcaSlicer's skirt now runs at the first-layer wall speed instead of its
  50 mm/s default.
- **The purge runs at the first layer's wall rate.** The start G-code passes
  the print profile's first-layer speed, width and height to `PURGE_LINE`
  (`FL_SPEED`, `FL_W`, `FL_H`), which works out the rate and never goes above
  the filament's maximum. So the ring follows the tier and the nozzle: 4.6
  mm³/s on the 0.4 Standard, 2.3 on Fine. With PLA it ran 11.2 mm³/s, held
  only by the macro's 25 mm/s ceiling. Update the macro pack with the
  profiles: an older `PURGE_LINE` ignores these and purges as before.
  - PrusaSlicer 2 reads the speed from `first_layer_speed_over_raft`, which
    the profiles set to the first-layer wall speed. PrusaSlicer 3 can't read
    `first_layer_speed` in custom G-code, and a 2.x project opened there keeps
    its G-code, so that's the one both resolve. If you change
    `first_layer_speed` by hand in PrusaSlicer 2, change that one too.
- **First-layer acceleration follows each tier's outer wall.** Standard runs
  1000 mm/s², as tested, and the rest keep the same ratio: Fine 348, Optimal
  and Strength 907, Draft 4000. They were 261, 261, 288 and 1000, low enough
  that 86 mm/s took 13 mm to reach on Standard. Precision and the 0.2–0.3
  keep theirs. Draft's 4000 hasn't been printed.

### Changed: `START_PRINT` meshes the whole bed

- **It meshed only the objects.** Sovol's `BED_MESH_CALIBRATE` asks for an
  adaptive mesh in every firmware, 1.3.8 to 1.4.7. Past a mesh Klipper holds
  Z at the nearest edge, and the purge ring, skirt and brim all lie past it.
  On a plate that falls toward the front right, that laid a ring up to
  0.13 mm high, with gaps between its rings.
- **A full-bed scan takes 13 s, against 10 s for a typical part's outline**,
  at the same point spacing. A partial mesh only skips area.
- **Set `variable_mesh_area: "adaptive"` in `START_PRINT`** to go back. The
  full mesh is saved as profile `svzero-print`, so a mesh you saved as
  `default` isn't overwritten. It calls the base command directly, so
  1.4.6+'s wrapper no longer re-homes or recalibrates around it.
### Fixed: by-object clearances measured from the Zero, per slicer

- **Orca could print a tall object where the gantry passes over it.** Sovol's
  140 mm "height to lid" let any object but the last rise past the Zero's
  gantry, 43.7 mm above the nozzle, if it stood in another row. Two 50 mm
  cubes, the rear one printed first and 40 mm behind the other, sliced; the
  gantry would have met the rear cube while the front one printed. Orca now
  keeps every object but the last under the gantry and refuses that layout.
- **The numbers come from Sovol's CAD**, not the SV08's shared 65 mm radius
  and 36 mm height. The toolhead, with the outer cover Sovol's toolhead STEP
  leaves out, and the gantry are measured from the full-printer STEP in
  `source/toolhead-clearance.json`, and the generator derives each slicer's
  values from them. Radii round up, heights down.
- **Each slicer gets what its own collision model needs:**
  - **SuperSlicer:** radius 47 and height 43 (were 65 and 36). Objects stand
    47 mm apart, and all but the last may be 43 mm tall.
  - **OrcaSlicer:** radius 47, nozzle height 2.4, rod and lid 43, rod
    distance 50 (were 65, Orca's 2.5, 36, 140 and Orca's 40). Orca's row rule
    is symmetric about an object, and the Zero's gantry is behind the nozzle,
    so only a lid at the rod's height is safe.
  - **PrusaSlicer 2.9 and 3.0:** radius 65 (unchanged) and height 43 (was
    36). PrusaSlicer treats the toolhead as a square that must hold all of it,
    up to the extruder knob 64 mm behind the nozzle. A closer fit needs an
    entry in PrusaSlicer's own gantry data, which a profile cannot add.
- **Only printing one object at a time uses these.** Checked by slicing two
  cubes either side of each limit: SuperSlicer and Orca refuse exactly the
  layouts they should. PrusaSlicer reads the values but reports conflicts only
  in its GUI.

### Fixed: the bed model loads without repair messages

- **PrusaSlicer logged 23 mesh-repair lines** each time it drew the bed
  ("edge … doesn't match", "probably a mobius part"), where the hotbed
  CAD's parts meet. The model is now repaired once, so it loads clean. 66
  small faces are re-triangulated on the same points; it looks the same, in
  every slicer.

### Added: PrusaSlicer 3 shows the Zero, takes the nozzle as hardware, and says which colour to load

- **The printer has its pictures.** PrusaSlicer 3 draws the Zero's own bed,
  lead screws and plate texture, the ones PrusaSlicer 2 uses, and the Add
  Printer wizard shows the printer, badged TUNED, and PRECISION on SV Zero
  Precision. The files ship in the bundle with their credits.
- **A colour change names the colour.** Before the pause, the printer's
  display and Mainsail's status line show `Load #FF0000` (the colour picked on
  the layer slider), and the console logs it. The message clears when the
  print resumes. M600 itself is unchanged, and both commands are stock on every
  Zero firmware, with or without the macro pack.
- **A hardened steel nozzle is a printer choice, not a filament.** In the
  Add Printer wizard, pick "0.4 Steel" (or another size) for the nozzle.
  PrusaSlicer 3 then lists one SV Zero PLA, PLA Silk and PETG, and gives
  them the steel nozzle's hotter temperatures and lower flow cap. The
  separate "- Brass" and "- Steel" presets stay in PrusaSlicer 2, OrcaSlicer
  and SuperSlicer, which have no way to tie a filament to the nozzle. A
  project saved in PrusaSlicer 2 with one of those presets opens with its own
  saved values.
- **The bundle now needs PrusaSlicer 3.0.0-beta1 or later.** Earlier builds
  have no colour placeholder, so their exports would fail at a colour change;
  they now decline the bundle instead. PrusaSlicer's own beta1 profiles need
  beta1 too.

### Fixed: PrusaSlicer 3.0.0-beta1 loads the bundle without errors

- **beta1 removed `max_print_speed` and the Print Settings
  `max_volumetric_speed`,** and the bundle still set both, so every slice
  logged about 100 `Invalid key` errors. The bundle no longer sets them.
- **Nothing printed changes.** The first only capped autospeed, for a speed
  left at 0, and no preset leaves one at 0. The second was the hotend's
  50 mm³/s ceiling, and every filament's own limit is lower. PrusaSlicer 3
  keeps only the filament's.
- **alpha12 to alpha15 use their defaults for the two**, which change nothing
  either.
- **Checked on beta1:** 0.4 Standard and Precision slices identical to
  before, and shrinkage compensation on every filament.

### Fixed: the cooldown policy is armed after `START_PRINT`

- **`COOLDOWN_ARM` now follows the `START_PRINT` line** in OrcaSlicer,
  PrusaSlicer 2 and 3, and SuperSlicer, after the current blocks and before
  `SVZERO_NOZZLE_GROWTH`.
- **Why:** `START_PRINT` kills a cooldown ramp the previous job may still be
  running (`COOLDOWN_ABORT`, from `_CHAMBER_AUTOSTART`). With no ramp running,
  that also cleared the policy just armed. The start G-code armed it before
  `START_PRINT`, so every print lost it:
  - the material came back only through the spool lookup, so without a spool
    record the descent used the generic default row;
  - an explicit `BED_RATE`, `CHAMBER_RATE` or `FINAL` never reached
    `END_PRINT`. A test armed at 1 °C/min descended at the default 2.
- **Re-slice to get it.** G-code sliced with 2.2.1 profiles keeps the old order.
  Prints that name only the material, with a spool record for it, cool exactly
  as before.
- **`tests/test_cooldown_arm.py`** holds every bundle to the new order.

### Changed: the ZIP's macro folder is `macro-pack/`

- **It was `optional-macros/`.** The name told users the pack could be
  skipped, and one did. It now matches what the guides call the pack. The
  files inside are unchanged.
- **Instructions written for 2.2.1 and earlier** that name `optional-macros/`
  mean this folder.

### Changed: the cooldown's curtain floor is 16 %, down from 20 %

- **20 % was never the fan's floor.** The 2026-08-17 campaign's coarse pass
  stepped 5 points and picked one step above where the fan held; its fine pass
  the same day found 14 % starting 5/5 and holding five minutes on both test
  Zeros, with 15 % as the minimum with margin. The cooldown kept the coarse
  number. 16 % leaves a point for other units and a warm chamber, and stays
  above the curtain's published `off_below` of 0.15.
- **What it fixes:** at 20 % the curtain's floor alone out-cooled the exhaust
  at full whenever the plate sat low, so when the curtain came in, both fans
  dropped to their floors, the plate got ahead of the schedule and the bed
  heater fought the fans for several minutes. At 16 % the handover is the swap
  it was meant to be: at a plate height of 22 mm the exhaust steps from full to
  about 71 % as the curtain comes in at 16 %.
- **Unchanged:** when the curtain comes in (once the exhaust alone is at its
  ceiling), and everything after.

### Changed: one stall guard for both fans, in print and cooldown

- **One guard instead of three.** The exhaust's stall detection and restart
  were written three times, once each for the chamber loop, ventilation under
  the loop, and the standalone hot-nozzle floor. They are now one shared
  guard in `chamber_fan.cfg`, `_FAN_GUARD`, that every owner arms and writes
  through.
- **The cooldown is guarded now, and so is the curtain.** Until now the
  cooldown turned the chamber loop's guard off and drove both fans unwatched,
  and nothing ever read the curtain's tach. The cooldown now arms the guard
  for both fans. The curtain counts as stalled under 300 rpm, the 2026-08-17
  campaign's own line; at its 14 % floor it runs 600 to 750 rpm.
- **A gentler ladder.** A fan that reads stalled for 3 s is stopped and
  restarted 1 point higher. If that fails, 3 points above where it stalled,
  then just under full (99 %). Only after that does it go to full and report an
  error. Each restart drops the fan to zero first, so Klipper's own
  `kick_start_time` fires on the way back up. It used to be one retry 1 point
  higher, then straight to full. On 1.3.7, Sovol's firmware shuts the printer
  down when a fan with a tach sits at exactly full reading 0 rpm, so full is
  kept for a fan that is really dead.
- **Floors.** A stall at the floor raises it as before: `ch_minfan` for the
  exhaust's learned floor, `ch_vent_floor` for the hot-nozzle floor, and the
  new `cool_curtain_floor` for the curtain, which the cooldown uses while it
  is above `curtain_min`. A failed adaptive floor trial still falls back to
  the known floor first. A stall above the floor restarts the same way but
  saves nothing.
- **Status:** `_FAN_GUARD_STATUS` reports both fans: owner, duty, floor,
  ladder step and tach.

## 2.2.1

### Fixed: an unheated bed no longer hangs the start

- **A first-layer bed temperature under 20 °C now means unheated.** The start
  G-code sends `M140 S0` and no `M190`, in OrcaSlicer, PrusaSlicer 2 and 3, and
  SuperSlicer. At 20 °C and above nothing changes.
- **Why 20 and not 0:** Orca cannot say "unheated". A plate temperature of 0
  there means the filament does not support that plate, so a cold-bed material
  has to ask for something like 1 °C. Passed through, `M190 S1` never finished:
  - the Zero's bed is PID-controlled, and Klipper waits for it to settle
    within 1 °C of target, which a plate in a warm room never does;
  - Sovol's own `M190` macro waits at S ± 2 for any S but 0;
  - Sovol's `Z_OFFSET_CALIBRATION` waits on its `BED_TEMP` too.
- **With the target at 0**, `START_PRINT` and the Z calibration skip their bed
  waits as well. A user printing colorFabb allPHA had to edit their printer
  macro to get a print started.
- **Checked by slicing** PHA and PLA through all four slicers. PHA gets
  `M140 S0` and no `M190`; PLA still gets `M140 S65` and `M190 S65`. At layer
  2 every slicer re-sends the preset's 1 °C as `M140 S1`, which leaves the
  heater off.

### Added: SV Zero PHA, from colorFabb allPHA

- **colorFabb's numbers:** 195 °C, an unheated bed, 100% fan from the first
  layer, 4 mm³/s and density 1.24. The nozzle temperature is the
  manufacturer's real one, so it is not rebased for the PT1000 reading.
- **Cooling:** Orca also runs the auxiliary part-cooling fan, the rear curtain
  fan, at 100%. Other presets leave it where they were.
- **Chamber:** no minimum, so there is no `M191` wait, which would never end
  with the bed off in a cold room. The ceiling is 20 °C, so the exhaust runs
  whenever the chamber is above room temperature. PHA warps as it
  crystallizes, and warmth speeds that.
- **Borrowed values:** flow ratio and pressure advance come from SV Zero PLA -
  Brass. They describe the Zero's extruder and are not measured on PHA.
- **Nozzle cleaning is 155 °C:** `pha` has its own row in
  `_BRUSH_CLEAN_TEMPS`. The pack's curve gives 140, under the 150 °C
  `min_extrude_temp`. Without the row PHA would clean at the 200 °C default,
  hotter than it prints.
- **No shrinkage compensation.** It is the one preset without a nominal
  value. No PHA filament maker publishes a figure, and the only PHA number
  found, a molded PHB homopolymer's, is not allPHA's.
- **PLA/PHA blends are not this preset.** They print as PLA.

### Fixed: a pause or filament change added in the slicer did nothing

- **A pause added at a layer never paused.** The profiles left the pause
  G-code unset, so PrusaSlicer sent its default `M601`, which no Zero firmware
  defines, and SuperSlicer and OrcaSlicer sent nothing. They now send `PAUSE`,
  Sovol's stock macro, the same on 1.3.7 and 1.4.7.
- **A filament change at a layer sent a bare `T1` from OrcaSlicer**, which the
  Zero answers with "Unknown command", and nothing from SuperSlicer. They now
  send `M600`, which on stock firmware parks and unloads 80 mm of filament.
  Feed the new filament to the nozzle, then resume; resuming reloads 40 mm.
  PrusaSlicer already sent `M600`.
- **OrcaSlicer also sets `manual_filament_change`**, so a two-filament job
  doesn't run `M600` before its first layer.
- **Checked on a 1.3.7 Zero** with OrcaSlicer jobs. `PAUSE` parked the head
  and held the nozzle at temperature, and `RESUME` carried the job on. `M600`
  parked it for a filament change, and `RESUME STATE=filament_change` carried
  on from there. The nozzle was clogged during these runs, so print quality
  across a pause is not yet checked.

### Changed: on 1.3.7, the tare-tap refines the Z reference against the eddy

- **Sovol's `Z_OFFSET_CALIBRATION` anchors the eddy's table to where its last
  tare-tap touch stopped**, so one touch at 3 mm/s set every print's Z, with
  about 9 µm of scatter over twelve repeats on a 1.3.7 Zero. The pack now
  calls it with `SAMPLES=1`: the same Z on average, about 7 s instead of 22.
- **After `G28 Z` and the mesh, `START_PRINT` reads the plate at Sovol's tap
  point twice:**
  - the eddy, with its coil over the point (E);
  - the tare-tap, as one touch thrown away and then three at 0.25 mm/s,
    averaged (R).

  It moves Z by `(R − E) − C`. The eddy term keeps plate tilt, bow and
  temperature, which the mesh already follows, from being counted twice.
- **C is learned over the first three prints**, which are not adjusted, so no
  tuned offset moves. `SVZERO_ZREF_RESET` relearns it. An adjustment over
  0.05 mm is skipped with a warning; so is the whole refine if the eddy reads
  the plate outside −1 to 2 mm there. STARTUP.md has the details.
- **`CLEAN_NOZZLE`'s final tap is one touch at 3 mm/s**, only to squash ooze.
  Its result was never used.
- **1.4.x is unchanged.**
- **On a 1.3.7 Zero:**
  - start-sequence runs without printing, on 2026-12-06, learned C twice
    (−0.134 and −0.124 mm) and then adjusted by +0.014 and +0.013 mm;
  - three prints on 2026-12-13 learned C = −0.121 mm, from readings of
    −0.084, −0.152 and −0.126 mm.

  No print has applied an adjustment yet.

### Fixed: a print sliced without the pack's profiles never got its retract back

- **The pack pulls the filament back 4 mm at the end of a print and 3 mm more
  at the brush, and only `PURGE_LINE` pushed it down again.** A job sliced
  with OrcaSlicer's or Sovol's own Zero profile never calls `PURGE_LINE`, so it
  started with the filament about 7 mm up the hotend. Nothing returned it
  for those jobs since the prime moved into `PURGE_LINE` in September,
  although `END_PRINT`'s notes still said `CLEAN_NOZZLE` did.
- **`START_PRINT` now marks a job that no pack profile identified, and that
  job's first `M109` at print temperature returns the debt in place**, once,
  before the slicer's own purge. Pack-sliced jobs are unchanged. The pack
  redefines Sovol's `M109` the way it already redefines `CANCEL_PRINT`: the
  same heat-and-wait, plus that one call.
- **Checked:** the macro scenarios render each branch, and Zero2's own
  Klipper loads the 1.3.7 bundle and runs `M109` and the return macro. Not
  yet run in a print.

### Changed: unloading filament clears the active Spoolman spool

- **`UNLOAD_FILAMENT` now clears Moonraker's active spool** once the
  filament is out, so the next spool's use isn't booked to the last one.
  With `spool_guard` installed, the next print is refused until a spool is
  set, and the console says so.
- **Not during a paused spool swap.** That unload keeps the spool, so the
  rest of the job is still tracked.
- **Without Spoolman nothing changes.** Klipper writes "Remote method not
  registered" to `klippy.log` and the unload carries on.
- The call sits in a separate macro, `_SVZERO_CLEAR_ACTIVE_SPOOL`, so the
  spool clears after the filament has moved rather than when the macro
  starts. Idea from DIEHARDave's FLSUN macros.

### Changed: camera_auto sets the stream to 672×456

- **The stock camera now streams at 672×456,** a size the camera makes itself:
  it scales the full sensor height down by 1.58 and crops the sides. That keeps
  the whole plate, with both build-area corners near the sides in frame at
  every bed height, and drops most of the room seen through the door. Its right
  edge runs along the front-right leadscrew. Stock asks crowsnest for 720×540,
  which the camera does not offer, and lands on 800×480.
- **It costs nothing extra.** Crowsnest passes the camera's MJPEG through:
  ustreamer used 2.1% of a core with one viewer at 672×456, 2.2% at 800×480 and
  2.9% at native 1280×720. Frames are 34–44 KB against 39–46 KB for 800×480.
  Native is barely sharper and is 2.3 to 5 times the bytes. Obico's detector
  stretches every frame to 416×416, so the size changes only what is in frame.
- **camera_auto writes it** into `crowsnest.conf`'s `resolution` at the next
  start or print's end where it differs. Crowsnest uses it from its next start,
  so no print's stream is cut. `resolution:` in `camera_auto.cfg` picks
  `1280x720`, `800x480` or `640x480` instead, or `keep` to leave crowsnest's
  alone. `640x480` clears the leadscrew area, where Obico is prone to false
  positives, but loses the build area's rear-right corner until the bed is
  about 50 mm down. INSTALL.md section 3 has the table and the framing figure.
- **A reference brightness now records its frame size.** A start that sees a
  different size meters toward `target_median` afresh rather than chase a
  brightness taken from another framing.
- **Measured** on two Zeros' stock cameras, 2026-11-22. Not yet run in a print.

### Changed: the chamber preheat helper's cooling asymptote is off by default

These changes are to the optional `chamber_preheat` Python helper only.

- **`asymptote_margin` is now 0.** On a Zero with the stir on, three
  projections accepted after a nozzle heat pulse read 37.4–39.5 °C with the
  rear sensor at 34.2–34.5, and ended the waits below the minimum. Along 13
  real cooldowns its estimates read high by up to 11.6 °C, with nothing
  observable to tell a good fit from a bad one. A warm nozzle now settles
  before it counts. Set a margin to study it.
- **The plate is let go on the chamber's measured climb.** Once the plate is
  back on its target the chamber climbs at its unboosted rate, about half the
  held one near the minimum. Each release now records that climb
  (`ch_release_climb`), and the next early release and the wipe lead's
  handover are planned on it. Planned on the held pace, every early release
  from 2026-10-14 to 12-04 took 1.1 to 1.6 times its ETA to reach the
  handover. Until a climb is learned, the held-pace ETA decides, as before.
- **The console and status say how the nozzle qualified.** The status adds
  `qualified_by` and `history_used`. After the asymptote, the settled line
  reads "nozzle at X, heading for Y" rather than reporting the nozzle as the
  chamber.
- **On Zero2 since 2026-12-04, but no chamber wait has run there since**, so
  the learned climb has not yet planned a release.

### Changed: the guides put the macro pack first

- **The README, both install guides and each download's README no longer call
  the macro pack optional.** They lead with installing it with the profiles. The
  profiles' temperatures are set for its PT1000 reading, and SV Zero PHA needs
  its cleaning row. A user had skipped it because it was listed as optional.
- **The profiles still run without it**, and the guides say so once, as help for
  debugging. The Python helpers and precision mode stay optional, and the
  ZIP's `optional-macros/` folder keeps its name.

### Fixed: PrusaSlicer 3 can open a project saved with the PrusaSlicer 2 presets

PrusaSlicer 3 converts a 2.x project's settings and keeps its start G-code
as it was. Tested on 3.0.0-alpha15 with the Git bundle.

- **Such a project failed to export.** The PrusaSlicer 2 start G-code wrote
  the purge clearance with the first-layer width in a form only 2.x reads.
  PrusaSlicer 3 reported "Placeholder parser substitution failed" and wrote
  no file. The clearance now takes the width as 105% of the nozzle, the
  value every preset uses, which both versions read. PrusaSlicer 2.9.8 gives
  the same clearance as before, and a hand-edited first-layer width no
  longer moves it.
- **A Precision project opened as the standard SV Zero.** Both printer
  families had the same printer model, and PrusaSlicer 3 matches a 2.x
  project by that name alone. The Precision printers are now "SV Zero
  Precision" in PrusaSlicer and SuperSlicer. Projects saved before this
  update still open as the standard printer.
- **Not fixed here:** PrusaSlicer 3.0.0-alpha15 drops nine retraction and
  layer-height settings from any single-extruder 2.x project. That is
  PrusaSlicer's converter.

## 2.2.0

### Fixed: on 1.4.6 and later, every print re-homed X and Y before the mesh

- **Sovol's `BED_MESH_CALIBRATE` on 1.4.6 and 1.4.7 homes X and Y again and
  forces a contact calibration unless its `has_z_offset_calibrated` flag is
  set.** Sovol's own `START_PRINT` sets it around the mesh; the pack's did not.
  So on 1.4.6+ every pack print homed X and Y a second time after `G28 Z`, then
  calibrated with the nozzle cooled to 130 °C: the calibration the pack skips
  on purpose when eddy data exists. A user's ABS job stopped on that second
  home with `No trigger on y after full movement`.
- **`START_PRINT` now sets the flag around the mesh**, as Sovol's does, and only
  where the variable exists. 1.3.7, 1.4.1 and 1.4.2 have no such flag and are
  unchanged.
- **Confirmed without motion** on a 1.4.7 Zero: its loaded wrapper matches
  Sovol's shipped one, and the flag reads False at runtime. Not yet run in a
  print on 1.4.x.

### Fixed: the orbiting stir's hooks, and the stir is back as a Git-only extra

- **`orbit: True` called a macro that no longer existed.** `chamber_preheat.py`
  sent `CHAMBER_ORBIT_CYCLE` each cycle after the macro had become
  `_CHAMBER_ORBIT_CYCLE`, so a wait with the orbit on would start the sweep
  and then answer every cycle with an unknown command. The flag is off by
  default.
- **The flag without the macros is refused** at the start of `M191`'s wait,
  before anything moves.
- **`chamber_orbit.cfg` is back in Git as a shelved extra**, outside the
  bundles and downloads. It left the repository in the 2.1.0 cycle and is
  kept for plates larger than the Zero's; INSTALL.md says how to switch it
  on.
- **The macro checker's orbit scenarios run again.** They were keyed to the
  macro names from before the underscore rename, so they never matched. A test
  now fails if the Python sends an orbit command the extra does not define.

### Changed: the hotend reads as a PT1000, and the profiles move with it

<p><img src="docs/images/hotend-pt1000.png" alt="Sovol's stock hotend table against Klipper's PT1000 on the Zero's 10 kOhm pull-up: set 200 C and the nozzle reaches 195, set 300 and it reaches 290, with atomique13's thermocouple readings and pi.r's reading inside the block beside the curve. Below, each filament's 2.1.2 temperature, its 2.2.0 temperature, and what stock firmware reaches at the 2.2.0 number; PCTG keeps 260"></p>

- **Klipper's own PT1000 conversion replaces Sovol's sensor table.** Sovol's
  three-point table on an 11 500 Ω pull-up ran the nozzle 5.1 °C cold at a
  200 °C set point, 7.8 at 250 and 9.8 at 300. The part is a catalogue PT1000
  on a 10 kΩ pull-up. pi.r measured it inside a Zero's block (forum t/10515),
  torch on a stock SV08 MAX, and both of the operator's Zeros read within
  0.5% of 10 kΩ at room temperature. `hotend_pt1000.cfg` sets
  `sensor_type: PT1000`, `pullup_resistor: 10000` and `max_temp: 344` over
  `printer.cfg`'s `[extruder]`.
- **The profiles' nozzle temperatures are rebased, so prints with the macro
  pack do not change.**
  Each Sovol-derived temperature is what the nozzle reached at the old set
  point, to the degree: Brass PLA 210/230 → 204/223, Steel PLA 230/245 →
  223/237, Silk PLA 220–230/245 → 214–223/237, PETG 245–250/265 →
  237–242/257, ABS 270/280 → 261/271, TPU 240/250 → 233/242, PC 260/280 →
  252/271. `tools/generate.py` computes
  them from `source/hotend-sensor.json`; none is typed.
- **Without the macro pack, the profiles now print 6–9 °C colder than in
  2.1.2.** Stock firmware keeps Sovol's reading, which runs the nozzle below
  the rebased numbers: PLA - Brass set to 204 °C reaches about 199, where
  2.1.2's 210 reached 204, and ABS set to 261 reaches about 253, where 270
  reached 261. Install the macro pack, or raise the nozzle and first-layer
  temperatures by that much. PCTG is unchanged. The download READMEs say so.
- **PCTG keeps its temperatures** (operator's own preset, not Sovol's), so
  with the macro pack it prints about 8 °C hotter than before: 260 °C at the
  nozzle where Sovol's curve gave 252.
- **`max_temp` 355 → 344**, the same rule, so the hottest the nozzle can be
  set to has not moved.
- **Nozzle growth k 1.1 → 1.15 µm/°C.** It was measured per degree on Sovol's
  curve; the runs' 150 and 280 °C set points were 146.6 and 270.9 °C at the
  nozzle, so the same growth is 1.1 × 130 / 124.3 per real degree. The
  first-layer offsets are unchanged to within 0.01 mm. The README's nozzle
  growth figure is redrawn in real degrees, and now shows Sovol stock's own
  tap at 130 °C (127 real): with no temperature term, an ABS first layer at
  271 °C sits 0.15–0.17 mm closer. 2.1.2's section keeps its own figure.
- **Profiles from elsewhere now print 5–11 °C hotter** at the same number,
  Sovol's stock filaments included. An OTA or factory reset drops the pack's
  include and the nozzle runs cold by the same amount, not hot. See INSTALL.md,
  "Hotend sensor: PT1000".

### Added: the stock camera's exposure follows the room

<p><img src="docs/images/camera-before-after.png" alt="A Zero's stock camera with a yellow Voron cube on the plate and the toolhead at five places. Under the camera's own auto exposure the cube's face is 71 to 76% white at every position. Under camera_auto, at the exposure its last end chose by judging the part, it is 1 to 62% white and the cube's logo reads. At the front right the toolhead covers the lens: stock brightens the frame and the cube stays white, while under camera_auto the frame goes dark and the cube reads best"></p>

<p><img src="docs/images/camera-auto.png" alt="camera_auto over four prints on a Zero's stock camera as a desk lamp came and went: each print's end tries up to three exposures with the part in frame and keeps the sharpest per unit of noise under 2% clipped, and its plate brightness becomes the next start's target. With the lamp aimed in, the next start read 79 and stepped back to 44 against 43; with the lamp off it climbed to the 600 exposure cap. Gain stays at 0, and the camera's own white balance stays on"></p>

- **`camera_auto`, an optional Python extra for the stock camera under stock
  crowsnest.** It uses only what the stock image ships. `_PREFLIGHT` starts it
  in the background, and it corrects the stored exposure for this room's light
  while the bed heats. `END_PRINT` starts it again on the finished part: it
  tries three exposures, keeps the best, and writes it into `crowsnest.conf`, so
  the next print and any restart start from it. It moves, heats and lights
  nothing.
- **It avoids the dark-plate trap.** Metered for "brightest without clipping",
  a bare dark plate drives exposure to the maximum, and the next white part
  blows out. The start phase only restores the brightness the last print's end
  chose, by at most a factor of 2. The end phase, where a part is in frame,
  moves at most one bracket step per print and stays under `exposure_max`.
- **The green cast goes.** `camera_auto` keeps the camera's automatic white
  balance on and persists it. Under the stock LED bar a fixed temperature
  cannot be neutral: on a dark-grey interior R/G stayed 0.20–0.54 across
  2800–6500 K. AWB made the same interior neutral (R/G 1.03, B/G 0.99) within
  1.6 s. Each phase reports the interior's colour as a check.
- Opt-in through its own include. Machines whose crowsnest camera is
  `/dev/null` are left alone. See INSTALL.md, "Camera exposure".

### Added: a PrusaSlicer 3 bundle in Git (alpha), not yet a download

- **`bundles/SVZero_PrusaSlicer3.zip`, for PrusaSlicer 3.0.0-alpha12 and
  later, from a Git checkout.** It is not one of this release's downloads. It is the PrusaSlicer 2 download's presets in PrusaSlicer 3's
  format, all ten nozzles and both machine modes, with Precision as its own
  printer as in PrusaSlicer 2. PrusaSlicer 3 does not yet list third-party
  printers, so the bundle is a ZIP added under *Local sources* in **Preset
  sources & updates**, not extracted.
- Installed and sliced from the command line on alpha12 and alpha13. Against
  PrusaSlicer 2.9.7 on the test objects, Precision included, the start G-code
  and acceleration limits match and speeds and line widths agree within 1%,
  with one exception: at 0.08 mm Precision PrusaSlicer 3 extrudes the 20 mm
  cube's outer wall about 7% thinner, for a reason not yet found. The feature
  cube's outer wall is the same in both. Not yet printed, the menu route has
  not been tried by hand, and the bed preview is not included yet.

### Changed: OrcaSlicer 2.5.0

OrcaSlicer 2.5.0's command line resolves the vendor's base files, as its GUI
does, where 2.4.2's used Orca's own defaults for anything the pack did not
set. These changes follow from that and from what 2.5.0 adds.

- **Support lines are 112.5% of the nozzle, in all three downloads and the
  PrusaSlicer 3 bundle**, the same
  as sparse and solid infill and as Sovol's own 0.4 process (0.45). Unset,
  Orca 2.5.0 took the base file's fixed 0.42 on every nozzle and refused the
  1.0, 1.2 and 1.4 slices ("Line width too small"). PrusaSlicer and
  SuperSlicer chose their own width before.
- **Orca decelerates as hard as it accelerates.** `accel_to_decel_factor` is
  100% where it was Orca's default 50%, so each acceleration change sends
  `MINIMUM_CRUISE_RATIO=0` (2.5.0) or `ACCEL_TO_DECEL` equal to the
  acceleration (2.4.2), which Sovol's Klipper reads the same way. PrusaSlicer
  and SuperSlicer send neither, so their prints use `printer.cfg`'s ratio.
  END_PRINT and CANCEL_PRINT now restore that ratio with the square corner
  velocity, so the next job doesn't inherit Orca's.
- **Support settings are stated, in all three downloads and the PrusaSlicer 3
  bundle.** Orca had been
  printing Sovol's base values in its GUI all along (top gap 0.15 mm, XY gap
  0.5 mm, two interface layers, 40 mm/s). Now every slicer gets top gap 0.2 mm,
  XY gap 50% of the outer wall width, three solid interface layers, a
  rectilinear base at 2.5 mm and 60% of the default speed.
- **Overhangs up to 45° from vertical print without support.** The threshold
  is 44 in all four: each slicer measures it from the horizontal and adds 1°.
  PrusaSlicer and SuperSlicer chose automatically before; Orca used 40.
- **Orca prints one skirt layer and detects overhanging walls**, as the other
  slicers do. Sovol's base gave it two skirt layers and no bridge speed on a
  fully overhanging wall. Retraction on layer change is pinned to the pack's
  value rather than Sovol's.
- **Overhang and bridge cooling follow the material, in every slicer.**
  Overhangs and bridges get the material's overhang fan speed: ABS 30%, PC
  20%, PETG and PCTG 70%, PLA and TPU 100%. Orca already did; PrusaSlicer,
  which prints detected overhangs as bridges, gave ABS 100% on both, so each
  material's bridge fan speed now equals it. Orca's per-material trigger
  (25% unsupported for ABS and PC, 50% for PLA and TPU, 95% for PETG and
  PCTG) is now the pack's own, not Sovol's.
- **The part fan may stop on slow layers for ABS and PC.** "Keep fan always
  on" (`fan_always_on`, Orca's `reduce_fan_stop_start_freq`) is off for ABS
  and PC and on for the rest, in all four. Sovol's Orca bases had it on for
  every material; PrusaSlicer's own tooltip calls it harmful for ABS.
- **By-object clearances are Sovol's, in all four:** 65 mm around the nozzle
  and 36 mm up to the gantry, the values every Sovol Klipper printer in
  OrcaSlicer inherits. PrusaSlicer and SuperSlicer used their 20 mm defaults.
- **Inward wipe on Fine and Precision** (Orca 2.5.0): the wipe after an outer
  wall ends over the inner wall instead of on the outer surface, by half the
  outer wall's width.
- **High-precision G-code on the 0.2, 0.25 and 0.3 nozzles and every
  Precision preset.** Orca 2.5.0 writes X, Y and Z to 4 decimals and E to 6
  there. 2.4.2 ignores the setting.
- **The printers open on SV Zero PLA - Brass.** Their default filament was
  Sovol's "SOVOL ZERO PLA - Brass", which this vendor does not contain. Both
  printer models now list the ten filaments as defaults, so adding the
  printer ticks them; the list was empty.
- **Orca 2.5.0 keeps a parsed copy of the vendor**, `system/SVZero.opc`, and
  rereads the profiles only when their version rises. `install-presets.py`
  deletes it, and the READMEs say to before reinstalling the same version.
  The generator writes the Orca vendor version from the PrusaSlicer one.
- `slice-harness.py` runs Orca with `--strict` where it exists, so a
  non-critical slicing warning fails the slice, and counts a value Orca
  replaced as refused.

### Changed: stepper currents per tier, Z included

- **Z current is set per print tier**, like X/Y's: 1.0 A on Fine to
  Strength, 1.2 A on Draft, 0.7 A on Precision (operator, 2026-11-08). Stock
  asks 1.5 A, which the Z driver can't deliver: on its 0.150 Ω sense
  resistor a TMC2209 gives at most 1.331 A, and that is what both stock
  firmwares have run. The new `SVZERO_Z_CURRENT` only lowers it, after
  `START_PRINT`, so Z homing, the tare-tap and the mesh keep `printer.cfg`'s
  current; `END_PRINT` and `CANCEL_PRINT` restore it.
- **Draft states its X/Y current**, stock's 3.5 A, instead of sending none.
- **Precision's X/Y current is 1.8 A**, was 1.4 (45% of the motors' 4.0 A
  rating).
- Not yet measured: that these currents hold each tier's accelerations and
  Z moves without lost steps.

### Checked: shrinkage compensation enlarges parts, in every slicer that can be asked

- **The shipped shrinkage values are unchanged and correct.** A 20 mm PLA
  cube comes out 20.060 mm in the G-code for 0.3%, and every other filament
  within 0.001 mm of its own figure, in PrusaSlicer 3, SuperSlicer and
  OrcaSlicer 2.5.0. `tools/slice-harness.py --shrinkage` now measures this,
  at the shipped values and at an exaggerated 5%, and fails if a part comes
  out smaller.
- PrusaSlicer 2.9's command line applies no shrinkage at all, and nor did
  OrcaSlicer's before 2.5.0, whatever the profile says; their GUIs do
  (PrusaSlicer 2.9.7: 20.060 mm at 0.3%). PrusaSlicer 2.9 is covered by the
  slicer that reads the same setting, and a new test holds every download's
  values to the same figure.

### Fixed: a chamber dip mid-print stopped the exhaust loop

- **The chamber loop no longer turns itself off while the bed or a chamber
  heater is on.** Once the chamber had reached its target, a reading 5 °C
  under it (`ch_auto_off`) stopped the loop and the exhaust for good, even
  mid-print. Opening the door was enough, and the chamber then ran
  uncontrolled for the rest of the print. Auto-off is meant for after the
  print, so it now waits until the bed target is 0, and the chamber heater's
  too where one is fitted. A print that ends with a cooldown ramp is
  unaffected: the ramp stops the loop itself.

### Fixed: the preheat helper's defaults match the config it ships with

- **`chamber_preheat.py` now defaults to what `chamber_preheat.cfg` sets**:
  `settle_dwell` 30, `max_bed_boost` 25 and `max_bed_temp` 120. Its own
  defaults had stayed at 60, 1000 and 100, against the rule in its own
  comment that the two must match. The pack's `svzero-python.cfg` carries all
  three values, so prints with the pack installed are unchanged.
- **`tests/test_exhaust_adaptive.py` pins them**, with the rest of the
  exhaust's adaptive-floor model, ported from the maintainer's own tests.

### Changed: square corner velocity raised at the fine end

- **Precision 4, Fine 5, Optimal 6, Standard 7** (were 1, 3, 4 and 5).
  Strength (5) and Draft (9) are unchanged.
- **Why:** square corner velocity limits curves as well as corners. Klipper
  caps the speed at every joint of a faceted curve, by SCV and the joint's
  angle, and the acceleration doesn't enter into it. So a low value slows
  every round feature.
- **Measured offline, not printed.** We ran Klipper's corner formula over
  Precision 0.4 G-code for small test pins. Outer walls the slicer sends at
  44 mm/s averaged 9-20 mm/s at SCV 1 and 18-39 mm/s at 4; the acceleration
  alone allows 19-42. Thanks to corgi108 for pointing at it.
- **Standard is no longer stock's 5.** OrcaSlicer's bundled Klipper profiles
  that set it per tier use about 7-8 on outer walls at every quality, and
  none goes below 4.
- **Not yet printed.** The visible effect on corners and curves still needs
  an A/B print.

### Changed: the install guides say where Orca's files go and what each part needs

- **Orca's configuration directory is named.** The guides said to copy into
  "Orca's configuration directory" without saying where that is. They now give
  **Help → Show Configuration Folder** and the path on each system:
  `%APPDATA%\OrcaSlicer` on Windows, which File Explorer hides.
- **What each part needs, in one table.** Precision mode needs the macro pack
  and the mode file beside it; automatic switching needs precision mode
  installed as well; neither needs Python.
- **`SVZERO_MODE` is the check.** Its reply says whether the pack is loaded,
  which mode is active and whether automatic switching is on. A
  precision-sliced job without the macro pack prints on the stock 16-microstep
  configuration with nothing refusing it, so a good print is not that check.
- **The Git INSTALL.md pointed at `optional-macros/`**, which exists only in the
  downloads. It now names `klipper/modes/` and `moonraker/`.

## 2.1.2

### Fixed: PrusaSlicer and SuperSlicer never ran the filament start G-code

- **The per-material Z offset never ran in PrusaSlicer or SuperSlicer**, in
  any release from 2.0.1-beta.1 to 2.1.1. Each filament's start G-code opens
  with a `;` comment. The slicers keep that setting as a list, one entry per
  extruder, and split an unquoted value at every `;`, so the extruder got an
  empty entry and `SET_GCODE_OFFSET Z_ADJUST=0.000 MOVE=1` never reached the
  G-code. OrcaSlicer was not affected.
- **PrusaSlicer never applied the filament's pressure advance** in those
  releases. PrusaSlicer has no pressure-advance setting, so the pack sends it
  on that same G-code as `SET_PRESSURE_ADVANCE`. Klipper kept the value it
  already had, printer.cfg's or the previous job's. SuperSlicer sets pressure
  advance itself and was not affected.
- **Both now run it**, written quoted as the slicers write it themselves.
  Sliced at 0.4 Standard, PLA - Brass runs `SET_GCODE_OFFSET Z_ADJUST=0.000
  MOVE=1` in both, and `SET_PRESSURE_ADVANCE ADVANCE=0.036` in PrusaSlicer.
  ABS, PC and TPU now get `ADVANCE=0` in PrusaSlicer, as in OrcaSlicer;
  SuperSlicer sends nothing for them and Klipper keeps its current value.
- **A filament preset copied from an earlier release still lacks the stub.**
  Copy it again from this release's preset.

### Fixed: 1.4.x prints stopped with "Probe triggered prior to movement"

- **On 1.4.x the macro pack's nozzle clean could stop a print** at its last
  step, the contact tap at X30 Y30, with "Probe triggered prior to movement".
  The pack went straight from the 150 mm/s move into
  `RUN_PROBE_VIR_CONTACT`; Sovol's own `CLEAN_NOZZLE` waits 300 ms first, and
  the eddy's contact detector fired before the move began.
- **The clean now waits the same 300 ms** (`G4 P300`, `M400`) before the tap,
  on both firmwares. Reported on a 1.4.7 Zero with no tare-tap hardware, and
  confirmed fixed there.

### Fixed: SuperSlicer stopped PLA, PLA Silk and PETG jobs at the start

- **SuperSlicer: PLA, PLA Silk and PETG no longer stop at the start.** The
  printer presets set `tool_name = brass`, and SuperSlicer writes each
  filament's pressure advance as `SET_PRESSURE_ADVANCE ... EXTRUDER=brass`.
  Klipper accepts only a configured extruder's name there, so it raised an
  error and stopped the job. `tool_name` is now empty, SuperSlicer's default,
  which writes `EXTRUDER=extruder`. ABS, PC and TPU carry no pressure advance
  and were unaffected. Shipped from 2.0.1 to 2.1.1; found reading the G-code,
  not on a printer.

### Fixed: PCTG cleaned and cooled as PC

- **The macro pack matches a material by prefix**, so with no row of its own
  `PCTG` matched `PC`: the nozzle was wiped at PC's 200 °C. PCTG now has a row
  in `_BRUSH_CLEAN_TEMPS`, ordered before `pc`, and wipes at 180 °C, the
  pack's curve for a 260 °C first layer (20 + ⅔ × 240). This applies to any
  print or spool named PCTG, from any slicer.
- **The cooldown table has a `pctg` row too**, copied from PETG's: 35 °C
  endpoint. PC's row is the same today, so the cooldown was right by accident.

### Fixed: OrcaSlicer never showed the bed preview

- **OrcaSlicer shows the bed preview at all.** It never did. The machine
  presets named the model by bare filename in `bed_custom_model`, which Orca
  uses verbatim as a path, so it failed and blocked the vendor's own preview
  as well. The printer model now carries it as `bed_model`. Orca only looks
  for that file under `vendor/SVZero/` in its configuration directory, so the
  download ships it there, and copying that folder in is a new install step.

### Fixed: the Orca installer added a SOVOL ZERO entry on every run

- **`tools/install-presets.py orca` registered Sovol's SOVOL ZERO printer
  model again each time it ran**, so `OrcaSlicer.conf` gained one more
  duplicate per install. Models are now registered by vendor and name: a
  second install leaves the file unchanged, an existing SOVOL ZERO entry keeps
  the nozzles it lists, and duplicates an earlier install wrote collapse to
  one. The release downloads do not use this installer.

### Fixed: OrcaSlicer flagged the pack's own nozzle temperatures

- **The recommended nozzle range each OrcaSlicer filament inherits sat below
  what the presets print.** The base profiles came from Sovol's stock Zero:
  PLA 190–210 °C against up to 245, PETG 235–240 against 245–265 and PCTG's
  260, ABS 235–240 against 270–280, TPU 190–210 against 240–250, so Orca
  marked the temperatures as out of range. Each base's range is now derived
  from the presets that inherit it, brass and steel included: their lowest and
  highest nozzle and first-layer temperature, 5 °C beyond, rounded out to 5 °C,
  and never narrower than Sovol's. PLA 190–250, PETG and PCTG 235–270, ABS
  235–285, TPU 190–255, PC 255–290. PrusaSlicer and SuperSlicer have no such
  range.

### Brass and Steel take upstream OrcaSlicer's temperatures and flow caps

Profile behaviour change: the Brass and Steel filament presets differ again,
in nozzle temperature and, on PLA, in flow cap. Not printed yet.

- **The pairs had been identical since the 2026-09-06 (8M) merge**, which gave
  both presets of each pair the SV08 Max's single temperature, so choosing a
  nozzle changed nothing.
- **Nozzle temperature, first-layer temperature and flow cap now come from
  OrcaSlicer's built-in Sovol Zero**, as rebuilt by Eric McCann (nuclearmistake)
  in [OrcaSlicer #15756](https://github.com/OrcaSlicer/OrcaSlicer/pull/15756).
  Brass presets take its brass filaments, Steel presets its Hardened Steel
  nozzle ones. The six files are pinned at OrcaSlicer `fd28f6c` with checksums,
  and the build stops if the pack's table drifts from them. These are
  upstream's interim values, adopted by the operator's decision; they are not
  measurements, and the pull request does not say which were printed.

  | Preset | Was: °C, first layer, mm³/s | Now |
  |---|---|---|
  | PLA - Brass | 230, 250, 21 | 210, 230, 25 |
  | PLA - Steel | 230, 250, 21 | 230, 245, 21 |
  | PLA Silk - Brass | 230, 250, 15 | 220, 245, 15 |
  | PLA Silk - Steel | 230, 250, 15 | 230, 245, 15 |
  | PETG - Brass | 255, 265, 15 | 245, 265, 15 |
  | PETG - Steel | 255, 265, 15 | 250, 265, 15 |

- **Brass PLA prints 20 °C cooler**, at 210 with a 230 first layer: Sovol's
  original Zero value, which upstream kept, in place of the Max's 230 and 250.
  This is the operator's decision.
- **Steel PLA's 20 °C over brass is upstream's number, not an endorsed one.**
  Sovol's SV08 Max PLA also prints at 230, and one owner measured a stock Max
  nozzle reading about 20 °C high, so the gap may be a sensor offset carried
  over rather than what steel needs.
- **Nothing else changes.** Pressure advance, flow ratio, retraction, cooling
  and bed are as they were. ABS, PC and TPU, which neither Sovol nor upstream
  splits by nozzle, keep their temperatures.
- **The tiers are not re-derived**; every tier is still authored against
  21 mm³/s, and no print profile changed. On Steel PLA the 21 cap clamps the
  same moves as before, with identical feedrates in all three slicers. On
  Brass PLA the 25 cap stops the slicers clamping moves that ask more than 21.
  Sliced on the 0.4: PrusaSlicer and SuperSlicer run Draft's sparse and solid
  infill at the asked 216 mm/s instead of trimming it to 212–213. Internal
  bridges run as asked on Standard (175 mm/s, was 167–171), and on Draft at
  199–203 mm/s (was 167–171), still capped below the asked 239.

### Scarf seams

- **Scarf seams on holes as well as outer contours.** OrcaSlicer's
  `seam_slope_type` goes from `external` (Contour) to `all` (Contour and
  hole), and PrusaSlicer's `scarf_seam_placement` from `contours` to
  `everywhere`. Inner perimeters stay unscarfed in both, and length and start
  height stay at the slicers' defaults (20 mm, 0%). Sliced on a 30 mm tube
  with a 15 mm hole, 0.4 Standard, PLA: the hole's outer wall now carries a
  scarf ramp in both slicers, and the contour's ramp is unchanged. SuperSlicer
  has no scarf seam option and is unaffected.

### Runout sensor checked before the start

- **A job started with no filament is refused.** `_PREFLIGHT` checks the
  runout sensor before any heater is commanded and stops the job with "No
  filament at the runout sensor". Klipper runs `runout_gcode` only when the
  sensor changes from loaded to empty during a print, so an empty start used
  to run the whole start sequence and then print with nothing loaded. A
  sensor that is switched off or absent is not checked.

### OrcaSlicer per-machine Z offset

- **OrcaSlicer machines carry the per-machine Z offset line** that the
  PrusaSlicer and SuperSlicer printer presets have had since v1.0.2:
  `SET_GCODE_OFFSET Z_ADJUST=-0.00 MOVE=1`, after the clearance move. Edit
  it in a machine preset to offset one printer. It adds to the filament's
  per-material offset rather than replacing it.

### PCTG filament preset

Sliced in all three slicers; not yet printed.

- **SV Zero PCTG** takes its material settings from Prusa's Generic PCTG for
  the CORE One 0.4 nozzle: 260 °C nozzle on every layer, 85 °C bed,
  12 mm³/s and density 1.23. The 12 mm³/s applies on every nozzle, as each
  filament's single limit already does.
- **Cooling is PETG's**: fan 10–40%, full fan below 50 s layers, slowdown
  below 10 s, bridges at 100% and overhangs at 70%. Temperatures carry over
  from another printer; fans and the cooling rates they imply do not.
- **The extruder settings are PETG's**, not Prusa's: pressure advance 0.048,
  flow ratio 0.98, 0.5 mm retraction with a 0.4 mm lift. They belong to the
  Zero's extruder rather than to the plastic, and are inferred from PETG,
  not measured on PCTG.
- **Chamber: wait for 30 °C, exhaust ceiling 40 °C.**
- **Shrinkage 0.4%, nominal**: the PETG class's value. No manufacturer
  publishes a figure for PCTG; to be replaced with a measurement.
- **One preset, not a brass and steel pair.** PETG's two presets have had
  identical settings in every public release, so a pair would offer an empty
  choice.
- In OrcaSlicer it inherits PETG's base profile, `fdm_filament_pet`.

### Nozzle growth compensation, on by default on 1.3.7, off on 1.4.x

<p><img src="https://raw.githubusercontent.com/rpcyan586/svzero-profiles/v2.1.2/docs/images/nozzle-growth.png" alt="A hot nozzle reaches about 0.14 mm further down at 280 C than at the 150 C tap: eight tap pairs beside the sensor on one Zero, the published rate of 1.1 um per degree against Sovol stock, which has a fixed offset and no temperature term, the first-layer lift for each material, and four printed single-layer squares, where the lifts for 0.67 and 1.0 came out over-squished and the lift for 1.3 came out flat"></p>

A hotter nozzle reaches further down, and every print's Z reference is taken
at one nozzle temperature while the first layer prints at another. On the
1.3.7 tare-tap path the reference is the 150 °C probe temperature and ABS's
first layer runs at 280 °C. On the operator's Zero2 the nozzle reaches about
0.15 mm further down at 280 °C than at 150 °C:
- **Taps beside the tare-tap's sensor**, 150 and 280 °C pairs on untouched
  spots, gave 1.13 µm/°C. Earlier pairs read 0.67, but they sat far from the
  sensor, which Sovol's CAD puts under the hotbed's front-left corner.
- **Printed single-layer squares** settled it. Squares lifted for k = 0.67 and
  1.0 came out over-squished; the one lifted for 1.3 was flat at 0.273 mm for
  a 0.25 mm layer, which is 1.13 µm/°C.
- **The published k is 1.1 µm/°C.**

- **`SVZERO_NOZZLE_GROWTH TEMP=<first-layer temperature>`** offsets Z by
  k × (first-layer − reference temperature), + farther from the plate, and
  reports every input with the result. All three slicers send it after
  `START_PRINT`, before any move or heat, with the placeholder their own
  `M104` uses.
- **On by default on 1.3.7**, the operator's decision. k is the value
  measured with the tare-tap on the operator's Zero2, and set in one
  place, `variable_mm_per_c` in `nozzle_growth.cfg`. On 1.3.7, against the
  150 °C probe temperature, the first layer moves farther from the bed by
  about +0.09 mm at 230 °C (PLA - Brass), +0.11 mm at 250 °C, +0.13 mm at
  PETG's 265 °C and +0.14 mm at ABS's and PC's 280 °C.
- **Turn it off on a machine** with
  `SAVE_VARIABLE VARIABLE=nozzle_growth_mm_per_c VALUE=0`, or **use that
  machine's own k** by storing it the same way, in mm per °C. A saved value
  takes precedence over the pack's and survives updates; the method is in
  [the startup guide](docs/STARTUP.md#nozzle-growth-compensation).
- **`START_PRINT` records the reference temperature**: on 1.3.7, the
  tap's `probe_temp`, every job.
- **Off on 1.4.x, stock behaviour**, also the operator's decision. k was
  measured with the 1.3.7 tare-tap; the eddy path has a term of its own,
  possible drift of the coil beside the nozzle, and has not been measured, so
  the tap's k is not carried over to it. On eddy-only firmware nothing is
  applied, with or without eddy data and whatever k is saved, there is no
  opt-in, and the console says so on each print.
- **An adjustment over 0.35 mm is refused**, not clamped: the hotend's whole
  range at the highest rate measured is 0.32 mm, so a larger one is a mistyped
  k.
- **On 1.3.7, per-material `Z_ADJUST` values become residuals.** One tuned
  with an earlier pack already holds the machine's growth for that material
  and is now counted twice: return it to 0 and tune it again.
- Rendered on Jinja 2.11.3 in both firmware files, every branch asserted,
  the published value and a saved 0 included, and the 1.4.x path with and
  without eddy data and with a saved k. Not yet run on a printer.

### Bed preview and texture

- **A real bed in the slicer preview.** `svzero_bed.stl` is now Sovol's own
  CAD for the Zero's hotbed, with the two lead screws raised to a full-height
  print, in place of the two-triangle square. It is 26,519 triangles
  (1.3 MB), within 0.2 mm of the CAD on every visible surface. Provenance and credits: `assets/svzero_bed.CREDITS.md` and
  `NOTICE`.
- **A bed texture again**, now that the plate sits below it: Chinchill's
  Sovol Zero buildplate texture (Printables 1263730, CC BY 4.0), unmodified.
  Its white border marks the 152.4 mm build area on the larger plate.
  PrusaSlicer and SuperSlicer get a copy with a 10 mm grid added, because
  they draw no grid of their own once a texture is set; OrcaSlicer does,
  over the plain copy.

## 2.1.1

Profile behaviour changes in this release: accelerations scaled to the Zero's
measured input-shaper limits, Draft's speeds under the PLA flow cap, a lower
X/Y stepper current on Fine to Strength, and a slower corner on precision. The
optional macro pack gains a 5-133 Hz input-shaper test. None of it has printed
yet; see the [validation record](docs/VALIDATION.md).

### Draft no longer clips

- **Draft was Sovol's speedBenchy verbatim**, authored against the 50 mm³/s
  machine rating. With PLA's 21 mm³/s the slicer clamped it: on the 0.4 nozzle
  the outer wall ran 248 mm/s instead of 251, the inner wall 248 instead of 302
  and infill 216 instead of 302, so the outer wall ran as fast as the inner.
- **Draft is now derived like the other tiers**, against the same 21 mm³/s PLA,
  its infill asking the 21 mm³/s cap itself on every Draft nozzle, and the
  walls in the usual proportion below it. On the 0.4: outer wall 180, inner
  wall 216, infill 216 mm/s. OrcaSlicer runs exactly that. PrusaSlicer and
  SuperSlicer trim the infill 2%, to 212, which is their clamp landing on 21
  without the filament's 0.98 flow ratio; their walls run as asked. Draft is
  still the fastest tier on every nozzle it ships on.
- **speedBenchy is kept as a hidden reference**, like Sovol's stock profile: not
  in any download, there for comparison.

### Precision mode

- **Square corner velocity 1** (was 3), the lowest of any tier, so precision
  takes its corners slowest. Sent the same way as the other tiers: the
  PrusaSlicer and SuperSlicer start G-code reads `SVZERO_SCV=1mm` from the
  preset's notes, and OrcaSlicer's jerk fields are all 1. Sliced in all three
  at 0.4 nozzle 0.08 mm and 0.2 nozzle 0.04 mm: `SQUARE_CORNER_VELOCITY=1`,
  `MODE=precision`, nothing refused.

### Accelerations scaled to the Zero's measured shaper limits

Each tier is scaled as a whole, every feature keeping its proportion to the
others, so that its peak acceleration sits on the input-shaper limits measured
on a Zero (11,500 mm/s² on X and 6,000 on Y, MZV):

| Tier | Peak | Was |
|---|---:|---:|
| Precision | 2,000 | 3,000 (travel 4,000) |
| Fine | 4,000 | 6,000 |
| Optimal | 6,000 | 11,500 |
| Standard | 11,500 | 40,000 |
| Strength | 6,000 (follows Optimal) | 11,500 |
| Draft | 40,000 (unchanged) | 40,000 |

- **Standard is no longer stock's accelerations verbatim**, but keeps stock's
  proportions: default and infill 11,500, solid and bridge 5,750, inner wall
  3,450, outer 2,875, top 1,438, first layer 288.
- **Two cells hold the ladder**, which may not go backwards from Fine to
  Draft: Fine's first layer is 261 (Optimal's) rather than its scaled 333, and
  Optimal's top surface is 1,438 (Standard's) rather than its scaled 1,565.
- **Travel acceleration is per tier**, at most the peak: 2,000 on Precision,
  4,000 on Fine, 5,000 elsewhere as before.
- **Small nozzles** (0.2, 0.25, 0.3) keep the SV08 0.2 accelerations' proportions,
  scaled so their peak is the tier's.

### Input shaping

- **The resonance test sweeps 5–133 Hz** instead of Sovol's 35–45 Hz. A Zero's
  X axis resonates near 61 Hz, so the stock test returned about 40 Hz for X
  and shaped where there is little resonance. The front screen's
  Setup → Resonances runs the same test and is fixed with it.
- **Shaper damping 0.1**, the value `SHAPER_CALIBRATE` fits at, in place of
  Sovol's 0.001. Measured damping on a Zero is 0.10–0.12.
- **1.3.7's accelerometer axes are corrected** (`axes_map: x,z,y`, as Sovol
  ships from 1.3.8). Stock 1.3.7 swaps the X and Y graphs and labels; the
  fitted frequency was not affected.
- **`SVZERO_SHAPER_CALIBRATE`** runs the full sweep on X and Y, or one axis,
  and is refused in precision mode or during a job.
- **`SVZERO_SHAPER_TYPICAL`** applies typical measured Zero values (X mzv
  62.5 Hz, Y mzv 46.5 Hz) until Klipper restarts.
- **No shaper type or frequency is set by the pack**, so `SAVE_CONFIG` still
  saves your calibration: Klipper refuses to save a value an include also sets.

### Changed: lower X/Y stepper current

- **Fine, Optimal, Standard and Strength run X and Y at 2.4 A**, against the
  3.5 A in Sovol's printer.cfg. Each print preset's Notes name the current
  (`SVZERO_XY_CURRENT=2.4A`), and the start G-code hands it to the macro pack
  right after `START_PRINT`, so homing and probing keep printer.cfg's current.
  `END_PRINT` and `CANCEL_PRINT` put printer.cfg's back. Same path in all three
  slicers; OrcaSlicer reads the Notes from its start G-code too.
- **Draft keeps printer.cfg's 3.5 A.** It runs at stock's accelerations.
- **Precision mode runs 1.4 A**, down from 2.4 A, in its mode file.
- **The macro only lowers.** `SVZERO_XY_CURRENT` refuses a value above the
  configured `run_current` and the job runs at that. Without the macro pack the
  line is an unknown command, which Klipper reports and steps over, and the
  printer keeps its own current.
- **Why:** less current is quieter and cooler, since dissipation goes with its
  square. 2.4 A is corgi108's published `run_current` for the Zero's TMC5160s,
  which other owners run. **Not yet measured:** that 2.4 A holds Standard's and
  Strength's accelerations, and 1.4 A Precision's, without lost steps.

## 2.1.0

Versions are now three numbers with no beta suffix. Profile behaviour changes
in this release: accelerations, walls, seams, square corner velocity and two
new nozzle sizes, and a new precision mode. Fan defaults change in the optional
macro pack.

### Fixed: filament shrinkage was backwards in OrcaSlicer and SuperSlicer

- **Parts came out smaller instead of larger.** 2.0.2-beta.1 and 2.0.3-beta.1
  set `filament_shrink` to 100 plus the shrinkage, 100.8% for ABS. OrcaSlicer
  and SuperSlicer read that number as the size a part measures once cooled, as
  their tooltips say, and scale by 100 divided by it. So every part was shrunk
  a further 0.8% rather than enlarged: undersized by about 1.6% for ABS, 1.4%
  for PC, 1.2% for TPU, 0.8% for PETG and 0.6% for PLA. It is now 100 minus the
  shrinkage: ABS 99.2%. Parts sliced in those two with 2.1.0 come out that much
  larger than with the betas.
- **PrusaSlicer was right and is unchanged in XY.** It takes the shrinkage
  itself (`filament_shrinkage_compensation_xy`, 0.8% for ABS).
- **Z is compensated too**, by the same figure, in OrcaSlicer
  (`filament_shrinkage_compensation_z`) and PrusaSlicer. It was 0. SuperSlicer
  has no Z compensation.
- **The values are still nominal**, not measured on a Zero: PLA 0.3, PETG 0.4,
  ABS 0.8, PC 0.7, TPU 0.6%.
- How it was settled: OrcaSlicer's source divides by the setting; a 20 mm
  cube sliced in SuperSlicer came out 21.8 mm at 90% and 17.8 mm at 110%; and
  the same ABS part re-sliced in OrcaSlicer's GUI at 99.2% came out 1.6% larger
  in X and Y than at 100.8%.

### Precision mode

- **A second machine configuration for slow, quiet, fine-detail printing on the
  0.4 nozzle and below** ([docs/PRECISION.md](docs/PRECISION.md)): 64 microsteps with
  interpolation off, 2.4 A, corgi108's chopper recipe, and a 300 mm/s /
  4000 mm/s² ceiling enforced by clamping `SET_VELOCITY_LIMIT` and `M204`.
- **Its own printer in every slicer**, `SV Zero Precision 0.4n` (Orca: the
  `SV Zero Precision` printer model), with five tiers, 0.04–0.12 mm over a
  0.20 first layer: 2 mm³/s through the normal ratios, outer walls at most
  45 mm/s, Prusa Core One 0.25 DETAIL accelerations, 3 walls, ironing, no
  z-hop, no TPU.
- **And on the smaller nozzles**, `SV Zero Precision 0.3n`, `0.25n` and
  `0.2n`: 0.04–0.08 mm on the 0.3 and 0.04–0.06 on the 0.25 and 0.2, the
  0.4's 10–30% of the bore on whole Z steps. Each layer height runs the 0.4's
  speeds and the same accelerations, with the small-nozzle first layer and
  walls. Sliced, not printed.
- **Selected by a file**, `svzero-mode-precision.cfg.off` beside the pack:
  rename it and restart Klipper. The firmware files end with
  `[include svzero-mode-*.cfg]`, so printer.cfg is not edited.
- **The handshake refuses the wrong mode before heating**, naming the file to
  rename, and refuses a precision job whose mode file did not take effect.
- **Optional automatic switching** with the `svzero_mode_switch` Moonraker
  component: a refused job switches the printer once idle and cold, and starts
  again.

### Bed boost on by default; fewer extras in the pack

- **Bed boost is the default** with the preheat helper: the plate runs above
  its print target while the chamber climbs, and is back before printing.
  `M191 ... BOOST=0` turns it off for one wait, and now actually does: the
  shipped hold policy boosted the bed whatever `BOOST` said.
- **Removed from the published pack:** the orbiting stir (`chamber_orbit.cfg`,
  `CHAMBER_ORBIT_SWEEP`, `ORBIT_WHINE_SWEEP`) and the fan duty and rpm chart
  sensors (`fan_duty.py`, `exhaust_duty.cfg`).

### M191 reads S and R as Marlin does

- **`M191 R<t>` is accepted.** It was refused. As in Marlin, it sets the
  chamber target and waits whichever way the chamber has to go. Below the
  target it runs the same soak as `S`. Above it, the exhaust runs at full until
  the chamber has been within 1 °C for 10 s, or gives up and carries on if it
  falls less than 1.5 °C in 2 minutes (Marlin's defaults). With both `S` and
  `R`, `S` wins.
- **The cooling wait needs the Python preheat helper.** Without it, an `R` that
  would have to cool is refused before anything changes, rather than skipped.
  An `R` below its target still waits on the rear sensor, as `S` does.
- **`TOL` is ignored with a notice** instead of refused.
- Unchanged: `S` sets the target and waits only while heating, and a bare
  `M191` keeps the pack's compatibility soak.

### M191 console lines in plain words

- **One status line a minute, without the seconds stamp.** It was every 30 s,
  each line led by a `:37`-style stamp.
- **Words and units instead of internal names.** `noz=32.1 eta=24.1
  bed=99.9>120.0 coast=--` now reads `chamber 32.1C of 45.0C, about 24 min to
  go. Bed 99.9C, set to 120.0C`. The nozzle's settling phase says `steady for
  0 of 30 s` rather than `dwell=0/30`, and every ETA carries its unit.
- An early wipe still says the chamber is not confirmed at temperature.
- The numbers behind the lines are unchanged in the extra's status and in
  `_CH_STATE`.

### M191: an ETA learned from past waits, and less hot waiting before the brush

- **The chamber ETA comes from the printer's own past waits.** Each completed
  wait saves how many minutes it still had to go at each whole degree short of
  its minimum (`ch_eta_profile` in `save_variables`, blended across waits), and
  the next wait reads its ETA off that from the first minute, scaled by its own
  pace once the bed is hot. The live fit had nothing to go on while the bed was
  still heating: on the test printer one wait opened at 134 min, then 49, 91 and
  29, for a 17 min soak. Predicting each of six recorded waits from the other
  five, the learned profile was out by 0.67 min on average. Without
  `[save_variables]`, or before a wait has completed, the live fit runs as
  before; `eta_learn: False` turns it off.
- **The plate comes back down before the soak ends.** Under the default hold
  policy the bed stayed on its ceiling until the chamber arrived, and the
  slicer's `M190` then waited out a 20 °C descent with the nozzle already
  heating. With a learned ETA it is released when the time left matches its
  descent, so it reaches the print temperature as the soak ends.
- **How fast the plate falls is learned too.** Each wait times the released
  plate to its landing and saves the rate (`ch_bed_fall_rate`), blended over
  waits like the ETA, since it differs between printers and conditions. On the
  test printer it falls about 14 °C/min with the part fan stirring, not the
  5 °C/min assumed before: the boost was being let go 6–7 minutes before the
  soak ended instead of about 2.5, and the chamber's climb dropped from 1.2–1.5
  to under 0.6 °C/min for the rest of the wait. `bed_release_rate` is now
  only the starting value.
- **The nozzle waits at the probe temperature, not the wipe temperature,
  while the bed is still more than 3 °C off its target.** `SET_CLEAN_TEMP`
  used to heat straight to the wipe temperature ahead of that `M190`; on the
  test printer the nozzle sat at 195 °C for 1.8 min before the brush. The brush
  sequence's own heat-up takes it the rest of the way.
- **`_PREFLIGHT` calls `_SVZERO_PRINT_START_HOOK` if one is defined**, at
  every job's first line before any heating: a place for machine-specific
  start actions, such as lights, that cannot wait for `START_PRINT` once the
  M191 soak holds the G-code queue. The pack defines none.

### Cooldown: one rate, one line per degree

- **The bed cools at 2 °C/min for every material.** The material table used to
  set its own rate, 1.0 to 5.0 °C/min; it now sets only the endpoint (30 °C for
  PLA, 35 °C otherwise). 2 °C/min is about as fast as the plate can still fall
  near the endpoint with both fans at full on the test printer: at 3 it fell
  behind from about 50 °C and finished 2.5 minutes late. `variable_bed_rate` in
  `_COOLDOWN_CFG` changes it, and `COOLDOWN_ARM BED_RATE=` still overrides one
  print.
- **One console line per degree of bed**, every degree, instead of one a
  minute. Re-sampled once a minute, the recorded ABS cooldowns skipped 19 of
  their 65 degrees. The prefix is `cooldown:` rather than `cool`, so a line
  reads `cooldown: bed 73C, about 23 min to 35C, exhaust 30%` instead of
  `cool cooling to 35C: bed 73C, 23.3min left (measured) of 43.3min (bed now
  73C), assist demand ...`.
- **A steadier time left.** It is the slower of the schedule and the plate's
  own rate over at least 4 minutes, and it never runs past the point where
  the ramp gives up. The old figure, a 60-second slope, rose between lines on a
  third of them. Replayed on five recorded cooldowns, the new one never rose.
  It still cannot predict the slow last few degrees, and reads short there.
- **The other lines are plain words too**, with minutes instead of seconds. The
  assist's controller terms are gone from the progress line; fan duties are
  shown as percentages.
- **The curtain fan, once on, stays on for the rest of the ramp**, at its floor
  or above (`curtain_hold`). It used to drop out a minute or so after coming on
  and come back.
- **The curtain fan joins the assist by default, once the exhaust is at
  full.** It comes in at its lowest speed while the exhaust gives back the same
  amount of cooling, so the handover is smooth; above that the exhaust returns
  to full first and the curtain carries the rest. It used to be off, and
  when switched on it was kept off above a 60 °C bed and came in early, at a
  low combined demand. A faster ramp can now use the curtain at any bed
  temperature; `variable_bed_ceiling` puts a temperature limit back.
  `variable_curtain_enable: 0` in `_COOLDOWN_ASSIST_CFG` leaves the exhaust on
  its own.
- **Each fan counts for what it was measured to do.** On the test printer, with
  the plate held at 80 °C, the curtain cooled it 1.3 to 3.4 times as hard as
  the exhaust, most with the bed high in the box, where the curtain's jet hits
  it. The assist splits its demand by that ratio at the plate's present height,
  and in each fan's rpm rather than its PWM duty. The ratio used to be a
  placeholder 1.0. `curtain_strength_factor` is now a trim on the measured
  ratio.
- **Steadier fans: the ramp checks in proportion to its rate.** It used to
  re-evaluate every 15 s whatever the rate. At 3 °C/min a degree is due every
  20 s, so the bed target held 15, 15, then 30 s, and on the test printer the
  exhaust swung between about 50 and 80 % on that one-minute beat. The tick is
  now 15 s at 1 °C/min and shorter in proportion, 5 s at 3 °C/min, so every
  degree takes four ticks (`ramp_tick`, between `ramp_tick_min` and
  `ramp_tick_max`).
- **The ramp ends at the endpoint, with the fans at full to the last.** It
  used to stop within 1 °C of it (`finish_tolerance`, now 0), and once the
  schedule had run out the fans eased off as the plate closed in. Past the
  schedule both fans now stay at their ceiling until the plate arrives.
- **The ramp starts the moment the nozzle has cooled to the bed**, with its
  first one-degree step at once. Settling checks every 5 s instead of 15, and
  the first step used to come up to a minute later.
- **The bed is aimed ahead of the schedule, not behind it.** The whole-degree
  target now steps as soon as the schedule line reaches a degree, so it sits
  up to 1 °C below the line; it used to round, up to 0.5 °C above it. The fan
  assist aims a quarter degree ahead of the line and comes on as soon as the
  heater has let go and the bed is behind that aim. It used to wait until the
  bed was 1 °C behind, and then hold it there: on Zero2's five recorded
  cooldowns the bed ran more than 0.2 °C behind the line for 67–73% of the
  ramp, a fan at full for almost none of it.
- **The bed heater is the measure of enough cooling.** While it fires, the
  assist does not push harder, and each progress line shows its average duty
  since the last one: a heater that blips now and then means the fans are
  keeping up.

### Purge ring: a lap and a half, drawn

- **The full lap of the purge ring is drawn again.** It was one `G3` ending
  where it began, which Klipper draws as a full circle only when its computed
  sweep is exactly zero; float residue in the other direction leaves no arc and
  extrudes the whole lap in place. On the last three jobs on the test printer
  the outer ring did exactly that: 27.6 mm³ of a 40 mm³ purge went into the
  start blob, and what showed was the half lap. Each full lap is now two half
  circles, which resolve the same either way.
- **Every nozzle lays at least a lap and a half**, the start blob opposite the
  part. From 0.8 mm up the purge used to be a single half circle; those nozzles
  now lay a narrower bead, down to 1.5 × the nozzle, so the same volume makes a
  lap and a half. At that floor, 1.2 and 1.4 lay a little more than their
  volume (71.5 and 102.5 mm³, against 70.5 and 82.9). 0.2 to 0.6 are unchanged.
- **No start blob.** The filament retracted by the brush and by the last
  print's end, plus the tip, used to be pushed back with the nozzle standing at
  the ring's start, and that was the blob. It now goes back while the nozzle
  arcs along the outer circle into the start, over as many half laps (up to 4)
  as keep it no richer per mm than the ring. A 0.4 nozzle with 7 mm to return
  takes one full lap.
- **The purge geometry check now draws arcs as Klipper does**, across every
  nozzle and a grid of part positions. Its old arc measure assumed a full
  circle where Klipper drew nothing. It also fails a purge that extrudes before
  its first arc, or a prime that is richer than the ring or does not end at its
  start.

### Fewer macros in Mainsail's panel

- **Seven macros now start with an underscore**, which keeps them out of
  Mainsail's macro panel: `_CHAMBER_ON`, `_CHAMBER_OFF` (`M141` covers both),
  `_BRUSH_STATUS`, `_BRUSH_TEACH`, `_PURGE_STATUS`, `_COOLDOWN_STATUS` and
  `_COOLDOWN_CONFIG`. Type them in the console under the new names; the old
  names are gone. Nothing a slicer sends was renamed, so files already sliced
  are unaffected.

### Licensing

- **`NOTICE` states why the Sovol macro text is GPL-3.0.** Sovol's Zero
  repository has no licence, but Sovol publishes the same macro family under
  GPL-3.0 in its SV08 repository (commit `a60644875f8c`), and every Sovol line
  in the pack is found there or is a macro name, a Klipper command, a pin, the
  park position or a status message.

### Acceleration cap holds in SuperSlicer

- **`install-presets.py --accel-cap` now caps SuperSlicer's percentage
  accelerations too.** It used to skip them, and some shares are above 100%: under
  a 5000 cap, Fine's infill still asked for 6000, and Optimal's and Strength's for
  5750. Each percentage is now resolved against the capped values and written as
  the cap only where it would exceed it.

### Re-anchored acceleration ladder

- **The 0.4 tiers keep their ramp, now anchored on outside references** (mm/s²):

  | Tier | Default | Inner | Outer | Solid | Infill | Top | Bridge | First layer | Anchor |
  |---|---|---|---|---|---|---|---|---|---|
  | Fine | 3,000 | 2,500 | 1,500 | 4,000 | 6,000 | 2,000 | 1,500 | 500 | Prusa Core One STRUCTURAL |
  | Optimal | 10,000 | 6,000 | 5,000 | 10,000 | 11,500 | 3,000 | 5,000 | 500 | The Zero's measured resonance limits |
  | Standard | 40,000 | 12,000 | 10,000 | 20,000 | 40,000 | 5,000 | 20,000 | 1,000 | Sovol stock, exactly |
  | Draft | 40,000 | 13,800 | 11,500 | 20,000 | 40,000 | 5,000 | 20,000 | 1,000 | Just above stock |

  - Strength uses Optimal's values.
  - SuperSlicer keeps them as percentages of each other; PrusaSlicer and
    OrcaSlicer receive the same numbers.
- **Nozzles below 0.4 now use every acceleration Sovol's SV08 0.2 profile
  sets:** default 20,000, walls 12,000 / 8,000, infill 20,000, top 12,000,
  bridges 8,000, first layer 3,000.

### 0.25 and 0.3 nozzles, small-nozzle rules

- **New nozzle sizes: 0.25 and 0.3 mm**, each with Fine, Optimal and Standard.
  - Layers follow the 0.2 ladder (25 / 50 / 75% of the bore), rounded to whole
    Z steps: 0.06 / 0.12 / 0.18 on the 0.25, and 0.08 / 0.16 / 0.22 on the 0.3.
- **Every nozzle below 0.4 gets the same three rules:**
  - a first layer at 80% of the nozzle (0.16 / 0.20 / 0.24 mm)
  - 3 walls
  - the Sovol SV08 0.2 speed and acceleration reference: inner walls capped at
    200 mm/s, accelerations 20,000 / 12,000 / 8,000 mm/s²
- A first layer or wall count set directly on a preset still wins, and is
  checked like any other value.

### Accelerations honoured in every slicer

- **PrusaSlicer and OrcaSlicer now request the accelerations the master asks for.**
  - The master is written in SuperSlicer's terms, where an acceleration
    percentage is measured against a neighbour: outer wall against inner wall,
    infill and top surfaces against solid infill, internal bridges against
    bridges.
  - The PrusaSlicer and OrcaSlicer outputs read every percentage against the
    default instead. They ran outer walls about 2.9× higher and infill and top
    surfaces 2× higher than SuperSlicer from the same profile.
  - Standard's outer wall now comes out at 9,960 mm/s² in all three, which is
    stock's 10,000 (it was 33,200 in PrusaSlicer and OrcaSlicer).
  - Each slicer keeps its own features; only the requested values change.

### 0.2 nozzle anchor, internal bridges, minimum layer time

- **The 0.2 nozzle now runs Sovol SV08's 0.2 wall speed and accelerations.**
  - Inner walls 200 mm/s; outer walls 166 with our 83% ratio.
  - Accelerations: 20,000 default, 12,000 inner walls, 8,000 outer walls.
  - This replaces the 500 mm/s motion cap and the 26k–40k tier accelerations.
    Every other speed keeps its proportion.
- **Internal bridges at 150% of bridge speed in SuperSlicer and OrcaSlicer.**
  - SuperSlicer previously got 400% (stock's 200/50 ratio), which asked for
    twice the tier's base speed and was clamped by the filament flow limit:
    668.5 mm/s on a 0.2 nozzle.
  - Orca, never given the setting, ran its default 150%.
- **Minimum layer time is at least 8 s for every filament,** after Prusa's Core
  One PLA. PETG keeps its 10 s.


- **Arachne is set explicitly in all three slicers.** Before this, PrusaSlicer
  and OrcaSlicer used it only as their default, and SuperSlicer printed classic walls.
- **Scarf seams in PrusaSlicer** on outer contours, matching what OrcaSlicer
  already shipped. SuperSlicer has no scarf seam option.
- **Square corner velocity per tier, sent explicitly.**
  - Values: Fine 3, Optimal 4, Standard 5, Strength 5, Draft 9 mm/s.
  - PrusaSlicer and SuperSlicer name the value in the print preset's Notes, and
    the start G-code sends it after `START_PRINT`.
  - OrcaSlicer carries it in its jerk fields. Its machine jerk ceiling is raised
    to 9, because Orca clamps jerk to that ceiling.
  - `END_PRINT` and `CANCEL_PRINT` restore `printer.cfg`'s value.
  - Previously the per-tier value was declared but never sent, so every job ran
    at `printer.cfg`'s 5.
- **Standard's square corner velocity is now 5** (it was declared as 7), which
  is what Sovol's stock profile uses. Optimal moves to 4 to stay between Fine and Standard.

### Machine mode in the handshake

- **The handshake carries the machine mode:** `SVZERO_REQUIRE VERSION=… MODE=standard`.
  - A mode mismatch refuses the job before any heater is commanded.
  - A version mismatch still only warns.
  - Jobs from older profiles name no mode and run as standard.
- **Outside standard mode**, a job that never identifies itself is refused at
  `START_PRINT`.
- **The pack ships only the standard mode.** This prepares for modes selected
  by a config include and a Klipper restart.
- `CANCEL_PRINT` clears a pending handshake, so a job cancelled during heat-up
  cannot vouch for the next one.
- Tests check that every slicer bundle emits the same handshake line. The macro
  checker now asserts refusals.

### Fan defaults

- Curtain fan (`fan2`) gets `off_below: 0.15`, so an auxiliary-fan request below
  its measured ~14% stall point switches it off instead of leaving it powered
  and stalled. The cooldown assist never asks for less than 0.20.
- Hotend fan tach: `tachometer_ppr: 2`. Stock says 1, so the UI showed twice the
  real speed, ~16,700 rpm at full; at 2 it reads 8,350-8,410 rpm against
  8,130-8,220 from the toolhead accelerometer. Display only.
- Exhaust fan defaults made conservative, on the curtain fan's rule of one point
  above the worst measured floor. `off_below: 0.15` on the exhaust section, so
  a request below it (a slicer `M106 P3` on 1.3.7, a UI slider) turns the fan
  off instead of stalling it powered. The chamber loop's known-good floor
  default goes from 0.13 to 0.15: one unit failed 13% in service and holds 14%.
  Adaptive floor trials (`ch_floor_autotune`) are now opt-in; they need
  `off_below: 0.00`. Saved values on an existing install are unaffected.

## 2.0.3-beta.1 — installation-only downloads

- Build only three slicer ZIPs; source and build tools remain in Git.
- Single INI imports for PrusaSlicer/SuperSlicer without duplicate loose presets.
- Three consolidated optional macro configs instead of the individual sources,
  with only the three runtime Python modules needed for preheat and Spoolman.
- Short installation guides and direct archive paths; no profile or macro
  settings changed. Existing published ZIPs retain their versioned contents.

## 2.0.2-beta.1 — installation and profile consistency

- Separate OrcaSlicer, PrusaSlicer and SuperSlicer ZIPs, each containing its own
  profiles and the optional macro pack; a complete source ZIP for development.
- One generated native macro config per firmware, with separate readable
  sources and a standard-library builder. Python enhancements remain opt-in.
- Included release builder, per-file inventory and reproducible ZIP checksums.
- Nozzle-specific layer bounds, with consistency tests across all eight sizes.
- Travel acceleration 5000 while retaining SuperSlicer's target-based deceleration.
- Derived motion values rounded to tenths, preserving geometry/calibration
  precision and native percentage relationships.

The 1.4.x stock exhaust section still needs to be disabled for the macro pack.
Physical commissioning and the existing upstream licensing question remain as
documented in INSTALL.md and NOTICE.

## 2.0.1-beta.1 — public repository candidate

- Standalone source, generator, pinned upstream inputs and automated checks.
- Eight nozzle sizes and 38 process presets, with regenerated slicer bundles.
- Public priming skirt and optional `PURGE_LINE`; explicit bed wait before stock
  startup. No separate stock/macro printer presets.
- Optional Python includes; native rear-sensor chamber wait without the helper.
- Correct firmware-specific brush probe selection and pressure-probe include.
- Missing Spoolman integration skips with a notice; configured failures refuse.
- Original schematic bed preview; no personal connections or tuning files.

This is a beta candidate, not a claim of completed physical stock validation.
See [validation](docs/VALIDATION.md) and [release procedure](docs/RELEASING.md).
