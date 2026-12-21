"""Small pixel icons for the launch bar."""
import tkinter as tk

PATTERNS = {
    "player": [
        "................", ".....hhhhhh.....", "....hhhhhhhh....", "....hsssssh.....",
        "....ssssssss....", "....sdsssdss....", "....ssssssss....", ".....ssssss.....",
        "......ss........", "...bbbbbbbbb....", "..bbbbbbbbbbb...", "..bbblbbblbbb...",
        "..bbblbbblbbb...", "..bbbbbbbbbbb...", "..bbbbbbbbbbb...", "................",
    ],
    "add": [
        "................", ".......gg.......", ".......gg.......", ".......gg.......",
        ".......gg.......", ".......gg.......", "..gggggggggggg..", "..gggggggggggg..",
        ".......gg.......", ".......gg.......", ".......gg.......", ".......gg.......",
        "................", "................", "................", "................",
    ],
    "remove": [
        "................", "......rrr.......", ".....rrrrr......", "..rrrrrrrrrrrr..",
        "..rrrrrrrrrrrr..", "....r.r.r.r.....", "....r.r.r.r.....", "....r.r.r.r.....",
        "....r.r.r.r.....", "....r.r.r.r.....", "....r.r.r.r.....", "....rrrrrrr.....",
        "................", "................", "................", "................",
    ],
}
COLORS = {"h": "#75533a", "s": "#e9b88c", "d": "#334155", "b": "#5da9d6",
          "l": "#397aa6", "g": "#62d9aa", "r": "#f17880"}


def icon(master, name):
    """
    Create a pixel icon.

    Args:
    - Misc: Parent widget
    - str: Name to use

    Returns:
    - PhotoImage
    """
    image = tk.PhotoImage(master=master, width=16, height=16)
    for y, row in enumerate(PATTERNS[name]):
        for x, pixel in enumerate(row):
            if pixel in COLORS:
                image.put(COLORS[pixel], (x, y))
    return image.zoom(2, 2)
