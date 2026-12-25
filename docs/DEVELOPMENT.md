# Building and testing

Use Python 3.11 for the reproducible macro-test environment:

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r tools/requirements-dev.txt
python tools/verify.py
```

This runs unit tests, bundle validation, macro rendering in Jinja 2.11.3,
purge-geometry checks, documentation-link checks and a complete rebuild in a
temporary directory. Rebuilt bundles must match checked-in output byte for
byte. It needs neither a printer nor private files or network services.

`source/presets.json` owns authored settings, `source/model.json` owns machine
and tier structure, and the other source tables own derivations. Edit those
sources and regenerate; do not patch generated bundles:

```sh
python tools/generate.py --check --emit ss,ps,ps-vendor,ps-presets,ss-presets,orca,orca-filament,orca-vendor,ps3
python tools/build-macros.py
python tools/verify.py
```

Pinned public Orca inputs and their checksums live under
`source/vendor-profiles/`: Sovol's Orca fork at the top, upstream OrcaSlicer's
Zero filaments under `OrcaSlicer/`, each with its own `provenance.json`.
Schema attribution is in
[source/ps3/PROVENANCE.md](../source/ps3/PROVENANCE.md).
`bundles/SVZero_PrusaSlicer3.zip` is the PrusaSlicer 3 bundle as a local preset
source, which is how PrusaSlicer 3 loads a third-party vendor until Prusa's
preset server carries them. It needs 3.0.0-beta1 or later. It is in Git only for now, not
a release download. To try it, open **Preset sources & updates**, choose **Add ZIP**
under *Local sources*, then add *SV Zero* or *SV Zero Precision* as a printer. From a shell,
`--preset-update-add-local bundles/SVZero_PrusaSlicer3.zip` followed by
`--preset-update` does the same; that route is the tested one.

Two things about a local source, seen on 3.0.0-beta1, matter when you test
a build of your own. PrusaSlicer installs it only when its version is newer
than the one installed: a rebuilt zip that keeps `VERSION` is registered and
quietly not installed. And it remembers the source by the path it was first
added from (`zip_path` in `shared_runtime/RepositoryManifest.json`) and
installs that file again at every start, even after you remove the source
and add another. Test in a data directory of its own (`--datadir`), give a
test build its own pre-release version, and keep it at one path.

Macro sources stay separate under `klipper/config/`. `tools/build-macros.py`
expands each firmware's explicit include tree into one config under
`bundles/klipper/`, with a separate opt-in config for the two Python helpers.
It requires only Python's standard library. Tests compare the effective
settings with the modular layout, including the 1.4.x probe overrides; the
full suite also renders the consolidated macros and checks a clean rebuild.

Bed preview assets live under `assets/`; installers copy them into the slicer's
data directory and Orca generation includes them in its vendor folder. Release
source-to-download path mappings are maintained in `tools/release-files.json`.
After committing a clean tree, `python tools/build-release.py --output PATH`
builds only the four slicer ZIPs and `SHA256SUMS`. Sources, builders and the
isolated-directory installer remain in the Git checkout; downloads use manual
INI import or Orca vendor copying. See [DOWNLOADS.md](DOWNLOADS.md).

## Actual slicing

The structural suite does not prove slicer acceptance. On Linux, install
OrcaSlicer and PrusaSlicer as Flatpaks, plus SuperSlicer. Set `SUPERSLICER_BIN`
if it is not installed under `~/opt/superslicer-*/superslicer`:

```sh
python tools/slice-harness.py --matrix --workdir "$HOME/svzero-slice-check" --keep
```

PrusaSlicer 3 is opt-in: `--slicers ps,ps3` also slices `bundles/ps3` with the
flathub-beta build, 3.0.0-beta1 or later. The harness installs the bundle into
a fresh data directory with one extra, test-only printer config per nozzle,
because the command line cannot choose a nozzle the way the Add Printer wizard
does. To test a build installed beside your own, point `FLATPAK_USER_DIR` at
that installation.

`--shrinkage` checks the direction and size of shrinkage compensation on a
20 mm cube: at an exaggerated 5% and at every shipped filament's value, the
outer wall must measure 20 × 100 / (100 − s) mm, larger than 20. Only
PrusaSlicer 3 and SuperSlicer apply compensation from the command line; the
PrusaSlicer 2.9 and Orca command lines apply none, so they are reported as
unmeasured and covered by the slicer that reads the same notation.
`tests/test_shrinkage.py` holds every artefact to that same value offline.

The harness currently expects these Linux installations. It is not a portable
installer for slicer binaries. See [VALIDATION.md](VALIDATION.md) for tested
versions and the difference between slicing and a physical print.

An optional upstream Orca validator can be downloaded with
`bash tools/fetch-vendor.sh`. It is not redistributed and is not required for
the offline suite. The checker explicitly reports when it is absent. Its older
loader is additional evidence, not a replacement for current-slicer tests.

## Ownership

Once public, this repository owns profile sources, generator code, public
macros and release artifacts. External research findings arrive as reviewed
changes. Do not periodically overwrite the repository from a private export.
The generator remains alongside its consumer until a stable, useful standalone
interface emerges. No separate generator release is required to build this pack.
