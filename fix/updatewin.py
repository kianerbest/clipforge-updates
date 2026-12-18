"""Tools > Updates: every published version, with Install / Go back buttons (updater.py does the work)."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

import brand
import updater

BG = "#1b1e22"
CARD = "#23272d"
TEXT = "#e6edf3"
SUBTLE = "#8b949e"
ACCENT = "#5865f2"
GOOD = "#3fb950"


class UpdateWindow(ctk.CTkToplevel):
    def __init__(self, app) -> None:
        super().__init__(app)
        self.app = app
        self.busy = False
        self.title("Updates")
        self.configure(fg_color=BG)
        self.geometry("620x560")
        self.minsize(520, 420)
        self.transient(app)
        self.protocol("WM_DELETE_WINDOW", self.close)

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=24, pady=(20, 4))
        ctk.CTkLabel(head, text=f"You have {brand.NAME} {updater.current_version()}",
                     font=ctk.CTkFont(size=17, weight="bold"), text_color=TEXT, anchor="w").pack(side="left")
        self.check_btn = ctk.CTkButton(head, text="Check now", width=110, height=32, command=self.refresh)
        self.check_btn.pack(side="right")
        ctk.CTkLabel(self, text="Installing keeps your settings, clips, edits and shortcuts. You can always go back "
                                "to an earlier version here if something breaks.",
                     text_color=SUBTLE, wraplength=560, justify="left", anchor="w").pack(fill="x", padx=24)
        self.auto_var = tk.BooleanVar(value=bool(app.settings.get("update_check", True)))
        ctk.CTkSwitch(self, text="Tell me when a new version is out", variable=self.auto_var,
                      command=self._toggle_auto).pack(anchor="w", padx=24, pady=(10, 6))
        self.status = ctk.CTkLabel(self, text="", text_color=SUBTLE, anchor="w")
        self.status.pack(fill="x", padx=24)
        self.bar_slot = ctk.CTkFrame(self, fg_color="transparent", height=0)   # the progress bar goes here
        self.bar_slot.pack(fill="x", padx=24)
        self.bar = ctk.CTkProgressBar(self.bar_slot, height=6)
        self.bar.set(0)
        self.list = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list.pack(fill="both", expand=True, padx=14, pady=(6, 14))
        self.refresh()

    # ---- list ------------------------------------------------------------------------------------------------
    def _toggle_auto(self) -> None:
        self.app.settings["update_check"] = bool(self.auto_var.get())
        try:
            import settings as settings_store
            settings_store.save(self.app.settings)
        except Exception:
            pass

    def refresh(self) -> None:
        if self.busy:
            return
        self.status.configure(text="Looking for versions…")
        self.check_btn.configure(state="disabled")
        result: dict = {}

        def work() -> None:
            try:
                result["rels"] = updater.check(force=True) or []
            except Exception as exc:
                result["error"] = exc

        threading.Thread(target=work, daemon=True).start()
        self._wait(result, self._show)

    def _wait(self, result: dict, then) -> None:
        if not result:
            self.after(150, lambda: self._wait(result, then))
            return
        then(result)

    def _show(self, result: dict) -> None:
        if not self.winfo_exists():
            return
        self.check_btn.configure(state="normal")
        for w in self.list.winfo_children():
            w.destroy()
        rels = result.get("rels") or []
        backups = updater.local_backups()
        if "error" in result:
            self.status.configure(text="Couldn't reach the update server (no internet?). "
                                       "Versions saved on this PC are listed below.")
        elif not rels:
            self.status.configure(text="No versions published yet.")
        else:
            newest = updater.newest_known()
            self.status.configure(text=f"{newest} is out." if newest else "You have the newest version.")
        cur = updater.vkey(updater.current_version())
        pkg = int((updater.channel() or {}).get("package", 1))
        online = {r["version"] for r in rels}
        for r in rels:
            self._row(r["version"], r["date"], r["notes"], cur, ("online", r), needs_full=r["package"] > pkg,
                      pre=r["prerelease"])
        for v in backups:
            if v not in online:
                self._row(v, "", "Saved on this PC before an update.", cur, ("backup", v))

    def _row(self, ver: str, date: str, notes: str, cur: tuple, src, needs_full=False, pre=False) -> None:
        row = ctk.CTkFrame(self.list, fg_color=CARD, corner_radius=6)
        row.pack(fill="x", padx=10, pady=4)
        txt = ctk.CTkFrame(row, fg_color="transparent")
        txt.pack(side="left", fill="x", expand=True, padx=14, pady=8)
        title = f"{brand.NAME} {ver}" + (f"   ·   {date}" if date else "") + ("   ·   test version" if pre else "")
        ctk.CTkLabel(txt, text=title, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT,
                     anchor="w").pack(fill="x")
        short = "\n".join(notes.strip().splitlines()[:4]) if notes else ""
        if short:
            ctk.CTkLabel(txt, text=short, text_color=SUBTLE, wraplength=400, justify="left",
                         anchor="w").pack(fill="x")
        k = updater.vkey(ver)
        if k == cur:
            ctk.CTkLabel(row, text="Installed", text_color=GOOD, width=110).pack(side="right", padx=14)
            return
        if needs_full:
            ctk.CTkLabel(row, text="Needs the full\ndownload", text_color=SUBTLE, width=110).pack(side="right",
                                                                                                padx=14)
            return
        word = "Install" if k > cur else "Go back"
        ctk.CTkButton(row, text=word, width=110, height=32,
                      fg_color=ACCENT if k > cur else "#3a4048",
                      command=lambda: self._install(ver, src)).pack(side="right", padx=14)

    # ---- install ---------------------------------------------------------------------------------------------
    def _install(self, ver: str, src) -> None:
        if self.busy:
            return
        rec = getattr(self.app, "recorder", None) is not None
        msg = (f"{brand.NAME} will close and open again as version {ver}.\n\n"
               "Your settings, clips, edits and screenshots stay as they are.")
        if rec:
            msg += "\n\nCapture is on: it starts again by itself, but the last minutes waiting to be saved are lost."
        if not messagebox.askokcancel("Updates", msg, parent=self):
            return
        self.busy = True
        self.check_btn.configure(state="disabled")
        self.bar.pack(fill="x", pady=(4, 0))
        self.status.configure(text=f"Getting {ver}…")
        result: dict = {}
        prog = [0.0]

        def work() -> None:
            try:
                if src[0] == "online":
                    path = updater.download(src[1], progress=lambda f: prog.__setitem__(0, f))
                else:
                    path = updater.BACKUPS / f"{src[1]}.zip"
                updater.read_package(path)                            # checked before anything is written
                result["path"] = path
            except Exception as exc:
                result["error"] = exc

        def tick() -> None:
            if not result:
                self.bar.set(prog[0])
                self.after(120, tick)
                return
            if "error" in result:
                self._fail(result["error"])
                return
            self.bar.set(1)
            self.status.configure(text=f"Installing {ver}…")
            self.update_idletasks()
            try:
                updater.install(result["path"])                       # on the Tk thread: nothing else runs meanwhile
            except Exception as exc:
                self._fail(exc)
                return
            updater.restart_into_new_version(self.app)

        threading.Thread(target=work, daemon=True).start()
        tick()

    def _fail(self, exc) -> None:
        self.busy = False
        self.bar.pack_forget()
        self.check_btn.configure(state="normal")
        self.status.configure(text="Nothing was changed.")
        messagebox.showerror("Updates", f"The update didn't work, nothing was changed.\n\n{exc}", parent=self)

    def close(self) -> None:
        if self.busy:
            return
        self.app._update_win = None
        self.destroy()


def open_window(app) -> None:
    win = getattr(app, "_update_win", None)
    if win is not None:
        try:
            win.deiconify()
            win.lift()
            win.focus_force()
            return
        except Exception:
            pass
    app._update_win = UpdateWindow(app)
    app._update_win.lift()
