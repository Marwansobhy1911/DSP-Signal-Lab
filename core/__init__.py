"""Core package for DSP primitives and operations."""

from .signal_io import Signal, read_signal, write_signal
from . import operations
from . import generation
from . import task2_operations
from . import quantization
from . import task6_operations
from . import task7_operations
from . import task8_operations
from . import task5_operations

__all__ = [
    "Signal",
    "read_signal",
    "write_signal",
    "operations",
    "generation",
    "task2_operations",
    "quantization",
    "task6_operations",
    "task7_operations",
    "task8_operations",
    "task5_operations",
]
