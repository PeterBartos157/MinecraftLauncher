"""Blocking startup update progress display."""
import math
import tkinter as tk


class UpdateOverlay(tk.Frame):
    """Display the current background and an animated progress indicator."""

    def __init__(self, app):
        self.app = app
        super().__init__(app.window, bg="#101923")
        self.place(x=0, y=0, width=1200, height=660)
        self.lift()
        self.canvas = tk.Canvas(self, bg="#101923", highlightthickness=0)
        self.canvas.place(x=0, y=0, width=1200, height=660)
        self.background_item = self.canvas.create_image(0, 0, image=app.art, anchor="nw")
        self.canvas.create_rectangle(0, 0, 1200, 660, fill="#101923",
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
        app.dim_launch_bar()
        self.animate()

    def animate(self):
        """Animate the progress indicator."""
        for i, dot in enumerate(self.dots):
            level = (i - self.frame) % 12
            color = ("#62d9aa", "#55bd98", "#499f83", "#40866f")[min(level, 3)]
            self.canvas.itemconfigure(dot, fill=color)
        self.frame = (self.frame + 1) % 12
        self.timer = self.after(80, self.animate)

    def update_background(self, image):
        """Keep the displayed background in sync with rotation."""
        self.canvas.itemconfigure(self.background_item, image=image)

    def set_message(self, message):
        """Update the displayed message."""
        self.canvas.itemconfigure(self.message, text=message)

    def close(self):
        """Close the overlay and restore the launch bar."""
        if self.timer is not None:
            self.after_cancel(self.timer)
        self.grab_release()
        self.destroy()
        self.app.restore_launch_bar()
