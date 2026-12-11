"""Verification against the supplied correlation and FIR recordings."""

from pathlib import Path

from .task7_operations import direct_correlation, time_delay
from .task8_operations import design_filter, filter_both, read_specs
from .signal_io import read_signal
from .task5_operations import CompareSignals

ROOT = Path(__file__).resolve().parents[1]
CORRELATION = ROOT / "Correlation Task Files"
FIR = ROOT / "FIR test cases"


def correlation_checks():
    point = CORRELATION / "Point1 Correlation"
    corr = direct_correlation(*(read_signal(point / f"Corr_input signal{i}.txt") for i in (1, 2)))
    passed = CompareSignals(point / "CorrOutput.txt", corr.indices, corr.values, verbose=False)
    point = CORRELATION / "Point2 Time analysis"
    corr = direct_correlation(*(read_signal(point / f"TD_input signal{i}.txt") for i in (1, 2)))
    lag, delay = time_delay(corr, 100)
    return [("Direct correlation", passed), (f"Delay: {lag} samples, {delay:g} s", delay == 5/100)]


def fir_checks():
    results = []
    for number in range(1, 9):
        directory = FIR / f"Testcase {number}"
        taps, _ = design_filter(read_specs(directory / "Filter Specifications.txt"))
        if number % 2:
            expected, = directory.glob("*Coefficients.txt")
            outputs = [("coefficients", taps)]
        else:
            expected, = directory.glob("*filtered.txt")
            direct, frequency = filter_both(read_signal(directory / "ecg400.txt"), taps)
            outputs = [("convolution", direct), ("DFT / IDFT", frequency)]
        for method, output in outputs:
            passed = CompareSignals(expected, output.indices, output.values, verbose=False)
            results.append((f"Case {number} - {method}", passed))
    return results
