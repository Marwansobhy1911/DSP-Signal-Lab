"""DSP operations module - re-exports from core.operations."""

from core.operations import (
    add,
    add_signals,
    multiply,
    multiply_signal,
    subtract,
    subtract_signals,
    advance,
    delay,
    shift_signal,
    fold,
    fold_signal,
)

__all__ = [
    "add",
    "add_signals",
    "multiply",
    "multiply_signal",
    "subtract",
    "subtract_signals",
    "advance",
    "delay",
    "shift_signal",
    "fold",
    "fold_signal",
]
