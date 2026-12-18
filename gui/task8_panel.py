import tkinter as tk
from tkinter import filedialog, ttk
from core.task7_operations import load_record
from core.task8_operations import design_filter, filter_both, read_specs
from core import task8_operations as fir
from core.task5_operations import convolve_signals
from core.task6_operations import fourier_transform
from core.lab_checks import FIR, fir_checks
from core.signal_io import write_signal
from .lab_panel import LabPanel


class Task8Panel(LabPanel):
    calculations = {
        "FIR coefficients and symmetry": design_filter,
        "Window selection from attenuation": fir.select_window,
        "Filter length N": fir.filter_length,
        "Cutoff adjustment and normalization": fir.normalized_edges,
        "Ideal impulse response hd[n]": fir.ideal_response,
        "Window weights w[n]": fir.window_weight,
        "Direct convolution (Task 5)": convolve_signals,
        "Zero padding, DFT product and IDFT": filter_both,
        "Shared DFT and IDFT formula (Task 6)": fourier_transform,
    }

    def __init__(self, parent):
        super().__init__(parent)
        self.button("Show calculation code", self.show_calculation_code)
        self.source = self.field("Signal to filter", FIR / "Testcase 2/ecg400.txt", filedialog.askopenfilename)
        self.kind = tk.StringVar(self, value="Low pass")
        ttk.Label(self.controls, text="Filter type").pack(anchor="w")
        ttk.Combobox(self.controls, state="readonly", textvariable=self.kind,
                     values=("Low pass", "High pass", "Band pass", "Band stop")).pack(fill="x")
        self.params = {
            "fs": self.field("Sampling frequency (Hz)", 8000),
            "fc": self.field("Cutoff (Hz) - low/high pass", 1500),
            "f1": self.field("Lower edge (Hz) - band filters", 150),
            "f2": self.field("Upper edge (Hz) - band filters", 250),
            "stopbandattenuation": self.field("Stopband attenuation (dB)", 50),
            "transitionband": self.field("Transition width (Hz)", 500),
        }
        self.button("Load filter specifications", self.load_specs)
        self.button("Plot coefficients", self.plot_coefficients)
        self.button("Filter and plot both methods", self.filter_signal)
        self.button("Save coefficients as text", self.save_coefficients)
        self.button("Verify all FIR cases", lambda: self.verify(fir_checks))

    def load_specs(self):
        path = filedialog.askopenfilename(parent=self, initialdir=FIR)
        if path:
            specs = read_specs(path)
            design_filter(specs)
            self.kind.set(specs["filtertype"].capitalize())
            for key, var in self.params.items():
                var.set(specs.get(key, ""))

    def design(self):
        specs = {key: var.get() for key, var in self.params.items()}
        taps, window = design_filter(dict(specs, filtertype=self.kind.get()))
        self.status.set(f"{taps.name}    {window} window    N = {len(taps.values)}")
        return taps

    def plot_coefficients(self):
        self.plot.show_signal(self.design(), mode="stem", label="FIR coefficients")

    def filter_signal(self):
        signal = load_record(self.source.get())
        direct, frequency = filter_both(signal, self.design())
        self.plot.show_dual(direct, frequency, mode="line", label1="Convolution", label2="DFT / IDFT")
        difference = max(abs(a-b) for a, b in zip(direct.values, frequency.values))
        self.status.set(f"{self.status.get()}    Max difference: {difference:.3g}")

    def save_coefficients(self):
        taps = self.design()
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".txt",
                                            initialfile="coefficients.txt", filetypes=[("Text files", "*.txt")])
        if path:
            write_signal(path, taps)
            self.status.set(f"Saved {len(taps.values)} coefficients to {path}")
