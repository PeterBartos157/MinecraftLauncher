"""Generate matching blue launcher icons with Pillow."""
from pathlib import Path

from PIL import Image, ImageDraw

image = Image.new("RGBA", (32, 32))
draw = ImageDraw.Draw(image)

# Stepped frame keeps the silhouette readable at taskbar sizes.
draw.polygon(
    [(4, 1), (27, 1), (30, 4), (30, 27), (27, 30), (4, 30), (1, 27), (1, 4)],
    fill="#101b2d",
)
draw.polygon(
    [(5, 2), (26, 2), (29, 5), (29, 26), (26, 29), (5, 29), (2, 26), (2, 5)],
    fill="#22364c",
)
draw.line([(5, 3), (25, 3)], fill="#4a6982")
draw.line([(3, 6), (3, 24)], fill="#34516a")

# A sapphire cube with a bright ice-blue top and shaded sides.
draw.polygon([(5, 11), (16, 5), (27, 11), (16, 18)], fill="#91dcf7")
draw.polygon([(5, 11), (16, 18), (16, 27), (5, 21)], fill="#3889bc")
draw.polygon([(16, 18), (27, 11), (27, 21), (16, 27)], fill="#235987")
draw.line([(5, 11), (16, 18), (27, 11)], fill="#b8efff")
draw.line([(16, 18), (16, 26)], fill="#65c5ef")
draw.line([(8, 10), (16, 6), (21, 9)], fill="#c6f3ff")

# Small facets and glints give the block a crystalline finish.
draw.polygon([(10, 11), (16, 8), (20, 10), (14, 14)], fill="#6ec7ec")
draw.line([(16, 9), (19, 10), (15, 12)], fill="#d2f6ff")
draw.polygon([(6, 14), (10, 17), (10, 20), (6, 18)], fill="#51aadd")
draw.line([(9, 15), (13, 18), (13, 21)], fill="#79c9ec")
draw.polygon([(19, 19), (24, 16), (24, 19), (19, 22)], fill="#3076a7")
draw.line([(23, 21), (25, 19)], fill="#4c9ac7")
draw.point((6, 7), fill="#a9eaff")
draw.point((25, 6), fill="#70c8ee")

large = image.resize((256, 256), Image.Resampling.NEAREST)
root = Path(__file__).resolve().parents[1]
large.save(root / "app.png")
large.save(
    root / "app.ico",
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
)
