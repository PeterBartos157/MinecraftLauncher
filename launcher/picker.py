"""In-window modal version selector."""
import tkinter as tk
from tkinter import ttk

from .icons import icon
from .widgets import VersionList, enable_edit_shortcuts


class VersionPicker(tk.Frame):
    """Display the in-window version library."""
    def __init__(self, app):
        """
        Initialize the interface.

        Args:
        - Launcher: Launcher instance

        Returns:
        - None
        """
        super().__init__(app.window, bg="#101923")
        self.app = app
        self.place(x=0, y=0, width=1200, height=660)
        self.lift()
        self.backdrop = tk.Canvas(self, bg="#101923", highlightthickness=0)
        self.backdrop.place(x=0, y=0, width=1200, height=660)
        self.background_item = self.backdrop.create_image(0, 0, image=app.art, anchor="nw")
        self.backdrop.create_rectangle(
            0, 0, 1200, 660, fill="#101923", stipple="gray75", outline=""
        )
        panel = tk.Frame(self, bg="#172331", highlightthickness=1, highlightbackground="#40586e")
        panel.place(x=240, y=35, width=720, height=590)
        self.selected = app.selected
        self.search = tk.StringVar()
        self.filter = tk.StringVar(value="Releases")
        self.summary = tk.StringVar()
        self.confirm = None
        self.icons = {
            name: icon(panel, name, scale=1)
            for name in ("refresh", "reinstall", "remove", "select_dark", "download_dark")
        }
        app.label(panel, "Version library", size=26, bold=True, bg="#172331").place(
            x=20, y=12, height=40)
        app.label(panel, "Browse and install Minecraft and Fabric versions", size=14,
                  color="#a3b6c8", bg="#172331").place(x=20, y=53)
        close = app.button(panel, "×", self.close)
        close.place(x=665, y=14, width=36, height=32)
        search = tk.Entry(panel, textvariable=self.search, bg="#243445", fg="#eef4fa",
                          insertbackground="#eef4fa", relief="flat", font=("Arial", -16))
        search.place(x=20, y=80, width=680, height=34)
        enable_edit_shortcuts(search)
        menu = tk.OptionMenu(panel, self.filter, "Releases", "Snapshots", "Historical",
            "Modded", "All versions", "Installed")
        menu.configure(bg="#243445", fg="#eef4fa", activebackground="#344a60",
            activeforeground="white",
                       relief="flat", borderwidth=0, highlightthickness=0)
        menu["menu"].configure(bg="#243445", fg="white")
        menu.place(x=20, y=124, width=160, height=32)
        refresh = app.button(panel, "Refresh catalog", app.refresh_catalog)
        refresh.configure(image=self.icons["refresh"], compound="left")
        refresh.place(x=490, y=124, width=210, height=32)
        self.list = VersionList(panel, self.select)
        self.list.place(x=20, y=168, width=680, height=320)
        app.label(panel, variable=self.summary, size=13, color="#a3b6c8",
            bg="#172331").place(x=20, y=496)
        # Use flat image backgrounds so the theme cannot add a raised border.
        style = ttk.Style(panel)
        if not hasattr(app, "library_button_backgrounds"):
            app.library_button_backgrounds = {}
        for name, background, hover, foreground in [
            ("Reinstall", "#2867a3", "#347dbc", "white"),
            ("Delete", "#b83e49", "#d14a56", "white"),
            ("Action", "#62d9aa", "#8be7c3", "#172331"),
        ]:
            style_name = f"Library{name}.TButton"
            element = f"Library{name}.background"
            if element not in style.element_names():
                images = []
                for color in (background, hover):
                    image = tk.PhotoImage(master=panel, width=2, height=2)
                    image.put(color, to=(0, 0, 2, 2))
                    images.append(image)
                app.library_button_backgrounds[name] = images
                style.element_create(element, "image", images[0],
                                     ("disabled", images[0]), ("active", images[1]),
                                     border=0, sticky="nsew")
            style.layout(style_name, [(element, {"sticky": "nsew", "children": [
                ("Button.padding", {"sticky": "nsew", "children": [
                    ("Button.label", {"sticky": "nsew"})]})]})])
            style.configure(style_name, background=background, foreground=foreground,
                            font=("Arial", -16, "bold"), padding=(8, 4))
            style.map(style_name, background=[("disabled", background), ("active", hover)],
                      foreground=[("disabled", "#a3b6c8"), ("active", foreground)])
        self.reinstall = ttk.Button(panel, text="Reinstall", style="LibraryReinstall.TButton",
                                    image=self.icons["reinstall"], compound="left",
                                    command=lambda: self.confirm_action("reinstall"))
        self.reinstall.place(x=20, y=534, width=190, height=42)
        self.delete = ttk.Button(panel, text="Delete", style="LibraryDelete.TButton",
                                 image=self.icons["remove"], compound="left",
                                 command=lambda: self.confirm_action("delete"))
        self.delete.place(x=220, y=534, width=200, height=42)
        self.action = ttk.Button(panel, text="Select version", style="LibraryAction.TButton",
                                 command=self.accept)
        self.action.place(x=470, y=534, width=230, height=42)
        self.search.trace_add("write", lambda *_: self.render())
        self.filter.trace_add("write", lambda *_: self.render())
        self.render()
        self.escape_binding = app.window.bind("<Escape>", lambda _: self.close(), add="+")
        self.tab_binding = app.window.bind("<Tab>", lambda e: self.traverse(e, 1), add="+")
        self.backtab_binding = app.window.bind("<Shift-Tab>", lambda e: self.traverse(e, -1),
            add="+")
        self.focusables = [close, search, menu, refresh, self.list.canvas, self.reinstall,
            self.delete, self.action]
        self.update_idletasks()
        self.grab_set()
        search.focus_set()

    def update_background(self, image):
        """Show the current launcher background behind the overlay."""
        self.backdrop.itemconfigure(self.background_item, image=image)

    def traverse(self, event, direction):
        """
        Move focus between dialog controls.

        Args:
        - Event: Tk event
        - int: Focus direction

        Returns:
        - str
        """
        widgets = [w for w in self.focusables
                   if "state" not in w.keys() or str(w.cget("state")) != "disabled"]
        if widgets:
            index = (widgets.index(event.widget) if event.widget in widgets
                     else (-1 if direction > 0 else 0))
            widgets[(index + direction) % len(widgets)].focus_set()
        return "break"

    def close(self):
        """
        Close the version overlay.

        Args:
        - None

        Returns:
        - None
        """
        self.app.window.unbind("<Escape>", self.escape_binding)
        self.app.window.unbind("<Tab>", self.tab_binding)
        self.app.window.unbind("<Shift-Tab>", self.backtab_binding)
        self.grab_release()
        self.app.picker = None
        self.destroy()
        self.app.restore_launch_bar()
        self.app.window.focus_set()

    def render(self):
        """
        Refresh the version list.

        Args:
        - None

        Returns:
        - None
        """
        entries = self.app.entries()
        query, mode = self.search.get().strip().lower(), self.filter.get()
        rows = []
        for version, entry in entries.items():
            kind = entry.get("type", "unknown")
            if query not in version.lower():
                continue
            if mode == "Releases" and kind != "release":
                continue
            if mode == "Snapshots" and kind != "snapshot":
                continue
            if mode == "Historical" and kind not in ("old_alpha", "old_beta"):
                continue
            if mode == "Modded" and kind != "modded":
                continue
            if mode == "Installed" and version not in self.app.installed:
                continue
            rows.append((version, kind.replace("old_", "").title(), version in self.app.installed))
        shown = {r[0] for r in rows}
        if self.selected not in shown:
            self.selected = next((v for v, _, installed in rows if installed),
                rows[0][0] if rows else "")
            self.confirm = None
        self.list.set_rows(rows, self.selected)
        self.update_buttons()
        summary = f"{len(rows)} versions  ·  {len(self.app.installed)} installed"
        if mode == "Modded" and self.app.fabric_error:
            summary = "Fabric catalog unavailable. Check your connection and refresh."
        elif mode == "Modded" and not rows and not query:
            summary = "No Fabric versions cached. Refresh the catalog to load them."
        self.summary.set(summary)

    def select(self, version):
        """
        Select a version or row.

        Args:
        - str: Minecraft version ID

        Returns:
        - None
        """
        self.selected = version
        self.confirm = None
        self.update_buttons()
        self.summary.set(version)

    def update_buttons(self):
        """
        Refresh version action buttons.

        Args:
        - None

        Returns:
        - None
        """
        installed = self.selected in self.app.installed
        official = (any(e.get("id") == self.selected for e in self.app.catalog)
                    or any(e.get("id") == self.selected for e in self.app.fabric_catalog))
        self.action.configure(text="Select version" if installed else "Install version",
                              image=self.icons["select_dark" if installed else "download_dark"],
                              compound="left",
                              state="normal" if self.selected and not self.app.busy else "disabled")
        label = "Confirm reinstall" if self.confirm == "reinstall" else "Reinstall"
        self.reinstall.configure(text=label,
                                 state="normal" if installed and official else "disabled")
        self.delete.configure(text="Confirm delete" if self.confirm == "delete" else "Delete",
                              state="normal" if installed else "disabled")

    def accept(self):
        """
        Apply the selected version action.

        Args:
        - None

        Returns:
        - None
        """
        if not self.selected:
            return
        version = self.selected
        self.close()
        if version in self.app.installed:
            self.app.set_version(version)
        else:
            self.app.start_install(version)

    def confirm_action(self, action):
        """
        Confirm a version maintenance action.

        Args:
        - str: Clipboard operation

        Returns:
        - None
        """
        if self.confirm != action:
            self.confirm = action
            self.update_buttons()
            self.summary.set("Click again to delete this version’s files." if action == "delete"
                             else "Click again to re-download the official client and metadata.")
            return
        version = self.selected
        self.close()
        if action == "delete":
            self.app.start_delete(version)
        else:
            self.app.start_install(version, reinstall=True)
