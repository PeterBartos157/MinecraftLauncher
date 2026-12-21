"""Modal messages drawn inside the launcher window."""
import tkinter as tk


class Dialog(tk.Frame):
    """Display a modal message inside the launcher."""
    def __init__(self, app, title, message, choices, danger=False):
        """
        Initialize the interface.

        Args:
        - Launcher: Launcher instance
        - str: Dialog title
        - str: Message text
        - list: Dialog actions
        - bool: Use warning styling

        Returns:
        - None
        """
        super().__init__(app.window, bg="#101923")
        self.app = app
        self.place(x=0, y=0, width=1200, height=800)
        self.lift()
        backdrop = tk.Canvas(self, bg="#101923", highlightthickness=0)
        backdrop.place(x=0, y=0, width=1200, height=800)
        backdrop.create_image(0, 0, image=app.art, anchor="nw")
        backdrop.create_rectangle(0, 0, 1200, 800, fill="#101923", stipple="gray75", outline="")
        panel = tk.Frame(self, bg="#1c2937", highlightthickness=1, highlightbackground="#40586e")
        panel.place(x=310, y=270, width=580, height=260)
        tk.Frame(panel, bg="#e36b75" if danger else "#62d9aa").place(x=0, y=0, width=580, height=3)
        app.label(panel, title, size=24, bold=True).place(x=24, y=20)
        app.label(panel, message, size=17, color="#c6d6e5", wraplength=530,
                  justify="left").place(x=24, y=65, width=530, height=105)
        self.buttons = []
        for label, callback, kind in choices:
            button = app.button(panel, label, lambda fn=callback: self.finish(fn),
                primary=kind == "primary")
            if kind == "danger":
                button.configure(bg="#b83e49", activebackground="#d14a56", fg="white")
            self.buttons.append(button)
        for i, button in enumerate(reversed(self.buttons)):
            button.place(x=556 - (i + 1) * 168 - i * 8, y=194, width=168, height=42)
        self.escape = app.window.bind("<Escape>", lambda _: self.finish(None), add="+")
        self.tab = app.window.bind("<Tab>", lambda e: self.traverse(e, 1), add="+")
        self.backtab = app.window.bind("<Shift-Tab>", lambda e: self.traverse(e, -1), add="+")
        self.update_idletasks()
        self.grab_set()
        self.buttons[0].focus_set()

    def traverse(self, event, delta):
        """
        Move focus between dialog controls.

        Args:
        - Event: Tk event
        - int: Movement direction

        Returns:
        - str
        """
        index = self.buttons.index(event.widget) if event.widget in self.buttons else 0
        self.buttons[(index + delta) % len(self.buttons)].focus_set()
        return "break"

    def finish(self, callback):
        """
        Close the dialog and run a callback.

        Args:
        - Callable | None: Callback to run

        Returns:
        - None
        """
        self.app.window.unbind("<Escape>", self.escape)
        self.app.window.unbind("<Tab>", self.tab)
        self.app.window.unbind("<Shift-Tab>", self.backtab)
        self.grab_release()
        self.app.dialog = None
        self.destroy()
        if callback:
            callback()
