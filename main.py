"""Run the desktop launcher and manage its interface."""

import os
import sys
import queue
import subprocess
import tempfile
import traceback
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from PIL import Image

from launcher.desktop import APP_CLASS, APP_ID, configure_window, install_desktop
from launcher.art import landscape
from launcher.backgrounds import background_files, starting_index, render_background, INTERVAL_MS
from launcher.tk_images import photo_image
from launcher.icons import icon
from launcher.processes import stop_process, hidden_console_options
from launcher.updater import (
    check_update, stage_update, handoff, helper_main, log_check_error, cleanup_previous,
)
from launcher.update_overlay import UpdateOverlay
from launcher.picker import VersionPicker
from launcher.dialog import Dialog
from launcher.delete import delete_version
from launcher.widgets import enable_edit_shortcuts
from launcher.core import (game_directory, state_directory, versions, metadata,
                           required_java, find_java, valid_name, remember_name, MAX_USERNAME_LENGTH,
                           read_json, write_json, launch_command)
from launcher.install import install_java, prepare_game
from launcher.catalog import cached_catalog, fetch_catalog, install_version
from launcher.fabric import (cached_fabric_catalog, fetch_fabric_catalog, install_fabric,
                             instance_directory)

BG = "#101923"
CARD = "#1c2937"
FIELD = "#243445"
TEXT = "#eef4fa"
MUTED = "#a3b6c8"
GREEN = "#62d9aa"


# pylint: disable=W0718
class Launcher:
    """Manage the launcher window and background tasks."""
    def __init__(self, wndw, root=None, state=None, start_background=True):
        """
        Initialize the interface.

        Args:
        - Tk: Root Tk window
        - Path | None: Minecraft directory override
        - Path | None: Launcher data override
        - bool: Start background network checks

        Returns:
        - None
        """
        self.window = wndw
        self.root = root if root is not None else game_directory()
        self.state = state if state is not None else state_directory()
        self.config_path = self.state / "profiles.json"
        self.events = queue.Queue()
        self.busy = False
        self.loading = False
        self.picker = None
        self.dialog = None
        self.name_popup = None
        self.game_process = None
        self.closing_launcher = False
        self.pending_update = None
        self.update_overlay = None
        self.icons = {name: icon(wndw, name)
                      for name in ("player", "player_female", "add", "remove", "version",
                                   "play", "stop")}
        self.dim_play_icons = {name: icon(wndw, name, brightness=0.55)
                               for name in ("play", "stop")}
        try:
            config = read_json(self.config_path) if self.config_path.exists() else {}
        except (ValueError, OSError):
            config = {}
        saved = config.get("names", [])
        self.names = [n for n in saved if isinstance(n, str) and valid_name(n)][:5]
        preferences = config.get("avatar_preferences", {})
        self.avatar_preferences = preferences if isinstance(preferences, dict) else {}
        self.name = tk.StringVar(value=self.names[0] if self.names else "")
        self.female_avatar = tk.BooleanVar(value=False)
        self.catalog = cached_catalog(self.state)
        self.fabric_catalog = cached_fabric_catalog(self.state, self.catalog)
        self.fabric_error = None
        self.installed = set(versions(self.root))
        selected = config.get("version", "")
        fallback = next(iter(sorted(self.installed, reverse=True)), "")
        self.selected = selected if selected in self.installed else fallback
        self.status = tk.StringVar(value="")
        self.version_label = tk.StringVar()
        self.hero_version = tk.StringVar()
        self.hero_info = tk.StringVar()
        configure_window(wndw)
        wndw.geometry("1200x800")
        wndw.resizable(False, False)
        wndw.configure(bg=BG)
        wndw.protocol("WM_DELETE_WINDOW", self.close_launcher)
        self.build()
        self.update_bar()
        wndw.after(100, self.poll)
        if start_background:
            self.refresh_catalog()
            self.window.after_idle(self.check_launcher_update)

    def show_background(self, scene):
        """Display the current image, skipping unreadable files."""
        # pylint: disable=W0201
        while self.backgrounds:
            try:
                rendered = render_background(self.backgrounds[self.background_index])
                self.art = photo_image(rendered, master=scene)
                self.background_button_art = {}
                for direction, x in (("prev", 992), ("next", 1090)):
                    crop = rendered.crop((x, 18, x + 90, 56))
                    self.background_button_art[direction] = photo_image(
                        Image.blend(
                            crop, Image.new("RGB", crop.size, "#101923"), 0.5),
                            master=scene
                        )
                break
            except (OSError, ValueError):
                self.backgrounds.pop(self.background_index)
                if self.backgrounds:
                    self.background_index %= len(self.backgrounds)
        if self.art is None:
            self.art = landscape(scene, scale=4, height=165)
        scene.itemconfigure(self.background_item, image=self.art)
        if self.picker is not None:
            self.picker.update_background(self.art)
        if self.update_overlay is not None:
            self.update_overlay.update_background(self.art)
        for direction, item in getattr(self, "background_button_items", {}).items():
            scene.itemconfigure(item, image=self.background_button_art[direction])

    def change_background(self, step):
        """Move cyclically and restart the rotation interval."""
        # pylint: disable=W0201
        if self.background_timer is not None:
            self.window.after_cancel(self.background_timer)
            self.background_timer = None
        if len(self.backgrounds) > 1:
            self.background_index = (self.background_index + step) % len(self.backgrounds)
            self.show_background(self.scene)
            self.background_timer = self.window.after(INTERVAL_MS, self.next_background)

    def next_background(self):
        """Advance to the next image."""
        self.change_background(1)

    def previous_background(self):
        """Return to the previous image."""
        self.change_background(-1)

    def check_launcher_update(self):
        """
        Check for a packaged update in the background.

        Args:
        - None

        Returns:
        - None
        """
        self.update_overlay = UpdateOverlay(self)

        def worker():
            """
            Run the background task.

            Args:
            - None

            Returns:
            - None
            """
            try:
                self.events.put(("launcher_checked", check_update()))
            except Exception as exc:
                log_check_error(exc)
                self.events.put(("launcher_check_failed", None))
        threading.Thread(target=worker, daemon=True).start()

    def close_update_overlay(self):
        """Close the update overlay if it is open."""
        if self.update_overlay is not None:
            self.update_overlay.close()
            self.update_overlay = None

    def download_launcher_update(self, update):
        """Download the update after the user accepts it."""
        self.update_overlay = UpdateOverlay(self)
        self.update_overlay.set_message("Downloading launcher update...")

        def worker():
            try:
                self.events.put(("launcher_update", stage_update(update)))
            except Exception as exc:
                log_check_error(exc)
                self.events.put(("launcher_download_failed", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def apply_pending_update(self):
        """
        Apply an update when the launcher is idle.

        Args:
        - None

        Returns:
        - None
        """
        if not self.pending_update:
            return
        if self.busy or self.game_process or self.picker or self.dialog or self.name_popup:
            self.window.after(2000, self.apply_pending_update)
            return
        try:
            handoff(*self.pending_update)
        except OSError as exc:
            self.pending_update = None
            self.show_dialog("Launcher update", f"Could not start the updater: {exc}", danger=True)
            return
        self.window.destroy()

    def label(self, parent, text=None, variable=None, size=14, color=TEXT, bold=False, bg=CARD,
        **kw):
        """
        Create a styled label.

        Args:
        - Misc: Parent widget
        - str | None: Label text
        - StringVar | None: Bound text variable
        - int: Font size
        - str: Pixel color
        - bool: Use bold text
        - str: Background color
        - dict: Widget options

        Returns:
        - Label
        """
        return tk.Label(parent, text=text, textvariable=variable, bg=bg, fg=color,
                        font=("Arial", -size, "bold" if bold else "normal"), anchor="w", **kw)

    def button(self, parent, text, command, primary=False, **kw):
        """
        Create a styled button.

        Args:
        - Misc: Parent widget
        - str | None: Label text
        - Callable: Button callback
        - bool: Use primary styling
        - dict: Widget options

        Returns:
        - Button
        """
        return tk.Button(parent, text=text, command=command, relief="flat", borderwidth=0,
                         bg=GREEN if primary else FIELD, fg=BG if primary else TEXT,
                         activebackground="#8be7c3" if primary else "#344a60",
                         activeforeground=BG if primary else TEXT,
                         font=("Arial", -16, "bold"), cursor="hand2", highlightthickness=0, **kw)

    def build(self):
        """
        Build the launcher interface.

        Args:
        - None

        Returns:
        - None
        """
        scene = tk.Canvas(self.window, bg=BG, highlightthickness=0)
        scene.place(x=0, y=0, width=1200, height=660)
        self.backgrounds = background_files()
        self.background_index = starting_index(len(self.backgrounds))
        self.background_timer = None
        self.art = None
        self.background_button_art = {}
        self.background_item = scene.create_image(0, 0, anchor="nw")
        self.show_background(scene)
        if len(self.backgrounds) > 1:
            self.background_button_items = {}
            for direction, x, label, command in (
                ("prev", 992, "‹", self.previous_background),
                ("next", 1090, "›", self.next_background),
            ):
                tag = "background_" + direction
                self.background_button_items[direction] = scene.create_image(
                    x, 18, image=self.background_button_art[direction], anchor="nw", tags=tag)
                scene.create_text(x + 45, 37, text=label, fill=TEXT,
                                  font=("Arial", -16, "bold"), tags=tag)
                scene.tag_bind(tag, "<Button-1>", lambda _, fn=command: fn())
                scene.tag_bind(tag, "<Enter>", lambda _: scene.configure(cursor="hand2"))
                scene.tag_bind(tag, "<Leave>", lambda _: scene.configure(cursor=""))
        scene.create_text(40, 35, text="JAVA EDITION    /    OFFLINE MODE", fill=GREEN,
                          anchor="w", font=("Arial", -15, "bold"))
        scene.create_text(38, 78, text="Minecraft Launcher", fill=TEXT,
                          anchor="w", font=("Arial", -42, "bold"))
        scene.create_text(40, 115, text="Stinky pinky, hihi", fill="#c6d6e5",
                          anchor="w", font=("Arial", -19))
        # A compact overlay keeps the selected version visible while browsing.
        scene.create_rectangle(38, 408, 400, 528, fill="#172735", outline="#385064", width=1)
        scene.create_rectangle(38, 408, 42, 528, fill=GREEN, outline="")
        self.hero_label_item = scene.create_text(58, 430, text="SELECTED VERSION", anchor="w",
            fill=MUTED,
                          font=("Arial", -13, "bold"))
        self.scene = scene
        if len(self.backgrounds) > 1:
            self.background_timer = self.window.after(INTERVAL_MS, self.next_background)
        self.hero_title_item = scene.create_text(58, 461, text="", anchor="w", fill=TEXT,
                          font=("Arial", -27, "bold"))
        self.hero_info_item = scene.create_text(58, 499, text="", anchor="w", fill=GREEN,
                          font=("Arial", -15))
        bar_ = tk.Frame(self.window, bg=CARD)
        self.launch_bar = bar_
        self.bar_appearance = []
        bar_.place(x=0, y=660, width=1200, height=140)
        tk.Frame(bar_, bg=GREEN).place(x=0, y=0, width=1200, height=2)
        self.label(bar_, "USERNAME", size=13, color=MUTED, bold=True).place(x=24, y=14)
        field = tk.Frame(bar_, bg=FIELD, highlightthickness=1, highlightbackground="#40586e")
        field.place(x=24, y=38, width=310, height=44)
        limit = (field.register(lambda proposed: len(proposed) <= MAX_USERNAME_LENGTH), "%P")
        entry = tk.Entry(field, textvariable=self.name, bg=FIELD, fg=TEXT, insertbackground=TEXT,
                         relief="flat", borderwidth=0, font=("Arial", -18),
                         validate="key", validatecommand=limit)
        self.player_icon = tk.Label(field, image=self.icons["player"], bg=FIELD, borderwidth=0)
        self.player_icon.place(x=4, y=5, width=32, height=32)
        entry.place(x=40, y=5, width=222, height=32)
        enable_edit_shortcuts(entry)
        self.name_arrow = tk.Button(field, text="▾", command=self.toggle_names, bg=FIELD, fg=TEXT,
                                    activebackground="#344a60", activeforeground=TEXT,
                                        relief="flat",
                                    borderwidth=0, font=("Arial", -20), cursor="hand2")
        self.name_arrow.place(x=265, y=2, width=41, height=38)
        self.name_field = field
        avatar_toggle = tk.Checkbutton(bar_, text="Female avatar", variable=self.female_avatar,
                                       command=self.save_avatar, bg=CARD, fg=MUTED,
                                       activebackground=CARD, activeforeground=TEXT,
                                       selectcolor=FIELD, highlightthickness=0, borderwidth=0,
                                       font=("Arial", -13), cursor="hand2")
        avatar_toggle.place(x=24, y=86, height=26)
        self.name.trace_add("write", lambda *_: self.sync_avatar())
        self.sync_avatar()
        self.window.bind("<Button-1>", self.dismiss_names, add="+")
        self.label(bar_, "VERSION", size=13, color=MUTED, bold=True).place(x=358, y=14)
        self.version_button = self.button(bar_, "", self.open_picker, anchor="w", padx=12)
        self.version_button.configure(textvariable=self.version_label, image=self.icons["version"],
                                      compound="left")
        self.version_button.place(x=358, y=38, width=360, height=44)
        self.play_button = self.button(bar_, "Enter the game", self.play, primary=True)
        self.play_button.configure(image=self.icons["play"], compound="left")
        self.play_button.place(x=826, y=34, width=350, height=52)
        self.mods_button = self.button(bar_, "Mods folder", lambda: self.open_pack_folder("mods"))
        self.shader_button = self.button(bar_, "Shaderpacks folder",
                                         lambda: self.open_pack_folder("shaderpacks"))
        self.status_label = self.label(bar_, variable=self.status, size=14, color=MUTED,
                                       wraplength=800, justify="left")
        self.status_label.place(x=358, y=99, width=800, height=30)
        style = ttk.Style(self.window)
        style.theme_use("clam")
        style.configure("Horizontal.TProgressbar", background=GREEN, troughcolor=FIELD)
        style.configure("Vertical.TScrollbar", background=FIELD, troughcolor=BG, borderwidth=0)
        self.progress = ttk.Progressbar(bar_, mode="indeterminate")


    def close_names(self):
        """
        Close the username dropdown.

        Args:
        - None

        Returns:
        - None
        """
        if self.name_popup is not None:
            self.name_popup.destroy()
            self.name_popup = None

    def toggle_names(self):
        """
        Toggle the username dropdown.

        Args:
        - None

        Returns:
        - None
        """
        if self.name_popup is not None:
            self.close_names()
            return
        actions = [(name, "player_female" if self.avatar_preferences.get(name.lower()) is True
                    else "player", lambda n=name: self.choose_name(n)) for name in self.names]
        actions += [("Save current username", "add", self.save_from_menu),
                    ("Remove current username", "remove", self.remove_from_menu)]
        height = len(actions) * 38 + 32
        popup = tk.Frame(self.window, bg=FIELD, highlightthickness=1, highlightbackground="#40586e")
        self.name_popup = popup
        popup.place(x=24, y=650 - height, width=310, height=height)
        popup.lift()
        self.label(popup, f"Saved players  ·  {len(self.names)}/5", size=13,
                   color=MUTED, bg=FIELD).place(x=10, y=4)
        for i, (label, symbol, command) in enumerate(actions):
            button = self.button(popup, label, command, anchor="w", padx=8)
            button.configure(image=self.icons[symbol], compound="left")
            button.place(x=3, y=26 + i * 38, width=302, height=36)

    def choose_name(self, name):
        """
        Select a saved username.

        Args:
        - str: Name to use

        Returns:
        - None
        """
        self.name.set(name)
        self.close_names()

    def save_from_menu(self):
        """
        Save the username from the menu.

        Args:
        - None

        Returns:
        - None
        """
        self.close_names()
        self.save_name()

    def remove_from_menu(self):
        """
        Remove the username from the menu.

        Args:
        - None

        Returns:
        - None
        """
        self.close_names()
        self.remove_name()

    def dismiss_names(self, event):
        """
        Close the menu on outside clicks.

        Args:
        - Event: Tk event

        Returns:
        - None
        """
        if self.name_popup is not None:
            path = str(event.widget)
            if not (path == str(self.name_popup) or path.startswith(str(self.name_popup) + ".")
                    or path == str(self.name_field) or path.startswith(str(self.name_field) + ".")):
                self.close_names()

    def entries(self):
        """
        Combine catalog and local versions.

        Args:
        - None

        Returns:
        - dict
        """
        result = {e["id"]: e for e in self.catalog if isinstance(e, dict) and "id" in e}
        bases = dict(result)
        for entry in self.fabric_catalog:
            result[entry["id"]] = {**entry, "base": bases[entry["game"]]}
        for version in sorted(self.installed, reverse=True):
            if version not in result:
                try:
                    kind = metadata(self.root, version).get("type", "release")
                except (OSError, ValueError):
                    kind = "release"
                result[version] = {"id": version, "type": kind}
        return result

    def update_bar(self):
        """
        Refresh the launch bar and session card.

        Args:
        - None

        Returns:
        - None
        """
        self.version_label.set(("Release " if self.entries().get(self.selected,
            {}).get("type") == "release" else "")
                               + self.selected + "   ▾" if self.selected else "Select version   ▾")
        self.hero_version.set(self.selected or "No version selected")
        info = "Select a version to get started."
        if self.selected in self.installed:
            try:
                info = f"● Installed  ·  Java {required_java(metadata(self.root, self.selected))}"
            except (OSError, ValueError):
                info = "● Installed"
        elif self.selected:
            info = "Installation required"
        if self.game_process is not None:
            info = f"● Game running  ·  PID {self.game_process.pid}"
        self.hero_info.set(info)
        self.scene.itemconfigure(self.hero_label_item,
            text="GAME SESSION" if self.game_process is not None else "SELECTED VERSION")
        self.scene.itemconfigure(self.hero_title_item, text=self.hero_version.get())
        self.scene.itemconfigure(self.hero_info_item, text=info)
        modded = self.entries().get(self.selected, {}).get("type") == "modded"
        if modded:
            self.mods_button.place(x=358, y=86, width=150, height=28)
            self.shader_button.place(x=514, y=86, width=204, height=28)
            self.status_label.place(x=740, y=100, width=420, height=32)
        else:
            self.mods_button.place_forget()
            self.shader_button.place_forget()
            self.status_label.place(x=358, y=99, width=800, height=30)
        running = self.game_process is not None
        can_play = not self.busy and (running or self.selected in self.installed)
        self.play_button.configure(text="Close game" if running else "Enter the game",
                                   image=(self.dim_play_icons if self.bar_appearance else self.icons)
                                   ["stop" if running else "play"],
                                   bg="#b83e49" if running else GREEN,
                                   activebackground="#d14a56" if running else "#8be7c3",
                                   fg="white" if running else BG,
                                   state="normal" if can_play or self.bar_appearance else "disabled")
        self.version_button.configure(state="disabled" if self.busy or running else "normal")
        if self.busy:
            self.progress.place(x=1040, y=108, width=136, height=8)
        else:
            self.progress.place_forget()

    def open_pack_folder(self, kind):
        """Open the selected Fabric instance's mods or shaderpacks folder."""
        if kind not in ("mods", "shaderpacks") or not self.selected:
            return
        try:
            if self.selected in self.installed:
                data = metadata(self.root, self.selected)
                if not data.get("_launcherFabric"):
                    return
            elif self.entries().get(self.selected, {}).get("type") == "modded":
                data = {"_launcherFabric": True}
            else:
                return
            folder = instance_directory(self.root, self.selected, data) / kind
            folder.mkdir(parents=True, exist_ok=True)
            # pylint: disable=E1101
            if os.name == "nt":
                os.startfile(str(folder))
            else:
                subprocess.Popen(["xdg-open", str(folder)], **hidden_console_options())
        except OSError as exc:
            self.show_dialog("Open folder", str(exc), danger=True)

    def sync_avatar(self):
        """Show the avatar preference for the current username."""
        key = self.name.get().strip().lower()
        female = self.avatar_preferences.get(key, self.avatar_preferences.get("", False)) is True
        self.female_avatar.set(female)
        self.player_icon.configure(image=self.icons["player_female" if female else "player"])

    def save_avatar(self):
        """Save the current username's avatar selection."""
        key = self.name.get().strip().lower()
        self.avatar_preferences[key] = self.female_avatar.get()
        self.sync_avatar()
        self.persist()

    def persist(self):
        """
        Save launcher preferences.

        Args:
        - None

        Returns:
        - None
        """
        write_json(self.config_path, {"names": self.names, "version": self.selected,
                                      "avatar_preferences": self.avatar_preferences})

    def show_dialog(self, title, message, choices=None, danger=False):
        """
        Display an in-window message.

        Args:
        - str: Dialog title
        - str: Message text
        - list: Dialog actions
        - bool: Use warning styling

        Returns:
        - None
        """
        if self.dialog is not None:
            self.dialog.finish(None)
        if choices is None:
            choices = [("OK", None, "primary")]
        self.dialog = Dialog(self, title, message, choices, danger)

    def validated_name(self):
        """
        Validate the entered username.

        Args:
        - None

        Returns:
        - str | None
        """
        name = self.name.get().strip()
        if not valid_name(name):
            self.show_dialog("Username", "Use 3–30 letters, digits or underscores.", danger=True)
            return None
        self.name.set(name)
        return name

    def save_name(self):
        """
        Save the entered username.

        Args:
        - None

        Returns:
        - bool
        """
        name = self.validated_name()
        if name is None:
            return False
        if name not in self.names and len(self.names) >= 5:
            self.show_dialog("Saved players",
                "You can save up to 5 usernames. Remove one to add another.")
            return False
        self.names = remember_name(self.names, name)
        self.name.set(name)
        self.persist()
        return True

    def remove_name(self):
        """
        Remove the entered saved username.

        Args:
        - None

        Returns:
        - None
        """
        self.names = [n for n in self.names if n != self.name.get().strip()]
        self.name.set(self.names[0] if self.names else "")
        self.persist()

    def dim_launch_bar(self):
        """Dim the launch bar and disable its controls while the picker is open."""
        if self.bar_appearance:
            return

        def visit(widget):
            options = {}
            keys = widget.keys()
            for key in ("background", "foreground", "highlightbackground", "selectcolor",
                        "disabledforeground", "disabledbackground"):
                if key not in keys:
                    continue
                try:
                    original = widget.cget(key)
                    red, green, blue = widget.winfo_rgb(str(original))
                except tk.TclError:
                    continue
                options[key] = original
                color = "#%02x%02x%02x" % tuple(int(c / 257 * 0.55) for c in (red, green, blue))
                widget.configure(**{key: color})
            if widget is self.play_button:
                # Tk's disabled button draws a stipple over the image on X11.
                # The modal grab and empty command keep this button inactive.
                options["image"] = widget.cget("image")
                options["state"] = widget.cget("state")
                options["command"] = widget.cget("command")
                options["takefocus"] = widget.cget("takefocus")
                name = "stop" if self.game_process is not None else "play"
                widget.configure(image=self.dim_play_icons[name], state="normal",
                                 command="", takefocus=0)
            elif isinstance(widget, (tk.Button, tk.Entry, tk.Checkbutton)):
                options["state"] = widget.cget("state")
                if isinstance(widget, tk.Entry):
                    options.setdefault("disabledbackground", widget.cget("disabledbackground"))
                    widget.configure(disabledbackground=widget.cget("background"))
                widget.configure(state="disabled")
            self.bar_appearance.append((widget, options))
            for child in widget.winfo_children():
                visit(child)

        visit(self.launch_bar)

    def restore_launch_bar(self):
        """Restore the launch bar's appearance and control states."""
        for widget, options in self.bar_appearance:
            if options and widget.winfo_exists():
                widget.configure(**options)
        self.bar_appearance.clear()
        self.update_bar()

    def open_picker(self):
        """
        Open the version overlay.

        Args:
        - None

        Returns:
        - None
        """
        if self.busy or self.game_process is not None:
            return
        if self.picker:
            self.picker.lift()
            return
        self.close_names()
        self.picker = VersionPicker(self)
        self.dim_launch_bar()

    def set_version(self, version):
        """
        Save the selected version.

        Args:
        - str: Minecraft version ID

        Returns:
        - None
        """
        self.selected = version
        self.persist()
        self.update_bar()

    def refresh_catalog(self):
        """
        Refresh the Mojang version catalog.

        Args:
        - None

        Returns:
        - None
        """
        if self.loading:
            return
        self.loading = True
        self.status.set("Refreshing Mojang catalog…")
        def worker():
            """
            Run the background task.

            Args:
            - None

            Returns:
            - None
            """
            try:
                official = fetch_catalog(self.state)
                official_error = None
            except (OSError, ValueError, KeyError, TypeError) as exc:
                official = cached_catalog(self.state)
                official_error = str(exc)
            try:
                fabric = fetch_fabric_catalog(self.state, official)
                fabric_error = None
            except (OSError, ValueError, KeyError, TypeError) as exc:
                fabric = cached_fabric_catalog(self.state, official)
                fabric_error = str(exc)
            self.events.put(("catalog", (official, fabric, official_error, fabric_error)))
        threading.Thread(target=worker, daemon=True).start()

    def start_install(self, version, reinstall=False):
        """
        Start a version installation.

        Args:
        - str: Minecraft version ID
        - bool: Force a fresh client download

        Returns:
        - None
        """
        entry = self.entries().get(version)
        if self.busy or not entry or not (entry.get("url") or entry.get("loader") == "fabric"):
            return
        self.busy = True
        self.update_bar()
        self.progress.start(12)
        threading.Thread(target=self.install_work, args=(entry, reinstall), daemon=True).start()

    def start_delete(self, version):
        """
        Start a local version deletion.

        Args:
        - str: Minecraft version ID

        Returns:
        - None
        """
        if self.busy or version not in self.installed:
            return
        self.busy = True
        self.update_bar()
        self.progress.start(12)
        def worker():
            """
            Run the background task.

            Args:
            - None

            Returns:
            - None
            """
            try:
                delete_version(self.root, version)
                self.events.put(("deleted", version))
            except Exception as exc:
                self.events.put(("error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def install_work(self, entry, reinstall):
        """
        Install a version in the background.

        Args:
        - dict: Version metadata entry
        - bool: Force a fresh client download

        Returns:
        - None
        """
        try:
            installer = install_fabric if entry.get("loader") == "fabric" else install_version
            installer(self.root, self.state, entry, lambda msg: self.events.put(("status", msg)),
                      reinstall=reinstall)
            self.events.put(("installed", entry["id"]))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def play(self):
        """
        Launch or close Minecraft.

        Args:
        - None

        Returns:
        - None
        """
        if self.game_process is not None:
            self.close_game()
            return
        if self.busy or self.selected not in self.installed:
            return
        if not self.names:
            if not self.save_name():
                return
        elif self.validated_name() is None:
            return
        self.busy = True
        self.update_bar()
        self.progress.start(12)
        threading.Thread(target=self.launch_work, args=(self.selected, self.name.get()),
            daemon=True).start()

    def launch_work(self, version, name):
        """
        Prepare and start Minecraft.

        Args:
        - str: Minecraft version ID
        - str: Name to use

        Returns:
        - None
        """
        report = lambda msg: self.events.put(("status", msg))
        try:
            data = metadata(self.root, version)
            major = required_java(data)
            java = find_java(self.root, self.state, major)
            if java is None:
                install_java(self.state, major, report)
                java = find_java(self.root, self.state, major)
                if java is None:
                    raise RuntimeError("Installed Java could not be located.")
            prepare_game(self.root, self.state, version, data, report)
            command = launch_command(self.root, self.state, version, name, java)
            self.state.mkdir(parents=True, exist_ok=True)
            with (self.state / "game.log").open("w", encoding="utf-8") as log:
                process = subprocess.Popen(
                    command,
                    cwd=instance_directory(self.root, version, data),
                    stdout=log,
                    stderr=subprocess.STDOUT, **hidden_console_options())
            self.events.put(("game_started", process))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def close_game(self, confirm=True):
        """
        Request termination of Minecraft.

        Args:
        - bool: Ask for confirmation

        Returns:
        - None
        """
        process = self.game_process
        if process is None or self.busy:
            return
        if confirm:
            self.show_dialog("Close game",
                "Close the Minecraft process? Unsaved progress may be lost.",
                             [("Cancel", None, "normal"),
                              ("Close game", lambda: self.close_game(False), "danger")],
                                  danger=True)
            return
        self.busy = True
        self.status.set("Closing game…")
        self.update_bar()
        self.progress.start(12)
        def worker():
            """
            Run the background task.

            Args:
            - None

            Returns:
            - None
            """
            try:
                stop_process(process)
            except Exception as exc:
                self.events.put(("close_error", str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def close_launcher(self):
        """
        Close the launcher safely.

        Args:
        - None

        Returns:
        - None
        """
        if self.dialog is not None:
            return
        if self.picker:
            self.picker.close()
            return
        if self.game_process is not None:
            def close_both():
                """
                Close Minecraft and the launcher.

                Args:
                - None

                Returns:
                - None
                """
                self.closing_launcher = True
                self.close_game(confirm=False)
                if not self.busy:
                    self.closing_launcher = False
            self.show_dialog("Close launcher", "Close Minecraft too? Unsaved progress may be lost.",
                             [("Cancel", None, "normal"),
                              ("Leave running", self.window.destroy, "normal"),
                              ("Close both", close_both, "danger")], danger=True)
        elif self.busy:
            self.show_dialog("Launcher busy",
                "Wait for the current operation to finish before closing.")
        else:
            self.window.destroy()

    def watch_game(self, process):
        """
        Wait for Minecraft to exit.

        Args:
        - Popen: Owned process handle

        Returns:
        - None
        """
        code = process.wait()
        self.events.put(("game_exit", (process, code)))

    def poll(self):
        """
        Handle background task events.

        Args:
        - None

        Returns:
        - None
        """
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "launcher_checked":
                    self.close_update_overlay()
                    if value:
                        self.show_dialog("Launcher update", "A launcher update is available. "
                                         "Would you like to update now?",
                                         [("No", None, "secondary"),
                                          ("Yes", lambda update=value:
                                           self.download_launcher_update(update), "primary")])
                elif kind == "launcher_check_failed":
                    self.close_update_overlay()
                elif kind == "launcher_download_failed":
                    self.close_update_overlay()
                    self.show_dialog("Launcher update", f"Could not download the update: {value}",
                                     danger=True)
                elif kind == "launcher_update":
                    self.close_update_overlay()
                    self.pending_update = value
                    self.status.set("Launcher update ready. Restarting when idle…")
                    self.window.after(1000, self.apply_pending_update)
                elif kind == "game_started":
                    self.game_process = value
                    self.busy = False
                    self.progress.stop()
                    self.status.set("")
                    self.update_bar()
                    threading.Thread(target=self.watch_game, args=(value,), daemon=True).start()
                elif kind == "game_exit":
                    process, code = value
                    if self.game_process is process:
                        self.game_process = None
                        self.busy = False
                        self.progress.stop()
                        log = self.state / "game.log"
                        message = f"Game exited (code {code}). See {log}"
                        self.status.set("" if code == 0 else message)
                        self.update_bar()
                        if self.closing_launcher:
                            self.window.destroy()
                            return
                elif kind == "close_error":
                    self.busy = False
                    self.closing_launcher = False
                    self.progress.stop()
                    self.update_bar()
                    self.show_dialog("Close game", value, danger=True)
                elif kind in ("catalog", "catalog_error"):
                    self.loading = False
                    if kind == "catalog":
                        self.catalog, self.fabric_catalog, official_error, self.fabric_error = value
                    else:
                        official_error = "Catalog unavailable"
                    if not self.busy:
                        if self.fabric_error:
                            self.status.set("Fabric catalog unavailable. Using cached versions.")
                        elif official_error:
                            self.status.set("Mojang catalog unavailable. Using cached versions.")
                        else:
                            self.status.set("")
                    if self.picker:
                        self.picker.render()
                else:
                    if kind == "deleted":
                        self.installed = set(versions(self.root))
                        if self.selected not in self.installed:
                            self.selected = next(iter(sorted(self.installed, reverse=True)), "")
                            self.persist()
                        self.status.set(f"Deleted {value}.")
                    elif kind == "installed":
                        self.installed = set(versions(self.root))
                        if value in self.installed:
                            self.set_version(value)
                        self.status.set(f"{value} installed.")
                    else:
                        self.status.set(value)
                    if kind in ("done", "error", "installed", "deleted"):
                        self.busy = False
                        self.progress.stop()
                        self.installed = set(versions(self.root))
                        self.update_bar()
                        if kind == "error":
                            self.show_dialog("Launcher error", value, danger=True)
        except queue.Empty:
            pass
        self.window.after(100, self.poll)


def smoke_test(report):
    """
    Start the packaged interface without network access.

    Args:
    - Path: Destination for the test report

    Returns:
    - int
    """
    window = None
    errors = []
    try:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            window = tk.Tk(baseName=APP_ID, className=APP_CLASS)
            window.report_callback_exception = lambda *exc: errors.append(
                "".join(traceback.format_exception(*exc))
            )
            app = Launcher(
                window,
                root=root / "minecraft",
                state=root / "state",
                start_background=False
            )
            if len(app.backgrounds) > 1:
                app.next_background()
                app.previous_background()
            window.update_idletasks()
            window.update()
            window.destroy()
            window = None
            if errors:
                raise RuntimeError("\n".join(errors))
        Path(report).write_text("Launcher UI smoke test passed.\n", encoding="utf-8")
        return 0
    except Exception:
        Path(report).write_text(traceback.format_exc(), encoding="utf-8")
        return 1
    finally:
        if window is not None:
            window.destroy()


if __name__ == "__main__":
    if helper_main():
        raise SystemExit(0)
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-test":
        raise SystemExit(smoke_test(sys.argv[2]))
    if "--install-desktop" in sys.argv[1:]:
        print(install_desktop())
        raise SystemExit(0)
    if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
        try:
            install_desktop()
        except OSError as exc:
            log_check_error(exc)
    windw = tk.Tk(baseName=APP_ID, className=APP_CLASS)
    Launcher(windw)
    windw.after(1000, cleanup_previous)
    windw.mainloop()
