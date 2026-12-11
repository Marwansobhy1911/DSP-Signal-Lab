"""Task 3 Panel: Signal Quantization, Encoding, and Error Analysis Workstation."""

from __future__ import annotations

from .sidebar import sidebar_controls

import math
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from dsp.signal import Signal, read_signal, write_signal
from core.quantization import (
    QuantizationResult,
    compute_levels_and_bits,
    quantize_signal,
    save_quantization_table,
)
from core.generation import generate_sinusoidal
from .plot import SignalPlot


class Task3Panel(ttk.Frame):
    """Panel implementing all Task 3 requirements.
    
    Features:
    1. Quantization of discrete-time input signals.
    2. Interactive specification by either:
       - Needed levels (L), computing bits b = ceil(log2(L)).
       - Available bits (b), computing levels L = 2^b.
    3. Live bi-directional synchronization between bits and levels.
    4. Comprehensive visualization of:
       - Quantized signal (staircase / discrete levels).
       - Quantization error signal e[n] with theoretical limits (+/- Delta / 2).
       - Overlaid comparison with original signal.
    5. Complete digital encoding display:
       - Sample-by-sample binary code word table.
       - Quantization intervals & codebook table.
       - Concatenated digital bitstream stream view with clipboard copy.
    6. Performance metrics: Delta, MSE, Max Error, and SQNR (dB).
    7. Flexible signal loading (files, presets, cross-task import) and saving.
    """

    def __init__(self, master: tk.Misc, app: object = None, **kwargs: object):
        super().__init__(master, **kwargs)
        self.app = app

        # State
        self.input_signal: Signal | None = None
        self.quant_result: QuantizationResult | None = None

        # Input mode & parameter variables
        self.param_mode = tk.StringVar(value="bits")  # "bits" or "levels"
        self.bits_var = tk.StringVar(value="3")
        self.levels_var = tk.StringVar(value="8")
        self.range_mode = tk.StringVar(value="auto")  # "auto" or "custom"
        self.custom_min_var = tk.StringVar(value="-1.0")
        self.custom_max_var = tk.StringVar(value="1.0")
        self.error_conv_var = tk.StringVar(value="quantized_minus_original")

        # Visualization variables
        self.plot_view = tk.StringVar(value="overlay")  # "overlay", "quantized", "error", "original"
        self.rep_mode = tk.StringVar(value="both")      # "discrete", "continuous", "both"

        self._updating_params: bool = False
        self._build_ui()
        self._load_default_sample()

    def _build_ui(self) -> None:
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=6, pady=6)

        # ---------------------------------------------------------------------
        # Left Sidebar: Signal input & Quantization Controls
        # ---------------------------------------------------------------------
        left_frame = sidebar_controls(body, 370, 10)

        scroll_content = left_frame

        # Section 1: Signal Source
        ttk.Label(scroll_content, text="SIGNAL SOURCE", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
        sig_box = ttk.LabelFrame(scroll_content, text=" Input Signal ", padding=8)
        sig_box.pack(fill="x", pady=(0, 8))

        btn_grid = ttk.Frame(sig_box)
        btn_grid.pack(fill="x", pady=(0, 4))
        ttk.Button(btn_grid, text="📂 Load .txt File", command=self.load_signal_file).grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        ttk.Button(btn_grid, text="📥 From Task 1", command=self.import_from_task1).grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        btn_grid.columnconfigure(0, weight=1)
        btn_grid.columnconfigure(1, weight=1)

        btn_grid2 = ttk.Frame(sig_box)
        btn_grid2.pack(fill="x", pady=(0, 4))
        ttk.Button(btn_grid2, text="📥 From Task 2", command=self.import_from_task2).grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        ttk.Button(btn_grid2, text="⚡ Load Signal1", command=self.load_preset_signal1).grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        btn_grid2.columnconfigure(0, weight=1)
        btn_grid2.columnconfigure(1, weight=1)

        # Signal Info Badge
        self.sig_info_label = ttk.Label(
            sig_box,
            text="Signal: None loaded",
            font=("Segoe UI", 9),
            foreground="#9aabb8",
            wraplength=330,
        )
        self.sig_info_label.pack(anchor="w", pady=(4, 0))

        # Section 2: Quantization Parameters
        ttk.Label(scroll_content, text="QUANTIZATION PARAMETERS", style="Section.TLabel").pack(anchor="w", pady=(4, 4))
        param_box = ttk.LabelFrame(scroll_content, text=" Levels & Bits Configuration ", padding=8)
        param_box.pack(fill="x", pady=(0, 8))

        # Mode selection
        f_mode = ttk.Frame(param_box)
        f_mode.pack(fill="x", pady=(0, 6))
        ttk.Label(f_mode, text="Specify By:", font=("Segoe UI", 9, "bold")).pack(side="left")
        ttk.Radiobutton(
            f_mode,
            text="Bits (b)",
            variable=self.param_mode,
            value="bits",
            command=self._on_param_mode_switch,
        ).pack(side="left", padx=(12, 6))
        ttk.Radiobutton(
            f_mode,
            text="Levels (L)",
            variable=self.param_mode,
            value="levels",
            command=self._on_param_mode_switch,
        ).pack(side="left", padx=6)

        # Number of Bits
        f_bits = ttk.Frame(param_box)
        f_bits.pack(fill="x", pady=2)
        ttk.Label(f_bits, text="Available Bits (b):", width=18, anchor="w").pack(side="left")
        self.bits_spin = ttk.Spinbox(
            f_bits,
            from_=1,
            to=16,
            textvariable=self.bits_var,
            width=8,
            command=self._on_bits_changed,
        )
        self.bits_spin.pack(side="left", padx=(0, 6))
        self.bits_spin.bind("<KeyRelease>", lambda e: self._on_bits_changed())
        ttk.Label(f_bits, text="bits", style="Hint.TLabel").pack(side="left")

        # Quick slider for bits
        self.bits_scale = ttk.Scale(
            param_box,
            from_=1,
            to=8,
            value=3,
            command=self._on_bits_scale,
        )
        self.bits_scale.pack(fill="x", pady=(2, 6))

        # Number of Levels
        f_lvl = ttk.Frame(param_box)
        f_lvl.pack(fill="x", pady=2)
        ttk.Label(f_lvl, text="Needed Levels (L):", width=18, anchor="w").pack(side="left")
        self.levels_spin = ttk.Spinbox(
            f_lvl,
            from_=2,
            to=65536,
            textvariable=self.levels_var,
            width=8,
            command=self._on_levels_changed,
        )
        self.levels_spin.pack(side="left", padx=(0, 6))
        self.levels_spin.bind("<KeyRelease>", lambda e: self._on_levels_changed())
        ttk.Label(f_lvl, text="levels", style="Hint.TLabel").pack(side="left")

        # Synchronization note
        self.sync_hint = ttk.Label(
            param_box,
            text="💡 Specifying bits automatically computes L = 2^b.",
            style="Hint.TLabel",
            wraplength=330,
        )
        self.sync_hint.pack(anchor="w", pady=(4, 6))

        # Dynamic Range Options
        f_rng = ttk.Frame(param_box)
        f_rng.pack(fill="x", pady=(4, 2))
        ttk.Label(f_rng, text="Dynamic Range:", font=("Segoe UI", 9, "bold")).pack(side="left")
        ttk.Radiobutton(
            f_rng,
            text="Auto [min, max]",
            variable=self.range_mode,
            value="auto",
            command=self._toggle_custom_range,
        ).pack(side="left", padx=(10, 4))
        ttk.Radiobutton(
            f_rng,
            text="Custom",
            variable=self.range_mode,
            value="custom",
            command=self._toggle_custom_range,
        ).pack(side="left", padx=4)

        self.custom_range_frame = ttk.Frame(param_box)
        f_c1 = ttk.Frame(self.custom_range_frame)
        f_c1.pack(fill="x", pady=2)
        ttk.Label(f_c1, text="Min Amp:", width=10, anchor="w").pack(side="left")
        ttk.Entry(f_c1, textvariable=self.custom_min_var, width=9).pack(side="left", padx=4)
        ttk.Label(f_c1, text="Max Amp:", width=10, anchor="w").pack(side="left", padx=(8, 0))
        ttk.Entry(f_c1, textvariable=self.custom_max_var, width=9).pack(side="left", padx=4)

        # Error convention toggle
        f_err_conv = ttk.Frame(param_box)
        f_err_conv.pack(fill="x", pady=(6, 2))
        ttk.Label(f_err_conv, text="Error Formula:", width=14, anchor="w").pack(side="left")
        cb_err = ttk.Combobox(
            f_err_conv,
            textvariable=self.error_conv_var,
            values=["quantized_minus_original", "original_minus_quantized"],
            state="readonly",
            width=22,
        )
        cb_err.pack(side="left")
        cb_err.bind("<<ComboboxSelected>>", lambda e: self.run_quantization())

        # Big Quantize Button
        ttk.Button(
            scroll_content,
            text="⚡ Quantize Signal & Encode",
            command=self.run_quantization,
            style="TButton",
        ).pack(fill="x", pady=(6, 10))

        # Section 3: Performance & Analytics Card
        ttk.Label(scroll_content, text="QUANTIZATION ANALYTICS", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
        self.metrics_box = ttk.LabelFrame(scroll_content, text=" Metrics & Fidelity ", padding=8)
        self.metrics_box.pack(fill="x", pady=(0, 8))

        self.metrics_labels: dict[str, ttk.Label] = {}
        metric_keys = [
            ("Levels & Bits", "levels_bits", "L = 8 levels  (b = 3 bits)"),
            ("Step Size (Δ)", "delta", "Δ = 0.0000"),
            ("Max Quant Error", "max_err", "0.0000 (Bound: ± Δ/2)"),
            ("Mean Squared Error", "mse", "0.0000"),
            ("Calculated SQNR", "sqnr", "0.00 dB"),
            ("Theoretical SQNR", "theo_sqnr", "19.82 dB"),
        ]
        for row_idx, (title, key, def_val) in enumerate(metric_keys):
            f_m = ttk.Frame(self.metrics_box)
            f_m.pack(fill="x", pady=1)
            ttk.Label(f_m, text=f"{title}:", width=18, anchor="w", font=("Segoe UI", 9)).pack(side="left")
            lbl_val = ttk.Label(f_m, text=def_val, font=("Segoe UI", 9, "bold"), foreground="#38bdf8")
            lbl_val.pack(side="right")
            self.metrics_labels[key] = lbl_val

        # Section 4: Export & Actions
        ttk.Label(scroll_content, text="EXPORT & TOOLS", style="Section.TLabel").pack(anchor="w", pady=(0, 4))
        exp_box = ttk.LabelFrame(scroll_content, text=" Save & Share ", padding=8)
        exp_box.pack(fill="x", pady=(0, 8))

        f_exp1 = ttk.Frame(exp_box)
        f_exp1.pack(fill="x", pady=2)
        ttk.Button(f_exp1, text="💾 Save Quantized", command=self.save_quantized_signal).grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        ttk.Button(f_exp1, text="💾 Save Error", command=self.save_error_signal).grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        f_exp1.columnconfigure(0, weight=1)
        f_exp1.columnconfigure(1, weight=1)

        f_exp2 = ttk.Frame(exp_box)
        f_exp2.pack(fill="x", pady=2)
        ttk.Button(f_exp2, text="📄 Export Table / CSV", command=self.export_table).grid(row=0, column=0, sticky="ew", padx=2, pady=2)
        ttk.Button(f_exp2, text="📋 Copy Bitstream", command=self.copy_bitstream).grid(row=0, column=1, sticky="ew", padx=2, pady=2)
        f_exp2.columnconfigure(0, weight=1)
        f_exp2.columnconfigure(1, weight=1)

        # ---------------------------------------------------------------------
        # Right Visualization Area
        # ---------------------------------------------------------------------
        display = ttk.Frame(body)
        display.pack(side="left", fill="both", expand=True)

        # Header controls
        disp_header = ttk.Frame(display)
        disp_header.pack(fill="x", pady=(0, 6))

        self.plot_title_label = ttk.Label(
            disp_header,
            text="Quantization & Encoding Plot",
            font=("Segoe UI", 12, "bold"),
            foreground="#ffffff",
        )
        self.plot_title_label.pack(side="left")

        controls_right = ttk.Frame(disp_header)
        controls_right.pack(side="right")

        # View Selector
        ttk.Label(controls_right, text="View:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 4))
        cb_view = ttk.Combobox(
            controls_right,
            textvariable=self.plot_view,
            values=[
                "Overlaid (Original vs Quantized)",
                "Quantized Signal (x_q[n])",
                "Quantization Error (e[n])",
                "Original Signal (x[n])",
            ],
            state="readonly",
            width=25,
        )
        cb_view.pack(side="left", padx=(0, 10))
        cb_view.current(0)
        cb_view.bind("<<ComboboxSelected>>", lambda e: self._on_view_changed())

        # Representation mode
        ttk.Radiobutton(controls_right, text="Stem", variable=self.rep_mode, value="discrete", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Line", variable=self.rep_mode, value="continuous", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Both", variable=self.rep_mode, value="both", command=self._update_plot_mode).pack(side="left", padx=2)

        # Signal Plot Canvas
        self.plot = SignalPlot(display)
        self.plot.pack(fill="both", expand=True, pady=(0, 6))

        # Bottom Data View Notebook
        self.data_notebook = ttk.Notebook(display)
        self.data_notebook.pack(fill="both", expand=False)
        self.data_notebook.configure(height=180)

        # Tab A: Samples & Encoded Signal Table
        tab_samples = ttk.Frame(self.data_notebook)
        self.data_notebook.add(tab_samples, text="  Quantized Samples & Encoded Table  ")
        self._build_samples_table(tab_samples)

        # Tab B: Quantization Intervals & Codebook
        tab_intervals = ttk.Frame(self.data_notebook)
        self.data_notebook.add(tab_intervals, text="  Intervals & Codebook  ")
        self._build_intervals_table(tab_intervals)

        # Tab C: Concatenated Bitstream Viewer
        tab_bitstream = ttk.Frame(self.data_notebook)
        self.data_notebook.add(tab_bitstream, text="  Encoded Digital Bitstream  ")
        self._build_bitstream_view(tab_bitstream)

    def _build_samples_table(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=4, pady=4)

        cols = ("sample_num", "n", "orig", "quant", "err", "interval", "code")
        self.samples_tree = ttk.Treeview(frame, columns=cols, show="headings", height=5)
        self.samples_tree.heading("sample_num", text="#")
        self.samples_tree.heading("n", text="Index (n)")
        self.samples_tree.heading("orig", text="Original x[n]")
        self.samples_tree.heading("quant", text="Quantized x_q[n]")
        self.samples_tree.heading("err", text="Error e[n]")
        self.samples_tree.heading("interval", text="Interval (k)")
        self.samples_tree.heading("code", text="Encoded Binary")

        self.samples_tree.column("sample_num", width=45, anchor="center")
        self.samples_tree.column("n", width=80, anchor="center")
        self.samples_tree.column("orig", width=120, anchor="center")
        self.samples_tree.column("quant", width=130, anchor="center")
        self.samples_tree.column("err", width=120, anchor="center")
        self.samples_tree.column("interval", width=95, anchor="center")
        self.samples_tree.column("code", width=120, anchor="center")

        sb = ttk.Scrollbar(frame, orient="vertical", command=self.samples_tree.yview)
        self.samples_tree.configure(yscrollcommand=sb.set)
        self.samples_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _build_intervals_table(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=4, pady=4)

        cols = ("interval", "range", "midpoint", "code", "count")
        self.intervals_tree = ttk.Treeview(frame, columns=cols, show="headings", height=5)
        self.intervals_tree.heading("interval", text="Interval (k)")
        self.intervals_tree.heading("range", text="Range [Lower .. Upper]")
        self.intervals_tree.heading("midpoint", text="Midpoint Level (x_q)")
        self.intervals_tree.heading("code", text="Binary Code Word")
        self.intervals_tree.heading("count", text="Sample Count")

        self.intervals_tree.column("interval", width=90, anchor="center")
        self.intervals_tree.column("range", width=180, anchor="center")
        self.intervals_tree.column("midpoint", width=150, anchor="center")
        self.intervals_tree.column("code", width=130, anchor="center")
        self.intervals_tree.column("count", width=100, anchor="center")

        sb = ttk.Scrollbar(frame, orient="vertical", command=self.intervals_tree.yview)
        self.intervals_tree.configure(yscrollcommand=sb.set)
        self.intervals_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _build_bitstream_view(self, parent: ttk.Frame) -> None:
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=4, pady=4)

        top_f = ttk.Frame(frame)
        top_f.pack(fill="x", pady=(0, 4))
        self.bitstream_stat_lbl = ttk.Label(
            top_f,
            text="Total Bits: 0 bits (0 words)",
            font=("Segoe UI", 9, "bold"),
            foreground="#38bdf8",
        )
        self.bitstream_stat_lbl.pack(side="left")
        ttk.Button(top_f, text="📋 Copy Bitstream", command=self.copy_bitstream).pack(side="right")

        self.bitstream_text = tk.Text(
            frame,
            height=4,
            background="#101820",
            foreground="#38bdf8",
            insertbackground="#ffffff",
            font=("Consolas", 10),
            wrap="char",
            borderwidth=1,
            relief="solid",
        )
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.bitstream_text.yview)
        self.bitstream_text.configure(yscrollcommand=sb.set)
        self.bitstream_text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    # -------------------------------------------------------------------------
    # Parameter Synchronization
    # -------------------------------------------------------------------------
    def _on_param_mode_switch(self) -> None:
        mode = self.param_mode.get()
        if mode == "bits":
            self.sync_hint.configure(text="💡 Specifying bits automatically computes L = 2^b.")
        else:
            self.sync_hint.configure(text="💡 Specifying levels automatically computes b = ceil(log2(L)).")

    def _on_bits_changed(self) -> None:
        if self._updating_params:
            return
        try:
            val = int(self.bits_var.get())
            if val >= 1:
                self._updating_params = True
                calc_l = 2 ** val
                self.levels_var.set(str(calc_l))
                if val <= 8:
                    self.bits_scale.set(val)
                self._updating_params = False
                self._update_preview_metrics()
        except ValueError:
            pass

    def _on_bits_scale(self, val_str: str) -> None:
        if self._updating_params:
            return
        b = int(round(float(val_str)))
        self._updating_params = True
        self.bits_var.set(str(b))
        self.levels_var.set(str(2 ** b))
        self._updating_params = False
        self._update_preview_metrics()

    def _on_levels_changed(self) -> None:
        if self._updating_params:
            return
        try:
            val = int(self.levels_var.get())
            if val >= 2:
                self._updating_params = True
                calc_b = max(1, math.ceil(math.log2(val)))
                self.bits_var.set(str(calc_b))
                if calc_b <= 8:
                    self.bits_scale.set(calc_b)
                self._updating_params = False
                self._update_preview_metrics()
        except ValueError:
            pass

    def _toggle_custom_range(self) -> None:
        if self.range_mode.get() == "custom":
            self.custom_range_frame.pack(fill="x", pady=2)
        else:
            self.custom_range_frame.pack_forget()

    def _update_preview_metrics(self) -> None:
        """Update preliminary metrics display before full execution."""
        try:
            l = int(self.levels_var.get())
            b = int(self.bits_var.get())
            self.metrics_labels["levels_bits"].configure(text=f"L = {l} levels  (b = {b} bits)")
            theo_sqnr = 6.02 * b + 1.76
            self.metrics_labels["theo_sqnr"].configure(text=f"{theo_sqnr:.2f} dB")
        except Exception:
            pass

    # -------------------------------------------------------------------------
    # Signal Loading & Presets
    # -------------------------------------------------------------------------
    def set_signal(self, signal: Signal) -> None:
        self.input_signal = signal
        min_s = min(signal.samples) if signal.samples else 0.0
        max_s = max(signal.samples) if signal.samples else 0.0
        self.sig_info_label.configure(
            text=f"Signal: {signal.name}\n"
                 f"Samples: {len(signal.indices)}  |  Range: [{min_s:.4g} .. {max_s:.4g}]"
        )
        self.custom_min_var.set(f"{min_s:.4g}")
        self.custom_max_var.set(f"{max_s:.4g}")
        self.run_quantization()

    def _load_default_sample(self) -> None:
        # Check if Signal1 fixture exists
        test_dir = Path(__file__).resolve().parent.parent / "test_1" / "Signal1.txt"
        if test_dir.exists():
            try:
                sig = read_signal(test_dir)
                self.set_signal(sig)
                return
            except Exception:
                pass

        # Fallback to a synthetic sample
        sig = generate_sinusoidal(wave_type="sine", amplitude=2.0, analog_freq=2.0, sampling_freq=16.0, duration=1.0)
        self.set_signal(sig)

    def load_signal_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Load Signal for Quantization",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            sig = read_signal(path)
            self.set_signal(sig)
            if self.app and hasattr(self.app, "set_status"):
                self.app.set_status(f"Task 3: Loaded '{Path(path).name}' ({len(sig.indices)} samples).")
        except Exception as err:
            messagebox.showerror("File Error", f"Failed to load signal:\n{err}")

    def import_from_task1(self) -> None:
        if self.app and hasattr(self.app, "active_signal") and self.app.active_signal:
            self.set_signal(self.app.active_signal)
            if hasattr(self.app, "set_status"):
                self.app.set_status(f"Task 3: Imported active signal '{self.app.active_signal.name}' from Task 1.")
        else:
            messagebox.showinfo("No Signal", "No active signal found in Task 1. Please load or generate a signal first.")

    def import_from_task2(self) -> None:
        if self.app and hasattr(self.app, "task2"):
            t2 = self.app.task2
            sig = t2.signal1 or t2.signal2
            if sig:
                self.set_signal(sig)
                if hasattr(self.app, "set_status"):
                    self.app.set_status(f"Task 3: Imported '{sig.name}' from Task 2.")
                return
        messagebox.showinfo("No Signal", "No signal found in Task 2. Please generate a waveform in Task 2 first.")

    def load_preset_signal1(self) -> None:
        fixtures = [
            Path(__file__).resolve().parent.parent / "test_1" / "Signal1.txt",
            Path(__file__).resolve().parent.parent / "Lab1" / "Task 1 testcases and testing functions" / "Signal1.txt",
        ]
        for p in fixtures:
            if p.exists():
                try:
                    sig = read_signal(p)
                    self.set_signal(sig)
                    return
                except Exception:
                    pass
        messagebox.showwarning("Preset Missing", "Could not locate Signal1.txt in project directory.")

    # -------------------------------------------------------------------------
    # Quantization Execution & Display
    # -------------------------------------------------------------------------
    def run_quantization(self) -> None:
        if not self.input_signal or not self.input_signal.indices:
            messagebox.showwarning("No Signal", "Please load or select an input signal first.")
            return

        try:
            mode = self.param_mode.get()
            b = int(self.bits_var.get()) if mode == "bits" else None
            l = int(self.levels_var.get()) if mode == "levels" else None

            # Handle custom range if checked
            custom_min = None
            custom_max = None
            if self.range_mode.get() == "custom":
                custom_min = float(self.custom_min_var.get())
                custom_max = float(self.custom_max_var.get())

            conv = self.error_conv_var.get()
            self.quant_result = quantize_signal(
                signal=self.input_signal,
                levels=l,
                bits=b,
                min_val=custom_min,
                max_val=custom_max,
                error_convention=conv,
            )

            # Update metrics
            res = self.quant_result
            self.metrics_labels["levels_bits"].configure(text=f"L = {res.levels} levels  (b = {res.bits} bits)")
            self.metrics_labels["delta"].configure(text=f"Δ = {res.delta:.4f}")
            self.metrics_labels["max_err"].configure(text=f"{res.max_error:.4f}  (Bound: ± {res.delta / 2.0:.4f})")
            self.metrics_labels["mse"].configure(text=f"{res.mse:.6f}")
            sqnr_txt = f"{res.sqnr_db:.2f} dB" if res.sqnr_db is not None else "N/A"
            self.metrics_labels["sqnr"].configure(text=sqnr_txt)
            theo_sqnr = 6.02 * res.bits + 1.76
            self.metrics_labels["theo_sqnr"].configure(text=f"{theo_sqnr:.2f} dB")

            # Update tables
            self._update_samples_table()
            self._update_intervals_table()
            self._update_bitstream_view()

            # Redraw plot
            self._render_plot()

            if self.app and hasattr(self.app, "set_status"):
                try:
                    self.app.set_status(
                        f"Task 3: Quantized with L={res.levels} levels ({res.bits} bits). "
                        f"Delta: {res.delta:.4g}, MSE: {res.mse:.4g}, SQNR: {sqnr_txt}."
                    )
                except Exception:
                    pass

        except Exception as err:
            messagebox.showerror("Quantization Error", f"Failed to quantize signal:\n{err}")

    def _render_plot(self) -> None:
        if not self.quant_result:
            return

        view = self.plot_view.get().lower()
        res = self.quant_result
        mode = self.rep_mode.get()

        if "overlaid" in view or "overlay" in view:
            self.plot_title_label.configure(text=f"Original vs Quantized (L={res.levels}, b={res.bits})")
            self.plot.show_dual(
                res.original_signal,
                res.quantized_signal,
                mode=mode,
                color1="#38bdf8",  # Sky Cyan
                color2="#34d399",  # Emerald Green
                label1="Original x[n]",
                label2=f"Quantized x_q[n] (L={res.levels})",
            )
        elif "quantized" in view:
            self.plot_title_label.configure(text=f"Quantized Signal x_q[n] (L={res.levels} levels, b={res.bits} bits)")
            self.plot.show_signal(
                res.quantized_signal,
                mode=mode,
                color="#34d399",
                label="Quantized x_q[n]",
            )
        elif "error" in view:
            conv_str = "x_q[n] - x[n]" if res.error_convention == "quantized_minus_original" else "x[n] - x_q[n]"
            self.plot_title_label.configure(text=f"Quantization Error e[n] = {conv_str} (Bound: ± {res.delta/2:.4g})")
            self.plot.show_signal(
                res.error_signal,
                mode=mode,
                color="#f43f5e",  # Rose Red
                label="Quant Error e[n]",
            )
        elif "original" in view:
            self.plot_title_label.configure(text=f"Original Input Signal: {res.original_signal.name}")
            self.plot.show_signal(
                res.original_signal,
                mode=mode,
                color="#38bdf8",
                label="Original x[n]",
            )

    def _on_view_changed(self) -> None:
        self._render_plot()

    def _update_plot_mode(self) -> None:
        self.plot.set_mode(self.rep_mode.get())

    def _update_samples_table(self) -> None:
        self.samples_tree.delete(*self.samples_tree.get_children())
        if not self.quant_result:
            return
        for row in self.quant_result.get_sample_details():
            self.samples_tree.insert(
                "",
                "end",
                values=(
                    row["sample_num"] + 1,
                    row["n"],
                    f"{row['original']:.4f}",
                    f"{row['quantized']:.4f}",
                    f"{row['error']:.4f}",
                    row["interval"],
                    row["encoded"],
                ),
            )

    def _update_intervals_table(self) -> None:
        self.intervals_tree.delete(*self.intervals_tree.get_children())
        if not self.quant_result:
            return
        for itv in self.quant_result.intervals:
            self.intervals_tree.insert(
                "",
                "end",
                values=(
                    itv.index,
                    f"[{itv.start:7.4f} .. {itv.end:7.4f}]",
                    f"{itv.midpoint:.4f}",
                    itv.binary_code,
                    itv.sample_count,
                ),
            )

    def _update_bitstream_view(self) -> None:
        self.bitstream_text.delete("1.0", "end")
        if not self.quant_result:
            return
        res = self.quant_result
        self.bitstream_stat_lbl.configure(
            text=f"Total Digital Stream: {res.total_bits} bits  ({len(res.encoded_signal)} code words × {res.bits} bits/sample)"
        )
        self.bitstream_text.insert("1.0", res.formatted_bitstream)

    # -------------------------------------------------------------------------
    # Saving & Export Actions
    # -------------------------------------------------------------------------
    def save_quantized_signal(self) -> None:
        if not self.quant_result:
            messagebox.showinfo("No Result", "No quantized signal to save. Please run quantization first.")
            return

        path = filedialog.asksaveasfilename(
            title="Save Quantized Signal",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            write_signal(path, self.quant_result.quantized_signal, header_format="course")
            messagebox.showinfo("Saved", f"Quantized signal saved successfully to:\n{Path(path).name}")
        except Exception as err:
            messagebox.showerror("Save Error", f"Could not save quantized signal:\n{err}")

    def save_error_signal(self) -> None:
        if not self.quant_result:
            messagebox.showinfo("No Result", "No error signal to save. Please run quantization first.")
            return

        path = filedialog.asksaveasfilename(
            title="Save Quantization Error Signal",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            write_signal(path, self.quant_result.error_signal, header_format="course")
            messagebox.showinfo("Saved", f"Quantization error signal saved successfully to:\n{Path(path).name}")
        except Exception as err:
            messagebox.showerror("Save Error", f"Could not save error signal:\n{err}")

    def export_table(self) -> None:
        if not self.quant_result:
            messagebox.showinfo("No Result", "No quantization data to export.")
            return

        path = filedialog.asksaveasfilename(
            title="Export Quantization Results Table",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("Text report", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            p = Path(path)
            if p.suffix.lower() == ".txt":
                p.write_text(self.quant_result.export_text_report(), encoding="utf-8")
            else:
                save_quantization_table(path, self.quant_result)
            messagebox.showinfo("Export Successful", f"Quantization results exported to:\n{p.name}")
        except Exception as err:
            messagebox.showerror("Export Error", f"Could not export table:\n{err}")

    def copy_bitstream(self) -> None:
        if not self.quant_result:
            messagebox.showinfo("No Result", "No encoded bitstream available.")
            return
        self.clipboard_clear()
        self.clipboard_append(self.quant_result.bitstream)
        messagebox.showinfo(
            "Copied",
            f"Copied encoded bitstream ({self.quant_result.total_bits} bits) to clipboard!",
        )


__all__ = ["Task3Panel"]
