"""Task 6 DSP Operations: Unified Discrete Fourier Transform (DFT & IDFT) and Frequency-Domain I/O."""

from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re
from typing import Sequence
import xml.etree.ElementTree as ET
import zipfile

from .signal_io import Signal


def fourier_transform(
    samples: Sequence[complex | float],
    *,
    inverse: bool = False,
) -> list[complex]:
    """Unified Discrete Fourier Transform (DFT) and Inverse DFT (IDFT).

    Uses a single shared transform kernel parameterized by direction:
        - Forward DFT (inverse=False):
            X[k] = sum_{n=0}^{N-1} x[n] * exp(-j * 2 * pi * k * n / N)
        - Inverse IDFT (inverse=True):
            x[n] = (1 / N) * sum_{k=0}^{N-1} X[k] * exp(+j * 2 * pi * k * n / N)
    """
    n_len = len(samples)
    if n_len == 0:
        raise ValueError("Input sequence cannot be empty.")

    sign = 1.0 if inverse else -1.0
    scale = (1.0 / n_len) if inverse else 1.0
    base_angle = sign * 2.0 * math.pi / n_len

    transformed: list[complex] = []
    for m in range(n_len):
        acc = 0j
        for r, val in enumerate(samples):
            angle = base_angle * m * r
            acc += complex(val) * complex(math.cos(angle), math.sin(angle))
        transformed.append(acc * scale)
    return transformed


@dataclass
class FourierResult:
    """Encapsulates the frequency-domain output of a DFT operation."""

    frequencies: list[float]
    amplitudes: list[float]
    phases: list[float]
    spectrum: list[complex]
    sampling_freq: float
    delta_f: float
    source_indices: list[int]
    source_name: str = "Signal"

    @property
    def bin_indices(self) -> list[int]:
        """Return 0-based frequency bin indices [0 .. N-1]."""
        return list(range(len(self.amplitudes)))

    @property
    def angular_frequencies(self) -> list[float]:
        """Return angular frequencies Omega_k = 2 * pi * f_k in rad/s."""
        return [2.0 * math.pi * f for f in self.frequencies]

    def reconstruct(self, name: str | None = None) -> Signal:
        """Reconstruct the discrete time-domain signal via IDFT."""
        sig_name = name or f"{self.source_name} (IDFT)"
        return apply_idft(
            self.amplitudes,
            self.phases,
            indices=self.source_indices,
            name=sig_name,
        )


def apply_dft(signal: Signal, sampling_freq: float) -> FourierResult:
    """Apply Discrete Fourier Transform (DFT) to a discrete-time signal.

    Args:
        signal: Time-domain input Signal.
        sampling_freq: Sampling frequency Fs in Hz (must be > 0).

    Returns:
        FourierResult containing frequencies (Hz), amplitudes, phases (rad), and complex spectrum.
    """
    if not signal.values:
        raise ValueError("Input signal cannot be empty.")
    if isinstance(sampling_freq, bool):
        raise ValueError("Sampling frequency Fs must be a positive number in Hz.")
    try:
        fs = float(sampling_freq)
    except (TypeError, ValueError) as exc:
        raise ValueError("Sampling frequency Fs must be a valid number in Hz.") from exc

    if not math.isfinite(fs) or fs <= 0.0:
        raise ValueError("Sampling frequency Fs must be strictly positive (> 0 Hz).")

    n_len = len(signal.values)
    spectrum = fourier_transform(signal.values, inverse=False)

    amplitudes: list[float] = []
    phases: list[float] = []
    for c in spectrum:
        amp = abs(c)
        if amp < 1e-12:
            amp = 0.0
            phase = 0.0
        elif abs(c.imag) < 1e-12 and c.real >= 0.0:
            phase = 0.0
        else:
            phase = math.atan2(c.imag, c.real)
        amplitudes.append(amp)
        phases.append(phase)

    delta_f = fs / n_len
    frequencies = [k * delta_f for k in range(n_len)]

    return FourierResult(
        frequencies=frequencies,
        amplitudes=amplitudes,
        phases=phases,
        spectrum=spectrum,
        sampling_freq=fs,
        delta_f=delta_f,
        source_indices=signal.indices[:],
        source_name=signal.name,
    )


def apply_idft(
    amplitudes: Sequence[float],
    phases: Sequence[float],
    *,
    start_index: int = 0,
    indices: Sequence[int] | None = None,
    name: str = "Reconstructed Signal (IDFT)",
) -> Signal:
    """Reconstruct a real discrete-time Signal from Amplitude and Phase spectra using IDFT."""
    if len(amplitudes) != len(phases):
        raise ValueError("Amplitude and phase lists must have the same length.")
    if len(amplitudes) == 0:
        raise ValueError("Frequency spectrum cannot be empty.")

    if indices is not None:
        if len(indices) != len(amplitudes):
            raise ValueError("Indices length must match frequency bin count.")
        out_indices = [int(i) for i in indices]
    else:
        out_indices = [int(start_index) + n for n in range(len(amplitudes))]

    complex_bins = [
        complex(float(a) * math.cos(float(p)), float(a) * math.sin(float(p)))
        for a, p in zip(amplitudes, phases)
    ]
    time_complex = fourier_transform(complex_bins, inverse=True)
    out_values = [0.0 if abs(v.real) < 1e-12 else float(v.real) for v in time_complex]

    return Signal(indices=out_indices, values=out_values, name=name)


def _parse_float_token(token: str) -> float:
    cleaned = token.strip()
    if cleaned.endswith(("f", "F")) and len(cleaned) > 1:
        cleaned = cleaned[:-1]
    return float(cleaned)


def _extract_docx_lines(path_obj: Path) -> list[str]:
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    lines: list[str] = []
    with zipfile.ZipFile(path_obj) as zf:
        xml_bytes = zf.read("word/document.xml")
    tree = ET.fromstring(xml_bytes)
    for para in tree.findall(".//w:p", ns):
        texts = [t.text for t in para.findall(".//w:t", ns) if t.text is not None]
        joined = "".join(texts).strip()
        if joined:
            lines.append(joined)
    return lines


def read_frequency_signal(path: str | Path) -> tuple[list[float], list[float]]:
    """Read (amplitudes, phases) frequency-domain pairs from a .txt or .docx file.

    Supports:
    - 3-line header (sig_type, is_periodic, N) followed by N rows
    - 1-line header (N) followed by N rows
    - Headerless 2-column (amp phase) or 3-column (bin amp phase) rows
    - Optional trailing 'f' on float literals (e.g. '20.9050074380220f')
    """
    path_obj = Path(path)
    if not path_obj.exists():
        raise FileNotFoundError(f"Frequency signal file not found: {path_obj}")

    if path_obj.suffix.lower() == ".docx":
        raw_lines = _extract_docx_lines(path_obj)
    else:
        raw_lines = [
            line.strip()
            for line in path_obj.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()
        ]

    rows = [
        (line_no, re.split(r"[\s,]+", line.strip()))
        for line_no, line in enumerate(raw_lines, start=1)
        if line.strip()
    ]
    if not rows:
        raise ValueError("The frequency file contains no data.")

    start = 0
    expected_count: int | None = None

    # Check 1-line header: single integer matching remaining row count
    if len(rows[0][1]) == 1:
        try:
            first_val = int(rows[0][1][0])
            if first_val == len(rows) - 1:
                expected_count = first_val
                start = 1
        except ValueError:
            pass

    # Check 3-line course header: three 1-column lines
    if expected_count is None and len(rows) >= 4 and all(len(r[1]) == 1 for r in rows[:3]):
        try:
            third_val = int(rows[2][1][0])
            expected_count = third_val
            start = 3
        except ValueError as exc:
            raise ValueError("Invalid 3-line frequency file header.") from exc

    data_rows = rows[start:]
    if expected_count is not None and len(data_rows) != expected_count:
        raise ValueError(
            f"Frequency file declares {expected_count} components, but contains {len(data_rows)} rows."
        )

    amplitudes: list[float] = []
    phases: list[float] = []
    for line_no, fields in data_rows:
        if len(fields) == 2:
            amp_tok, phase_tok = fields[0], fields[1]
        elif len(fields) == 3:
            amp_tok, phase_tok = fields[1], fields[2]
        else:
            raise ValueError(
                f"Line {line_no}: expected `amplitude phase` (2 columns), got {' '.join(fields)}."
            )
        try:
            amp = _parse_float_token(amp_tok)
            phase = _parse_float_token(phase_tok)
        except ValueError as err:
            raise ValueError(f"Line {line_no}: invalid numeric value ({err}).") from None
        amplitudes.append(amp)
        phases.append(phase)

    if not amplitudes:
        raise ValueError("No amplitude/phase rows found in file.")
    return amplitudes, phases


def write_frequency_signal(
    path: str | Path,
    amplitudes: Sequence[float],
    phases: Sequence[float],
    *,
    header_format: str = "course",
) -> None:
    """Write frequency-domain (amplitude, phase) pairs to a .txt file."""
    if len(amplitudes) != len(phases):
        raise ValueError("Amplitude and phase lists must have the same length.")

    with Path(path).open("w", encoding="utf-8") as file:
        if header_format == "course":
            file.write("0\n1\n")
        file.write(f"{len(amplitudes)}\n")
        for amp, phase in zip(amplitudes, phases):
            file.write(f"{amp:.15g} {phase:.15g}\n")


def round_phase_shift(phase: float) -> float:
    """Normalize a phase angle in radians into [0, 2*pi)."""
    two_pi = 2.0 * math.pi
    wrapped = float(phase) % two_pi
    if wrapped < 0.0:
        wrapped += two_pi
    return wrapped


def _angular_diff(a: float, b: float) -> float:
    """Shortest angular distance between two radian phases modulo 2*pi."""
    two_pi = 2.0 * math.pi
    diff = (float(a) - float(b) + math.pi) % two_pi - math.pi
    return abs(diff)


def compare_amplitude(
    expected: Sequence[float],
    actual: Sequence[float],
    *,
    tolerance: float = 0.001,
) -> bool:
    """Compare amplitude arrays element-wise within tolerance."""
    if len(expected) != len(actual):
        return False
    return all(abs(float(a) - float(b)) <= tolerance for a, b in zip(expected, actual))


def compare_phase_shift(
    expected: Sequence[float],
    actual: Sequence[float],
    *,
    tolerance: float = 0.0001,
) -> bool:
    """Compare phase arrays modulo 2*pi within tolerance."""
    if len(expected) != len(actual):
        return False
    return all(_angular_diff(a, b) <= tolerance for a, b in zip(expected, actual))


def compare_fourier_detailed(
    expected_amps: Sequence[float],
    expected_phases: Sequence[float],
    actual_amps: Sequence[float],
    actual_phases: Sequence[float],
    *,
    amp_tolerance: float = 0.001,
    phase_tolerance: float = 0.0001,
) -> tuple[bool, str]:
    """Compare DFT amplitude and phase lists with detailed diagnostics."""
    if len(expected_amps) != len(actual_amps) or len(expected_phases) != len(actual_phases):
        return (
            False,
            f"Length mismatch: got {len(actual_amps)} bins, expected {len(expected_amps)}.",
        )

    max_amp_diff = 0.0
    for k, (ea, aa) in enumerate(zip(expected_amps, actual_amps)):
        diff = abs(float(ea) - float(aa))
        max_amp_diff = max(max_amp_diff, diff)
        if diff > amp_tolerance:
            return (
                False,
                f"Amplitude mismatch at bin k={k}: got {aa:.6g}, expected {ea:.6g} (diff={diff:.6g}).",
            )

    max_phase_diff = 0.0
    for k, (ep, ap) in enumerate(zip(expected_phases, actual_phases)):
        diff = _angular_diff(ep, ap)
        max_phase_diff = max(max_phase_diff, diff)
        if diff > phase_tolerance:
            return (
                False,
                f"Phase mismatch at bin k={k}: got {ap:.6g}, expected {ep:.6g} (diff={diff:.6g}).",
            )

    return (
        True,
        f"Passed (max |dA|={max_amp_diff:.2e}, max |dPhi|={max_phase_diff:.2e}).",
    )


# Course-style naming aliases
SignalCompareAmplitude = compare_amplitude
SignalComparePhaseShift = compare_phase_shift
RoundPhaseShift = round_phase_shift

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
