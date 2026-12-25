# Printer pictures: svzero_cover.png and svzero_precision_cover.png

The picture of the printer is OrcaSlicer's own Sovol Zero cover,
`resources/profiles/Sovol/Sovol Zero_cover.png` in
https://github.com/OrcaSlicer/OrcaSlicer (240 × 240, sha256
`630b52c92e2edc4f…`, identical at v2.5.0 and v2.5.1). OrcaSlicer is licensed
under the GNU Affero General Public License, version 3; see
https://github.com/OrcaSlicer/OrcaSlicer/blob/main/LICENSE.txt.

Added by rpcyan, 2026-11-16: a gold "TUNED" badge on both, which tells these
profiles from Sovol's stock ones, and a blue "PRECISION" badge under it on
`svzero_precision_cover.png`. The badges are set in Cantarell ExtraBold (SIL
Open Font License) and drawn on their own layer, so the printer's pixels are
unchanged. `tools/badge-covers.py` rebuilds both files byte for byte from the
cover above. These changes are GPL-3.0; see `LICENSE` in the repository or
release archive.

PrusaSlicer 3 shows the picture for the printer in its Add Printer wizard.
