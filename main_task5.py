"""DSP Signal Lab - Task 5 Standalone Application.

Run with:
    python main_task5.py

Features:
1. Moving Average smoothing y(n) with user-configurable window size M.
2. Signal Sharpening:
   - First Derivative: Y(n) = x(n) - x(n-1)
   - Second Derivative: Y(n) = x(n+1) - 2*x(n) + x(n-1)
3. Linear Convolution of two signals y[n] = x[n] * h[n].
4. Output visualization (Discrete / Continuous / Both) and verification via CompareSignals.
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

from core.signal_io import Signal, read_signal, write_signal
from core.task5_operations import (
    CompareSignals,
    compare_signals,
    convolve_signals,
    first_derivative,
    moving_average,
    second_derivative,
)
from gui.plot import SignalPlot
from gui.task5_panel import Task5Panel


class Task5StandaloneApp(tk.Tk):
    """Standalone window dedicated solely to Task 5 (Smoothing, Sharpening & Convolution)."""

    def __init__(self) -> None:
        super().__init__()
        self.title("DSP Signal Lab - Task 5: Moving Average, Derivatives & Convolution")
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
        file_menu.add_command(label="Load Signal 1 (.txt)...", command=lambda: self.task5_panel.load_signal_file(1))
        file_menu.add_command(label="Load Signal 2 (.txt)...", command=lambda: self.task5_panel.load_signal_file(2))
        file_menu.add_separator()
        file_menu.add_command(label="Save Output Signal (.txt)...", command=lambda: self.task5_panel.save_output_signal())
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        # Operations menu
        op_menu = tk.Menu(menubar, tearoff=0)
        op_menu.add_command(label="Moving Average (Window = 3)", command=lambda: self._quick_ma(3))
        op_menu.add_command(label="Moving Average (Window = 5)", command=lambda: self._quick_ma(5))
        op_menu.add_separator()
        op_menu.add_command(label="First Derivative: Y(n) = x(n) - x(n-1)", command=lambda: self.task5_panel.run_first_derivative())
        op_menu.add_command(label="Second Derivative: Y(n) = x(n+1) - 2x(n) + x(n-1)", command=lambda: self.task5_panel.run_second_derivative())
        op_menu.add_command(label="Compare Both Derivatives", command=lambda: self.task5_panel.run_both_derivatives())
        op_menu.add_separator()
        op_menu.add_command(label="Convolve Two Signals (x * h)", command=lambda: self.task5_panel.run_convolution())
        menubar.add_cascade(label="Operations", menu=op_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Output Signal (y[n])", command=lambda: self._set_view("Output Signal (y[n])"))
        view_menu.add_command(label="Overlay (Input x[n] vs Output y[n])", command=lambda: self._set_view("Overlay (Input x[n] vs Output y[n])"))
        view_menu.add_command(label="Dual Derivatives (1st vs 2nd)", command=lambda: self._set_view("Dual Derivatives (1st vs 2nd)"))
        view_menu.add_command(label="Input Signal 1 (x[n])", command=lambda: self._set_view("Input Signal 1 (x[n])"))
        view_menu.add_command(label="Input Signal 2 (h[n])", command=lambda: self._set_view("Input Signal 2 (h[n])"))
        view_menu.add_separator()
        view_menu.add_command(label="Discrete Mode (Stem)", command=lambda: self._set_rep_mode("discrete"))
        view_menu.add_command(label="Continuous Mode (Line)", command=lambda: self._set_rep_mode("continuous"))
        view_menu.add_command(label="Combined Mode (Both)", command=lambda: self._set_rep_mode("both"))
        menubar.add_cascade(label="View", menu=view_menu)

        # Verification menu
        ver_menu = tk.Menu(menubar, tearoff=0)
        ver_menu.add_command(label="Run Task 5 Verification Tests (CompareSignals)", command=lambda: self.task5_panel.run_tests_dialog())
        ver_menu.add_command(label="Compare Output vs File...", command=lambda: self.task5_panel.compare_output_dialog())
        menubar.add_cascade(label="Verification", menu=ver_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About Task 5", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=(16, 12))
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 6))
        ttk.Label(header, text="DSP Signal Lab - Task 5", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Smoothing (Moving Average) • Sharpening (1st & 2nd Derivatives) • Convolution • CompareSignals",
            style="Subtitle.TLabel",
        ).pack(anchor="w")

        self.status_bar = ttk.Label(
            root,
            text="Ready. Choose an operation or run Task 5 Verification Tests.",
            style="Hint.TLabel",
        )
        self.status_bar.pack(side="bottom", anchor="w", pady=(6, 0))

        self.task5_panel = Task5Panel(root, app=self)
        self.task5_panel.pack(fill="both", expand=True)

    def set_status(self, text: str) -> None:
        if hasattr(self, "status_bar") and self.status_bar:
            self.status_bar.configure(text=text)

    def _quick_ma(self, window_size: int) -> None:
        self.task5_panel.window_size_var.set(str(window_size))
        self.task5_panel.run_moving_average()

    def _set_view(self, view_name: str) -> None:
        self.task5_panel.plot_view.set(view_name)
        self.task5_panel._render_plot()

    def _set_rep_mode(self, mode: str) -> None:
        self.task5_panel.rep_mode.set(mode)
        self.task5_panel._update_plot_mode()

    def show_about(self) -> None:
        messagebox.showinfo(
            "About Task 5",
            "DSP Framework - Task 5\n\n"
            "Implemented Operations:\n"
            "1. Moving Average y[n] with custom window size M.\n"
            "2. Sharpening Signals:\n"
            "   - First Derivative: Y(n) = x(n) - x(n-1)\n"
            "   - Second Derivative: Y(n) = x(n+1) - 2*x(n) + x(n-1)\n"
            "3. Linear Convolution of two signals.\n"
            "4. Verification via CompareSignals.",
        )


if __name__ == "__main__":
    app = Task5StandaloneApp()
    app.mainloop()

