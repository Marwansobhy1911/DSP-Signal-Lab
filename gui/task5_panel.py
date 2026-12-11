"""Task 5 Panel: Smoothing (Moving Average), Sharpening (Derivatives), Convolution & Verification."""

from __future__ import annotations

from .sidebar import sidebar_controls

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from core.signal_io import Signal, read_signal, write_signal
from core.task5_operations import (
    CompareSignals,
    compare_signals_detailed,
    convolve_signals,
    first_derivative,
    moving_average,
    second_derivative,
)
from .plot import SignalPlot


class Task5Panel(ttk.Frame):
    """Panel implementing all Task 5 requirements.

    Features:
    1. Moving Average smoothing y[n] with user-specified window size M.
    2. Signal Sharpening:
       - First Derivative: Y(n) = x(n) - x(n-1)
       - Second Derivative: Y(n) = x(n+1) - 2*x(n) + x(n-1)
    3. Discrete-time Convolution of two signals x[n] * h[n].
    4. Interactive output visualization (Stem / Line / Both, Output / Overlay / Inputs).
    5. Verification suite and ad-hoc comparison using CompareSignals.
    """

    def __init__(self, master: tk.Misc, app: object = None, **kwargs: object):
        super().__init__(master, **kwargs)
        self.app = app

        # Signals state
        self.signal1: Signal | None = None
        self.signal2: Signal | None = None
        self.output_signal: Signal | None = None
        self.last_deriv1: Signal | None = None
        self.last_deriv2: Signal | None = None

        # Control variables
        self.window_size_var = tk.StringVar(value="3")
        self.plot_view = tk.StringVar(value="Output Signal (y[n])")
        self.rep_mode = tk.StringVar(value="discrete")

        self._build_ui()
        self._load_default_signals()

    def _build_ui(self) -> None:
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=6, pady=6)

        # ---------------------------------------------------------------------
        # Left Sidebar: Inputs, Task 5 Operations & Verification
        # ---------------------------------------------------------------------
        left_frame = sidebar_controls(body, 380, 12)

        # Section 1: Input Signals
        ttk.Label(left_frame, text="INPUT SIGNALS", style="Section.TLabel").pack(anchor="w", pady=(0, 3))
        sig_box = ttk.LabelFrame(left_frame, text=" Signal Sources ", padding=7)
        sig_box.pack(fill="x", pady=(0, 6))

        # Signal 1 row
        self.sig1_label = ttk.Label(
            sig_box,
            text="Signal 1 (x[n]): None",
            foreground="#38bdf8",
            font=("Segoe UI", 9, "bold"),
            wraplength=345,
        )
        self.sig1_label.pack(anchor="w")
        f_s1 = ttk.Frame(sig_box)
        f_s1.pack(fill="x", pady=(2, 5))
        ttk.Button(f_s1, text="📂 Load Sig 1", command=lambda: self.load_signal_file(1)).pack(side="left", fill="x", expand=True, padx=(0, 2))
        if self.app and hasattr(self.app, "task1"):
            ttk.Button(f_s1, text="📥 Task 1", command=lambda: self.import_from_task1(1)).pack(side="left", fill="x", expand=True, padx=2)
        if self.app and hasattr(self.app, "task2"):
            ttk.Button(f_s1, text="📥 Task 2", command=lambda: self.import_from_task2(1)).pack(side="left", fill="x", expand=True, padx=(2, 0))

        # Signal 2 row
        self.sig2_label = ttk.Label(
            sig_box,
            text="Signal 2 (h[n]): None",
            foreground="#fbbf24",
            font=("Segoe UI", 9, "bold"),
            wraplength=345,
        )
        self.sig2_label.pack(anchor="w")
        f_s2 = ttk.Frame(sig_box)
        f_s2.pack(fill="x", pady=(2, 5))
        ttk.Button(f_s2, text="📂 Load Sig 2", command=lambda: self.load_signal_file(2)).pack(side="left", fill="x", expand=True, padx=(0, 2))
        if self.app and hasattr(self.app, "task1"):
            ttk.Button(f_s2, text="📥 Task 1", command=lambda: self.import_from_task1(2)).pack(side="left", fill="x", expand=True, padx=2)
        if self.app and hasattr(self.app, "task2"):
            ttk.Button(f_s2, text="📥 Task 2", command=lambda: self.import_from_task2(2)).pack(side="left", fill="x", expand=True, padx=(2, 0))

        # Quick Test Fixture Presets
        f_pre = ttk.Frame(sig_box)
        f_pre.pack(fill="x", pady=(2, 0))
        ttk.Label(f_pre, text="Presets:", style="Hint.TLabel").pack(side="left", padx=(0, 4))
        ttk.Button(f_pre, text="MovingAvg", command=lambda: self.load_fixture_preset("moving_avg")).pack(side="left", fill="x", expand=True, padx=1)
        ttk.Button(f_pre, text="Derivative", command=lambda: self.load_fixture_preset("derivative")).pack(side="left", fill="x", expand=True, padx=1)
        ttk.Button(f_pre, text="Conv Pair", command=lambda: self.load_fixture_preset("convolution")).pack(side="left", fill="x", expand=True, padx=1)

        # Section 2: Moving Average (Smoothing)
        ttk.Label(left_frame, text="1) SMOOTHING (MOVING AVERAGE)", style="Section.TLabel").pack(anchor="w", pady=(2, 3))
        ma_box = ttk.LabelFrame(left_frame, text=" Window Averaging Filter ", padding=7)
        ma_box.pack(fill="x", pady=(0, 6))

        f_ma = ttk.Frame(ma_box)
        f_ma.pack(fill="x")
        ttk.Label(f_ma, text="Window Size (M):").pack(side="left")
        self.window_spin = ttk.Spinbox(
            f_ma,
            from_=1,
            to=10000,
            textvariable=self.window_size_var,
            width=7,
        )
        self.window_spin.pack(side="left", padx=6)
        ttk.Button(f_ma, text="Compute Moving Avg", command=self.run_moving_average).pack(side="right", fill="x", expand=True)

        # Section 3: Sharpening (Derivatives)
        ttk.Label(left_frame, text="2) SHARPENING SIGNALS", style="Section.TLabel").pack(anchor="w", pady=(2, 3))
        deriv_box = ttk.LabelFrame(left_frame, text=" Finite Difference Derivatives ", padding=7)
        deriv_box.pack(fill="x", pady=(0, 6))

        ttk.Button(
            deriv_box,
            text="1st Derivative:  Y(n) = x(n) − x(n−1)",
            command=self.run_first_derivative,
        ).pack(fill="x", pady=(0, 4))
        ttk.Button(
            deriv_box,
            text="2nd Derivative:  Y(n) = x(n+1) − 2x(n) + x(n−1)",
            command=self.run_second_derivative,
        ).pack(fill="x", pady=(0, 4))
        ttk.Button(
            deriv_box,
            text="Compute & Compare Both Derivatives",
            command=self.run_both_derivatives,
        ).pack(fill="x")

        # Section 4: Convolution
        ttk.Label(left_frame, text="3) CONVOLUTION", style="Section.TLabel").pack(anchor="w", pady=(2, 3))
        conv_box = ttk.LabelFrame(left_frame, text=" Linear Convolution (Signal 1 * Signal 2) ", padding=7)
        conv_box.pack(fill="x", pady=(0, 6))

        ttk.Button(
            conv_box,
            text="⚡ Convolve Two Signals  y[n] = x[n] * h[n]",
            command=self.run_convolution,
        ).pack(fill="x")

        # Section 5: Output & Verification
        ttk.Label(left_frame, text="OUTPUT & VERIFICATION", style="Section.TLabel").pack(anchor="w", pady=(2, 3))
        tools_box = ttk.LabelFrame(left_frame, text=" Save & CompareSignals ", padding=7)
        tools_box.pack(fill="x", pady=(0, 4))

        f_tools = ttk.Frame(tools_box)
        f_tools.pack(fill="x", pady=(0, 4))
        ttk.Button(f_tools, text="💾 Save Output (.txt)", command=self.save_output_signal).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ttk.Button(f_tools, text="🔍 Compare vs File", command=self.compare_output_dialog).pack(side="right", fill="x", expand=True, padx=(3, 0))

        ttk.Button(
            tools_box,
            text="🧪 Run Task 5 Verification Tests (CompareSignals)",
            command=self.run_tests_dialog,
        ).pack(fill="x")

        # ---------------------------------------------------------------------
        # Right Area: Plot & Samples Inspection Table
        # ---------------------------------------------------------------------
        display = ttk.Frame(body)
        display.pack(side="left", fill="both", expand=True)

        disp_header = ttk.Frame(display)
        disp_header.pack(fill="x", pady=(0, 6))

        self.plot_title_label = ttk.Label(
            disp_header,
            text="Task 5 Output Signal Plot",
            font=("Segoe UI", 12, "bold"),
            foreground="#ffffff",
        )
        self.plot_title_label.pack(side="left")

        controls_right = ttk.Frame(disp_header)
        controls_right.pack(side="right")

        ttk.Label(controls_right, text="View:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 4))
        self.view_combo = ttk.Combobox(
            controls_right,
            textvariable=self.plot_view,
            values=[
                "Output Signal (y[n])",
                "Overlay (Input x[n] vs Output y[n])",
                "Dual Derivatives (1st vs 2nd)",
                "Input Signal 1 (x[n])",
                "Input Signal 2 (h[n])",
            ],
            state="readonly",
            width=27,
        )
        self.view_combo.pack(side="left", padx=(0, 8))
        self.view_combo.bind("<<ComboboxSelected>>", lambda _e: self._render_plot())

        ttk.Radiobutton(controls_right, text="Stem", variable=self.rep_mode, value="discrete", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Line", variable=self.rep_mode, value="continuous", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Both", variable=self.rep_mode, value="both", command=self._update_plot_mode).pack(side="left", padx=2)

        # Canvas Plot
        self.plot = SignalPlot(display)
        self.plot.pack(fill="both", expand=True, pady=(0, 6))

        # Summary bar above table
        self.output_summary_label = ttk.Label(
            display,
            text="No output computed yet. Choose an operation on the left.",
            style="Hint.TLabel",
        )
        self.output_summary_label.pack(anchor="w", pady=(0, 4))

        # Samples inspection table
        table_frame = ttk.Frame(display)
        table_frame.pack(fill="x")
        cols = ("pos", "n", "sig1", "sig2", "output")
        self.samples_tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=6)
        self.samples_tree.heading("pos", text="#")
        self.samples_tree.heading("n", text="Index (n)")
        self.samples_tree.heading("sig1", text="Signal 1 x[n]")
        self.samples_tree.heading("sig2", text="Signal 2 h[n]")
        self.samples_tree.heading("output", text="Output y[n]")

        self.samples_tree.column("pos", width=50, anchor="center")
        self.samples_tree.column("n", width=90, anchor="center")
        self.samples_tree.column("sig1", width=130, anchor="center")
        self.samples_tree.column("sig2", width=130, anchor="center")
        self.samples_tree.column("output", width=150, anchor="center")

        sb = ttk.Scrollbar(table_frame, orient="vertical", command=self.samples_tree.yview)
        self.samples_tree.configure(yscrollcommand=sb.set)
        self.samples_tree.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")

    # -------------------------------------------------------------------------
    # Signal Loading & Helpers
    # -------------------------------------------------------------------------
    @staticmethod
    def _testcases_dir() -> Path:
        return Path(__file__).resolve().parent.parent / "task5" / "testcases"

    def _set_status(self, message: str) -> None:
        if self.app and hasattr(self.app, "set_status"):
            try:
                self.app.set_status(message)
            except Exception:
                pass

    def set_signal(self, channel: int, signal: Signal) -> None:
        rng = f"[{signal.indices[0]}..{signal.indices[-1]}]" if signal.indices else "empty"
        text = f"Signal {channel}: {signal.name} (N={len(signal.indices)}, {rng})"
        if channel == 1:
            self.signal1 = signal
            self.sig1_label.configure(text=text)
        else:
            self.signal2 = signal
            self.sig2_label.configure(text=text)
        self._refresh_table()

    def _load_default_signals(self) -> None:
        tc_dir = self._testcases_dir()
        ma_path = tc_dir / "Moving Average testcases" / "MovingAvg_input.txt"
        conv2_path = tc_dir / "Convolution testcases" / "Signal 2.txt"
        if ma_path.exists():
            try:
                self.set_signal(1, read_signal(ma_path))
            except Exception:
                pass
        if conv2_path.exists():
            try:
                self.set_signal(2, read_signal(conv2_path))
            except Exception:
                pass
        if self.signal1 is not None:
            self.plot_view.set("Input Signal 1 (x[n])")
            self._render_plot()

    def load_fixture_preset(self, preset: str) -> None:
        tc_dir = self._testcases_dir()
        try:
            if preset == "moving_avg":
                sig = read_signal(tc_dir / "Moving Average testcases" / "MovingAvg_input.txt")
                self.set_signal(1, sig)
                self.plot_view.set("Input Signal 1 (x[n])")
                self._render_plot()
                self._set_status("Task 5: Loaded MovingAvg_input.txt into Signal 1.")
            elif preset == "derivative":
                sig = read_signal(tc_dir / "Derivative testcases" / "Derivative_input.txt")
                self.set_signal(1, sig)
                self.plot_view.set("Input Signal 1 (x[n])")
                self._render_plot()
                self._set_status("Task 5: Loaded Derivative_input.txt into Signal 1.")
            elif preset == "convolution":
                s1 = read_signal(tc_dir / "Convolution testcases" / "Signal 1.txt")
                s2 = read_signal(tc_dir / "Convolution testcases" / "Signal 2.txt")
                self.set_signal(1, s1)
                self.set_signal(2, s2)
                self.plot_view.set("Input Signal 1 (x[n])")
                self._render_plot()
                self._set_status("Task 5: Loaded Convolution Signal 1 & Signal 2.")
        except Exception as err:
            messagebox.showerror("Preset Error", f"Could not load Task 5 preset:\n{err}")

    def load_signal_file(self, channel: int) -> None:
        path = filedialog.askopenfilename(
            title=f"Load Signal {channel} (.txt)",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            sig = read_signal(path)
            self.set_signal(channel, sig)
            self.plot_view.set("Input Signal 1 (x[n])" if channel == 1 else "Input Signal 2 (h[n])")
            self._render_plot()
            self._set_status(f"Task 5: Loaded '{sig.name}' into Signal {channel} ({len(sig.indices)} samples).")
        except Exception as err:
            messagebox.showerror("File Error", f"Failed to load signal:\n{err}")

    def import_from_task1(self, channel: int) -> None:
        if self.app and hasattr(self.app, "active_signal") and self.app.active_signal:
            sig = self.app.active_signal
            self.set_signal(channel, sig)
            self.plot_view.set("Input Signal 1 (x[n])" if channel == 1 else "Input Signal 2 (h[n])")
            self._render_plot()
            self._set_status(f"Task 5: Imported '{sig.name}' from Task 1 into Signal {channel}.")
        else:
            messagebox.showinfo("No Signal", "No active signal found in Task 1. Please load or compute a signal first.")

    def import_from_task2(self, channel: int) -> None:
        if self.app and hasattr(self.app, "task2"):
            t2 = self.app.task2
            sig = t2.signal1 if (channel == 1 and t2.signal1) else (t2.signal2 if (channel == 2 and t2.signal2) else (t2.signal1 or t2.signal2))
            if sig:
                self.set_signal(channel, sig)
                self.plot_view.set("Input Signal 1 (x[n])" if channel == 1 else "Input Signal 2 (h[n])")
                self._render_plot()
                self._set_status(f"Task 5: Imported '{sig.name}' from Task 2 into Signal {channel}.")
                return
        messagebox.showinfo("No Signal", "No signal found in Task 2. Please generate a waveform in Task 2 first.")

    # -------------------------------------------------------------------------
    # Task 5 Operations
    # -------------------------------------------------------------------------
    def _set_output_signal(self, sig: Signal, keep_overlay: bool = True) -> None:
        self.output_signal = sig
        if not (keep_overlay and self.plot_view.get() == "Overlay (Input x[n] vs Output y[n])"):
            self.plot_view.set("Output Signal (y[n])")
        self._render_plot()
        self._refresh_table()
        if sig.values:
            rng_n = f"[{sig.indices[0]}..{sig.indices[-1]}]"
            rng_v = f"[{min(sig.values):.4g}..{max(sig.values):.4g}]"
            self.output_summary_label.configure(
                text=f"Output: {sig.name}  |  N = {len(sig.indices)}  |  Index Range: {rng_n}  |  Value Range: {rng_v}"
            )
        self._set_status(f"Task 5: Computed {sig.name} ({len(sig.indices)} samples).")

    def run_moving_average(self) -> Signal | None:
        if not self.signal1 or not self.signal1.indices:
            messagebox.showwarning("No Input Signal", "Please load Signal 1 (x[n]) first.")
            return None
        try:
            raw = self.window_size_var.get().strip()
            window_size = int(raw)
            res = moving_average(self.signal1, window_size)
        except ValueError as err:
            messagebox.showerror("Moving Average Error", str(err))
            return None
        self._set_output_signal(res)
        return res

    def run_first_derivative(self) -> Signal | None:
        if not self.signal1 or not self.signal1.indices:
            messagebox.showwarning("No Input Signal", "Please load Signal 1 (x[n]) first.")
            return None
        try:
            res = first_derivative(self.signal1)
        except ValueError as err:
            messagebox.showerror("1st Derivative Error", str(err))
            return None
        self.last_deriv1 = res
        self._set_output_signal(res)
        return res

    def run_second_derivative(self) -> Signal | None:
        if not self.signal1 or not self.signal1.indices:
            messagebox.showwarning("No Input Signal", "Please load Signal 1 (x[n]) first.")
            return None
        try:
            res = second_derivative(self.signal1)
        except ValueError as err:
            messagebox.showerror("2nd Derivative Error", str(err))
            return None
        self.last_deriv2 = res
        self._set_output_signal(res)
        return res

    def run_both_derivatives(self) -> tuple[Signal, Signal] | None:
        if not self.signal1 or not self.signal1.indices:
            messagebox.showwarning("No Input Signal", "Please load Signal 1 (x[n]) first.")
            return None
        try:
            d1 = first_derivative(self.signal1)
            d2 = second_derivative(self.signal1)
        except ValueError as err:
            messagebox.showerror("Derivative Error", str(err))
            return None
        self.last_deriv1 = d1
        self.last_deriv2 = d2
        self.output_signal = d1
        self.plot_view.set("Dual Derivatives (1st vs 2nd)")
        self._render_plot()
        self._refresh_table()
        self.output_summary_label.configure(
            text=f"Computed 1st Derivative (N={len(d1.indices)}) and 2nd Derivative (N={len(d2.indices)}) for {self.signal1.name}."
        )
        self._set_status(f"Task 5: Computed both 1st and 2nd derivatives of {self.signal1.name}.")
        return d1, d2

    def run_convolution(self) -> Signal | None:
        if not self.signal1 or not self.signal1.indices:
            messagebox.showwarning("No Signal 1", "Please load Signal 1 (x[n]) first.")
            return None
        if not self.signal2 or not self.signal2.indices:
            messagebox.showwarning("No Signal 2", "Please load Signal 2 (h[n]) for convolution.")
            return None
        try:
            res = convolve_signals(self.signal1, self.signal2)
        except ValueError as err:
            messagebox.showerror("Convolution Error", str(err))
            return None
        self._set_output_signal(res, keep_overlay=False)
        return res

    # -------------------------------------------------------------------------
    # Rendering & Table
    # -------------------------------------------------------------------------
    def _update_plot_mode(self) -> None:
        self.plot.set_mode(self.rep_mode.get())

    def _render_plot(self) -> None:
        view = self.plot_view.get()
        mode = self.rep_mode.get()

        if view == "Output Signal (y[n])":
            sig = self.output_signal or Signal([], [], "No Output")
            title = f"Output: {sig.name} ({len(sig.indices)} samples)" if sig.indices else "Task 5 Output Signal Plot"
            self.plot_title_label.configure(text=title)
            self.plot.show_signal(sig, mode=mode, color="#34d399", label="Output y[n]")
        elif view == "Overlay (Input x[n] vs Output y[n])":
            self.plot_title_label.configure(text="Overlay: Input x[n] vs Output y[n]")
            self.plot.show_dual(
                self.signal1,
                self.output_signal,
                mode=mode,
                color1="#38bdf8",
                color2="#34d399",
                label1="Input x[n]",
                label2="Output y[n]",
            )
        elif view == "Dual Derivatives (1st vs 2nd)":
            self.plot_title_label.configure(text="Sharpening: 1st Derivative vs 2nd Derivative")
            self.plot.show_dual(
                self.last_deriv1,
                self.last_deriv2,
                mode=mode,
                color1="#34d399",
                color2="#fbbf24",
                label1="1st Deriv",
                label2="2nd Deriv",
            )
        elif view == "Input Signal 1 (x[n])":
            sig = self.signal1 or Signal([], [], "No Signal 1")
            self.plot_title_label.configure(text=f"Input Signal 1: {sig.name}" if sig.indices else "Input Signal 1")
            self.plot.show_signal(sig, mode=mode, color="#38bdf8", label="x[n]")
        else:
            sig = self.signal2 or Signal([], [], "No Signal 2")
            self.plot_title_label.configure(text=f"Input Signal 2: {sig.name}" if sig.indices else "Input Signal 2")
            self.plot.show_signal(sig, mode=mode, color="#fbbf24", label="h[n]")

    def _refresh_table(self) -> None:
        self.samples_tree.delete(*self.samples_tree.get_children())
        s1_map = self.signal1.to_dict() if self.signal1 else {}
        s2_map = self.signal2.to_dict() if self.signal2 else {}
        out_map = self.output_signal.to_dict() if self.output_signal else {}

        all_indices = sorted(set(s1_map.keys()) | set(s2_map.keys()) | set(out_map.keys()))
        for pos, n in enumerate(all_indices, start=1):
            v1 = f"{s1_map[n]:.6g}" if n in s1_map else "—"
            v2 = f"{s2_map[n]:.6g}" if n in s2_map else "—"
            vo = f"{out_map[n]:.6g}" if n in out_map else "—"
            self.samples_tree.insert("", "end", values=(pos, n, v1, v2, vo))

    # -------------------------------------------------------------------------
    # Save & CompareSignals Verification
    # -------------------------------------------------------------------------
    def save_output_signal(self) -> None:
        if not self.output_signal or not self.output_signal.indices:
            messagebox.showinfo("No Output", "Compute an output signal first before saving.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Output Signal",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            write_signal(path, self.output_signal, header_format="course")
            messagebox.showinfo("Saved", f"Saved output signal to:\n{Path(path).name}")
            self._set_status(f"Task 5: Saved output signal to {Path(path).name}.")
        except Exception as err:
            messagebox.showerror("Save Error", f"Could not save output signal:\n{err}")

    def compare_output_dialog(self) -> None:
        if not self.output_signal or not self.output_signal.indices:
            messagebox.showinfo("No Output", "Compute an output signal first before comparing.")
            return
        path = filedialog.askopenfilename(
            title="Select Expected Signal File for CompareSignals",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            passed = CompareSignals(path, self.output_signal.indices, self.output_signal.values, verbose=False)
            _, detail = compare_signals_detailed(path, self.output_signal.indices, self.output_signal.values)
            if passed:
                messagebox.showinfo("CompareSignals Result", f"✓ PASSED\n\n{detail}")
            else:
                messagebox.showwarning("CompareSignals Result", f"✗ FAILED\n\n{detail}")
        except Exception as err:
            messagebox.showerror("Compare Error", f"Failed to compare signal:\n{err}")

    @classmethod
    def run_official_testcases(cls) -> list[tuple[str, Signal, Path, bool, str]]:
        """Execute all 5 official Task 5 test cases using CompareSignals."""
        tc_dir = cls._testcases_dir()
        if not tc_dir.exists():
            raise FileNotFoundError(f"Task 5 testcases directory not found: {tc_dir}")

        ma_in = read_signal(tc_dir / "Moving Average testcases" / "MovingAvg_input.txt")
        deriv_in = read_signal(tc_dir / "Derivative testcases" / "Derivative_input.txt")
        conv_s1 = read_signal(tc_dir / "Convolution testcases" / "Signal 1.txt")
        conv_s2 = read_signal(tc_dir / "Convolution testcases" / "Signal 2.txt")

        cases = [
            (
                "1. Moving Average (Window = 3)",
                moving_average(ma_in, 3),
                tc_dir / "Moving Average testcases" / "MovingAvg_out1.txt",
            ),
            (
                "2. Moving Average (Window = 5)",
                moving_average(ma_in, 5),
                tc_dir / "Moving Average testcases" / "MovingAvg_out2.txt",
            ),
            (
                "3. First Derivative (Sharpening)",
                first_derivative(deriv_in),
                tc_dir / "Derivative testcases" / "1st_derivative_out.txt",
            ),
            (
                "4. Second Derivative (Sharpening)",
                second_derivative(deriv_in),
                tc_dir / "Derivative testcases" / "2nd_derivative_out.txt",
            ),
            (
                "5. Convolution (Signal 1 * Signal 2)",
                convolve_signals(conv_s1, conv_s2),
                tc_dir / "Convolution testcases" / "Conv_output.txt",
            ),
        ]

        results: list[tuple[str, Signal, Path, bool, str]] = []
        for name, out_sig, exp_path in cases:
            passed = CompareSignals(exp_path, out_sig.indices, out_sig.values, verbose=False)
            _, detail = compare_signals_detailed(exp_path, out_sig.indices, out_sig.values)
            results.append((name, out_sig, exp_path, passed, detail))
        return results

    def run_tests_dialog(self) -> None:
        """Run Task 5 verification tests using CompareSignals and display results."""
        try:
            results = self.run_official_testcases()
        except Exception as exc:
            messagebox.showerror("Tests Error", str(exc))
            return

        report_win = tk.Toplevel(self)
        report_win.title("Task 5 Verification Tests (CompareSignals)")
        report_win.geometry("640x410")
        report_win.configure(background="#17232d")
        report_win.transient(self)

        ttk.Label(
            report_win,
            text="Task 5 Test Verification Results",
            font=("Segoe UI", 13, "bold"),
            foreground="#ffffff",
        ).pack(pady=(14, 4))
        ttk.Label(
            report_win,
            text="Verified via CompareSignals against task5/testcases fixtures",
            style="Hint.TLabel",
        ).pack(pady=(0, 10))

        tree = ttk.Treeview(report_win, columns=("status", "samples", "detail"), show="tree headings", height=6)
        tree.heading("#0", text="Test Case")
        tree.heading("status", text="Result")
        tree.heading("samples", text="Samples")
        tree.heading("detail", text="CompareSignals Message")
        tree.column("#0", width=230)
        tree.column("status", width=85, anchor="center")
        tree.column("samples", width=70, anchor="center")
        tree.column("detail", width=210, anchor="w")
        tree.pack(fill="x", padx=16, pady=4)

        all_passed = True
        computed_signals: dict[str, Signal] = {}
        for name, out_sig, exp_path, passed, detail in results:
            if not passed:
                all_passed = False
            exp_sig = read_signal(exp_path)
            status_text = "✓ PASSED" if passed else "✗ FAILED"
            match_text = f"{len(out_sig.indices)}/{len(exp_sig.indices)}"
            tree.insert("", "end", iid=name, text=name, values=(status_text, match_text, detail))
            computed_signals[name] = out_sig

        res_box = ttk.Frame(report_win)
        res_box.pack(fill="x", padx=16, pady=10)
        final_msg = (
            "All 5 Task 5 test cases passed via CompareSignals (100% match)!"
            if all_passed
            else "Some Task 5 test cases failed."
        )
        final_color = "#34d399" if all_passed else "#f87171"
        ttk.Label(res_box, text=final_msg, font=("Segoe UI", 10, "bold"), foreground=final_color).pack(anchor="w")

        def load_selected_test() -> None:
            sel = tree.selection()
            if sel and sel[0] in computed_signals:
                self._set_output_signal(computed_signals[sel[0]], keep_overlay=False)
                report_win.destroy()

        btn_box = ttk.Frame(report_win)
        btn_box.pack(pady=8)
        ttk.Button(btn_box, text="Display Selected Output in Plot", command=load_selected_test).pack(side="left", padx=4)
        ttk.Button(btn_box, text="Close", command=report_win.destroy).pack(side="left", padx=4)

