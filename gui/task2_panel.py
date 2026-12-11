"""Task 2 Panel: Sinusoidal signal generator, sampling theorem validator, and dual-signal display."""

from __future__ import annotations

from .sidebar import sidebar_controls

import math
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from dsp.signal import Signal, read_signal, write_signal
from core.generation import (
    generate_sinusoidal,
    check_sampling_theorem,
)
from .plot import SignalPlot


class Task2Panel(ttk.Frame):
    """Panel implementing all Task 2 requirements.
    
    Features:
    1. Continuous vs. Discrete signal representation toggle.
    2. Sine and Cosine wave generator with parameters:
       - Amplitude A
       - Phase shift theta (Radians or Degrees)
       - Analog Frequency F (Hz)
       - Sampling Frequency Fs (Hz)
       - Duration / Number of samples
       - Live Nyquist-Shannon sampling theorem validator & warning.
    3. Simultaneous display of two signals on the same plot with legend.
    4. Data table showing samples of both signals.
    5. Save/Load signal capabilities.
    """

    def __init__(self, master: tk.Misc, app: object = None, **kwargs: object):
        super().__init__(master, **kwargs)
        self.app = app

        # Channels for dual signal display
        self.signal1: Signal | None = None
        self.signal2: Signal | None = None

        # Generator form variables
        self.wave_type = tk.StringVar(value="sine")
        self.amplitude_var = tk.StringVar(value="1.0")
        self.phase_var = tk.StringVar(value="0.0")
        self.phase_unit_var = tk.StringVar(value="rad")
        self.analog_freq_var = tk.StringVar(value="5.0")
        self.sampling_freq_var = tk.StringVar(value="30.0")
        self.duration_var = tk.StringVar(value="1.0")
        self.target_channel = tk.StringVar(value="1")

        # Visualization mode variables
        self.rep_mode = tk.StringVar(value="discrete")  # "discrete", "continuous", "both"
        self.display_target = tk.StringVar(value="both")  # "both", "sig1", "sig2"

        self._build_ui()
        # Initial check
        self._update_sampling_check()

    def _build_ui(self) -> None:
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=6, pady=6)

        # Left Column: Generator controls & Signal Management (scrollable or fixed width)
        left_frame = sidebar_controls(body, 370, 12)

        # Title
        ttk.Label(left_frame, text="SIGNAL GENERATOR", style="Section.TLabel").pack(anchor="w", pady=(0, 4))

        # Wave type selector
        w_box = ttk.LabelFrame(left_frame, text=" Waveform Type ", padding=8)
        w_box.pack(fill="x", pady=(0, 8))
        f_type = ttk.Frame(w_box)
        f_type.pack(fill="x")
        ttk.Radiobutton(f_type, text="Sine Wave", variable=self.wave_type, value="sine", command=self._on_param_change).pack(side="left", padx=10)
        ttk.Radiobutton(f_type, text="Cosine Wave", variable=self.wave_type, value="cosine", command=self._on_param_change).pack(side="left", padx=10)

        # Parameters Frame
        p_box = ttk.LabelFrame(left_frame, text=" Generator Parameters ", padding=8)
        p_box.pack(fill="x", pady=(0, 8))

        # Amplitude A
        self._param_entry(p_box, "Amplitude (A):", self.amplitude_var, "e.g. 1.0, 5.0")

        # Analog frequency F
        self._param_entry(p_box, "Analog Freq (F) [Hz]:", self.analog_freq_var, "e.g. 5.0", on_key=self._on_param_change)

        # Sampling frequency Fs
        self._param_entry(p_box, "Sampling Freq (Fs) [Hz]:", self.sampling_freq_var, "e.g. 30.0", on_key=self._on_param_change)

        # Phase Shift theta
        f_phase = ttk.Frame(p_box)
        f_phase.pack(fill="x", pady=2)
        ttk.Label(f_phase, text="Phase Shift (θ):", width=18, anchor="w").pack(side="left")
        ttk.Entry(f_phase, textvariable=self.phase_var, width=8).pack(side="left", padx=(0, 6))
        ttk.Radiobutton(f_phase, text="rad", variable=self.phase_unit_var, value="rad", command=self._on_param_change).pack(side="left")
        ttk.Radiobutton(f_phase, text="deg", variable=self.phase_unit_var, value="deg", command=self._on_param_change).pack(side="left", padx=4)

        # Duration (seconds)
        self._param_entry(p_box, "Duration (T) [sec]:", self.duration_var, "e.g. 1.0")

        # Target Channel selector
        f_chan = ttk.Frame(p_box)
        f_chan.pack(fill="x", pady=(4, 0))
        ttk.Label(f_chan, text="Assign To:", width=18, anchor="w").pack(side="left")
        ttk.Radiobutton(f_chan, text="Channel 1", variable=self.target_channel, value="1").pack(side="left", padx=4)
        ttk.Radiobutton(f_chan, text="Channel 2", variable=self.target_channel, value="2").pack(side="left", padx=4)

        # Sampling Theorem validation feedback box
        self.theorem_frame = tk.Frame(left_frame, background="#1e2c38", highlightbackground="#38bdf8", highlightthickness=1, padx=8, pady=6)
        self.theorem_frame.pack(fill="x", pady=(0, 8))
        self.theorem_title = tk.Label(self.theorem_frame, text="Sampling Theorem Check", font=("Segoe UI", 9, "bold"), fg="#38bdf8", bg="#1e2c38")
        self.theorem_title.pack(anchor="w")
        self.theorem_text = tk.Label(self.theorem_frame, text="Checking...", font=("Segoe UI", 8), fg="#c9d5dd", bg="#1e2c38", wraplength=340, justify="left")
        self.theorem_text.pack(anchor="w", pady=(2, 0))

        # Generate Action Buttons
        btn_gen_box = ttk.Frame(left_frame)
        btn_gen_box.pack(fill="x", pady=(0, 10))
        ttk.Button(btn_gen_box, text="⚡ Generate Selected Channel", command=self.generate_signal_action).pack(fill="x", pady=2)

        # Dual Channel Management Card
        ch_box = ttk.LabelFrame(left_frame, text=" Channels (Dual Signals) ", padding=8)
        ch_box.pack(fill="x", pady=(0, 8))

        # Channel 1 Card
        self.c1_label = ttk.Label(ch_box, text="Channel 1 (Cyan): Empty", foreground="#38bdf8", font=("Segoe UI", 9, "bold"))
        self.c1_label.pack(anchor="w")
        f_c1_btns = ttk.Frame(ch_box)
        f_c1_btns.pack(fill="x", pady=(2, 6))
        ttk.Button(f_c1_btns, text="Load .txt", width=9, command=lambda: self.load_channel(1)).pack(side="left", padx=2)
        ttk.Button(f_c1_btns, text="Save", width=7, command=lambda: self.save_channel(1)).pack(side="left", padx=2)
        ttk.Button(f_c1_btns, text="Clear", width=7, command=lambda: self.clear_channel(1)).pack(side="left", padx=2)

        # Channel 2 Card
        self.c2_label = ttk.Label(ch_box, text="Channel 2 (Amber): Empty", foreground="#fbbf24", font=("Segoe UI", 9, "bold"))
        self.c2_label.pack(anchor="w")
        f_c2_btns = ttk.Frame(ch_box)
        f_c2_btns.pack(fill="x", pady=(2, 4))
        ttk.Button(f_c2_btns, text="Load .txt", width=9, command=lambda: self.load_channel(2)).pack(side="left", padx=2)
        ttk.Button(f_c2_btns, text="Save", width=7, command=lambda: self.save_channel(2)).pack(side="left", padx=2)
        ttk.Button(f_c2_btns, text="Clear", width=7, command=lambda: self.clear_channel(2)).pack(side="left", padx=2)

        # Quick preset generators
        f_presets = ttk.Frame(left_frame)
        f_presets.pack(fill="x", pady=(2, 0))
        ttk.Button(f_presets, text="Load Demo Pair", command=self.load_demo_pair).pack(side="left", fill="x", expand=True, padx=(0, 2))
        if self.app and hasattr(self.app, "tab1"):
            ttk.Button(f_presets, text="Send to Task 1", command=self.send_to_task1).pack(side="right", fill="x", expand=True, padx=(2, 0))

        # Right Column: Visualization & Samples Table
        right_frame = ttk.Frame(body)
        right_frame.pack(side="left", fill="both", expand=True)

        # Display Toolbar
        toolbar = ttk.Frame(right_frame)
        toolbar.pack(fill="x", pady=(0, 6))

        self.plot_title = ttk.Label(toolbar, text="Dual-Signal Visualization", font=("Segoe UI", 12, "bold"), foreground="#ffffff")
        self.plot_title.pack(side="left")

        # Controls on right: Representation mode & Display targets
        tb_controls = ttk.Frame(toolbar)
        tb_controls.pack(side="right")

        # Display target selector (Signal 1 / Signal 2 / Both)
        ttk.Label(tb_controls, text="View:", font=("Segoe UI", 9, "bold"), foreground="#9aabb8").pack(side="left", padx=(0, 4))
        ttk.Radiobutton(tb_controls, text="Both", variable=self.display_target, value="both", command=self._refresh_plot).pack(side="left", padx=2)
        ttk.Radiobutton(tb_controls, text="Sig 1", variable=self.display_target, value="sig1", command=self._refresh_plot).pack(side="left", padx=2)
        ttk.Radiobutton(tb_controls, text="Sig 2", variable=self.display_target, value="sig2", command=self._refresh_plot).pack(side="left", padx=2)

        ttk.Separator(tb_controls, orient="vertical").pack(side="left", fill="y", padx=8)

        # Representation mode (Continuous vs Discrete vs Both)
        ttk.Label(tb_controls, text="Mode:", font=("Segoe UI", 9, "bold"), foreground="#9aabb8").pack(side="left", padx=(0, 4))
        ttk.Radiobutton(tb_controls, text="Continuous", variable=self.rep_mode, value="continuous", command=self._refresh_plot).pack(side="left", padx=2)
        ttk.Radiobutton(tb_controls, text="Discrete", variable=self.rep_mode, value="discrete", command=self._refresh_plot).pack(side="left", padx=2)
        ttk.Radiobutton(tb_controls, text="Both", variable=self.rep_mode, value="both", command=self._refresh_plot).pack(side="left", padx=2)

        # Canvas Plot
        self.plot = SignalPlot(right_frame)
        self.plot.pack(fill="both", expand=True)

        # Bottom Samples Table (displays both signals side-by-side)
        self.tree_table = ttk.Treeview(
            right_frame,
            columns=("index", "time", "sig1", "sig2"),
            show="headings",
            height=5
        )
        self.tree_table.heading("index", text="Sample (n)")
        self.tree_table.heading("time", text="Time (t = n·Ts)")
        self.tree_table.heading("sig1", text="Channel 1 (Cyan)")
        self.tree_table.heading("sig2", text="Channel 2 (Amber)")

        self.tree_table.column("index", width=80, anchor="center")
        self.tree_table.column("time", width=120, anchor="center")
        self.tree_table.column("sig1", width=160, anchor="center")
        self.tree_table.column("sig2", width=160, anchor="center")
        self.tree_table.pack(fill="x", pady=(8, 0))

    def _param_entry(self, parent: ttk.Frame, label: str, var: tk.StringVar, placeholder: str = "", on_key: object = None) -> None:
        f = ttk.Frame(parent)
        f.pack(fill="x", pady=2)
        ttk.Label(f, text=label, width=18, anchor="w").pack(side="left")
        entry = ttk.Entry(f, textvariable=var, width=12)
        entry.pack(side="left")
        if on_key:
            entry.bind("<KeyRelease>", lambda _e: on_key())

    def set_wave_type(self, wave: str) -> None:
        """Called when menu items 'sine wave' or 'cosine wave' are selected."""
        self.wave_type.set(wave.lower())
        self._update_sampling_check()

    def _on_param_change(self) -> None:
        self._update_sampling_check()

    def _update_sampling_check(self) -> None:
        """Live validation of Nyquist-Shannon sampling theorem."""
        try:
            f_a = float(self.analog_freq_var.get())
            fs = float(self.sampling_freq_var.get())
            is_valid, msg = check_sampling_theorem(f_a, fs)
            if is_valid:
                self.theorem_frame.configure(highlightbackground="#34d399")
                self.theorem_title.configure(text="✔ Nyquist Criterion Satisfied", fg="#34d399")
                self.theorem_text.configure(text=msg, fg="#a7f3d0")
            else:
                self.theorem_frame.configure(highlightbackground="#f87171")
                self.theorem_title.configure(text="⚠ Aliasing Alert (Sampling Theorem)", fg="#f87171")
                self.theorem_text.configure(text=msg, fg="#fecaca")
        except ValueError:
            self.theorem_title.configure(text="Sampling Theorem Check", fg="#9aabb8")
            self.theorem_text.configure(text="Enter numeric values for F and Fs.", fg="#c9d5dd")

    def _parse_phase(self) -> float:
        text = self.phase_var.get().strip().lower()
        # Support pi expressions like 'pi', 'pi/2', 'pi/4', '2*pi'
        try:
            if "pi" in text:
                expr = text.replace("pi", str(math.pi))
                # Safe eval of basic math expressions
                allowed = set("0123456789.+-*/() ")
                if all(c in allowed for c in expr):
                    return float(eval(expr, {"__builtins__": None}, {}))
            return float(text)
        except Exception:
            raise ValueError(f"Invalid phase value: '{text}'")

    def generate_signal_action(self) -> None:
        """Generate signal according to inputs and assign to chosen channel."""
        try:
            amp = float(self.amplitude_var.get())
            f_analog = float(self.analog_freq_var.get())
            fs = float(self.sampling_freq_var.get())
            dur = float(self.duration_var.get())
            phase = self._parse_phase()
            p_unit = self.phase_unit_var.get()
            w_type = self.wave_type.get()
        except ValueError as exc:
            messagebox.showerror("Invalid Input", str(exc))
            return

        is_valid, warn_msg = check_sampling_theorem(f_analog, fs)
        if not is_valid:
            # Let user know about aliasing per requirement hint
            resp = messagebox.askokcancel(
                "Sampling Theorem Warning",
                f"{warn_msg}\n\nDo you want to proceed anyway with this aliased signal?"
            )
            if not resp:
                return

        target_ch = int(self.target_channel.get())
        label_ch = f"Ch{target_ch}: {w_type.capitalize()} (F={f_analog:g}Hz, Fs={fs:g}Hz)"

        signal = generate_sinusoidal(
            wave_type=w_type,
            amplitude=amp,
            phase=phase,
            analog_freq=f_analog,
            sampling_freq=fs,
            duration=dur,
            phase_unit=p_unit,
            name=label_ch,
        )

        if target_ch == 1:
            self.signal1 = signal
            self.c1_label.configure(text=f"Channel 1: {signal.name}")
        else:
            self.signal2 = signal
            self.c2_label.configure(text=f"Channel 2: {signal.name}")

        self._refresh_plot()
        if self.app and hasattr(self.app, "set_status"):
            self.app.set_status(f"Generated {signal.name} with {len(signal.indices)} samples into Channel {target_ch}.")

    def _refresh_plot(self) -> None:
        """Render the appropriate signals and update the table."""
        target = self.display_target.get()
        mode = self.rep_mode.get()

        if target == "both":
            self.plot.show_dual(self.signal1, self.signal2, mode=mode)
            title = "Simultaneous Dual-Signal Plot"
        elif target == "sig1":
            self.plot.show_signal(self.signal1 or Signal([], [], ""), mode=mode)
            title = "Channel 1 Plot"
        else:
            self.plot.show_signal(self.signal2 or Signal([], [], ""), mode=mode)
            title = "Channel 2 Plot"

        self.plot_title.configure(text=f"{title} ({mode.capitalize()} Mode)")
        self._refresh_table()

    def _refresh_table(self) -> None:
        """Populate the bottom table with samples from both channels."""
        self.tree_table.delete(*self.tree_table.get_children())
        s1 = self.signal1
        s2 = self.signal2

        all_indices = sorted(set((s1.indices if s1 else []) + (s2.indices if s2 else [])))
        if not all_indices:
            return

        d1 = s1.to_dict() if s1 else {}
        d2 = s2.to_dict() if s2 else {}

        try:
            fs = float(self.sampling_freq_var.get())
        except ValueError:
            fs = 1.0

        for n in all_indices:
            t_val = f"{n / fs:.4g}s"
            v1_str = f"{d1[n]:.4g}" if n in d1 else "—"
            v2_str = f"{d2[n]:.4g}" if n in d2 else "—"
            self.tree_table.insert("", "end", values=(n, t_val, v1_str, v2_str))

    def load_channel(self, channel: int) -> None:
        path = filedialog.askopenfilename(
            title=f"Load Signal File for Channel {channel}",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            sig = read_signal(path)
            sig.name = f"Ch{channel}: {sig.name}"
            if channel == 1:
                self.signal1 = sig
                self.c1_label.configure(text=f"Channel 1: {sig.name}")
            else:
                self.signal2 = sig
                self.c2_label.configure(text=f"Channel 2: {sig.name}")
            self._refresh_plot()
            if self.app and hasattr(self.app, "set_status"):
                self.app.set_status(f"Loaded {sig.name} into Channel {channel}.")
        except Exception as exc:
            messagebox.showerror("Error loading signal", str(exc))

    def save_channel(self, channel: int) -> None:
        sig = self.signal1 if channel == 1 else self.signal2
        if not sig or not sig.indices:
            messagebox.showinfo("No Signal", f"Channel {channel} is currently empty.")
            return

        path = filedialog.asksaveasfilename(
            title=f"Save Channel {channel} Signal",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            write_signal(path, sig, header_format="course")
            messagebox.showinfo("Saved", f"Signal saved successfully to {Path(path).name}!")
        except Exception as exc:
            messagebox.showerror("Error saving signal", str(exc))

    def clear_channel(self, channel: int) -> None:
        if channel == 1:
            self.signal1 = None
            self.c1_label.configure(text="Channel 1 (Cyan): Empty")
        else:
            self.signal2 = None
            self.c2_label.configure(text="Channel 2 (Amber): Empty")
        self._refresh_plot()

    def load_demo_pair(self) -> None:
        """Load an educational demo pair: Sine (5Hz) and Cosine (5Hz) sampled at 40Hz."""
        fs = 40.0
        dur = 1.0
        self.signal1 = generate_sinusoidal(
            wave_type="sine", amplitude=1.0, phase=0.0,
            analog_freq=5.0, sampling_freq=fs, duration=dur,
            name="Ch1: Sine (5Hz, Fs=40Hz)"
        )
        self.signal2 = generate_sinusoidal(
            wave_type="cosine", amplitude=0.8, phase=0.0,
            analog_freq=5.0, sampling_freq=fs, duration=dur,
            name="Ch2: Cosine (5Hz, Fs=40Hz)"
        )
        self.c1_label.configure(text=f"Channel 1: {self.signal1.name}")
        self.c2_label.configure(text=f"Channel 2: {self.signal2.name}")
        self.display_target.set("both")
        self._refresh_plot()
        if self.app and hasattr(self.app, "set_status"):
            self.app.set_status("Loaded demo Sine and Cosine pair for simultaneous comparison.")

    def send_to_task1(self) -> None:
        """Transfer active generated signal to Task 1 panel for operations."""
        if not self.app or not hasattr(self.app, "task1"):
            messagebox.showinfo("Not Available", "Task 1 is not loaded in this session.")
            return

        active_sig = self.signal1 or self.signal2
        if not active_sig:
            messagebox.showinfo("No Signal", "Please generate at least one signal first.")
            return

        t1 = self.app.task1
        t1.signals.append(active_sig)
        rng = f"{active_sig.indices[0]} … {active_sig.indices[-1]}" if active_sig.indices else "empty"
        t1.tree.insert("", "end", iid=str(len(t1.signals) - 1), text=active_sig.name,
                       values=(len(active_sig.indices), rng))
        # Switch tab to Task 1
        if hasattr(self.app, "notebook"):
            self.app.notebook.select(self.app.tab1)
        self.app.display(active_sig)
        self.app.set_status(f"Sent {active_sig.name} to Task 1 operations!")
