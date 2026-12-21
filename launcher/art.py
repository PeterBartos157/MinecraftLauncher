"""Original, deterministic pixel landscape for the launcher header."""
import math
import random
import tkinter as tk


def landscape(master, scale=3, height=50):
    """
    Draw the pixel landscape.

    Args:
    - Misc: Parent widget
    - int: Pixel zoom factor
    - int: Image height

    Returns:
    - PhotoImage
    """
    width = 300
    floor = height - 50
    rng = random.Random(42)
    pixels = []
    top, bottom = (24, 35, 67), (118, 102, 139)
    for y in range(height):
        t = y / height
        color = tuple(int(a + (b - a) * t) for a, b in zip(top, bottom))
        pixels.append([color] * width)

    def put(x, y, color):
        """
        Set a landscape pixel.

        Args:
        - int: Pixel column
        - int: Pixel row
        - str: Pixel color

        Returns:
        - None
        """
        if 0 <= x < width and 0 <= y < height:
            pixels[y][x] = color

    # Square stars and a warm, stepped sun.
    for _ in range(75 + floor * 2):
        x, y = rng.randrange(width), rng.randrange(height - 24)
        put(x, y, (153, 170, 202))
    for y in range(4, 25):
        for x in range(245, 268):
            if (x - 256) ** 2 + (y - 14) ** 2 < 100:
                put(x, y, (255, 202 - y // 2, 134 - y // 2))
    for cx, cy in [(168, 9), (212, 16), (282, 7)]:
        for dy, span in [(0, 7), (1, 13), (2, 17)]:
            for x in range(cx - span, cx + span):
                put(x, cy + dy, (100, 105, 145))

    if floor:
        for cx, cy, span in [(177, 42, 15), (230, 66, 22), (284, 37, 12),
                             (150, 88, 18), (265, 100, 19), (202, 119, 12)]:
            for dy, inset in [(0, 5), (1, 2), (2, 0), (3, 0)]:
                for x in range(cx - span + inset, cx + span - inset):
                    put(x, cy + dy, (112 + dy * 3, 116 + dy * 2, 150 + dy * 2))

    for base, amplitude, phase, color in [
        (29, 6, 1.2, (79, 83, 123)),
        (34, 5, 2.8, (51, 72, 103)),
        (40, 4, 0.4, (35, 66, 83)),
        (46, 3, 2.1, (23, 49, 61)),
    ]:
        for x in range(width):
            ridge = int(floor + base + amplitude * math.sin(x * .065 + phase)
                        + 2 * math.sin(x * .17 + phase))
            for y in range(max(0, ridge), height):
                put(x, y, color)
    # Spruce silhouettes along the foreground.
    for x in range(8, width, 4):
        if x < 130:
            continue
        ground = floor + 46 + int(2 * math.sin(x * .065 + 2.1))
        size = rng.randrange(5, 13)
        for dy in range(size):
            span = max(0, (dy % 4) + dy // 4 - 1)
            for px in range(x - span, x + span + 1):
                put(px, ground - size + dy, (17, 40, 48))
        for y in range(ground - 2, height):
            put(x, y, (17, 40, 48))

    # Shade the title area for legibility while preserving the scenery.
    for x in range(155):
        opacity = max(0, 0.87 * (1 - max(0, x - 90) / 65))
        for y in range(height):
            pixels[y][x] = tuple(int(c * (1 - opacity) + d * opacity)
                                 for c, d in zip(pixels[y][x], (15, 23, 38)))
    raw = bytes(channel for row in pixels for pixel in row for channel in pixel)
    image = tk.PhotoImage(master=master, data=f"P6\n{width} {height}\n255\n".encode() + raw,
        format="PPM")
    return image.zoom(scale, scale)
