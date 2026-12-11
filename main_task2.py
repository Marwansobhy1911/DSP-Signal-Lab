"""DSP Signal Lab - Task 2 Standalone Application.

Run with:
    python main_task2.py

Features:
1. Signal Generation Menu with 'sine wave' and 'cosine wave'.
2. Continuous and Discrete signal representation.
3. Generation of Sinusoidal and Cosinusoidal signals with:
   - Amplitude A
   - Phase shift theta (Radians or Degrees)
   - Analog Frequency F (Hz)
   - Sampling Frequency Fs (Hz)
   - Live Nyquist-Shannon sampling theorem check.
4. Ability to display two signals at the same time (Simultaneous Dual-Signal Plot).
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

LOCAL_LIBS = PROJECT_ROOT / "libs"
if LOCAL_LIBS.exists() and str(LOCAL_LIBS) not in sys.path:
    sys.path.insert(0, str(LOCAL_LIBS))

import tkinter as tk
from tkinter import ttk, messagebox

# Core DSP Task 2 primitives
from core.signal_io import Signal, read_signal, write_signal
from core.generation import (
    generate_sinusoidal,
    check_sampling_theorem,
)
from core.task2_operations import (
    generate_sine,
    generate_cosine,
)
from gui.plot import SignalPlot
from gui.task2_panel import Task2Panel


class Task2StandaloneApp(tk.Tk):
    """Standalone window dedicated solely to Task 2."""

    def __init__(self) -> None:
        super().__init__()
        self.title("DSP Signal Lab - Task 2: Signal Generation & Multi-Signal Framework")
        self.geometry("1180x760")
        self.minsize(960, 620)
        self.configure(background="#17232d")

        self._setup_styles()
        self._build_menu()
        self._build_ui()

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#17232d")
        style.configure("TLabel", background="#17232d", foreground="#e6edf2", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 18, "bold"), foreground="#ffffff")
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10), foreground="#9aabb8")
        style.configure("Section.TLabel", font=("Segoe UI", 10, "bold"), foreground="#38bdf8")
        style.configure("Hint.TLabel", foreground="#8a9ba8", font=("Segoe UI", 9))
        style.configure("TButton", padding=(8, 5), font=("Segoe UI", 9))
        style.configure("Treeview", rowheight=24, background="#101820", fieldbackground="#101820", foreground="#e6edf2")
        style.configure("Treeview.Heading", background="#263744", foreground="#e6edf2", font=("Segoe UI", 9, "bold"))
        style.configure("TLabelframe", background="#17232d", foreground="#38bdf8")
        style.configure("TLabelframe.Label", background="#17232d", foreground="#38bdf8", font=("Segoe UI", 9, "bold"))

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Load Demo Pair", command=lambda: self.task2_panel.load_demo_pair())
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        # MANDATORY SPECIFICATION: Menu named "Signal Generation" with items "sine wave" and "cosine wave"
        sig_gen_menu = tk.Menu(menubar, tearoff=0)
        sig_gen_menu.add_command(label="sine wave", command=self.on_menu_sine_wave)
        sig_gen_menu.add_command(label="cosine wave", command=self.on_menu_cosine_wave)
        menubar.add_cascade(label="Signal Generation", menu=sig_gen_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Continuous Representation", command=lambda: self._set_rep_mode("continuous"))
        view_menu.add_command(label="Discrete Representation", command=lambda: self._set_rep_mode("discrete"))
        view_menu.add_command(label="Combined (Both)", command=lambda: self._set_rep_mode("both"))
        view_menu.add_separator()
        view_menu.add_command(label="Display Both Signals", command=lambda: self._set_display_target("both"))
        view_menu.add_command(label="Display Channel 1 Only", command=lambda: self._set_display_target("sig1"))
        view_menu.add_command(label="Display Channel 2 Only", command=lambda: self._set_display_target("sig2"))
        menubar.add_cascade(label="View", menu=view_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Sampling Theorem Info", command=self.show_theorem_info)
        help_menu.add_command(label="About Task 2", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=(16, 12))
        root.pack(fill="both", expand=True)

        # Header bar
        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 6))
        ttk.Label(header, text="DSP Signal Lab - Task 2", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Signal Generation & Multi-Signal Framework • Continuous / Discrete Display • Nyquist-Shannon Theorem",
            style="Subtitle.TLabel"
        ).pack(anchor="w")

        # Task 2 Main Panel
        self.task2_panel = Task2Panel(root, app=self)
        self.task2_panel.pack(fill="both", expand=True)

        # Status Bar
        self.status_bar = ttk.Label(root, text="Ready. Use 'Signal Generation' menu or the controls panel to generate waves.", style="Hint.TLabel")
        self.status_bar.pack(anchor="w", pady=(6, 0))

    def set_status(self, text: str) -> None:
        self.status_bar.configure(text=text)

    def on_menu_sine_wave(self) -> None:
        self.task2_panel.set_wave_type("sine")
        self.set_status("Selected Sine Wave in Signal Generation menu. Configure parameters and click Generate.")

    def on_menu_cosine_wave(self) -> None:
        self.task2_panel.set_wave_type("cosine")
        self.set_status("Selected Cosine Wave in Signal Generation menu. Configure parameters and click Generate.")

    def _set_rep_mode(self, mode: str) -> None:
        self.task2_panel.rep_mode.set(mode)
        self.task2_panel._refresh_plot()

    def _set_display_target(self, target: str) -> None:
        self.task2_panel.display_target.set(target)
        self.task2_panel._refresh_plot()

    def show_theorem_info(self) -> None:
        messagebox.showinfo(
            "Nyquist-Shannon Sampling Theorem",
            "Sampling Theorem (Nyquist Criterion):\n\n"
            "To reconstruct a continuous analog signal of maximum frequency F without aliasing, "
            "the sampling frequency Fs must be at least twice the maximum analog frequency:\n\n"
            "    Fs >= 2 * F\n\n"
            "If Fs < 2*F, high-frequency components wrap around into lower frequencies, creating aliasing distortion."
        )

    def show_about(self) -> None:
        messagebox.showinfo(
            "About Task 2",
            "DSP Framework - Task 2\n\n"
            "Features:\n"
            "1. Continuous and Discrete visual representations.\n"
            "2. Sinusoidal & Cosinusoidal wave generator.\n"
            "3. Interactive Amplitude (A), Phase (θ), Analog Freq (F), Sampling Freq (Fs).\n"
            "4. Nyquist-Shannon Sampling Theorem validation.\n"
            "5. Signal Generation menu ('sine wave', 'cosine wave').\n"
            "6. Simultaneous dual-signal display."
        )


if __name__ == "__main__":
    app = Task2StandaloneApp()
    app.mainloop()
