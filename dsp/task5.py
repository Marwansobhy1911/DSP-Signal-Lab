"""DSP Task 5 module - re-exports from core.task5_operations."""

from core.task5_operations import (
    moving_average,
    moving_average_signal,
    first_derivative,
    second_derivative,
    convolve_signals,
    convolve,
    CompareSignals,
    compare_signals,
    compare_signals_detailed,
)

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

