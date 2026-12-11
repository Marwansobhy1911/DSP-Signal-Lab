"""DSP Task 6 module - re-exports from core.task6_operations."""

from core.task6_operations import (
    FourierResult,
    RoundPhaseShift,
    SignalCompareAmplitude,
    SignalComparePhaseShift,
    apply_dft,
    apply_idft,
    compare_amplitude,
    compare_fourier_detailed,
    compare_phase_shift,
    fourier_transform,
    read_frequency_signal,
    round_phase_shift,
    write_frequency_signal,
)

__all__ = [
    "FourierResult",
    "fourier_transform",
    "apply_dft",
    "apply_idft",
    "read_frequency_signal",
    "write_frequency_signal",
    "round_phase_shift",
    "RoundPhaseShift",
    "compare_amplitude",
    "compare_phase_shift",
    "compare_fourier_detailed",
    "SignalCompareAmplitude",
    "SignalComparePhaseShift",
]
