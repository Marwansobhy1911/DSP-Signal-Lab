from pathlib import Path
from tkinter import filedialog
from core.task7_operations import class_score, classify, direct_correlation, load_record, time_delay
from core.lab_checks import CORRELATION, correlation_checks
from .lab_panel import LabPanel


class Task7Panel(LabPanel):
    calculations = {
        "Normalized circular correlation": direct_correlation,
        "Peak lag and delay in seconds": time_delay,
        "Classification - maximum per template and class average": class_score,
        "Classification - A, B or tie": classify,
    }

    def __init__(self, parent):
        super().__init__(parent)
        self.button("Show calculation code", self.show_calculation_code)
        point = CORRELATION / "Point1 Correlation"
        self.first = self.field("First signal", point / "Corr_input signal1.txt", filedialog.askopenfilename)
        self.second = self.field("Second signal", point / "Corr_input signal2.txt", filedialog.askopenfilename)
        self.fs = self.field("Sampling frequency (Hz) for delay", "100")
        self.button("Plot correlation", self.correlate)
        self.button("Compute time delay", self.delay)
        training = CORRELATION / "point3 Files"
        self.record = self.field("Recording to classify", training / "Test Signals/Test1.txt", filedialog.askopenfilename)
        self.a = self.field("Class A training folder", training / "Class 1", filedialog.askdirectory)
        self.b = self.field("Class B training folder", training / "Class 2", filedialog.askdirectory)
        self.button("Classify recording", self.classify_record)
        self.button("Verify correlation and delay", lambda: self.verify(correlation_checks))

    def correlate(self):
        result = direct_correlation(load_record(self.first.get()), load_record(self.second.get()))
        self.plot.show_xy(result.indices, result.values, mode="stem", x_label="Lag (samples)",
                          y_label="Normalized correlation", integer_x=True)
        self.status.set(f"{Path(self.first.get()).name} vs {Path(self.second.get()).name}")
        return result

    def delay(self):
        lag, seconds = time_delay(self.correlate(), float(self.fs.get()))
        self.status.set(f"Peak lag: {lag} samples    Delay: {seconds:g} s")

    def classify_record(self):
        label, a, b = classify(load_record(self.record.get()), self.a.get(), self.b.get())
        self.status.set(f"{Path(self.record.get()).name}: {label}    Mean peak A: {a:.8f}    B: {b:.8f}")
        self.plot.show_xy([1, 2], [a, b], mode="stem", x_label="Class (1 = A, 2 = B)",
                          y_label="Mean peak correlation", integer_x=True)
