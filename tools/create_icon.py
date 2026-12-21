"""Generate app.ico. Requires Pillow only when regenerating the icon."""
from pathlib import Path
from PIL import Image, ImageDraw

image = Image.new("RGBA", (32, 32))
d = ImageDraw.Draw(image)
d.polygon([(3, 10), (16, 3), (29, 10), (16, 18)], fill="#78d45b")
d.polygon([(3, 10), (16, 18), (16, 30), (3, 22)], fill="#805330")
d.polygon([(16, 18), (29, 10), (29, 22), (16, 30)], fill="#593b29")
d.polygon([(3, 10), (16, 18), (16, 21), (3, 14)], fill="#449a3e")
d.polygon([(16, 18), (29, 10), (29, 14), (16, 21)], fill="#327c38")
for x, y, color in [(8, 10, "#9fe578"), (15, 7, "#a2e47e"), (21, 11, "#58b747"),
                    (13, 12, "#56b94b"), (6, 18, "#a47045"), (11, 23, "#a47045"),
                    (21, 20, "#795037"), (24, 23, "#795037")]:
    d.rectangle((x, y, x + 1, y + 1), fill=color)
large = image.resize((256, 256), Image.Resampling.NEAREST)
large.save(Path(__file__).resolve().parents[1] / "app.ico",
           sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
