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

    # Falling snow and a warm, stepped moon.
    for _ in range(75 + floor * 2):
        x, y = rng.randrange(width), rng.randrange(height - 24)
        put(x, y, (190, 207, 229))
    for _ in range(65 + floor):
        x, y = rng.randrange(width), rng.randrange(height - 30)
        put(x, y, (209, 224, 239))
        if rng.random() < .28:
            put(x + 1, y, (174, 195, 220))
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
            # Snow catches the light along the mountain ridges.
            if base <= 34:
                depth = 1 + int(2 * (1 + math.sin(x * .23 + phase)) / 2)
                for y in range(max(0, ridge), min(height, ridge + depth)):
                    put(x, y, (139, 151, 181) if base == 29 else (92, 116, 144))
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
                if dy % 4 == 2 and abs(px - x) == span:
                    put(px, ground - size + dy, (94, 127, 145))
        for y in range(ground - 2, height):
            put(x, y, (17, 40, 48))

    # A decorated spruce on the snowy hillside.
    if height >= 80:
        cx, tip, tree_height = 263, height - 34, 29
        for dy in range(tree_height):
            span = max(1, int(dy * .34))
            if dy > 5:
                span = max(1, span - (dy % 6) // 2)
            for dx in range(-span, span + 1):
                color = (29, 86, 70) if dx < 0 else (22, 65, 59)
                if dy % 6 == 0 and abs(dx) > span // 2:
                    color = (133, 170, 177)
                put(cx + dx, tip + dy, color)
        for dx, dy, color in [
            (0, 5, (255, 202, 97)), (-2, 11, (239, 81, 77)),
            (3, 15, (255, 202, 97)), (-5, 20, (96, 222, 191)),
            (2, 23, (239, 81, 77)), (7, 26, (255, 202, 97)),
        ]:
            put(cx + dx, tip + dy, color)
        for dx, dy in [(0, -3), (0, -2), (-2, -1), (-1, -1), (0, -1),
                       (1, -1), (2, -1), (0, 0), (-1, 1), (1, 1)]:
            put(cx + dx, tip + dy, (255, 211, 110))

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
