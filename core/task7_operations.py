"""Direct normalized circular correlation and lab template matching."""

import math
from pathlib import Path
from statistics import mean

from .signal_io import Signal, read_signal


def load_record(path):
    """Accept both course signals and the single-column EOG recordings."""
    path = Path(path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    rows = [line.strip() for line in lines if line.strip()]
    if rows and all(len(line.split()) == 1 for line in rows):
        return Signal(list(range(len(rows))), list(map(float, rows)), path.stem)
    return read_signal(path)


def direct_correlation(first, second):
    x, y = first.values, second.values
    if not x or len(x) != len(y):
        raise ValueError("Circular correlation requires two records of equal nonzero length.")
    for signal in (first, second):
        if signal.indices[-1] - signal.indices[0] + 1 != len(signal.values):
            raise ValueError("Correlation requires consecutive sample indices.")
    norm = math.hypot(*x) * math.hypot(*y)
    if not math.isfinite(norm) or norm == 0:
        raise ValueError("Both recordings must have finite, nonzero energy.")
    n = len(x)
    wrapped = y + y
    values = [sum(a*b for a, b in zip(x, wrapped[k:k+n])) / norm for k in range(n)]
    return Signal(list(range(n)), values, "Normalized correlation")


def time_delay(correlation, fs):
    if not math.isfinite(fs) or fs <= 0:
        raise ValueError("Sampling frequency must be positive and finite.")
    lag = max(correlation.indices, key=lambda k: abs(correlation.values[k]))
    return lag, lag / fs


def classify(signal, class_a, class_b):
    scores = []
    for folder in (class_a, class_b):
        files = sorted(Path(folder).glob("*.txt"))
        if not files:
            raise ValueError(f"No training recordings in {folder}")
        scores.append(mean(max(direct_correlation(signal, load_record(p)).values) for p in files))
    a, b = scores
    label = "Tie" if math.isclose(a, b, abs_tol=1e-12) else ("A" if a > b else "B")
    return label, a, b
