"""Task 6 Panel: Fourier Transform (Unified DFT / IDFT) Analysis, Visualization & Verification."""

from __future__ import annotations

from .sidebar import sidebar_controls

import math
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk

from core.signal_io import Signal, read_signal, write_signal
from core.task6_operations import (
    FourierResult,
    apply_dft,
    apply_idft,
    compare_amplitude,
    compare_fourier_detailed,
    compare_phase_shift,
    read_frequency_signal,
    write_frequency_signal,
)
from .plot import SignalPlot


class Task6Panel(ttk.Frame):
    """Panel implementing all Task 6 (DFT & IDFT) requirements.

    Features:
    1. Apply DFT to any discrete-time input signal after obtaining Sampling Frequency Fs (Hz).
    2. Display Frequency (Hz) vs Amplitude and Frequency (Hz) vs Phase relations.
    3. Reconstruct time-domain signal via IDFT (using the same unified transform engine).
    4. Load/save both time-domain (.txt) and frequency-domain (.txt / .docx) files,
       plus optional per-bin Amplitude/Phase editing before IDFT reconstruction.
    5. Built-in test suite verification against Test Cases fixtures.
    """

    def __init__(self, master: tk.Misc, app: object = None, **kwargs: object):
        super().__init__(master, **kwargs)
        self.app = app

        # State
        self.input_signal: Signal | None = None
        self.dft_result: FourierResult | None = None
        self.freq_list: list[float] = []
        self.amplitudes: list[float] = []
        self.phases: list[float] = []
        self.source_indices: list[int] | None = None
        self.reconstructed_signal: Signal | None = None

        # Controls
        self.fs_var = tk.StringVar(value="")
        self.plot_view = tk.StringVar(value="Freq vs Amplitude & Phase (Both)")
        self.rep_mode = tk.StringVar(value="discrete")

        self._build_ui()
        self._load_default_signal()

    def _build_ui(self) -> None:
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=6, pady=6)

        # ---------------------------------------------------------------------
        # Left Sidebar: Signal Source, DFT, Frequency Editing & IDFT
        # ---------------------------------------------------------------------
        left_frame = sidebar_controls(body, 380, 12)

        # Section 1: Time-Domain Input Signal
        ttk.Label(left_frame, text="1) INPUT TIME SIGNAL", style="Section.TLabel").pack(anchor="w", pady=(0, 3))
        in_box = ttk.LabelFrame(left_frame, text=" Time-Domain Source ", padding=7)
        in_box.pack(fill="x", pady=(0, 6))

        self.input_info_label = ttk.Label(
            in_box,
            text="Input Signal: None loaded",
            foreground="#38bdf8",
            font=("Segoe UI", 9, "bold"),
            wraplength=345,
        )
        self.input_info_label.pack(anchor="w", pady=(0, 4))

        f_in1 = ttk.Frame(in_box)
        f_in1.pack(fill="x", pady=(0, 3))
        ttk.Button(f_in1, text="📂 Load Signal (.txt)", command=self.load_time_signal).pack(side="left", fill="x", expand=True, padx=(0, 2))
        ttk.Button(f_in1, text="⚡ Load DFT Test", command=self.load_dft_testcase).pack(side="right", fill="x", expand=True, padx=(2, 0))

        if self.app and (hasattr(self.app, "task1") or hasattr(self.app, "task2")):
            f_in2 = ttk.Frame(in_box)
            f_in2.pack(fill="x")
            if hasattr(self.app, "task1"):
                ttk.Button(f_in2, text="📥 From Task 1", command=self.import_from_task1).pack(side="left", fill="x", expand=True, padx=(0, 2))
            if hasattr(self.app, "task2"):
                ttk.Button(f_in2, text="📥 From Task 2", command=self.import_from_task2).pack(side="right", fill="x", expand=True, padx=(2, 0))

        # Section 2: Fourier Transform (DFT)
        ttk.Label(left_frame, text="2) FOURIER TRANSFORM (DFT)", style="Section.TLabel").pack(anchor="w", pady=(2, 3))
        dft_box = ttk.LabelFrame(left_frame, text=" Sampling Frequency & Spectrum ", padding=7)
        dft_box.pack(fill="x", pady=(0, 6))

        f_fs = ttk.Frame(dft_box)
        f_fs.pack(fill="x", pady=(0, 4))
        ttk.Label(f_fs, text="Sampling Freq Fs (Hz):").pack(side="left")
        self.fs_entry = ttk.Entry(f_fs, textvariable=self.fs_var, width=12)
        self.fs_entry.pack(side="right", fill="x", expand=True, padx=(6, 0))

        ttk.Label(
            dft_box,
            text="Computes f_k = k · Fs / N, Amplitude |X[k]|, Phase ∠X[k].",
            style="Hint.TLabel",
            wraplength=345,
        ).pack(anchor="w", pady=(0, 5))

        ttk.Button(
            dft_box,
            text="⚡ Apply Fourier Transform (DFT)",
            command=lambda: self.apply_dft_action(prompt_if_empty=True),
        ).pack(fill="x")

        # Section 3: Frequency Domain & IDFT Reconstruction
        ttk.Label(left_frame, text="3) RECONSTRUCT SIGNAL (IDFT)", style="Section.TLabel").pack(anchor="w", pady=(2, 3))
        idft_box = ttk.LabelFrame(left_frame, text=" Frequency Spectrum -> Time Signal ", padding=7)
        idft_box.pack(fill="x", pady=(0, 6))

        self.spec_info_label = ttk.Label(
            idft_box,
            text="Spectrum: Empty (apply DFT or load A/Phase file)",
            foreground="#fbbf24",
            font=("Segoe UI", 9, "bold"),
            wraplength=345,
        )
        self.spec_info_label.pack(anchor="w", pady=(0, 4))

        f_spec = ttk.Frame(idft_box)
        f_spec.pack(fill="x", pady=(0, 4))
        ttk.Button(f_spec, text="📂 Load Freq (.txt/.docx)", command=self.load_frequency_file).pack(side="left", fill="x", expand=True, padx=(0, 2))
        ttk.Button(f_spec, text="✏️ Edit Selected Bin", command=self.edit_selected_bin).pack(side="right", fill="x", expand=True, padx=(2, 0))

        ttk.Button(
            idft_box,
            text="🔄 Reconstruct Signal via IDFT",
            command=self.reconstruct_idft_action,
        ).pack(fill="x")

        # Section 4: Export & Verification
        ttk.Label(left_frame, text="4) EXPORT & VERIFICATION", style="Section.TLabel").pack(anchor="w", pady=(2, 3))
        exp_box = ttk.LabelFrame(left_frame, text=" Save & Test Cases ", padding=7)
        exp_box.pack(fill="x", pady=(0, 4))

        f_save = ttk.Frame(exp_box)
        f_save.pack(fill="x", pady=(0, 4))
        ttk.Button(f_save, text="💾 Save Spectrum (.txt)", command=self.save_spectrum_file).pack(side="left", fill="x", expand=True, padx=(0, 2))
        ttk.Button(f_save, text="💾 Save Reconstructed", command=self.save_reconstructed_file).pack(side="right", fill="x", expand=True, padx=(2, 0))

        ttk.Button(
            exp_box,
            text="🧪 Run Task 6 Verification Tests (DFT/IDFT)",
            command=self.run_tests_dialog,
        ).pack(fill="x")

        # ---------------------------------------------------------------------
        # Right Area: Plots (Freq vs Amp & Freq vs Phase) + Data Table
        # ---------------------------------------------------------------------
        display = ttk.Frame(body)
        display.pack(side="left", fill="both", expand=True)

        disp_header = ttk.Frame(display)
        disp_header.pack(fill="x", pady=(0, 6))

        self.plot_title_label = ttk.Label(
            disp_header,
            text="Task 6: Fourier Transform (DFT / IDFT)",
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
                "Freq vs Amplitude & Phase (Both)",
                "Frequency vs Amplitude",
                "Frequency vs Phase",
                "Reconstructed Signal (IDFT)",
                "Original vs Reconstructed (IDFT)",
                "Input Time Signal (x[n])",
            ],
            state="readonly",
            width=29,
        )
        self.view_combo.pack(side="left", padx=(0, 8))
        self.view_combo.bind("<<ComboboxSelected>>", lambda _e: self._render_plots())

        ttk.Radiobutton(controls_right, text="Stem", variable=self.rep_mode, value="discrete", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Line", variable=self.rep_mode, value="continuous", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Both", variable=self.rep_mode, value="both", command=self._update_plot_mode).pack(side="left", padx=2)

        # Plot container holding top/bottom canvases
        self.plot_container = ttk.Frame(display)
        self.plot_container.pack(fill="both", expand=True, pady=(0, 6))

        self.amp_plot = SignalPlot(self.plot_container, height=64)
        self.phase_plot = SignalPlot(self.plot_container, height=64)

        # Summary label above inspection table
        self.summary_label = ttk.Label(
            display,
            text="Load or select an input signal, enter Sampling Frequency Fs (Hz), and click Apply DFT.",
            style="Hint.TLabel",
        )
        self.summary_label.pack(anchor="w", pady=(0, 4))

        # Inspection table
        table_frame = ttk.Frame(display)
        table_frame.pack(fill="x")
        cols = ("k", "freq", "amp", "phase", "reconstructed")
        self.spec_tree = ttk.Treeview(table_frame, columns=cols, show="headings", height=6)
        self.spec_tree.heading("k", text="Bin / n")
        self.spec_tree.heading("freq", text="Freq f (Hz)")
        self.spec_tree.heading("amp", text="Amplitude |X[k]|")
        self.spec_tree.heading("phase", text="Phase ∠X[k] (rad)")
        self.spec_tree.heading("reconstructed", text="IDFT x̂[n]")

        self.spec_tree.column("k", width=70, anchor="center")
        self.spec_tree.column("freq", width=110, anchor="center")
        self.spec_tree.column("amp", width=150, anchor="center")
        self.spec_tree.column("phase", width=150, anchor="center")
        self.spec_tree.column("reconstructed", width=140, anchor="center")

        sb = ttk.Scrollbar(table_frame, orient="vertical", command=self.spec_tree.yview)
        self.spec_tree.configure(yscrollcommand=sb.set)
        self.spec_tree.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")

    # -------------------------------------------------------------------------
    # Helpers & Signal Loading
    # -------------------------------------------------------------------------
    @staticmethod
    def _testcases_dir() -> Path:
        return Path(__file__).resolve().parent.parent / "Test Cases"

    def _set_status(self, message: str) -> None:
        if self.app and hasattr(self.app, "set_status"):
            try:
                self.app.set_status(message)
            except Exception:
                pass

    def set_input_signal(self, signal: Signal) -> None:
        self.input_signal = signal
        rng = f"[{signal.indices[0]}..{signal.indices[-1]}]" if signal.indices else "empty"
        self.input_info_label.configure(
            text=f"Input: {signal.name} (N={len(signal.indices)}, {rng})"
        )
        self.plot_view.set("Input Time Signal (x[n])")
        self._render_plots()
        self._refresh_table()

    def _load_default_signal(self) -> None:
        dft_in = self._testcases_dir() / "DFT" / "input_Signal_DFT.txt"
        if dft_in.exists():
            try:
                self.set_input_signal(read_signal(dft_in))
                return
            except Exception:
                pass
        self._render_plots()

    def load_dft_testcase(self) -> None:
        dft_in = self._testcases_dir() / "DFT" / "input_Signal_DFT.txt"
        if not dft_in.exists():
            messagebox.showerror("Missing Fixture", f"Could not find:\n{dft_in}")
            return
        try:
            sig = read_signal(dft_in)
            self.set_input_signal(sig)
            self._set_status("Task 6: Loaded DFT test fixture input_Signal_DFT.txt (N=8).")
        except Exception as err:
            messagebox.showerror("Load Error", str(err))

    def load_time_signal(self) -> None:
        path = filedialog.askopenfilename(
            title="Load Input Time Signal (.txt)",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            sig = read_signal(path)
            self.set_input_signal(sig)
            self._set_status(f"Task 6: Loaded '{sig.name}' ({len(sig.indices)} samples).")
        except Exception as err:
            messagebox.showerror("File Error", f"Failed to load signal:\n{err}")

    def import_from_task1(self) -> None:
        if self.app and hasattr(self.app, "active_signal") and self.app.active_signal:
            sig = self.app.active_signal
            self.set_input_signal(sig)
            self._set_status(f"Task 6: Imported '{sig.name}' from Task 1.")
        else:
            messagebox.showinfo("No Signal", "No active signal found in Task 1. Load or compute a signal first.")

    def import_from_task2(self) -> None:
        if self.app and hasattr(self.app, "task2"):
            t2 = self.app.task2
            sig = t2.signal1 or t2.signal2
            if sig:
                self.set_input_signal(sig)
                self._set_status(f"Task 6: Imported '{sig.name}' from Task 2.")
                return
        messagebox.showinfo("No Signal", "No signal found in Task 2. Generate a wave in Task 2 first.")

    # -------------------------------------------------------------------------
    # DFT & IDFT Actions
    # -------------------------------------------------------------------------
    def _resolve_sampling_freq(self, *, prompt_if_empty: bool = True, force_prompt: bool = False) -> float | None:
        raw = self.fs_var.get().strip()
        if force_prompt or (not raw and prompt_if_empty):
            initial = 8.0
            if raw:
                try:
                    val = float(raw)
                    if val > 0:
                        initial = val
                except ValueError:
                    pass
            fs_val = simpledialog.askfloat(
                "Sampling Frequency (Hz)",
                "Enter the Sampling Frequency Fs in Hz (> 0):",
                parent=self,
                minvalue=1e-9,
                initialvalue=initial,
            )
            if fs_val is None:
                return None
            self.fs_var.set(f"{fs_val:g}")
            return float(fs_val)

        try:
            fs = float(raw)
        except ValueError as exc:
            raise ValueError("Sampling frequency Fs must be a valid positive number in Hz.") from exc
        if not math.isfinite(fs) or fs <= 0.0:
            raise ValueError("Sampling frequency Fs must be strictly positive (> 0 Hz).")
        return fs

    def apply_dft_action(
        self,
        *,
        sampling_freq: float | None = None,
        prompt_if_empty: bool = True,
        force_prompt: bool = False,
    ) -> FourierResult | None:
        if not self.input_signal or not self.input_signal.indices:
            messagebox.showwarning("No Signal", "Please load or import a time-domain input signal first.")
            return None

        try:
            if sampling_freq is not None:
                fs = float(sampling_freq)
                self.fs_var.set(f"{fs:g}")
            else:
                fs = self._resolve_sampling_freq(
                    prompt_if_empty=prompt_if_empty,
                    force_prompt=force_prompt,
                )
                if fs is None:
                    return None
            res = apply_dft(self.input_signal, fs)
        except ValueError as err:
            messagebox.showerror("DFT Error", str(err))
            return None

        self.dft_result = res
        self.freq_list = res.frequencies[:]
        self.amplitudes = res.amplitudes[:]
        self.phases = res.phases[:]
        self.source_indices = res.source_indices[:]
        self.reconstructed_signal = None

        self.spec_info_label.configure(
            text=f"Spectrum: N={len(self.amplitudes)} bins | Fs={res.sampling_freq:g} Hz | Δf={res.delta_f:.4g} Hz"
        )
        self.plot_view.set("Freq vs Amplitude & Phase (Both)")
        self._render_plots()
        self._refresh_table()

        max_amp = max(self.amplitudes) if self.amplitudes else 0.0
        self.summary_label.configure(
            text=(
                f"DFT of '{self.input_signal.name}' | N={len(self.amplitudes)} | "
                f"Fs={res.sampling_freq:g} Hz | Δf={res.delta_f:.4g} Hz | "
                f"DC |X[0]|={self.amplitudes[0]:.4g} | Peak |X|={max_amp:.4g}"
            )
        )
        self._set_status(f"Task 6: Applied DFT (Fs={res.sampling_freq:g} Hz, N={len(self.amplitudes)} bins).")
        return res

    def load_frequency_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Load Frequency Spectrum (Amplitude & Phase)",
            filetypes=[("Signal or Docx files", "*.txt *.docx"), ("Text files", "*.txt"), ("Word files", "*.docx"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            amps, phs = read_frequency_signal(path)
        except Exception as err:
            messagebox.showerror("Load Frequency Error", f"Could not read frequency file:\n{err}")
            return

        self.dft_result = None
        self.amplitudes = amps
        self.phases = phs
        self.source_indices = None
        self.reconstructed_signal = None

        fs_raw = self.fs_var.get().strip()
        if fs_raw:
            try:
                fs = float(fs_raw)
                if fs > 0:
                    df = fs / len(amps)
                    self.freq_list = [k * df for k in range(len(amps))]
                else:
                    self.freq_list = [float(k) for k in range(len(amps))]
            except ValueError:
                self.freq_list = [float(k) for k in range(len(amps))]
        else:
            self.freq_list = [float(k) for k in range(len(amps))]

        self.spec_info_label.configure(
            text=f"Loaded Spectrum: {Path(path).name} (N={len(amps)} bins)"
        )
        self.plot_view.set("Freq vs Amplitude & Phase (Both)")
        self._render_plots()
        self._refresh_table()
        self.summary_label.configure(
            text=f"Loaded {len(amps)} (Amplitude, Phase) pairs from {Path(path).name}. Click 'Reconstruct Signal via IDFT' to recover x[n]."
        )
        self._set_status(f"Task 6: Loaded frequency spectrum from {Path(path).name} ({len(amps)} bins).")

    def edit_selected_bin(self) -> None:
        if not self.amplitudes:
            messagebox.showinfo("No Spectrum", "Compute DFT or load a frequency spectrum first.")
            return
        sel = self.spec_tree.selection()
        if not sel:
            messagebox.showinfo("Select a Bin", "Select a frequency bin row in the table below first.")
            return
        bin_idx = int(self.spec_tree.index(sel[0]))
        cur_amp = self.amplitudes[bin_idx]
        cur_phase = self.phases[bin_idx]

        dlg = tk.Toplevel(self)
        dlg.title(f"Edit Frequency Bin k={bin_idx}")
        dlg.geometry("330x170")
        dlg.resizable(False, False)
        dlg.configure(background="#17232d")
        dlg.transient(self)
        dlg.grab_set()

        ttk.Label(dlg, text=f"Bin k = {bin_idx}  (f = {self.freq_list[bin_idx]:.4g} Hz)", font=("Segoe UI", 10, "bold")).pack(pady=(12, 8))

        amp_var = tk.StringVar(value=f"{cur_amp:.10g}")
        ph_var = tk.StringVar(value=f"{cur_phase:.10g}")

        r1 = ttk.Frame(dlg)
        r1.pack(fill="x", padx=20, pady=3)
        ttk.Label(r1, text="Amplitude:", width=14).pack(side="left")
        ttk.Entry(r1, textvariable=amp_var, width=18).pack(side="right")

        r2 = ttk.Frame(dlg)
        r2.pack(fill="x", padx=20, pady=3)
        ttk.Label(r2, text="Phase (rad):", width=14).pack(side="left")
        ttk.Entry(r2, textvariable=ph_var, width=18).pack(side="right")

        def save_bin() -> None:
            try:
                new_a = float(amp_var.get())
                new_p = float(ph_var.get())
            except ValueError:
                messagebox.showerror("Invalid Input", "Enter valid numeric values for Amplitude and Phase.", parent=dlg)
                return
            self.amplitudes[bin_idx] = new_a
            self.phases[bin_idx] = new_p
            dlg.destroy()
            self._render_plots()
            self._refresh_table()
            self._set_status(f"Task 6: Updated bin k={bin_idx}: A={new_a:.6g}, phase={new_p:.6g} rad.")

        btns = ttk.Frame(dlg)
        btns.pack(pady=(10, 0))
        ttk.Button(btns, text="Apply", command=save_bin).pack(side="left", padx=4)
        ttk.Button(btns, text="Cancel", command=dlg.destroy).pack(side="left", padx=4)

    def reconstruct_idft_action(self) -> Signal | None:
        if not self.amplitudes or not self.phases:
            messagebox.showwarning("No Spectrum", "Compute DFT or load an (Amplitude, Phase) file first.")
            return None

        try:
            src_name = self.input_signal.name if self.input_signal else "Spectrum"
            indices = (
                self.source_indices
                if (self.source_indices and len(self.source_indices) == len(self.amplitudes))
                else None
            )
            rec = apply_idft(
                self.amplitudes,
                self.phases,
                indices=indices,
                name=f"{src_name} (IDFT)",
            )
        except ValueError as err:
            messagebox.showerror("IDFT Error", str(err))
            return None

        self.reconstructed_signal = rec
        if self.input_signal and len(self.input_signal.values) == len(rec.values):
            self.plot_view.set("Original vs Reconstructed (IDFT)")
            errs = [abs(a - b) for a, b in zip(self.input_signal.values, rec.values)]
            max_err = max(errs)
            rmse = math.sqrt(sum(e * e for e in errs) / len(errs))
            self.summary_label.configure(
                text=f"IDFT Reconstructed N={len(rec.values)} samples | Max Error vs Original: {max_err:.2e} | RMSE: {rmse:.2e}"
            )
        else:
            self.plot_view.set("Reconstructed Signal (IDFT)")
            self.summary_label.configure(
                text=f"IDFT Reconstructed N={len(rec.values)} samples | Range: [{min(rec.values):.4g} .. {max(rec.values):.4g}]"
            )

        self._render_plots()
        self._refresh_table()
        self._set_status(f"Task 6: Reconstructed signal via IDFT ({len(rec.values)} samples).")
        return rec

    # -------------------------------------------------------------------------
    # Rendering & Table
    # -------------------------------------------------------------------------
    def _update_plot_mode(self) -> None:
        mode = self.rep_mode.get()
        self.amp_plot.set_mode(mode)
        self.phase_plot.set_mode(mode)

    def _render_plots(self) -> None:
        view = self.plot_view.get()
        mode = self.rep_mode.get()

        self.amp_plot.pack_forget()
        self.phase_plot.pack_forget()

        x_vals = self.freq_list if self.freq_list else [float(k) for k in range(len(self.amplitudes))]
        x_lbl = "f (Hz)"

        if view == "Freq vs Amplitude & Phase (Both)":
            self.amp_plot.pack(fill="both", expand=True, pady=(0, 4))
            self.phase_plot.pack(fill="both", expand=True)

            fs_txt = f" | Fs={self.dft_result.sampling_freq:g} Hz" if self.dft_result else ""
            self.plot_title_label.configure(text=f"Frequency vs Amplitude & Phase{fs_txt}")

            if self.amplitudes:
                self.amp_plot.show_xy(
                    x_vals,
                    self.amplitudes,
                    mode=mode,
                    color="#38bdf8",
                    label="Amplitude |X(f)|",
                    x_label=x_lbl,
                    y_label="Amplitude |X(f)|",
                )
                self.phase_plot.show_xy(
                    x_vals,
                    self.phases,
                    mode=mode,
                    color="#fbbf24",
                    label="Phase ∠X(f) (rad)",
                    x_label=x_lbl,
                    y_label="Phase ∠X(f) [rad]",
                )
            else:
                self.amp_plot.clear()
                self.amp_plot.draw()
                self.phase_plot.clear()
                self.phase_plot.draw()
        elif view == "Frequency vs Amplitude":
            self.amp_plot.pack(fill="both", expand=True)
            self.plot_title_label.configure(text="Frequency (Hz) vs Amplitude")
            if self.amplitudes:
                self.amp_plot.show_xy(
                    x_vals,
                    self.amplitudes,
                    mode=mode,
                    color="#38bdf8",
                    label="Amplitude |X(f)|",
                    x_label=x_lbl,
                    y_label="Amplitude |X(f)|",
                )
            else:
                self.amp_plot.clear()
                self.amp_plot.draw()
        elif view == "Frequency vs Phase":
            self.amp_plot.pack(fill="both", expand=True)
            self.plot_title_label.configure(text="Frequency (Hz) vs Phase")
            if self.phases:
                self.amp_plot.show_xy(
                    x_vals,
                    self.phases,
                    mode=mode,
                    color="#fbbf24",
                    label="Phase ∠X(f) (rad)",
                    x_label=x_lbl,
                    y_label="Phase ∠X(f) [rad]",
                )
            else:
                self.amp_plot.clear()
                self.amp_plot.draw()
        elif view == "Reconstructed Signal (IDFT)":
            self.amp_plot.pack(fill="both", expand=True)
            sig = self.reconstructed_signal or Signal([], [], "No IDFT Output")
            self.plot_title_label.configure(
                text=f"Reconstructed Signal via IDFT ({len(sig.indices)} samples)" if sig.indices else "Reconstructed Signal (IDFT)"
            )
            self.amp_plot.show_signal(sig, mode=mode, color="#34d399", label="IDFT x̂[n]")
        elif view == "Original vs Reconstructed (IDFT)":
            self.amp_plot.pack(fill="both", expand=True)
            self.plot_title_label.configure(text="Overlay: Original x[n] vs Reconstructed IDFT x̂[n]")
            self.amp_plot.show_dual(
                self.input_signal,
                self.reconstructed_signal,
                mode=mode,
                color1="#38bdf8",
                color2="#34d399",
                label1="Original x[n]",
                label2="IDFT x̂[n]",
            )
        else:
            self.amp_plot.pack(fill="both", expand=True)
            sig = self.input_signal or Signal([], [], "No Input Signal")
            self.plot_title_label.configure(
                text=f"Input Time Signal: {sig.name} ({len(sig.indices)} samples)" if sig.indices else "Input Time Signal"
            )
            self.amp_plot.show_signal(sig, mode=mode, color="#38bdf8", label="Input x[n]")

    def _refresh_table(self) -> None:
        self.spec_tree.delete(*self.spec_tree.get_children())
        n_rows = max(
            len(self.amplitudes),
            len(self.reconstructed_signal.values) if self.reconstructed_signal else 0,
            len(self.input_signal.values) if self.input_signal else 0,
        )
        for idx in range(n_rows):
            freq_str = f"{self.freq_list[idx]:.4g}" if idx < len(self.freq_list) else "—"
            amp_str = f"{self.amplitudes[idx]:.6g}" if idx < len(self.amplitudes) else "—"
            ph_str = f"{self.phases[idx]:.6g}" if idx < len(self.phases) else "—"
            rec_str = (
                f"{self.reconstructed_signal.values[idx]:.6g}"
                if self.reconstructed_signal and idx < len(self.reconstructed_signal.values)
                else "—"
            )
            self.spec_tree.insert("", "end", values=(idx, freq_str, amp_str, ph_str, rec_str))

    # -------------------------------------------------------------------------
    # Save & Verification Dialog
    # -------------------------------------------------------------------------
    def save_spectrum_file(self) -> None:
        if not self.amplitudes:
            messagebox.showinfo("No Spectrum", "Compute DFT first before saving the frequency spectrum.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Frequency Spectrum (Amplitude & Phase)",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            write_frequency_signal(path, self.amplitudes, self.phases, header_format="course")
            messagebox.showinfo("Saved", f"Saved spectrum to:\n{Path(path).name}")
            self._set_status(f"Task 6: Saved spectrum to {Path(path).name}.")
        except Exception as err:
            messagebox.showerror("Save Error", f"Could not save spectrum:\n{err}")

    def save_reconstructed_file(self) -> None:
        if not self.reconstructed_signal or not self.reconstructed_signal.indices:
            messagebox.showinfo("No Reconstructed Signal", "Run IDFT reconstruction first before saving.")
            return
        path = filedialog.asksaveasfilename(
            title="Save Reconstructed Time Signal (IDFT)",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            write_signal(path, self.reconstructed_signal, header_format="course")
            messagebox.showinfo("Saved", f"Saved reconstructed signal to:\n{Path(path).name}")
            self._set_status(f"Task 6: Saved reconstructed signal to {Path(path).name}.")
        except Exception as err:
            messagebox.showerror("Save Error", f"Could not save reconstructed signal:\n{err}")

    @classmethod
    def run_official_testcases(cls) -> list[tuple[str, bool, str]]:
        """Verify DFT and IDFT against official Test Cases fixtures and analytical signals."""
        tc_dir = cls._testcases_dir()
        if not tc_dir.exists():
            raise FileNotFoundError(f"Test Cases directory not found: {tc_dir}")

        in_sig = read_signal(tc_dir / "DFT" / "input_Signal_DFT.txt")
        dft_res = apply_dft(in_sig, sampling_freq=8.0)

        exp_amps_7, exp_phases_7 = read_frequency_signal(
            tc_dir / "DFT" / "Output_Signal_DFT_A,Phase.docx"
        )
        # Course .docx omits k=0 (DC=64, Phase=0); bins k=1..7 match Output_Signal_DFT_A,Phase.docx
        amp_ok = compare_amplitude(exp_amps_7, dft_res.amplitudes[1:])
        phase_ok = compare_phase_shift(exp_phases_7, dft_res.phases[1:])
        _, dft_detail = compare_fourier_detailed(
            exp_amps_7, exp_phases_7, dft_res.amplitudes[1:], dft_res.phases[1:]
        )
        dc_ok = abs(dft_res.amplitudes[0] - 64.0) < 1e-9 and abs(dft_res.phases[0]) < 1e-9

        # IDFT reconstruction from full 8-bin spectrum (DC + 7 docx bins)
        idft_from_docx = apply_idft([64.0] + exp_amps_7, [0.0] + exp_phases_7, indices=in_sig.indices)
        idft_docx_ok = compare_amplitude(in_sig.values, idft_from_docx.values, tolerance=0.001)
        idft_docx_err = max(abs(a - b) for a, b in zip(in_sig.values, idft_from_docx.values))

        # Full DFT -> IDFT roundtrip
        roundtrip = dft_res.reconstruct()
        rt_ok = compare_amplitude(in_sig.values, roundtrip.values, tolerance=1e-9)
        rt_err = max(abs(a - b) for a, b in zip(in_sig.values, roundtrip.values))

        # Sinusoidal frequency accuracy check: 5 Hz cosine sampled at Fs = 40 Hz (N = 40 -> bin k = 5 at f = 5 Hz)
        n_pts = 40
        fs_sine = 40.0
        cos_sig = Signal(
            indices=list(range(n_pts)),
            values=[2.0 * math.cos(2.0 * math.pi * 5.0 * n / fs_sine) for n in range(n_pts)],
            name="5Hz Cosine",
        )
        cos_dft = apply_dft(cos_sig, fs_sine)
        peak_bin = max(range(n_pts // 2), key=lambda k: cos_dft.amplitudes[k])
        freq_ok = (
            abs(cos_dft.frequencies[peak_bin] - 5.0) < 1e-9
            and abs(cos_dft.amplitudes[peak_bin] - 40.0) < 1e-9
        )

        return [
            (
                "1. DFT vs Output_Signal_DFT_A,Phase.docx (k=1..7 + DC=64)",
                amp_ok and phase_ok and dc_ok,
                dft_detail,
            ),
            (
                "2. IDFT Reconstruction (DC + Input_Signal_IDFT_A,Phase.docx)",
                idft_docx_ok,
                f"Max err vs input_Signal_DFT.txt = {idft_docx_err:.2e}",
            ),
            (
                "3. Full DFT -> IDFT Roundtrip Reconstruction",
                rt_ok,
                f"Max roundtrip error = {rt_err:.2e}",
            ),
            (
                "4. Frequency Axis Accuracy (5 Hz Cosine @ Fs=40 Hz)",
                freq_ok,
                f"Peak at f={cos_dft.frequencies[peak_bin]:g} Hz, |X|={cos_dft.amplitudes[peak_bin]:.2f}",
            ),
        ]

    def run_tests_dialog(self) -> None:
        try:
            results = self.run_official_testcases()
        except Exception as exc:
            messagebox.showerror("Test Error", str(exc))
            return

        win = tk.Toplevel(self)
        win.title("Task 6 Verification Results (DFT / IDFT)")
        win.geometry("680x360")
        win.configure(background="#17232d")
        win.transient(self)

        ttk.Label(
            win,
            text="Task 6: Fourier Transform (DFT / IDFT) Verification",
            font=("Segoe UI", 13, "bold"),
            foreground="#ffffff",
        ).pack(pady=(14, 4))
        ttk.Label(
            win,
            text="Verifying DFT & IDFT against Test Cases/ fixtures using unified fourier_transform()",
            style="Hint.TLabel",
        ).pack(pady=(0, 10))

        tree = ttk.Treeview(win, columns=("status", "detail"), show="tree headings", height=5)
        tree.heading("#0", text="Test Case")
        tree.heading("status", text="Result")
        tree.heading("detail", text="Details")
        tree.column("#0", width=320)
        tree.column("status", width=90, anchor="center")
        tree.column("detail", width=230, anchor="w")
        tree.pack(fill="x", padx=16, pady=4)

        all_passed = True
        for name, passed, detail in results:
            if not passed:
                all_passed = False
            tree.insert("", "end", text=name, values=("✓ PASSED" if passed else "✗ FAILED", detail))

        msg = (
            "All 4 Task 6 (DFT / IDFT) verification tests passed!"
            if all_passed
            else "Some Task 6 verification tests failed."
        )
        color = "#34d399" if all_passed else "#f87171"
        ttk.Label(win, text=msg, font=("Segoe UI", 10, "bold"), foreground=color).pack(pady=10)

        def load_demo_into_ui() -> None:
            self.load_dft_testcase()
            self.apply_dft_action(sampling_freq=8.0)
            self.reconstruct_idft_action()
            win.destroy()

        btns = ttk.Frame(win)
        btns.pack(pady=6)
        ttk.Button(btns, text="Load Test Case & Run DFT/IDFT in UI", command=load_demo_into_ui).pack(side="left", padx=4)
        ttk.Button(btns, text="Close", command=win.destroy).pack(side="left", padx=4)
