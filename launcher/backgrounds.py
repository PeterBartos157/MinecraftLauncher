"""Load and render the launcher's bundled background images."""
from pathlib import Path
import random

from PIL import Image, ImageFilter, ImageOps

SIZE = (1200, 660)
INTERVAL_MS = 15_000
IMAGE_EXTENSIONS = {".webp", ".png", ".jpg", ".jpeg"}


def background_files(directory=None):
    """Return a stable list of supported images from the bundled directory."""
    directory = Path(directory) if directory is not None else Path(__file__).resolve().parent.parent / "background"
    if not directory.is_dir():
        return []
    return sorted(path for path in directory.iterdir()
                  if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS)


def starting_index(count):
    """Choose a fresh random starting image on each launch."""
    return random.randrange(count) if count else 0


def render_background(path, size=SIZE):
    """Cover the scene with landscapes and center complete portrait images."""
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    if image.height > image.width:
        backdrop = ImageOps.fit(image, size, method=Image.Resampling.LANCZOS)
        backdrop = backdrop.filter(ImageFilter.GaussianBlur(30))
        backdrop = Image.blend(backdrop, Image.new("RGB", size, "#101923"), 0.35)
        foreground = ImageOps.contain(image, size, method=Image.Resampling.LANCZOS)
        backdrop.paste(foreground, ((size[0] - foreground.width) // 2,
                                    (size[1] - foreground.height) // 2))
    else:
        backdrop = ImageOps.fit(image, size, method=Image.Resampling.LANCZOS)

    # Keep the header and selected-version text readable over bright images.
    shade = Image.new("L", (size[0], 1))
    shade.putdata([int(205 * max(0, min(1, (size[0] * 0.45 - x) / (size[0] * 0.12)))) for x in range(size[0])])
    shade = shade.resize(size)
    return Image.composite(Image.new("RGB", size, "#101923"), backdrop, shade)
