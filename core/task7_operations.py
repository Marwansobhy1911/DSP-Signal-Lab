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
    """Normalized dot product at every circular shift of the second signal."""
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
    values = []
    for lag in range(n):
        shifted = wrapped[lag:lag + n]
        dot_product = sum(a * b for a, b in zip(x, shifted))
        values.append(dot_product / norm)
    return Signal(list(range(n)), values, "Normalized correlation")


def time_delay(correlation, fs):
    """Use the strongest absolute peak and the lab's unsigned circular lag."""
    if not math.isfinite(fs) or fs <= 0:
        raise ValueError("Sampling frequency must be positive and finite.")
    lag = max(correlation.indices, key=lambda k: abs(correlation.values[k]))
    return lag, lag / fs


def class_score(signal, folder):
    """Take one signed maximum per recording, then average those peaks."""
    files = sorted(Path(folder).glob("*.txt"))
    if not files:
        raise ValueError(f"No training recordings in {folder}")
    peaks = []
    for path in files:
        template = load_record(path)
        correlation = direct_correlation(signal, template)
        peaks.append(max(correlation.values))
    return mean(peaks)


def classify(signal, class_a, class_b):
    """Compare both scores at full precision before formatting for display."""
    score_a = class_score(signal, class_a)
    score_b = class_score(signal, class_b)
    if math.isclose(score_a, score_b, abs_tol=1e-12):
        label = "Tie"
    else:
        label = "A" if score_a > score_b else "B"
    return label, score_a, score_b
