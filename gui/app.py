"""Main DSP Signal Lab desktop application integrating Tasks 1, 2, 3, 5, 6, 7, and 8 with tabbed architecture."""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from dsp.signal import Signal, write_signal
from .plot import SignalPlot
from .task7_panel import Task7Panel
from .task8_panel import Task8Panel
from .task1_panel import Task1Panel
from .task2_panel import Task2Panel
from .task3_panel import Task3Panel
from .task6_panel import Task6Panel
from .task5_panel import Task5Panel


class SignalLabApp(tk.Tk):
    """Main application window uniting Tasks 1, 2, 3, 5, 6, 7, and 8 under one workstation."""

    def __init__(self) -> None:
        super().__init__()
        self.title("DSP Signal Lab - Digital Signal Processing Suite")
        self.geometry("1220x800")
        self.minsize(980, 660)
        self.configure(background="#17232d")

        self.active_signal: Signal | None = None
        self._setup_styles()
        self._build_menu()
        self._build_ui()

    def _setup_styles(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#17232d")
        style.configure("TLabel", background="#17232d", foreground="#e6edf2", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground="#ffffff")
        style.configure("Subtitle.TLabel", font=("Segoe UI", 10), foreground="#9aabb8")
        style.configure("Section.TLabel", font=("Segoe UI", 10, "bold"), foreground="#38bdf8")
        style.configure("Hint.TLabel", foreground="#8a9ba8", font=("Segoe UI", 9))
        style.configure("TButton", padding=(8, 5), font=("Segoe UI", 9))
        style.configure("Treeview", rowheight=24, background="#101820", fieldbackground="#101820", foreground="#e6edf2")
        style.configure("Treeview.Heading", background="#263744", foreground="#e6edf2", font=("Segoe UI", 9, "bold"))
        style.configure("TNotebook", background="#17232d", borderwidth=0)
        style.configure("TNotebook.Tab", background="#101820", foreground="#9aabb8", padding=(16, 7), font=("Segoe UI", 9, "bold"))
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
        file_menu.add_command(label="Load Signal into Task 1 (.txt)", command=lambda: self.task1.load_signals())
        file_menu.add_command(label="Save Active Signal", command=self.save_result)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        menubar.add_cascade(label="File", menu=file_menu)

        # MANDATORY SPECIFICATION: Menu named "Signal Generation" with items "sine wave" and "cosine wave"
        sig_gen_menu = tk.Menu(menubar, tearoff=0)
        sig_gen_menu.add_command(label="sine wave", command=self.on_menu_sine_wave)
        sig_gen_menu.add_command(label="cosine wave", command=self.on_menu_cosine_wave)
        menubar.add_cascade(label="Signal Generation", menu=sig_gen_menu)

        # Quantization menu
        quant_menu = tk.Menu(menubar, tearoff=0)
        quant_menu.add_command(label="Quantize with 2 bits (4 levels)", command=lambda: self.on_menu_quantize(2))
        quant_menu.add_command(label="Quantize with 3 bits (8 levels)", command=lambda: self.on_menu_quantize(3))
        quant_menu.add_command(label="Quantize with 4 bits (16 levels)", command=lambda: self.on_menu_quantize(4))
        quant_menu.add_command(label="Quantize with 8 bits (256 levels)", command=lambda: self.on_menu_quantize(8))
        quant_menu.add_separator()
        quant_menu.add_command(label="Switch to Task 3 (Quantizer)", command=lambda: self.notebook.select(self.tab3))
        menubar.add_cascade(label="Quantization", menu=quant_menu)

        # Task 5: Filtering & Convolution menu
        task5_menu = tk.Menu(menubar, tearoff=0)
        task5_menu.add_command(label="Moving Average (Window = 3)", command=lambda: self.on_menu_moving_average(3))
        task5_menu.add_command(label="Moving Average (Window = 5)", command=lambda: self.on_menu_moving_average(5))
        task5_menu.add_separator()
        task5_menu.add_command(label="First Derivative (Sharpening)", command=self.on_menu_first_derivative)
        task5_menu.add_command(label="Second Derivative (Sharpening)", command=self.on_menu_second_derivative)
        task5_menu.add_separator()
        task5_menu.add_command(label="Convolve Two Signals", command=self.on_menu_convolution)
        task5_menu.add_separator()
        task5_menu.add_command(label="Switch to Task 5 (Smoothing, Sharpening & Conv)", command=lambda: self.notebook.select(self.tab5))
        menubar.add_cascade(label="Task 5", menu=task5_menu)

        # Task 6: Fourier Transform (DFT / IDFT) menu
        task6_menu = tk.Menu(menubar, tearoff=0)
        task6_menu.add_command(label="Apply Fourier Transform (DFT)...", command=self.on_menu_apply_dft)
        task6_menu.add_command(label="Reconstruct Signal (IDFT)", command=self.on_menu_reconstruct_idft)
        task6_menu.add_separator()
        task6_menu.add_command(label="Switch to Task 6 (Fourier Transform)", command=lambda: self.notebook.select(self.tab6))
        menubar.add_cascade(label="Task 6 (Fourier)", menu=task6_menu)

        # Tasks menu
        tasks_menu = tk.Menu(menubar, tearoff=0)
        tasks_menu.add_command(label="Switch to Task 1 (Operations)", command=lambda: self.notebook.select(self.tab1))
        tasks_menu.add_command(label="Switch to Task 2 (Generation & Dual Plot)", command=lambda: self.notebook.select(self.tab2))
        tasks_menu.add_command(label="Switch to Task 3 (Quantization & Encoding)", command=lambda: self.notebook.select(self.tab3))
        tasks_menu.add_command(label="Switch to Task 5 (Smoothing, Sharpening & Conv)", command=lambda: self.notebook.select(self.tab5))
        tasks_menu.add_command(label="Switch to Task 6 (Fourier Transform DFT/IDFT)", command=lambda: self.notebook.select(self.tab6))
        tasks_menu.add_command(label="Task 7: Correlation", command=lambda: self.notebook.select(self.task7))
        tasks_menu.add_command(label="Task 8: FIR filters", command=lambda: self.notebook.select(self.task8))
        menubar.add_cascade(label="Tasks", menu=tasks_menu)

        # Verification menu
        test_menu = tk.Menu(menubar, tearoff=0)
        test_menu.add_command(label="Run Lab 1 Verification Tests", command=lambda: self.task1.run_tests_dialog())
        test_menu.add_command(label="Run Task 5 Verification Tests (CompareSignals)", command=lambda: self.task5.run_tests_dialog())
        test_menu.add_command(label="Run Task 6 Verification Tests (DFT / IDFT)", command=lambda: self.task6.run_tests_dialog())
        menubar.add_cascade(label="Verification", menu=test_menu)

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=(18, 14))
        root.pack(fill="both", expand=True)

        # Header bar
        header = ttk.Frame(root)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(header, text="DSP Signal Lab", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="Digital Signal Processing Workstation",
            style="Subtitle.TLabel"
        ).pack(anchor="w")

        # Main notebook for tasks
        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True)

        # Tab 1: Task 1 Operations
        self.tab1 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab1, text="Task 1: Operations")
        self._build_task1_tab(self.tab1)

        # Tab 2: Task 2 Generation & Multi-Signal Plot
        self.tab2 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab2, text="Task 2: Generation")
        self._build_task2_tab(self.tab2)

        # Tab 3: Task 3 Quantization & Encoding
        self.tab3 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab3, text="Task 3: Quantization")
        self._build_task3_tab(self.tab3)

        # Tab 5: Task 5 Smoothing, Sharpening & Convolution
        self.tab5 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab5, text="Task 5: Convolution")
        self._build_task5_tab(self.tab5)

        # Tab 6: Task 6 Fourier Transform (DFT & IDFT)
        self.tab6 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab6, text="Task 6: Fourier")
        self._build_task6_tab(self.tab6)
        self.task7 = Task7Panel(self.notebook)
        self.task8 = Task8Panel(self.notebook)
        self.notebook.add(self.task7, text="Task 7: Correlation")
        self.notebook.add(self.task8, text="Task 8: FIR filters")

        # Status footer
        self.status = ttk.Label(
            root,
            text="Ready.",
            style="Hint.TLabel"
        )
        self.status.pack(anchor="w", pady=(8, 0))

    def _build_task1_tab(self, parent: ttk.Frame) -> None:
        body = ttk.Frame(parent)
        body.pack(fill="both", expand=True, pady=(8, 0))

        # Task 1 panel (left sidebar)
        self.task1 = Task1Panel(body, app=self)
        self.task1.pack(side="left", fill="y")

        # Right visualization area
        display = ttk.Frame(body)
        display.pack(side="left", fill="both", expand=True)

        disp_header = ttk.Frame(display)
        disp_header.pack(fill="x", pady=(0, 6))
        self.result_label = ttk.Label(disp_header, text="Signal Plot", font=("Segoe UI", 12, "bold"), foreground="#ffffff")
        self.result_label.pack(side="left")

        # View mode controls
        controls_right = ttk.Frame(disp_header)
        controls_right.pack(side="right")

        self.view_mode = tk.StringVar(value="stem")
        ttk.Radiobutton(controls_right, text="Stem (Discrete)", variable=self.view_mode, value="stem", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Line (Continuous)", variable=self.view_mode, value="line", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Radiobutton(controls_right, text="Both", variable=self.view_mode, value="both", command=self._update_plot_mode).pack(side="left", padx=2)
        ttk.Button(controls_right, text="💾 Save Result", command=self.save_result).pack(side="left", padx=(10, 0))

        # Canvas plot
        self.plot = SignalPlot(display)
        self.plot.pack(fill="both", expand=True)

        # Samples table
        self.data = ttk.Treeview(display, columns=("index", "value"), show="headings", height=5)
        self.data.heading("index", text="Sample Index (n)")
        self.data.heading("value", text="Amplitude Value (x[n])")
        self.data.column("index", width=120, anchor="center")
        self.data.column("value", width=180, anchor="center")
        self.data.pack(fill="x", pady=(8, 0))

    def _build_task2_tab(self, parent: ttk.Frame) -> None:
        self.task2 = Task2Panel(parent, app=self)
        self.task2.pack(fill="both", expand=True, pady=(8, 0))

    def _build_task3_tab(self, parent: ttk.Frame) -> None:
        self.task3 = Task3Panel(parent, app=self)
        self.task3.pack(fill="both", expand=True, pady=(8, 0))

    def _build_task6_tab(self, parent: ttk.Frame) -> None:
        self.task6 = Task6Panel(parent, app=self)
        self.task6.pack(fill="both", expand=True, pady=(8, 0))

    def _build_task5_tab(self, parent: ttk.Frame) -> None:
        self.task5 = Task5Panel(parent, app=self)
        self.task5.pack(fill="both", expand=True, pady=(8, 0))

    def on_menu_sine_wave(self) -> None:
        """Switch to Task 2 and preselect Sine Wave."""
        self.notebook.select(self.tab2)
        self.task2.set_wave_type("sine")
        self.set_status("Switched to Task 2: Selected Sine Wave from 'Signal Generation' menu.")

    def on_menu_cosine_wave(self) -> None:
        """Switch to Task 2 and preselect Cosine Wave."""
        self.notebook.select(self.tab2)
        self.task2.set_wave_type("cosine")
        self.set_status("Switched to Task 2: Selected Cosine Wave from 'Signal Generation' menu.")

    def on_menu_quantize(self, bits: int = 3) -> None:
        """Switch to Task 3 and quantize with specified bits."""
        self.notebook.select(self.tab3)
        self.task3.param_mode.set("bits")
        self.task3.bits_var.set(str(bits))
        self.task3.levels_var.set(str(2 ** bits))
        self.task3.run_quantization()
        self.set_status(f"Switched to Task 3: Quantized signal with {bits} bits ({2 ** bits} levels).")

    def on_menu_moving_average(self, window_size: int = 3) -> None:
        """Switch to Task 5 and run moving average with specified window size."""
        self.notebook.select(self.tab5)
        self.task5.window_size_var.set(str(window_size))
        self.task5.run_moving_average()

    def on_menu_first_derivative(self) -> None:
        """Switch to Task 5 and compute first derivative."""
        self.notebook.select(self.tab5)
        self.task5.run_first_derivative()

    def on_menu_second_derivative(self) -> None:
        """Switch to Task 5 and compute second derivative."""
        self.notebook.select(self.tab5)
        self.task5.run_second_derivative()

    def on_menu_convolution(self) -> None:
        """Switch to Task 5 and compute convolution."""
        self.notebook.select(self.tab5)
        self.task5.run_convolution()

    def on_menu_apply_dft(self, sampling_freq: float | None = None) -> None:
        """Switch to Task 6 and apply DFT (asking user for Fs in Hz when omitted)."""
        self.notebook.select(self.tab6)
        if sampling_freq is None:
            self.task6.apply_dft_action(force_prompt=True)
        else:
            self.task6.apply_dft_action(sampling_freq=sampling_freq)

    def on_menu_reconstruct_idft(self) -> None:
        """Switch to Task 6 and reconstruct signal via IDFT."""
        self.notebook.select(self.tab6)
        self.task6.reconstruct_idft_action()

    def _update_plot_mode(self) -> None:
        self.plot.set_mode(self.view_mode.get())

    def display(self, signal: Signal) -> None:
        self.active_signal = signal
        self.result_label.configure(text=f"Displaying: {signal.name}  ({len(signal.indices)} samples)")
        self.plot.show_signal(signal, mode=self.view_mode.get())
        self.data.delete(*self.data.get_children())
        for index, value in zip(signal.indices, signal.samples):
            self.data.insert("", "end", values=(index, f"{value:g}"))
        self.set_status(f"Active signal: {signal.name} ({len(signal.indices)} samples).")

    def clear_display(self) -> None:
        self.active_signal = None
        self.result_label.configure(text="Signal Plot")
        self.plot.show_signal(Signal([], [], ""))
        self.data.delete(*self.data.get_children())

    def set_status(self, text: str) -> None:
        if hasattr(self, "status") and self.status:
            self.status.configure(text=text)

    def save_result(self) -> None:
        if not self.active_signal:
            messagebox.showinfo("No result", "No active signal to save.")
            return

        save_win = tk.Toplevel(self)
        save_win.title("Save Signal")
        save_win.geometry("380x190")
        save_win.resizable(False, False)
        save_win.configure(background="#17232d")
        save_win.transient(self)
        save_win.grab_set()

        ttk.Label(save_win, text=f"Save '{self.active_signal.name}':", font=("Segoe UI", 11, "bold")).pack(pady=(12, 6))

        fmt_var = tk.StringVar(value="course")
        f_fmt = ttk.Frame(save_win)
        f_fmt.pack(padx=20, pady=4, anchor="w")
        ttk.Radiobutton(
            f_fmt,
            text="Course/Lab format (3-line header: 0, 0, N)\n- Recommended for lab test functions",
            variable=fmt_var,
            value="course"
        ).pack(anchor="w", pady=2)
        ttk.Radiobutton(
            f_fmt,
            text="Simple format (1-line header: N)\n- Described in Task 1 specification",
            variable=fmt_var,
            value="simple"
        ).pack(anchor="w", pady=2)

        def proceed_save() -> None:
            fmt = fmt_var.get()
            save_win.destroy()
            path = filedialog.asksaveasfilename(
                title="Save Signal File",
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if path:
                try:
                    write_signal(path, self.active_signal, header_format=fmt)
                    self.set_status(f"Saved signal to {Path(path).name} in {fmt} format.")
                    messagebox.showinfo("Saved", f"Signal saved successfully to:\n{Path(path).name}")
                except Exception as err:
                    messagebox.showerror("Save error", f"Could not save file:\n{err}")

        btn_box = ttk.Frame(save_win)
        btn_box.pack(pady=(10, 0))
        ttk.Button(btn_box, text="Choose Path & Save", command=proceed_save).pack(side="left", padx=4)
        ttk.Button(btn_box, text="Cancel", command=save_win.destroy).pack(side="left", padx=4)
