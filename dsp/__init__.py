"""DSP Core Package."""

from .signal import Signal, read_signal, write_signal
from .operations import (
    add_signals,
    multiply_signal,
    subtract_signals,
    shift_signal,
    fold_signal,
)
from core.task2_operations import (
    generate_sinusoidal,
    generate_sine,
    generate_cosine,
    check_sampling_theorem,
)
from .quantization import (
    QuantizationInterval,
    QuantizationResult,
    compute_levels_and_bits,
    quantize_signal,
    save_quantization_table,
)
from .task6 import (
    FourierResult,
    fourier_transform,
    apply_dft,
    apply_idft,
    read_frequency_signal,
    write_frequency_signal,
    compare_amplitude,
    compare_phase_shift,
)
from .task5 import (
    moving_average,
    first_derivative,
    second_derivative,
    convolve_signals,
    CompareSignals,
    compare_signals,
)

__all__ = [
    "Signal",
    "read_signal",
    "write_signal",
    "add_signals",
    "multiply_signal",
    "subtract_signals",
    "shift_signal",
    "fold_signal",
    "generate_sinusoidal",
    "generate_sine",
    "generate_cosine",
    "check_sampling_theorem",
    "QuantizationInterval",
    "QuantizationResult",
    "compute_levels_and_bits",
    "quantize_signal",
    "save_quantization_table",
    "FourierResult",
    "fourier_transform",
    "apply_dft",
    "apply_idft",
    "read_frequency_signal",
    "write_frequency_signal",
    "compare_amplitude",
    "compare_phase_shift",
    "moving_average",
    "first_derivative",
    "second_derivative",
    "convolve_signals",
    "CompareSignals",
    "compare_signals",
]
