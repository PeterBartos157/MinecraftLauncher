"""Small pixel icons for the launch bar."""
import tkinter as tk

PATTERNS = {
    "refresh": [
        "................", ".....bbbbbb.....", "...bbb....bbb...", "..bb........bb..",
        ".bb.........bbb.", ".bb.......bbbbb.", ".bb........bbb..", "................",
        "..bbb........bb.", ".bbbbb.......bb.", ".bbb.........bb.", "..bb........bb..",
        "...bbb....bbb...", ".....bbbbbb.....", "................", "................",
    ],
    "reinstall": [
        "................", ".....gggggg.....", "...gg....ggg....", "..gg.......gg...",
        ".gg........ggg..", ".gg......ggggg..", ".gg.......ggg...", "................",
        "..ggg.......gg..", ".ggggg......gg..", "..ggg.......gg..", "..gg.......gg...",
        "...gg....ggg....", ".....gggggg.....", "................", "................",
    ],
    "select": [
        "................", "................", "............gg..", "...........ggg..",
        "..........ggg...", ".........ggg....", "........ggg.....", "..gg...ggg......",
        "..ggg.ggg.......", "...ggggg........", "....ggg.........", ".....g..........",
        "................", "................", "................", "................",
    ],
    "download": [
        "................", "......gggg......", "......gggg......", "......gggg......",
        "......gggg......", "......gggg......", "..ggg.gggg.ggg..", "...gggggggggg...",
        "....gggggggg....", ".....gggggg.....", "......gggg......", ".......gg.......",
        "..gg........gg..", "..gggggggggggg..", "................", "................",
    ],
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
PATTERNS["select_dark"] = [row.replace("g", "d") for row in PATTERNS["select"]]
PATTERNS["player_female"] = [
    "................", ".....hhhhhh.....", "....hhhhhhhh....", "...hhhssssshh...",
    "...hhsssssshh...", "...hhsdsssdsh...", "...hhsssssshh...", "...hhhsssshhh...",
    "...hhhsssshhh...", "...hhpppppphh...", "..pppppppppppp..", "..pppplpplpppp..",
    "..pppplpplpppp..", "..pppppppppppp..", "..pppppppppppp..", "................",
]
PATTERNS["download_dark"] = [row.replace("g", "d") for row in PATTERNS["download"]]
PATTERNS["version"] = [
    "................", "......bbbb......", "....bbbbbbbb....", "..bbbbbbbbbbbb..",
    ".bbbbbbbbbbbbbb.", ".llbbbbbbbbbbll.", ".llllbbbbbbllll.", ".llllllbbllllll.",
    ".llllllbbllllll.", ".llllllbbllllll.", ".llllllbbllllll.", ".llllllbbllllll.",
    "..lllllbblllll..", "....lllbblll....", "......llll......", "................",
]
PATTERNS["play"] = [
    "................", "....dd..........", "....ddd.........", "....dddd........",
    "....ddddd.......", "....dddddd......", "....ddddddd.....", "....dddddddd....",
    "....ddddddd.....", "....dddddd......", "....ddddd.......", "....dddd........",
    "....ddd.........", "....dd..........", "................", "................",
]
PATTERNS["stop"] = [
    "................", "................", "...rrrrrrrrrr...", "..rrrrrrrrrrrr..",
    "..rrrrrrrrrrrr..", "..rrrrrrrrrrrr..", "..rrrrrrrrrrrr..", "..rrrrrrrrrrrr..",
    "..rrrrrrrrrrrr..", "..rrrrrrrrrrrr..", "..rrrrrrrrrrrr..", "..rrrrrrrrrrrr..",
    "..rrrrrrrrrrrr..", "...rrrrrrrrrr...", "................", "................",
]
PATTERNS["stop"] = [row.replace("r", "w") for row in PATTERNS["stop"]]
PATTERNS["reinstall"] = [
    "................", "......yyyy......", "....yyyyyyyy....", "...yyy....yyy...",
    "..yyy.......yyy.", "..yy........yyy.", ".yyy......yyyyyy", ".yy.............",
    ".............yy.", "yyyyyy......yyy.", ".yyy........yy..", ".yyy.......yyy..",
    "...yyy....yyy...", "....yyyyyyyy....", "......yyyy......", "................",
]
COLORS = {"h": "#75533a", "s": "#e9b88c", "d": "#253445", "b": "#5da9d6",
          "l": "#397aa6", "g": "#62d9aa", "r": "#f17880", "y": "#ffd078", "w": "#ffffff",
          "p": "#df8bb7"}


def icon(master, name, scale=2, brightness=1.0):
    """
    Create a pixel icon.

    Args:
    - Misc: Parent widget
    - str: Name to use
    - int: Pixel zoom factor

    Returns:
    - PhotoImage
    """
    image = tk.PhotoImage(master=master, width=16, height=16)
    for y, row in enumerate(PATTERNS[name]):
        for x, pixel in enumerate(row):
            if pixel in COLORS:
                color = COLORS[pixel]
                if brightness != 1.0:
                    color = "#%02x%02x%02x" % tuple(
                        max(0, min(255, round(int(color[i:i+2], 16) * brightness)))
                        for i in (1, 3, 5))
                image.put(color, (x, y))
    return image.zoom(scale, scale)
