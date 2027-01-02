#!/usr/bin/env python3
"""Terminal-inspired desktop front end for the Minecraft 3DS O3DS patcher.

The current build performs CIA preflight and executable fingerprinting only.
It deliberately does not generate or install a patch until a USA profile exists.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

ROOT = Path(__file__).resolve().parent
INSPECTOR = ROOT / "tools" / "inspect_cia.py"
CIA_WORKFLOW = ROOT / "tools" / "build_from_gui.py"
TOOLS = ROOT / "tools"
OUTPUT = ROOT / "build" / "reports"
USA_BASE = "00040000001B8700"
USA_UPDATE = "0004000E001B8700"

BG = "#10151d"
PANEL = "#171f2b"
PANEL_ALT = "#1d2938"
TEXT = "#e6edf5"
MUTED = "#91a0b2"
CYAN = "#61d9e8"
GREEN = "#79d6a3"
AMBER = "#f0bd68"
RED = "#f07878"


class PatcherApp:
    def __init__(self, root: tk.Tk, startup_message: str | None = None) -> None:
        self.root = root
        self.root.title("MC3DS / O3DS PATCHER")
        self.root.geometry("920x760")
        self.root.minsize(780, 600)
        self.base_path = tk.StringVar()
        self.update_path = tk.StringVar()
        self.seeddb_path = tk.StringVar()
        self.patcher_path = tk.StringVar()
        self.package_path = tk.StringVar()
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.busy = False
        self.startup_message = startup_message
        self._style()
        self._build()
        self.root.after(100, self._poll_events)

    def _style(self) -> None:
        self.root.configure(bg=BG)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Menlo", 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Menlo", 9))
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT, font=("Menlo", 10))
        style.configure("Title.TLabel", background=BG, foreground=CYAN, font=("Menlo", 20, "bold"))
        style.configure("Section.TLabel", background=PANEL, foreground=CYAN, font=("Menlo", 10, "bold"))
        style.configure("TButton", font=("Menlo", 10, "bold"), padding=(12, 9),
                        background=PANEL_ALT, foreground=TEXT, borderwidth=0)
        style.map("TButton", background=[("active", "#2a3a4e"), ("disabled", "#222a35")])
        style.configure("Start.TButton", background="#14515d", foreground="#ffffff")
        style.map("Start.TButton", background=[("active", "#1c7180"), ("disabled", "#26343d")])
        style.configure("Horizontal.TProgressbar", troughcolor=PANEL_ALT,
                        background=CYAN, bordercolor=PANEL_ALT, lightcolor=CYAN, darkcolor=CYAN)

    def _build(self) -> None:
        outer = ttk.Frame(self.root, padding=22)
        outer.pack(fill="both", expand=True)

        top = ttk.Frame(outer)
        top.pack(fill="x", pady=(0, 18))
        ttk.Label(top, text="MC3DS / O3DS", style="Title.TLabel").pack(anchor="w")
        ttk.Label(top, text="USA UPDATE WORKBENCH   •   LEGACY-STYLE TOOL CONSOLE",
                  style="Muted.TLabel").pack(anchor="w", pady=(5, 0))

        files = ttk.Frame(outer, style="Panel.TFrame", padding=18)
        files.pack(fill="x", pady=(0, 14))
        ttk.Label(files, text="01  INPUT FILES", style="Section.TLabel").pack(anchor="w", pady=(0, 14))
        self._file_row(files, "BASE GAME CIA", self.base_path, self._browse_base)
        self._file_row(files, "OFFICIAL UPDATE CIA", self.update_path, self._browse_update)
        self._file_row(files, "SEED DATABASE (OPTIONAL)", self.seeddb_path, self._browse_seeddb)
        self._file_row(files, "USA PATCHER EXECUTABLE", self.patcher_path, self._browse_patcher)
        self._file_row(files, "NuMC3DS PACKAGE FOLDER", self.package_path, self._browse_package)

        actions = ttk.Frame(outer)
        actions.pack(fill="x", pady=(0, 14))
        self.start_button = ttk.Button(actions, text="▶   START PREFLIGHT", style="Start.TButton",
                                        command=self._start)
        self.start_button.pack(side="left")
        self.build_cia_button = ttk.Button(actions, text="BUILD CIA PAIR", style="Start.TButton",
                                           command=self._build_cia_pair)
        self.build_cia_button.pack(side="left", padx=(10, 0))
        ttk.Label(actions, text="Select both USA CIA files to begin.",
                  style="Muted.TLabel").pack(side="left", padx=14)
        self.open_reports_button = ttk.Button(actions, text="OPEN REPORTS", command=self._open_reports)
        self.open_reports_button.pack(side="right", padx=(0, 8))
        self.fix_ctrtool_button = ttk.Button(actions, text="FIX CTRTOOL", command=self._fix_ctrtool)
        self.fix_ctrtool_button.pack(side="right")
        self.fix_ctrtool_button.pack_forget()

        status = ttk.Frame(outer, style="Panel.TFrame", padding=18)
        status.pack(fill="both", expand=True)
        head = ttk.Frame(status, style="Panel.TFrame")
        head.pack(fill="x")
        ttk.Label(head, text="02  PROCESS LOG", style="Section.TLabel").pack(side="left")
        self.state_label = tk.Label(head, text="● IDLE", bg=PANEL, fg=GREEN,
                                    font=("Menlo", 9, "bold"))
        self.state_label.pack(side="right")
        self.progress = ttk.Progressbar(status, mode="indeterminate")
        self.progress.pack(fill="x", pady=13)
        self.log = tk.Text(status, height=13, bg="#0b1017", fg=TEXT, insertbackground=CYAN,
                           relief="flat", borderwidth=0, font=("Menlo", 9),
                           padx=12, pady=12, wrap="word")
        self.log.pack(fill="both", expand=True)
        self.log.tag_configure("good", foreground=GREEN)
        self.log.tag_configure("warn", foreground=AMBER)
        self.log.tag_configure("bad", foreground=RED)
        self.log.tag_configure("info", foreground=CYAN)
        self._log("MC3DS O3DS PATCHER / INITIAL DEVELOPMENT BUILD", "info")
        self._log("Choose your own dumped USA base CIA and official update CIA.")
        self._log("An optional local seed database can be selected for encrypted inputs.")
        self._log("Preflight checks the selected USA base/update pair.", "info")
        self._log("BUILD CIA PAIR exports verified components, applies the merged NuMC3DS update IPS,", "warn")
        self._log("then builds and round-trip verifies the separate-title base and update CIAs.", "warn")
        if self.startup_message:
            tag = "good" if self.startup_message.startswith("GitHub check: already") or self.startup_message.startswith("Updated from GitHub") else "warn"
            self._log(self.startup_message, tag)

        footer = ttk.Frame(outer)
        footer.pack(fill="x", pady=(14, 0))
        ttk.Label(footer, text="OUTPUT: build/reports/     •     NO CIA FILES ARE UPLOADED",
                  style="Muted.TLabel").pack(side="left")
        ttk.Label(footer, text="PATCH ENGINE: IN DEVELOPMENT", style="Muted.TLabel").pack(side="right")

    def _file_row(self, parent: ttk.Frame, label: str, variable: tk.StringVar, command) -> None:
        row = ttk.Frame(parent, style="Panel.TFrame")
        row.pack(fill="x", pady=5)
        ttk.Label(row, text=label, style="Panel.TLabel", width=22).pack(side="left")
        entry = tk.Entry(row, textvariable=variable, bg="#0d141d", fg=TEXT,
                         insertbackground=CYAN, relief="flat", font=("Menlo", 9))
        entry.pack(side="left", fill="x", expand=True, ipady=9, padx=(8, 10))
        ttk.Button(row, text="BROWSE…", command=command).pack(side="right")

    def _browse(self, variable: tk.StringVar, title: str) -> None:
        path = filedialog.askopenfilename(
            title=title,
            filetypes=[("Nintendo 3DS CIA", "*.cia"), ("All files", "*.*")]
        )
        if path:
            variable.set(path)

    def _browse_base(self) -> None:
        self._browse(self.base_path, "Select USA Minecraft base CIA")

    def _browse_update(self) -> None:
        self._browse(self.update_path, "Select USA Minecraft official update CIA")

    def _browse_patcher(self) -> None:
        path = filedialog.askopenfilename(title="Select built mc3ds-patcher executable")
        if path:
            self.patcher_path.set(path)

    def _browse_package(self) -> None:
        path = filedialog.askdirectory(title="Select the conflict-checked NuMC3DS package folder")
        if path:
            self.package_path.set(path)

    def _browse_seeddb(self) -> None:
        path = filedialog.askopenfilename(
            title="Select seed database (optional)",
            filetypes=[("Seed database", "*.dat *.bin"), ("All files", "*.*")]
        )
        if path:
            self.seeddb_path.set(path)

    def _open_reports(self) -> None:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", str(OUTPUT)])
            elif os.name == "nt":
                os.startfile(str(OUTPUT))
            else:
                subprocess.Popen(["xdg-open", str(OUTPUT)])
        except (OSError, subprocess.SubprocessError) as exc:
            messagebox.showerror("Cannot open reports", str(exc))

    def _log(self, message: str, tag: str = "normal") -> None:
        self.log.insert("end", f"> {message}\n", tag)
        self.log.see("end")

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        self.start_button.configure(state="disabled" if busy else "normal")
        self.build_cia_button.configure(state="disabled" if busy else "normal")
        if busy:
            self.progress.start(10)
            self.state_label.configure(text="● RUNNING", fg=CYAN)
        else:
            self.progress.stop()
            self.state_label.configure(text="● IDLE", fg=GREEN)

    def _start(self) -> None:
        if self.busy:
            return
        base = Path(self.base_path.get()).expanduser()
        update = Path(self.update_path.get()).expanduser()
        if not base.is_file() or not update.is_file():
            messagebox.showerror("Missing CIA", "Select both the USA base CIA and official update CIA.")
            return
        if base.resolve() == update.resolve():
            messagebox.showerror("Invalid selection", "The base and update must be two different CIA files.")
            return
        if not INSPECTOR.is_file():
            messagebox.showerror("Missing tool", f"Cannot find {INSPECTOR}")
            return
        seeddb_text = self.seeddb_path.get().strip()
        seeddb = Path(seeddb_text).expanduser().resolve() if seeddb_text else None
        if seeddb is not None and not seeddb.is_file():
            messagebox.showerror("Missing seed database", f"Seed database does not exist:\\n{seeddb}")
            return
        self._set_busy(True)
        self._log("Starting local CIA inspection…", "info")
        threading.Thread(target=self._worker, args=(base.resolve(), update.resolve(), seeddb), daemon=True).start()

    def _worker(self, base: Path, update: Path, seeddb: Path | None = None) -> None:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        results = {}
        for label, path, expected in (
            ("base", base, USA_BASE),
            ("update", update, USA_UPDATE),
        ):
            self.events.put(("log", f"Inspecting {label}: {path.name}"))
            report_path = OUTPUT / f"{label}-report.json"
            command = [sys.executable, str(INSPECTOR), str(path),
                       "--extract", "--tools-dir", str(TOOLS), "--json", str(report_path)]
            if seeddb is not None:
                command.extend(["--seeddb", str(seeddb)])
            try:
                run = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, check=False)
                if run.returncode:
                    raise RuntimeError(run.stdout.strip() or f"Inspector exited with {run.returncode}")
                report = json.loads(report_path.read_text(encoding="utf-8"))
                if report.get("title_id") != expected:
                    raise RuntimeError(
                        f"Wrong title ID for {label}: {report.get('title_id')} (expected {expected})"
                    )
                results[label] = report
                self.events.put(("log", f"{label.upper()} accepted • title version {report['title_version']} • "
                                        f"code SHA-256 {report['executable']['code_bin_sha256']}", "good"))
            except Exception as exc:
                error_text = str(exc)
                if "ctrtool not found" in error_text.lower():
                    self.events.put(("missing_ctrtool", f"{label.upper()} inspection needs ctrtool. Use FIX CTRTOOL to install the official tool automatically."))
                else:
                    self.events.put(("failed", f"{label.upper()} inspection failed: {error_text}"))
                return

        if results["base"]["region"] != "USA" or results["update"]["region"] != "USA":
            self.events.put(("failed", "Both inputs must be North American USA releases."))
            return
        summary = {
            "base": results["base"],
            "official_update": results["update"],
            "patch_generation": "not-implemented",
            "note": "No patch was generated. USA executable profiles are still being developed."
        }
        (OUTPUT / "preflight-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        self.events.put(("complete", "Both USA CIA files passed metadata and executable extraction checks. "
                                     "Patch generation is not available in this development build."))


    def _build_cia_pair(self) -> None:
        if self.busy:
            return
        base = Path(self.base_path.get()).expanduser()
        update = Path(self.update_path.get()).expanduser()
        patcher = Path(self.patcher_path.get()).expanduser()
        package = Path(self.package_path.get()).expanduser()
        seed_text = self.seeddb_path.get().strip()
        seeddb = Path(seed_text).expanduser() if seed_text else None
        for label, path in (("USA base CIA", base), ("USA update CIA", update),
                            ("USA patcher executable", patcher), ("NuMC3DS package folder", package)):
            if not path.exists():
                messagebox.showerror("Missing input", f"Select a valid {label}:\\n{path}")
                return
        if seeddb is not None and not seeddb.is_file():
            messagebox.showerror("Missing seed database", f"Seed database does not exist:\\n{seeddb}")
            return
        if not CIA_WORKFLOW.is_file():
            messagebox.showerror("Missing workflow", f"Cannot find {CIA_WORKFLOW}")
            return
        command = [sys.executable, str(CIA_WORKFLOW),
                   "--base-cia", str(base.resolve()),
                   "--update-cia", str(update.resolve()),
                   "--usa-patcher", str(patcher.resolve()),
                   "--package", str(package.resolve()),
                   "--tools-dir", str(TOOLS)]
        if seeddb is not None:
            command.extend(["--seeddb", str(seeddb.resolve())])
        self._set_busy(True)
        self._log("Starting separate-title CIA pair build…", "info")
        threading.Thread(target=self._cia_build_worker, args=(command,), daemon=True).start()

    def _cia_build_worker(self, command: list[str]) -> None:
        try:
            run = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, check=False)
            for line in run.stdout.splitlines():
                self.events.put(("log", line, "normal"))
            if run.returncode:
                self.events.put(("cia_build_failed", f"CIA workflow stopped (exit {run.returncode})."))
            else:
                self.events.put(("cia_build_complete", "Both separate-title CIA files passed structural verification."))
        except Exception as exc:
            self.events.put(("cia_build_failed", f"CIA workflow failed: {exc}"))

    def _fix_ctrtool(self) -> None:
        if self.busy:
            return
        self._set_busy(True)
        self.fix_ctrtool_button.configure(state="disabled")
        self._log("Downloading the official Project_CTR ctrtool release…", "info")
        threading.Thread(target=self._install_ctrtool_worker, daemon=True).start()

    def _install_ctrtool_worker(self) -> None:
        try:
            from ctrtool_installer import install_ctrtool
            installed = install_ctrtool(TOOLS)
            self.events.put(("ctrtool_installed", f"Installed and checksum-verified: {installed}"))
        except Exception as exc:
            self.events.put(("ctrtool_install_failed", f"ctrtool installation failed: {exc}"))

    def _poll_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                kind, payload, *rest = event
                if kind == "log":
                    self._log(str(payload), rest[0] if rest else "normal")
                elif kind == "missing_ctrtool":
                    self._set_busy(False)
                    self._log(str(payload), "warn")
                    self.state_label.configure(text="● DEPENDENCY MISSING", fg=AMBER)
                    self.fix_ctrtool_button.pack(side="right")
                elif kind == "ctrtool_installed":
                    self._set_busy(False)
                    self._log(str(payload), "good")
                    self.state_label.configure(text="● READY", fg=GREEN)
                    self.fix_ctrtool_button.configure(state="normal")
                    self.fix_ctrtool_button.pack_forget()
                    messagebox.showinfo("ctrtool installed", "ctrtool was installed into this project tools folder. Press START PREFLIGHT again.")
                elif kind == "ctrtool_install_failed":
                    self._set_busy(False)
                    self._log(str(payload), "bad")
                    self.state_label.configure(text="● INSTALL FAILED", fg=RED)
                    self.fix_ctrtool_button.configure(state="normal")
                elif kind == "failed":
                    self._set_busy(False)
                    self._log(str(payload), "bad")
                    self.state_label.configure(text="● CHECK FAILED", fg=RED)
                elif kind == "cia_build_failed":
                    self._set_busy(False)
                    self._log(str(payload), "bad")
                    self.state_label.configure(text="● CIA BUILD FAILED", fg=RED)
                elif kind == "cia_build_complete":
                    self._set_busy(False)
                    self._log(str(payload), "good")
                    self.state_label.configure(text="● CIA PAIR VERIFIED", fg=GREEN)
                    messagebox.showinfo("CIA pair verified",
                        "Both separate-title CIA files passed structural checks.\\n\\n"
                        "They have not yet been tested on an Original 3DS.")
                elif kind == "complete":
                    self._set_busy(False)
                    self._log(str(payload), "warn")
                    self._log("Reports saved in build/reports/. No patch files were created.", "info")
                    self._log("Do not install anything to the SD card from this run.", "warn")
                    messagebox.showinfo("Preflight complete",
                        "Both CIA files were inspected. No patch was generated yet.\n\n"
                        "Reports are in build/reports/. There is nothing to install to the SD card yet.")
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)


def main(startup_message: str | None = None) -> None:
    root = tk.Tk()
    PatcherApp(root, startup_message=startup_message)
    root.mainloop()


if __name__ == "__main__":
    main()
