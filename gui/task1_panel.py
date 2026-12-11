"""Task 1 Panel: Signal loading, operations, and test runner."""

from __future__ import annotations

from .sidebar import sidebar_controls

from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from dsp.signal import Signal, read_signal, write_signal
from dsp.operations import (
    add_signals,
    multiply_signal,
    subtract_signals,
    shift_signal,
    fold_signal,
)


class Task1Panel(ttk.Frame):
    """Panel containing all Task 1 controls and logic."""
    def __init__(self, master: tk.Misc, app: object, **kwargs: object):
        super().__init__(master, **kwargs)
        self.app = app
        self.signals: list[Signal] = []
        self._build_ui()

    def _build_ui(self) -> None:
        # Left sidebar with operations
        sidebar = sidebar_controls(self, 340, 16)

        ttk.Button(sidebar, text="＋  Load Signal (.txt)", command=self.load_signals).pack(fill="x", pady=(0, 6))

        ttk.Label(sidebar, text="LOADED SIGNALS", style="Section.TLabel").pack(anchor="w", pady=(4, 4))
        self.tree = ttk.Treeview(sidebar, columns=("samples", "range"), show="tree headings", height=6)
        self.tree.heading("#0", text="Signal Name")
        self.tree.heading("samples", text="N")
        self.tree.heading("range", text="Range [n]")
        self.tree.column("#0", width=140)
        self.tree.column("samples", width=45, anchor="center")
        self.tree.column("range", width=105, anchor="center")
        self.tree.pack(fill="x")
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        btn_row = ttk.Frame(sidebar)
        btn_row.pack(fill="x", pady=(4, 8))
        ttk.Button(btn_row, text="View Selected", command=self.view_selected).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(btn_row, text="Remove", command=self.remove_selected).pack(side="right", fill="x", expand=True)

        ttk.Separator(sidebar).pack(fill="x", pady=6)
        ttk.Label(sidebar, text="OPERATIONS", style="Section.TLabel").pack(anchor="w", pady=(2, 4))

        # Multiply
        self.factor = tk.StringVar(value="5")
        self._operation_row(sidebar, "Multiply (Scale) ×", self.factor, "Multiply", self.scale_selected)

        # Delay / Advance
        self.k_value = tk.StringVar(value="3")
        shift_frame = ttk.Frame(sidebar)
        shift_frame.pack(fill="x", pady=3)
        ttk.Label(shift_frame, text="Steps k:").pack(side="left")
        ttk.Entry(shift_frame, textvariable=self.k_value, width=5).pack(side="left", padx=4)
        ttk.Button(shift_frame, text="Delay x[n-k]", command=lambda: self.shift_selected(False)).pack(side="left", padx=2, fill="x", expand=True)
        ttk.Button(shift_frame, text="Advance x[n+k]", command=lambda: self.shift_selected(True)).pack(side="right", fill="x", expand=True)

        # Fold
        ttk.Button(sidebar, text="Fold Signal  x[−n]", command=self.fold_selected).pack(fill="x", pady=(4, 6))

        ttk.Separator(sidebar).pack(fill="x", pady=6)
        ttk.Label(sidebar, text="COMBINE SIGNALS", style="Section.TLabel").pack(anchor="w", pady=(2, 4))

        ttk.Button(sidebar, text="＋  Add Signals (Selected or All)", command=self.sum_signals).pack(fill="x", pady=2)
        ttk.Button(sidebar, text="−  Subtract Signals (A − B)", command=self.subtract_dialog).pack(fill="x", pady=2)

        ttk.Separator(sidebar).pack(fill="x", pady=8)
        ttk.Button(sidebar, text="🧪 Run Lab 1 Verification Tests", command=self.run_tests_dialog).pack(fill="x", pady=2)

    @staticmethod
    def _operation_row(parent: ttk.Frame, label: str, variable: tk.StringVar, button: str, command: object) -> None:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=3)
        ttk.Label(row, text=label).pack(side="left")
        ttk.Entry(row, textvariable=variable, width=6).pack(side="left", padx=4)
        ttk.Button(row, text=button, command=command).pack(side="right", fill="x", expand=True)

    def _on_tree_select(self, _event: tk.Event) -> None:
        selected = self.selected_signals()
        if len(selected) == 1:
            self.app.display(selected[0])

    def load_signals(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Choose signal text files",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not paths:
            return
        loaded = 0
        last_sig = None
        for path in paths:
            try:
                signal = read_signal(path)
                self.signals.append(signal)
                rng = f"{signal.indices[0]} … {signal.indices[-1]}" if signal.indices else "empty"
                self.tree.insert("", "end", iid=str(len(self.signals) - 1), text=signal.name,
                                 values=(len(signal.indices), rng))
                loaded += 1
                last_sig = signal
            except (OSError, ValueError) as exc:
                messagebox.showerror("Could not load signal", f"{Path(path).name}:\n{exc}")
        if last_sig:
            self.app.display(last_sig)
        self.app.set_status(f"Loaded {loaded} signal{'s' if loaded != 1 else ''}.")

    def selected_signals(self) -> list[Signal]:
        return [self.signals[int(iid)] for iid in self.tree.selection() if int(iid) < len(self.signals)]

    def view_selected(self) -> None:
        sig = self.selected_one()
        if sig:
            self.app.display(sig)

    def remove_selected(self) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        selected_iids = {int(iid) for iid in selection}
        self.signals = [sig for i, sig in enumerate(self.signals) if i not in selected_iids]
        for item in self.tree.get_children():
            self.tree.delete(item)
        for index, signal in enumerate(self.signals):
            rng = f"{signal.indices[0]} … {signal.indices[-1]}" if signal.indices else "empty"
            self.tree.insert("", "end", iid=str(index), text=signal.name,
                             values=(len(signal.indices), rng))
        self.app.set_status("Removed selected signal(s).")
        if self.signals:
            self.app.display(self.signals[-1])
        else:
            self.app.clear_display()

    def selected_one(self) -> Signal | None:
        chosen = self.selected_signals()
        if len(chosen) == 1:
            return chosen[0]
        if self.app.active_signal:
            return self.app.active_signal
        if self.signals:
            return self.signals[0]
        messagebox.showinfo("Select a signal", "Please load or select an input signal first.")
        return None

    def scale_selected(self) -> None:
        signal = self.selected_one()
        if signal:
            try:
                factor = float(self.factor.get())
                self.app.display(multiply_signal(signal, factor))
            except ValueError:
                messagebox.showerror("Invalid factor", "Please enter a valid numeric scale factor.")

    def shift_selected(self, advance: bool) -> None:
        signal = self.selected_one()
        if signal:
            try:
                k = int(self.k_value.get())
                if k < 0:
                    raise ValueError
                self.app.display(shift_signal(signal, k, advance=advance))
            except ValueError:
                messagebox.showerror("Invalid k", "Enter a non-negative integer for step count k.")

    def fold_selected(self) -> None:
        signal = self.selected_one()
        if signal:
            self.app.display(fold_signal(signal))

    def sum_signals(self) -> None:
        selected = self.selected_signals()
        inputs = selected if len(selected) >= 2 else [s for s in self.signals if s is not None]
        if not inputs:
            messagebox.showinfo("No signals", "Please load at least one signal first.")
            return
        self.app.display(add_signals(inputs))

    def subtract_dialog(self) -> None:
        if len(self.signals) < 2:
            messagebox.showinfo("Need 2 signals", "Please load at least two signals to perform subtraction.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Subtract Signals (A − B)")
        dialog.geometry("380x200")
        dialog.resizable(False, False)
        dialog.configure(background="#17232d")
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text="Select signals to subtract:", font=("Segoe UI", 11, "bold")).pack(pady=(14, 10))

        names = [f"{i}: {s.name}" for i, s in enumerate(self.signals)]
        chosen = self.selected_signals()
        idx_a = self.signals.index(chosen[0]) if len(chosen) >= 1 else 0
        idx_b = self.signals.index(chosen[1]) if len(chosen) >= 2 else (1 if len(self.signals) > 1 else 0)

        f_a = ttk.Frame(dialog)
        f_a.pack(fill="x", padx=20, pady=4)
        ttk.Label(f_a, text="Signal A (first):").pack(side="left")
        cb_a = ttk.Combobox(f_a, values=names, state="readonly", width=24)
        cb_a.current(idx_a)
        cb_a.pack(side="right")

        f_b = ttk.Frame(dialog)
        f_b.pack(fill="x", padx=20, pady=4)
        ttk.Label(f_b, text="Signal B (second):").pack(side="left")
        cb_b = ttk.Combobox(f_b, values=names, state="readonly", width=24)
        cb_b.current(idx_b)
        cb_b.pack(side="right")

        def apply_sub() -> None:
            a_idx = cb_a.current()
            b_idx = cb_b.current()
            sig_a = self.signals[a_idx]
            sig_b = self.signals[b_idx]
            dialog.destroy()
            self.app.display(subtract_signals(sig_a, sig_b))

        btn_box = ttk.Frame(dialog)
        btn_box.pack(pady=(14, 0))
        ttk.Button(btn_box, text="Subtract (A − B)", command=apply_sub).pack(side="left", padx=4)
        ttk.Button(btn_box, text="Cancel", command=dialog.destroy).pack(side="left", padx=4)

    def run_tests_dialog(self) -> None:
        """Run verification tests against lab fixtures and display report."""
        test_dir = Path(__file__).resolve().parent.parent / "Lab1" / "Task 1 testcases and testing functions"
        if not test_dir.exists():
            messagebox.showerror("Tests not found", f"Could not find testcases directory at:\n{test_dir}")
            return

        def read_expected(path: Path) -> tuple[list[int], list[float]]:
            lines = [l.strip() for l in path.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
            indices, samples = [], []
            for l in lines[3:]:
                parts = l.split()
                if len(parts) == 2:
                    indices.append(int(parts[0]))
                    samples.append(float(parts[1]))
            return indices, samples

        try:
            s1 = read_signal(test_dir / "Signal1.txt")
            s2 = read_signal(test_dir / "Signal2.txt")
        except Exception as exc:
            messagebox.showerror("Error loading test inputs", str(exc))
            return

        test_cases = [
            ("Addition (Signal1 + Signal2)", add_signals([s1, s2]), test_dir / "add.txt"),
            ("Subtraction (Signal1 − Signal2)", subtract_signals(s1, s2), test_dir / "subtract.txt"),
            ("Multiplication × 5", multiply_signal(s1, 5), test_dir / "mul5.txt"),
            ("Advance by 3 (x[n+3])", shift_signal(s1, 3, advance=True), test_dir / "advance3.txt"),
            ("Delay by 3 (x[n-3])", shift_signal(s1, 3, advance=False), test_dir / "delay3.txt"),
            ("Folding (x[−n])", fold_signal(s1), test_dir / "folding.txt"),
        ]

        report_win = tk.Toplevel(self)
        report_win.title("Lab 1 Verification Tests")
        report_win.geometry("560x420")
        report_win.configure(background="#17232d")
        report_win.transient(self)

        ttk.Label(report_win, text="Lab 1 Test Verification Results", font=("Segoe UI", 13, "bold"), foreground="#ffffff").pack(pady=(14, 4))
        ttk.Label(report_win, text="Comparing operations against provided test fixtures", style="Hint.TLabel").pack(pady=(0, 10))

        tree = ttk.Treeview(report_win, columns=("status", "samples"), show="tree headings", height=7)
        tree.heading("#0", text="Operation")
        tree.heading("status", text="Result")
        tree.heading("samples", text="Samples Match")
        tree.column("#0", width=240)
        tree.column("status", width=90, anchor="center")
        tree.column("samples", width=110, anchor="center")
        tree.pack(fill="x", padx=16, pady=4)

        all_passed = True
        computed_signals: dict[str, Signal] = {}

        for name, result_sig, exp_path in test_cases:
            exp_i, exp_s = read_expected(exp_path)
            idx_match = (result_sig.indices == exp_i)
            val_match = len(result_sig.samples) == len(exp_s) and all(abs(a - b) < 0.01 for a, b in zip(result_sig.samples, exp_s))
            passed = idx_match and val_match
            if not passed:
                all_passed = False
            status_text = "✓ PASSED" if passed else "✗ FAILED"
            match_text = f"{len(result_sig.indices)}/{len(exp_i)}"
            tree.insert("", "end", iid=name, text=name, values=(status_text, match_text))
            computed_signals[name] = result_sig

        res_box = ttk.Frame(report_win)
        res_box.pack(fill="x", padx=16, pady=10)
        final_msg = "🎉 All 6 test cases passed successfully! Code is 100% verified." if all_passed else "Some test cases failed."
        final_color = "#34d399" if all_passed else "#f87171"
        ttk.Label(res_box, text=final_msg, font=("Segoe UI", 10, "bold"), foreground=final_color).pack(anchor="w")

        def load_selected_test() -> None:
            sel = tree.selection()
            if sel and sel[0] in computed_signals:
                self.app.display(computed_signals[sel[0]])
                report_win.destroy()

        btn_box = ttk.Frame(report_win)
        btn_box.pack(pady=8)
        ttk.Button(btn_box, text="Load Selected into Plot", command=load_selected_test).pack(side="left", padx=4)
        ttk.Button(btn_box, text="Close", command=report_win.destroy).pack(side="left", padx=4)
