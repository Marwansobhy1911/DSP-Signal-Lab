"""DSP Signal Lab - Task 3 Standalone Application.

Run with:
    python main_task3.py

Features:
1. Signal Quantization (Discrete samples uniform scalar quantizer).
2. Ask user for needed levels (L) or number of bits available (b):
   - In case of bits, automatically computes L = 2^b.
   - In case of levels, automatically computes b = ceil(log2(L)).
3. Interactive display of:
   - Quantized signal (discrete/continuous/both).
   - Quantization error signal e[n] with error bound checking (+/- Delta / 2).
   - Encoded digital signal (binary code words and bitstream).
4. Detailed tabular inspection of samples, intervals, and codebook.
5. Export capabilities for quantized signals, error signals, and bitstreams.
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

# Core DSP Task 3 primitives
from core.signal_io import Signal, read_signal, write_signal
from core.quantization import (
    QuantizationInterval,
    QuantizationResult,
    compute_levels_and_bits,
    quantize_signal,
    save_quantization_table,
)
from gui.plot import SignalPlot
from gui.task3_panel import Task3Panel


class Task3StandaloneApp(tk.Tk):
    """Standalone window dedicated solely to Task 3 (Signal Quantization & Encoding)."""

    def __init__(self) -> None:
        super().__init__()
        self.title("DSP Signal Lab - Task 3: Signal Quantization & Encoding Workstation")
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
        style.configure("TNotebook", background="#17232d", borderwidth=0)
        style.configure("TNotebook.Tab", background="#101820", foreground="#9aabb8", padding=(14, 6), font=("Segoe UI", 9, "bold"))
        style.map("TNotebook.Tab",
                  background=[("selected", "#263744")],
                  foreground=[("selected", "#38bdf8")])
        style.configure("TLabelframe", background="#17232d", foreground="#38bdf8")
        style.configure("TLabelframe.Label", background="#17232d", foreground="#38bdf8", font=("Segoe UI", 9, "bold"))

    def _build_menu(self) -> None:
        menubar = tk.Menu(self)
        self.config(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Open Signal (.txt)...", command=lambda: self.task3_panel.load_signal_file())
        file_menu.add_command(label="Load Preset Signal1", command=lambda: self.task3_panel.load_preset_signal1())
        file_menu.add_separator()
        file_menu.add_command(label="Save Quantized Signal (.txt)", command=lambda: self.task3_panel.save_quantized_signal())
        file_menu.add_command(label="Save Quantization Error (.txt)", command=lambda: self.task3_panel.save_error_signal())
        file_menu.add_command(label="Export Full Results Table (.csv)", command=lambda: self.task3_panel.export_table())
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        # Quantize menu
        q_menu = tk.Menu(menubar, tearoff=0)
        q_menu.add_command(label="Quantize with 2 bits (4 levels)", command=lambda: self._quick_quantize(bits=2))
        q_menu.add_command(label="Quantize with 3 bits (8 levels)", command=lambda: self._quick_quantize(bits=3))
        q_menu.add_command(label="Quantize with 4 bits (16 levels)", command=lambda: self._quick_quantize(bits=4))
        q_menu.add_command(label="Quantize with 8 bits (256 levels)", command=lambda: self._quick_quantize(bits=8))
        q_menu.add_separator()
        q_menu.add_command(label="Execute Current Quantization", command=lambda: self.task3_panel.run_quantization())
        menubar.add_cascade(label="Quantization", menu=q_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        view_menu.add_command(label="Overlaid View (Original vs Quantized)", command=lambda: self._set_view("Overlaid (Original vs Quantized)"))
        view_menu.add_command(label="Quantized Signal Only", command=lambda: self._set_view("Quantized Signal (x_q[n])"))
        view_menu.add_command(label="Quantization Error Only", command=lambda: self._set_view("Quantization Error (e[n])"))
        view_menu.add_command(label="Original Signal Only", command=lambda: self._set_view("Original Signal (x[n])"))
        view_menu.add_separator()
        view_menu.add_command(label="Discrete Mode (Stem)", command=lambda: self._set_rep_mode("discrete"))
        view_menu.add_command(label="Continuous Mode (Line)", command=lambda: self._set_rep_mode("continuous"))
        view_menu.add_command(label="Combined Mode (Both)", command=lambda: self._set_rep_mode("both"))
        menubar.add_cascade(label="View", menu=view_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Quantization Theory & Formulas", command=self.show_theory_info)
        help_menu.add_command(label="About Task 3", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=(16, 12))
        root.pack(fill="both", expand=True)

        # Header bar
        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 6))
        ttk.Label(header, text="DSP Signal Lab - Task 3", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Signal Quantization, Encoding & Error Analysis • Uniform Scalar Midpoint Quantizer",
            style="Subtitle.TLabel",
        ).pack(anchor="w")

        # Status Bar
        self.status_bar = ttk.Label(
            root,
            text="Ready. Load an input signal or click 'Quantize Signal & Encode' to inspect results.",
            style="Hint.TLabel",
        )
        self.status_bar.pack(side="bottom", anchor="w", pady=(6, 0))

        # Task 3 Main Panel
        self.task3_panel = Task3Panel(root, app=self)
        self.task3_panel.pack(fill="both", expand=True)

    def set_status(self, text: str) -> None:
        if hasattr(self, "status_bar") and self.status_bar:
            self.status_bar.configure(text=text)

    def _quick_quantize(self, bits: int) -> None:
        self.task3_panel.param_mode.set("bits")
        self.task3_panel.bits_var.set(str(bits))
        self.task3_panel.levels_var.set(str(2 ** bits))
        self.task3_panel.run_quantization()

    def _set_view(self, view_name: str) -> None:
        self.task3_panel.plot_view.set(view_name)
        self.task3_panel._render_plot()

    def _set_rep_mode(self, mode: str) -> None:
        self.task3_panel.rep_mode.set(mode)
        self.task3_panel._update_plot_mode()

    def show_theory_info(self) -> None:
        messagebox.showinfo(
            "Quantization Theory & Formulas",
            "Uniform Scalar Quantization:\n\n"
            "1. Relation between Levels (L) and Bits (b):\n"
            "   - If bits b is given: L = 2^b\n"
            "   - If levels L is given: b = ceil(log2(L))\n\n"
            "2. Step Size (Resolution Delta):\n"
            "   - Delta = (max(x) - min(x)) / L\n\n"
            "3. Midpoint Reconstruction Level for interval k in [1 .. L]:\n"
            "   - x_q = min + (k - 0.5) * Delta\n\n"
            "4. Quantization Error:\n"
            "   - e[n] = x_q[n] - x[n]  (Bounded by |e[n]| <= Delta / 2)\n\n"
            "5. Encoding:\n"
            "   - Each interval k is assigned binary representation of (k - 1) with b bits.\n\n"
            "6. Theoretical SQNR (Sine wave):\n"
            "   - SQNR approx. 6.02 * b + 1.76 dB",
        )

    def show_about(self) -> None:
        messagebox.showinfo(
            "About Task 3",
            "DSP Framework - Task 3: Signal Quantization & Encoding\n\n"
            "Specifications:\n"
            "- Quantizes input signal discrete samples.\n"
            "- Prompts for needed levels or available bits.\n"
            "- Computes levels from bits and vice versa.\n"
            "- Displays quantized signal, quantization error, and encoded binary signal.\n"
            "- Comprehensive tables and charts.",
        )


if __name__ == "__main__":
    app = Task3StandaloneApp()
    app.mainloop()
