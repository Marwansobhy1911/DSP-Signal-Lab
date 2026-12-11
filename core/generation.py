"""Sinusoidal and cosinusoidal signal generation and sampling theorem validation."""

from __future__ import annotations

import math
from typing import Literal

from .signal_io import Signal


WaveType = Literal["sine", "cosine", "sin", "cos"]
PhaseUnit = Literal["rad", "deg", "radians", "degrees"]


def check_sampling_theorem(analog_freq: float, sampling_freq: float) -> tuple[bool, str]:
    """Validate whether sampling frequency satisfies the Nyquist-Shannon theorem.
    
    Theorem: Fs >= 2 * F_max (Nyquist rate).
    
    Returns:
        (is_valid, explanation_message)
    """
    f_analog = abs(float(analog_freq))
    fs = float(sampling_freq)
    nyquist_rate = 2.0 * f_analog

    if fs <= 0:
        return False, "Sampling frequency Fs must be strictly positive (> 0 Hz)."

    if fs >= nyquist_rate:
        margin = fs - nyquist_rate
        return (
            True,
            f"Satisfies Sampling Theorem: Fs ({fs:g} Hz) >= 2*F ({nyquist_rate:g} Hz). "
            f"No aliasing (Margin: +{margin:g} Hz)."
        )
    else:
        deficit = nyquist_rate - fs
        return (
            False,
            f"Violates Sampling Theorem: Fs ({fs:g} Hz) < 2*F ({nyquist_rate:g} Hz). "
            f"Aliasing will occur! (Deficit: -{deficit:g} Hz; Minimum Fs needed is {nyquist_rate:g} Hz)."
        )


def generate_sinusoidal(
    wave_type: WaveType = "sine",
    amplitude: float = 1.0,
    phase: float = 0.0,
    analog_freq: float = 1.0,
    sampling_freq: float = 10.0,
    duration: float = 1.0,
    num_samples: int | None = None,
    phase_unit: PhaseUnit = "rad",
    start_index: int = 0,
    name: str | None = None,
) -> Signal:
    """Generate a discrete-time sampled sinusoidal or cosinusoidal signal.
    
    Formula:
        x[n] = A * sin(2 * pi * (F / Fs) * n + theta)
        or
        x[n] = A * cos(2 * pi * (F / Fs) * n + theta)
        
    Args:
        wave_type: 'sine' or 'cosine'
        amplitude: Amplitude A (peak)
        phase: Phase shift theta (in radians or degrees according to phase_unit)
        analog_freq: Analog frequency F in Hz (cycles per second)
        sampling_freq: Sampling frequency Fs in Hz (samples per second)
        duration: Time duration in seconds (used if num_samples is None)
        num_samples: Total number of discrete samples N (optional override)
        phase_unit: 'rad' or 'deg'
        start_index: Initial discrete sample index n0 (default: 0)
        name: Custom display name for the signal
        
    Returns:
        Signal instance with integer sample indices and float sample values.
    """
    w_type = wave_type.strip().lower()
    if w_type in ("sin", "sine"):
        trig_fn = math.sin
        wave_label = "Sine"
    elif w_type in ("cos", "cosine"):
        trig_fn = math.cos
        wave_label = "Cosine"
    else:
        raise ValueError(f"Unknown wave_type '{wave_type}'. Expected 'sine' or 'cosine'.")

    amp = float(amplitude)
    f_analog = float(analog_freq)
    fs = float(sampling_freq)
    if fs <= 0:
        raise ValueError("Sampling frequency Fs must be positive (> 0).")

    # Convert phase to radians if provided in degrees
    p_unit = phase_unit.strip().lower()
    if p_unit in ("deg", "degrees"):
        phase_rad = math.radians(float(phase))
        phase_str = f"{phase:g}°"
    else:
        phase_rad = float(phase)
        # Pretty string for phase in radians
        if abs(phase_rad) < 1e-9:
            phase_str = "0"
        elif abs(phase_rad - math.pi) < 1e-4:
            phase_str = "π"
        elif abs(phase_rad - math.pi / 2) < 1e-4:
            phase_str = "π/2"
        elif abs(phase_rad - math.pi / 4) < 1e-4:
            phase_str = "π/4"
        else:
            phase_str = f"{phase_rad:g} rad"

    # Determine total sample count
    if num_samples is not None:
        n_samples = max(1, int(num_samples))
    else:
        dur = max(0.0, float(duration))
        n_samples = max(1, round(dur * fs))

    indices: list[int] = []
    values: list[float] = []

    # Digital normalized angular frequency: omega = 2 * pi * (F / Fs)
    omega = 2.0 * math.pi * (f_analog / fs)

    for step in range(n_samples):
        n = start_index + step
        angle = omega * n + phase_rad
        val = amp * trig_fn(angle)
        # Clean up floating point near-zeros (e.g. 1.22e-16 -> 0.0)
        if abs(val) < 1e-12:
            val = 0.0
        indices.append(n)
        values.append(val)

    if name is None:
        sig_name = f"{wave_label} (A={amp:g}, F={f_analog:g}Hz, Fs={fs:g}Hz, θ={phase_str})"
    else:
        sig_name = name

    return Signal(indices=indices, values=values, name=sig_name)


def generate_dense_analog_curve(
    wave_type: WaveType = "sine",
    amplitude: float = 1.0,
    phase: float = 0.0,
    analog_freq: float = 1.0,
    sampling_freq: float = 10.0,
    num_samples: int = 50,
    start_index: int = 0,
    phase_unit: PhaseUnit = "rad",
    points_per_sample: int = 20,
) -> tuple[list[float], list[float]]:
    """Generate dense continuous points (continuous index n, amplitude x(n)) for smooth curve plotting.
    
    Used to render true continuous analog curves on the canvas.
    """
    w_type = wave_type.strip().lower()
    trig_fn = math.cos if w_type in ("cos", "cosine") else math.sin

    p_unit = phase_unit.strip().lower()
    phase_rad = math.radians(float(phase)) if p_unit in ("deg", "degrees") else float(phase)

    omega = 2.0 * math.pi * (float(analog_freq) / float(sampling_freq))
    total_pts = max(100, num_samples * points_per_sample)

    n_min = float(start_index)
    n_max = float(start_index + num_samples - 1)
    if n_max <= n_min:
        n_max = n_min + 1.0

    cont_n: list[float] = []
    cont_x: list[float] = []

    for i in range(total_pts):
        n = n_min + i * (n_max - n_min) / (total_pts - 1)
        angle = omega * n + phase_rad
        val = float(amplitude) * trig_fn(angle)
        cont_n.append(n)
        cont_x.append(val)

    return cont_n, cont_x
