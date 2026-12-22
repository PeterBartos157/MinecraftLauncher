"""Blocking startup update progress display."""
import math
import tkinter as tk


class UpdateOverlay(tk.Frame):
    """Display a blurred snapshot and an animated progress indicator."""

    def __init__(self, app):
        self.snapshot = None
        # Capture before placing the overlay so the launcher remains visible.
        try:
            from PIL import ImageFilter, ImageGrab, ImageTk
        except ImportError:
            ImageGrab = None
        app.window.update_idletasks()
        if ImageGrab is not None and ImageTk is not None:
            try:
                x, y = app.window.winfo_rootx(), app.window.winfo_rooty()
                w, h = app.window.winfo_width(), app.window.winfo_height()
                image = ImageGrab.grab(bbox=(x, y, x + w, y + h))
                image = image.filter(ImageFilter.GaussianBlur(12))
                self.snapshot = ImageTk.PhotoImage(image, master=app.window)
            except (OSError, RuntimeError, tk.TclError):
                pass
        super().__init__(app.window, bg="#101923")
        self.place(x=0, y=0, width=1200, height=800)
        self.lift()
        self.canvas = tk.Canvas(self, bg="#101923", highlightthickness=0)
        self.canvas.place(x=0, y=0, width=1200, height=800)
        if self.snapshot is not None:
            self.canvas.create_image(0, 0, image=self.snapshot, anchor="nw")
        else:
            self.canvas.create_image(0, 0, image=app.art, anchor="nw")
        self.canvas.create_rectangle(0, 0, 1200, 800, fill="#101923",
                                     stipple="gray50", outline="")
        self.canvas.create_rectangle(380, 300, 820, 500, fill="#1c2937",
                                     outline="#40586e")
        self.message = self.canvas.create_text(
            600, 442, text="Checking for launcher updates...", fill="#eef4fa",
            font=("Arial", -20, "bold"))
        self.dots = []
        for i in range(12):
            angle = i * math.tau / 12
            x, y = 600 + 25 * math.cos(angle), 365 + 25 * math.sin(angle)
            self.dots.append(self.canvas.create_oval(x-4, y-4, x+4, y+4, outline=""))
        self.frame = 0
        self.timer = None
        self.grab_set()
        self.animate()

    def animate(self):
        for i, dot in enumerate(self.dots):
            level = (i - self.frame) % 12
            color = ("#62d9aa", "#55bd98", "#499f83", "#40866f")[min(level, 3)]
            self.canvas.itemconfigure(dot, fill=color)
        self.frame = (self.frame + 1) % 12
        self.timer = self.after(80, self.animate)

    def set_message(self, message):
        self.canvas.itemconfigure(self.message, text=message)

    def close(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
        self.grab_release()
        self.destroy()
