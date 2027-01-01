"""The SV Zero printer covers in assets/: OrcaSlicer's own Sovol Zero cover
(resources/profiles/Sovol/Sovol Zero_cover.png, AGPL-3.0, sha256 630b52c9...) with badges.
Badges are drawn at 4x and downsampled on their own layer, so the printer's pixels are untouched.
Needs Pillow and the Cantarell font; see assets/svzero_cover.CREDITS.md.

    python3 tools/badge-covers.py <Sovol Zero_cover.png> assets
"""
import hashlib, os, sys
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
assert hashlib.sha256(open(SRC, "rb").read()).hexdigest().startswith("630b52c92e2edc4f"), "not the pinned Orca cover"
FONT = "/usr/share/fonts/abattis-cantarell-fonts/Cantarell-ExtraBold.otf"
GOLD, INK, BLUE, WHITE = (216, 178, 90, 255), (19, 23, 27, 255), (42, 111, 163, 255), (255, 255, 255, 255)
K = 4

def cover(badges):
    base = Image.open(SRC).convert("RGBA")
    layer = Image.new("RGBA", (base.width * K, base.height * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, 14 * K)
    x, y = 5 * K, 5 * K
    for text, fill, ink in badges:
        l, t, r, b = d.textbbox((0, 0), text, font=font)
        w, h = r - l + 14 * K, b - t + 8 * K
        d.rounded_rectangle((x, y, x + w, y + h), radius=6 * K, fill=fill, outline=(255, 255, 255, 200), width=K)
        d.text((x + 7 * K - l, y + 4 * K - t), text, font=font, fill=ink)
        y += h + 4 * K
    return Image.alpha_composite(base, layer.resize(base.size, Image.LANCZOS))

os.makedirs(OUT, exist_ok=True)
for name, badges in (("svzero_cover.png", [("TUNED", GOLD, INK)]),
                     ("svzero_precision_cover.png", [("TUNED", GOLD, INK), ("PRECISION", BLUE, WHITE)])):
    cover(badges).save(os.path.join(OUT, name), optimize=True)
    print("wrote", name)
