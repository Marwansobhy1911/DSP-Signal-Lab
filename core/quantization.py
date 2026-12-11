"""Core mathematical algorithms and data structures for Signal Quantization and Encoding.

Implements Uniform Scalar Quantization (Midpoint Interval Mapping):
1. Calculates step size Delta = (max - min) / L.
2. Divides dynamic range [min, max] into L discrete intervals.
3. Maps each input sample to its corresponding interval.
4. Assigns the interval midpoint as the quantized sample value.
5. Encodes each interval into a unique binary code word of length b = ceil(log2(L)).
6. Computes the quantization error e[n] = x_q[n] - x[n] (or x[n] - x_q[n]).
7. Evaluates performance metrics: Delta, Max Absolute Error, MSE, and SQNR (dB).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
from typing import Literal

from .signal_io import Signal, write_signal


ErrorConvention = Literal["quantized_minus_original", "original_minus_quantized"]


@dataclass
class QuantizationInterval:
    """Represents a single quantization interval/zone."""
    index: int                  # 1-based interval index (1 to L)
    start: float                # Lower bound
    end: float                  # Upper bound
    midpoint: float             # Quantized reconstruction level
    binary_code: str            # Assigned digital code word (e.g. '010')
    sample_count: int = 0       # Number of samples falling into this interval

    def contains(self, value: float, is_last: bool = False, eps: float = 1e-9) -> bool:
        """Check if a sample value falls into this interval."""
        if is_last:
            return (self.start - eps) <= value <= (self.end + eps)
        return (self.start - eps) <= value < (self.end + eps)


@dataclass
class QuantizationResult:
    """Encapsulates the complete result of a signal quantization operation."""
    original_signal: Signal
    quantized_signal: Signal
    error_signal: Signal
    encoded_signal: list[str]
    interval_indices: list[int]
    intervals: list[QuantizationInterval]
    levels: int
    bits: int
    delta: float
    min_val: float
    max_val: float
    mse: float
    max_error: float
    sqnr_db: float | None
    error_convention: ErrorConvention = "quantized_minus_original"

    @property
    def bitstream(self) -> str:
        """Return the concatenated binary bitstream of the encoded signal."""
        return "".join(self.encoded_signal)

    @property
    def formatted_bitstream(self) -> str:
        """Return the space-separated binary bitstream."""
        return " ".join(self.encoded_signal)

    @property
    def total_bits(self) -> int:
        """Total number of bits in the encoded signal stream."""
        return len(self.encoded_signal) * self.bits

    def get_sample_details(self) -> list[dict[str, object]]:
        """Return a structured row-by-row table of all samples and their quantization data."""
        rows: list[dict[str, object]] = []
        for idx, (n, orig, quant, err, k, code) in enumerate(zip(
            self.original_signal.indices,
            self.original_signal.samples,
            self.quantized_signal.samples,
            self.error_signal.samples,
            self.interval_indices,
            self.encoded_signal,
        )):
            rows.append({
                "sample_num": idx,
                "n": n,
                "original": orig,
                "quantized": quant,
                "error": err,
                "interval": k,
                "encoded": code,
            })
        return rows

    def export_text_report(self) -> str:
        """Generate a clean ASCII summary report of the quantization results."""
        lines = [
            "=" * 72,
            "                   DSP SIGNAL QUANTIZATION REPORT",
            "=" * 72,
            f"Signal Name          : {self.original_signal.name}",
            f"Sample Count (N)     : {len(self.original_signal.indices)}",
            f"Signal Dynamic Range : [{self.min_val:.6g} .. {self.max_val:.6g}] (Span: {self.max_val - self.min_val:.6g})",
            f"Quantization Levels  : {self.levels}",
            f"Number of Bits (b)   : {self.bits} bits/sample",
            f"Step Size (Delta)    : {self.delta:.6g}",
            f"Theoretical Max Error: +/- {self.delta / 2.0:.6g} (Delta / 2)",
            f"Actual Max Error     : {self.max_error:.6g}",
            f"Mean Squared Error   : {self.mse:.6g}",
            f"SQNR (dB)            : {f'{self.sqnr_db:.2f} dB' if self.sqnr_db is not None else 'N/A'}",
            f"Theoretical SQNR     : {6.02 * self.bits + 1.76:.2f} dB (approx. full-scale sine)",
            f"Error Convention     : {self.error_convention}",
            "-" * 72,
            "QUANTIZATION INTERVALS & CODEBOOK:",
            f"{'Interval':<10}{'Range [Start .. End]':<26}{'Midpoint (Level)':<20}{'Binary Code':<12}{'Count':<8}",
            "-" * 72,
        ]
        for itv in self.intervals:
            rng_str = f"[{itv.start:8.4f} .. {itv.end:8.4f}]"
            lines.append(f"{itv.index:<10}{rng_str:<26}{itv.midpoint:<20.4f}{itv.binary_code:<12}{itv.sample_count:<8}")

        lines.extend([
            "-" * 72,
            "SAMPLES, QUANTIZED VALUES, ERRORS & ENCODED WORDS (First 20 samples):",
            f"{'Index (n)':<12}{'Original':<14}{'Quantized':<14}{'Error':<14}{'Interval':<10}{'Encoded':<10}",
            "-" * 72,
        ])
        for row in self.get_sample_details()[:20]:
            lines.append(
                f"{row['n']:<12}{row['original']:<14.4f}{row['quantized']:<14.4f}"
                f"{row['error']:<14.4f}{row['interval']:<10}{row['encoded']:<10}"
            )
        if len(self.original_signal.indices) > 20:
            lines.append(f"... and {len(self.original_signal.indices) - 20} more samples.")

        lines.extend([
            "-" * 72,
            f"TOTAL ENCODED BITSTREAM ({self.total_bits} bits):",
            self.formatted_bitstream,
            "=" * 72,
        ])
        return "\n".join(lines)


def compute_levels_and_bits(
    levels: int | None = None,
    bits: int | None = None,
) -> tuple[int, int]:
    """Compute and synchronize quantization levels and number of bits.
    
    If bits is given:
        levels = 2 ** bits
    If levels is given:
        bits = ceil(log2(levels))
    If both are given, bits takes precedence if conflicting, or validates matching.
    
    Returns:
        (levels, bits)
        
    Raises:
        ValueError: If neither parameter is given or values are non-positive.
    """
    if bits is not None:
        b = int(bits)
        if b < 1:
            raise ValueError(f"Number of bits must be at least 1 (received {bits}).")
        # In case of number of bits, compute the appropriate number of levels: L = 2^b
        l = 2 ** b
        return l, b

    if levels is not None:
        l = int(levels)
        if l < 2:
            raise ValueError(f"Number of levels must be at least 2 (received {levels}).")
        # Compute number of bits needed to encode L levels: b = ceil(log2(L))
        b = max(1, math.ceil(math.log2(l)))
        return l, b

    raise ValueError("Either 'levels' or 'bits' must be specified.")


def quantize_signal(
    signal: Signal,
    levels: int | None = None,
    bits: int | None = None,
    min_val: float | None = None,
    max_val: float | None = None,
    error_convention: ErrorConvention = "quantized_minus_original",
) -> QuantizationResult:
    """Quantize an input signal's discrete samples using uniform scalar quantization.
    
    Args:
        signal: Input discrete Signal object containing indices and samples.
        levels: Needed quantization levels (L). If specified, bits is computed.
        bits: Available number of bits (b). If specified, levels = 2 ** bits.
        min_val: Optional custom minimum amplitude bound (defaults to min(samples)).
        max_val: Optional custom maximum amplitude bound (defaults to max(samples)).
        error_convention: 'quantized_minus_original' (x_q - x) or 'original_minus_quantized' (x - x_q).
        
    Returns:
        QuantizationResult containing quantized signal, error signal, encoded signal,
        intervals, and statistical performance metrics.
        
    Raises:
        ValueError: If signal is empty, levels/bits are invalid, or min_val > max_val.
    """
    if not signal.indices or not signal.samples:
        raise ValueError("Cannot quantize an empty signal.")

    num_levels, num_bits = compute_levels_and_bits(levels=levels, bits=bits)

    # Determine dynamic range
    sig_min = float(min(signal.samples)) if min_val is None else float(min_val)
    sig_max = float(max(signal.samples)) if max_val is None else float(max_val)

    if sig_min > sig_max:
        sig_min, sig_max = sig_max, sig_min

    # Handle edge case: perfectly flat/constant signal (sig_min == sig_max)
    if math.isclose(sig_min, sig_max, abs_tol=1e-12):
        delta = 1.0 / num_levels
        sig_max = sig_min + 1.0
    else:
        delta = (sig_max - sig_min) / float(num_levels)

    # 1. Build the L quantization intervals & codebook
    intervals: list[QuantizationInterval] = []
    for k in range(1, num_levels + 1):
        start = sig_min + (k - 1) * delta
        end = sig_min + k * delta
        midpoint = (start + end) / 2.0
        # Standard digital encoding: (k - 1) formatted as an unsigned binary integer of width num_bits
        code = format(k - 1, f"0{num_bits}b")
        intervals.append(
            QuantizationInterval(
                index=k,
                start=start,
                end=end,
                midpoint=midpoint,
                binary_code=code,
                sample_count=0,
            )
        )

    # 2. Quantize each sample and encode
    quantized_values: list[float] = []
    error_values: list[float] = []
    encoded_codes: list[str] = []
    sample_interval_indices: list[int] = []

    for x in signal.samples:
        # Determine which interval the sample falls into
        if x <= sig_min:
            k = 1
        elif x >= sig_max:
            k = num_levels
        else:
            # Mathematical bin calculation: k = floor((x - min) / delta) + 1
            calc_k = int(math.floor((x - sig_min) / delta)) + 1
            k = max(1, min(num_levels, calc_k))

        interval = intervals[k - 1]
        interval.sample_count += 1

        x_q = interval.midpoint
        quantized_values.append(x_q)

        # Quantization Error
        if error_convention == "quantized_minus_original":
            err = x_q - x
        else:
            err = x - x_q
        error_values.append(err)

        encoded_codes.append(interval.binary_code)
        sample_interval_indices.append(k)

    # 3. Compute error metrics
    n_samples = len(signal.samples)
    squared_errors = [e ** 2 for e in error_values]
    mse = sum(squared_errors) / n_samples
    max_err = max(abs(e) for e in error_values)

    # Signal to Quantization Noise Ratio (SQNR)
    signal_power = sum(s ** 2 for s in signal.samples) / n_samples
    if mse > 1e-15 and signal_power > 1e-15:
        sqnr_db = 10.0 * math.log10(signal_power / mse)
    else:
        sqnr_db = None

    # Construct result Signal objects
    quantized_sig = Signal(
        indices=list(signal.indices),
        samples=quantized_values,
        name=f"Quantized({signal.name}, L={num_levels}, b={num_bits})",
    )
    error_sig = Signal(
        indices=list(signal.indices),
        samples=error_values,
        name=f"QuantError({signal.name})",
    )

    return QuantizationResult(
        original_signal=signal,
        quantized_signal=quantized_sig,
        error_signal=error_sig,
        encoded_signal=encoded_codes,
        interval_indices=sample_interval_indices,
        intervals=intervals,
        levels=num_levels,
        bits=num_bits,
        delta=delta,
        min_val=sig_min,
        max_val=sig_max,
        mse=mse,
        max_error=max_err,
        sqnr_db=sqnr_db,
        error_convention=error_convention,
    )


def save_quantization_table(path: str | Path, result: QuantizationResult) -> None:
    """Save full tabular quantization results to a text or CSV file."""
    path_obj = Path(path)
    is_csv = path_obj.suffix.lower() == ".csv"
    sep = "," if is_csv else "\t"

    lines: list[str] = []
    # Header
    lines.append(sep.join(["SampleIndex", "n", "OriginalValue", "QuantizedValue", "QuantizationError", "IntervalIndex", "EncodedBinary"]))
    for row in result.get_sample_details():
        lines.append(
            sep.join([
                str(row["sample_num"]),
                str(row["n"]),
                f"{row['original']:.6g}",
                f"{row['quantized']:.6g}",
                f"{row['error']:.6g}",
                str(row["interval"]),
                str(row["encoded"]),
            ])
        )

    path_obj.write_text("\n".join(lines), encoding="utf-8")


__all__ = [
    "QuantizationInterval",
    "QuantizationResult",
    "ErrorConvention",
    "compute_levels_and_bits",
    "quantize_signal",
    "save_quantization_table",
]
