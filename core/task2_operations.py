"""Task 2 Operations module: Signal generation and multi-signal comparison."""

from __future__ import annotations

from .signal_io import Signal
from .generation import (
    generate_sinusoidal,
    check_sampling_theorem,
    generate_dense_analog_curve,
)


def generate_sine(
    amplitude: float = 1.0,
    phase: float = 0.0,
    analog_freq: float = 1.0,
    sampling_freq: float = 10.0,
    duration: float = 1.0,
    num_samples: int | None = None,
    phase_unit: str = "rad",
    name: str | None = None,
) -> Signal:
    """Generate a sampled sine wave signal."""
    return generate_sinusoidal(
        wave_type="sine",
        amplitude=amplitude,
        phase=phase,
        analog_freq=analog_freq,
        sampling_freq=sampling_freq,
        duration=duration,
        num_samples=num_samples,
        phase_unit=phase_unit,
        name=name,
    )


def generate_cosine(
    amplitude: float = 1.0,
    phase: float = 0.0,
    analog_freq: float = 1.0,
    sampling_freq: float = 10.0,
    duration: float = 1.0,
    num_samples: int | None = None,
    phase_unit: str = "rad",
    name: str | None = None,
) -> Signal:
    """Generate a sampled cosine wave signal."""
    return generate_sinusoidal(
        wave_type="cosine",
        amplitude=amplitude,
        phase=phase,
        analog_freq=analog_freq,
        sampling_freq=sampling_freq,
        duration=duration,
        num_samples=num_samples,
        phase_unit=phase_unit,
        name=name,
    )


__all__ = [
    "generate_sinusoidal",
    "generate_sine",
    "generate_cosine",
    "check_sampling_theorem",
    "generate_dense_analog_curve",
]
