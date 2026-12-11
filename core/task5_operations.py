"""Task 5 DSP Operations: Smoothing (Moving Average), Sharpening (Derivatives), Convolution & Signal Comparison."""

from __future__ import annotations

import math
from pathlib import Path

from .signal_io import Signal, read_signal


def moving_average(signal: Signal, window_size: int) -> Signal:
    """Compute moving average y[n] for signal x[n] with the given window size M.

    Uses the valid sliding window of M consecutive samples:
        y[k] = (1 / M) * sum_{j=0}^{M-1} x[k + j],  for k = 0 .. N - M

    Output length is N - M + 1, indexed using signal.indices[:N - M + 1].
    """
    if isinstance(window_size, bool) or not isinstance(window_size, int):
        raise ValueError("Window size must be an integer.")
    if not signal.values:
        raise ValueError("Input signal cannot be empty.")
    n_samples = len(signal.values)
    if window_size < 1:
        raise ValueError("Window size must be a positive integer (>= 1).")
    if window_size > n_samples:
        raise ValueError(
            f"Window size ({window_size}) cannot exceed signal length ({n_samples})."
        )

    out_len = n_samples - window_size + 1
    out_indices = signal.indices[:out_len]
    out_values = [
        math.fsum(signal.values[i : i + window_size]) / window_size
        for i in range(out_len)
    ]
    return Signal(
        indices=out_indices,
        values=out_values,
        name=f"{signal.name} (Moving Avg M={window_size})",
    )


def first_derivative(signal: Signal) -> Signal:
    """Compute the first derivative (sharpening) of input signal x[n]:
        Y(n) = x(n) - x(n - 1)

    Computes differences over consecutive sample pairs (length N - 1),
    indexed by signal.indices[:-1].
    """
    if len(signal.values) < 2:
        raise ValueError("First derivative requires at least 2 samples.")

    out_indices = signal.indices[:-1]
    out_values = [
        signal.values[i] - signal.values[i - 1]
        for i in range(1, len(signal.values))
    ]
    return Signal(
        indices=out_indices,
        values=out_values,
        name=f"{signal.name} (1st Derivative)",
    )


def second_derivative(signal: Signal) -> Signal:
    """Compute the second derivative (sharpening) of input signal x[n]:
        Y(n) = x(n + 1) - 2*x(n) + x(n - 1)

    Computes the 3-point stencil across interior samples (length N - 2),
    indexed by signal.indices[:-2].
    """
    if len(signal.values) < 3:
        raise ValueError("Second derivative requires at least 3 samples.")

    out_indices = signal.indices[:-2]
    out_values = [
        signal.values[i + 1] - 2.0 * signal.values[i] + signal.values[i - 1]
        for i in range(1, len(signal.values) - 1)
    ]
    return Signal(
        indices=out_indices,
        values=out_values,
        name=f"{signal.name} (2nd Derivative)",
    )


def convolve_signals(first: Signal, second: Signal, name: str | None = None) -> Signal:
    """Compute discrete-time linear convolution of two signals:
        y[n] = sum_k x1[k] * x2[n - k]
    """
    if not first.indices or not second.indices:
        raise ValueError("Both signals must be non-empty to perform convolution.")

    out_map: dict[int, float] = {}
    for i1, v1 in zip(first.indices, first.values):
        for i2, v2 in zip(second.indices, second.values):
            idx = i1 + i2
            out_map[idx] = out_map.get(idx, 0.0) + v1 * v2

    sig_name = name or f"{first.name} * {second.name}"
    return Signal(
        indices=list(out_map.keys()),
        values=list(out_map.values()),
        name=sig_name,
    )


def compare_signals_detailed(
    file_name: str | Path,
    your_indices: list[int],
    your_samples: list[float],
    *,
    tolerance: float = 0.01,
) -> tuple[bool, str]:
    """Compare computed signal indices and samples against an expected signal file.

    Returns:
        (passed, status_message)
    """
    expected = read_signal(file_name)
    expected_indices = expected.indices
    expected_samples = expected.values

    if (
        len(expected_samples) != len(your_samples)
        or len(expected_indices) != len(your_indices)
        or len(your_indices) != len(your_samples)
    ):
        return (
            False,
            f"Test case failed, your signal has different length ({len(your_samples)}) "
            f"from the expected one ({len(expected_samples)}).",
        )

    for i, (actual_idx, exp_idx) in enumerate(zip(your_indices, expected_indices)):
        if actual_idx != exp_idx:
            return (
                False,
                f"Test case failed at position {i}: index {actual_idx} != expected {exp_idx}.",
            )

    for i, (actual_val, exp_val) in enumerate(zip(your_samples, expected_samples)):
        if abs(actual_val - exp_val) >= tolerance:
            return (
                False,
                f"Test case failed at index {your_indices[i]}: value {actual_val} != expected {exp_val} "
                f"(diff {abs(actual_val - exp_val):.6g} >= {tolerance}).",
            )

    return True, "Test case passed successfully"


def CompareSignals(
    file_name: str | Path,
    Your_indices: list[int],
    Your_samples: list[float],
    *,
    tolerance: float = 0.01,
    verbose: bool = True,
) -> bool:
    """Standard lab signal comparison helper compatible with course test instructions."""
    passed, msg = compare_signals_detailed(
        file_name,
        Your_indices,
        Your_samples,
        tolerance=tolerance,
    )
    if verbose:
        print(msg)
    return passed


# Convenience aliases
compare_signals = CompareSignals
convolve = convolve_signals
moving_average_signal = moving_average

__all__ = [
    "moving_average",
    "moving_average_signal",
    "first_derivative",
    "second_derivative",
    "convolve_signals",
    "convolve",
    "CompareSignals",
    "compare_signals",
    "compare_signals_detailed",
]

