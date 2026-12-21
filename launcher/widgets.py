"""A compact, scrollable version picker."""
import tkinter as tk
from tkinter import ttk

ROW = 36
BG = "#182331"
HOVER = "#24364a"
SELECTED = "#29495a"
TEXT = "#e9f1f8"
MUTED = "#94a9bb"
GREEN = "#62d9aa"


class VersionList(tk.Frame):
    """Display a scrollable list of versions."""
    def __init__(self, parent, on_select):
        """
        Initialize the interface.

        Args:
        - Misc: Parent widget
        - Callable: Selection callback

        Returns:
        - None
        """
        super().__init__(parent, bg=BG)
        self.on_select = on_select
        self.rows = []
        self.selected = ""
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, takefocus=True)
        self.scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.redraw_pending = False
        self.canvas.configure(yscrollcommand=self.scrolled)
        self.scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _: self.draw())
        self.canvas.bind("<Button-1>", self.click)
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Button-4>", lambda _: self.canvas.yview_scroll(-2, "units"))
        self.canvas.bind("<Button-5>", lambda _: self.canvas.yview_scroll(2, "units"))
        self.canvas.bind("<Up>", lambda _: self.move(-1))
        self.canvas.bind("<Down>", lambda _: self.move(1))
        self.canvas.configure(yscrollincrement=ROW)

    def scrolled(self, first, last):
        """
        Update the scrollbar after scrolling.

        Args:
        - str: First visible fraction
        - str: Last visible fraction

        Returns:
        - None
        """
        self.scroll.set(first, last)
        if not self.redraw_pending:
            self.redraw_pending = True
            self.after_idle(self.redraw)

    def redraw(self):
        """
        Redraw visible version rows.

        Args:
        - None

        Returns:
        - None
        """
        self.redraw_pending = False
        self.draw()

    def set_rows(self, rows, selected):
        """
        Replace the displayed version rows.

        Args:
        - list: Version rows
        - str: Selected row ID

        Returns:
        - None
        """
        self.rows = rows
        self.selected = selected
        self.canvas.configure(scrollregion=(0, 0, 1, len(rows) * ROW))
        self.draw()
        self.reveal()

    def draw(self):
        """
        Draw visible version rows.

        Args:
        - None

        Returns:
        - None
        """
        c = self.canvas
        c.delete("all")
        width = max(c.winfo_width(), 280)
        start = max(0, int(c.canvasy(0) // ROW) - 1)
        end = min(len(self.rows), int(c.canvasy(c.winfo_height()) // ROW) + 2)
        for i in range(start, end):
            version, kind, installed = self.rows[i]
            y = i * ROW
            if version == self.selected:
                c.create_rectangle(0, y, width, y + ROW, fill=SELECTED, outline="")
                c.create_rectangle(0, y, 3, y + ROW, fill=GREEN, outline="")
            elif i % 2:
                c.create_rectangle(0, y, width, y + ROW, fill="#1b2736", outline="")
            color = GREEN if installed else MUTED
            c.create_oval(12, y + 9, 29, y + 26, outline=color, width=1)
            if installed:
                c.create_line(16, y + 17, 19, y + 20, 25, y + 14, fill=color, width=2)
            else:
                c.create_line(20, y + 12, 20, y + 21, 16, y + 17, fill=color, width=2)
                c.create_line(20, y + 21, 24, y + 17, fill=color, width=2)
            c.create_text(39, y + ROW / 2, text=version, anchor="w", fill=TEXT, font=("Arial",
                -14, "bold"))
            c.create_text(width - 10, y + ROW / 2, text="Installed" if installed else kind,
                          anchor="e", fill=color, font=("Arial", -12))

    def reveal(self):
        """
        Scroll to the selected row.

        Args:
        - None

        Returns:
        - None
        """
        index = next((i for i, row in enumerate(self.rows) if row[0] == self.selected), None)
        if index is None or not self.rows:
            return
        top = self.canvas.canvasy(0)
        height = self.canvas.winfo_height()
        y = index * ROW
        if y < top or y + ROW > top + height:
            self.canvas.yview_moveto(max(0, y - height / 2) / (len(self.rows) * ROW))

    def select(self, index):
        """
        Select a version or row.

        Args:
        - int: Row index

        Returns:
        - None
        """
        if 0 <= index < len(self.rows):
            self.selected = self.rows[index][0]
            self.draw()
            self.reveal()
            self.on_select(self.selected)

    def click(self, event):
        """
        Select the clicked row.

        Args:
        - Event: Tk event

        Returns:
        - None
        """
        self.canvas.focus_set()
        self.select(int(self.canvas.canvasy(event.y) // ROW))

    def move(self, delta):
        """
        Move the current row selection.

        Args:
        - int: Movement direction

        Returns:
        - str
        """
        index = next((i for i, row in enumerate(self.rows) if row[0] == self.selected), -1)
        self.select(max(0, index + delta))
        return "break"

    def wheel(self, event):
        """
        Scroll using the mouse wheel.

        Args:
        - Event: Tk event

        Returns:
        - str
        """
        self.canvas.yview_scroll(-2 if event.delta > 0 else 2, "units")
        return "break"


def enable_edit_shortcuts(entry):
    """
    Bind common clipboard shortcuts.

    Args:
    - dict: Version metadata entry

    Returns:
    - None
    """
    def select_all(event):
        """
        Select all entry text.

        Args:
        - Event: Tk event

        Returns:
        - str
        """
        event.widget.selection_range(0, "end")
        event.widget.icursor("end")
        return "break"

    def clipboard(action):
        """
        Create a clipboard event handler.

        Args:
        - str: Clipboard operation

        Returns:
        - Callable
        """
        def handle(event):
            """
            Perform the clipboard action.

            Args:
            - Event: Tk event

            Returns:
            - str
            """
            widget = event.widget
            if action == "paste":
                try:
                    text = widget.clipboard_get()
                except tk.TclError:
                    return "break"
                if widget.selection_present():
                    widget.delete("sel.first", "sel.last")
                widget.insert("insert", text)
            elif widget.selection_present():
                widget.clipboard_clear()
                widget.clipboard_append(widget.selection_get())
                if action == "cut":
                    widget.delete("sel.first", "sel.last")
            return "break"
        return handle

    for key in ("a", "A"):
        entry.bind("<Control-KeyPress-" + key + ">", select_all)
    for key, action in (("c", "copy"), ("v", "paste"), ("x", "cut")):
        for case in (key, key.upper()):
            entry.bind("<Control-KeyPress-" + case + ">", clipboard(action))
