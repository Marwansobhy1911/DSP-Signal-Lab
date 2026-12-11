"""DSP quantization module - re-exports from core.quantization."""

from core.quantization import (
    QuantizationInterval,
    QuantizationResult,
    compute_levels_and_bits,
    quantize_signal,
    save_quantization_table,
)

__all__ = [
    "QuantizationInterval",
    "QuantizationResult",
    "compute_levels_and_bits",
    "quantize_signal",
    "save_quantization_table",
]
