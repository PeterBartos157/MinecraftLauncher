"""Bridge Pillow images to Tk using Tk's built-in PPM support."""
import tkinter as tk


def photo_image(image, master):
    """Create a Tk image without Pillow's optional Tk extension."""
    rgb = image.convert("RGB")
    width, height = rgb.size
    data = f"P6\n{width} {height}\n255\n".encode("ascii") + rgb.tobytes()
    return tk.PhotoImage(master=master, data=data, format="PPM")
