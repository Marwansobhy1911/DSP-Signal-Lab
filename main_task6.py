"""DSP Signal Lab - Task 6 Standalone Application (Fourier Transform: DFT & IDFT).

Run with:
    python main_task6.py

Features:
1. Unified DFT & IDFT implementation (single smart transform kernel).
2. Prompts user for Sampling Frequency Fs (Hz) and computes frequency axis f_k = k * Fs / N.
3. Displays Frequency vs Amplitude and Frequency vs Phase relations simultaneously.
4. Reconstructs time-domain signals via IDFT (from DFT output, edited bins, or .txt/.docx files).
5. Verification suite against Test Cases fixtures.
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
from tkinter import messagebox, ttk

from core.signal_io import Signal, read_signal, write_signal
from core.task6_operations import (
    FourierResult,
    apply_dft,
    apply_idft,
    fourier_transform,
    read_frequency_signal,
    write_frequency_signal,
)
from gui.plot import SignalPlot
from gui.task6_panel import Task6Panel


class Task6StandaloneApp(tk.Tk):
    """Standalone window dedicated solely to Task 6 (Fourier Transform: DFT & IDFT)."""

    def __init__(self) -> None:
        super().__init__()
        self.title("DSP Signal Lab - Task 6: Fourier Transform (DFT & IDFT)")
        self.geometry("1200x780")
        self.minsize(960, 640)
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
        file_menu.add_command(label="Load Input Time Signal (.txt)...", command=lambda: self.task6_panel.load_time_signal())
        file_menu.add_command(label="Load Frequency Spectrum (.txt/.docx)...", command=lambda: self.task6_panel.load_frequency_file())
        file_menu.add_separator()
        file_menu.add_command(label="Save Frequency Spectrum (.txt)...", command=lambda: self.task6_panel.save_spectrum_file())
        file_menu.add_command(label="Save Reconstructed Signal (.txt)...", command=lambda: self.task6_panel.save_reconstructed_file())
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        # Fourier menu
        ft_menu = tk.Menu(menubar, tearoff=0)
        ft_menu.add_command(
            label="Apply Fourier Transform (DFT)...",
            command=lambda: self.task6_panel.apply_dft_action(force_prompt=True),
        )
        ft_menu.add_command(
            label="Reconstruct Signal (IDFT)",
            command=lambda: self.task6_panel.reconstruct_idft_action(),
        )
        ft_menu.add_separator()
        ft_menu.add_command(label="Load Official DFT Test Signal", command=lambda: self.task6_panel.load_dft_testcase())
        menubar.add_cascade(label="Fourier Transform", menu=ft_menu)

        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        for view_name in [
            "Freq vs Amplitude & Phase (Both)",
            "Frequency vs Amplitude",
            "Frequency vs Phase",
            "Reconstructed Signal (IDFT)",
            "Original vs Reconstructed (IDFT)",
            "Input Time Signal (x[n])",
        ]:
            view_menu.add_command(label=view_name, command=lambda v=view_name: self._set_view(v))
        view_menu.add_separator()
        view_menu.add_command(label="Discrete Mode (Stem)", command=lambda: self._set_rep_mode("discrete"))
        view_menu.add_command(label="Continuous Mode (Line)", command=lambda: self._set_rep_mode("continuous"))
        view_menu.add_command(label="Combined Mode (Both)", command=lambda: self._set_rep_mode("both"))
        menubar.add_cascade(label="View", menu=view_menu)

        # Verification menu
        ver_menu = tk.Menu(menubar, tearoff=0)
        ver_menu.add_command(label="Run Task 6 Verification Tests (DFT / IDFT)", command=lambda: self.task6_panel.run_tests_dialog())
        menubar.add_cascade(label="Verification", menu=ver_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About Task 6", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=(16, 12))
        root.pack(fill="both", expand=True)

        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 6))
        ttk.Label(header, text="DSP Signal Lab - Task 6", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Fourier Transform (DFT / IDFT) • Frequency vs Amplitude & Phase • Sampling Frequency Fs (Hz)",
            style="Subtitle.TLabel",
        ).pack(anchor="w")

        self.status_bar = ttk.Label(
            root,
            text="Ready. Enter Sampling Frequency Fs (Hz) and click Apply Fourier Transform (DFT).",
            style="Hint.TLabel",
        )
        self.status_bar.pack(side="bottom", anchor="w", pady=(6, 0))

        self.task6_panel = Task6Panel(root, app=self)
        self.task6_panel.pack(fill="both", expand=True)

    def set_status(self, text: str) -> None:
        if hasattr(self, "status_bar") and self.status_bar:
            self.status_bar.configure(text=text)

    def _set_view(self, view_name: str) -> None:
        self.task6_panel.plot_view.set(view_name)
        self.task6_panel._render_plots()

    def _set_rep_mode(self, mode: str) -> None:
        self.task6_panel.rep_mode.set(mode)
        self.task6_panel._update_plot_mode()

    def show_about(self) -> None:
        messagebox.showinfo(
            "About Task 6",
            "DSP Framework - Task 6: Fourier Transform (DFT & IDFT)\n\n"
            "Unified Transform Engine:\n"
            "  DFT : X[k] = sum_{n=0}^{N-1} x[n] exp(-j 2*pi*k*n / N)\n"
            "  IDFT: x[n] = (1/N) sum_{k=0}^{N-1} X[k] exp(+j 2*pi*k*n / N)\n\n"
            "Displays Frequency (Hz) vs Amplitude |X[k]| and Frequency (Hz) vs Phase ∠X[k]\n"
            "and reconstructs time-domain signals via IDFT.",
        )


if __name__ == "__main__":
    app = Task6StandaloneApp()
    app.mainloop()
