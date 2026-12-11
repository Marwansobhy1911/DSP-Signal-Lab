"""Discrete-time signal operations module (core.operations)."""

from __future__ import annotations

from .signal_io import Signal


def add(signals: list[Signal] | Signal, *other_signals: Signal, name: str | None = None) -> Signal:
    """Add signals together. Missing indices contribute 0.0.
    
    Can be called as:
        add([sig1, sig2, ...])
    or
        add(sig1, sig2, ...)
    """
    if isinstance(signals, Signal):
        sig_list = [signals, *other_signals]
    elif isinstance(signals, (list, tuple)):
        sig_list = list(signals)
        if other_signals:
            sig_list.extend(other_signals)
    else:
        raise TypeError("Expected a Signal or a list of Signals.")

    if not sig_list:
        raise ValueError("Provide at least one input signal to add.")

    values_map: dict[int, float] = {}
    for sig in sig_list:
        for idx, val in zip(sig.indices, sig.values):
            values_map[idx] = values_map.get(idx, 0.0) + val

    sig_name = name or (" + ".join(s.name for s in sig_list) if len(sig_list) <= 3 else f"Sum ({len(sig_list)} signals)")
    return Signal(indices=list(values_map.keys()), values=list(values_map.values()), name=sig_name)


def multiply(signal: Signal, factor: float) -> Signal:
    """Multiply signal amplitude values by a scalar factor."""
    factor_str = f"{int(factor)}" if factor.is_integer() else f"{factor:g}"
    return Signal(
        indices=signal.indices[:],
        values=[v * factor for v in signal.values],
        name=f"{signal.name} × {factor_str}",
    )


def subtract(first: Signal, second: Signal) -> Signal:
    """Subtract second signal from first (first - second).
    
    Calculated as addition with second signal multiplied by -1.
    """
    return add([first, multiply(second, -1.0)], name=f"{first.name} − {second.name}")


def shift_signal(signal: Signal, k: int, *, advance: bool | None = None) -> Signal:
    """General shift function for delay/advance.
    
    If advance is True: advance x[n+k], indices move left (offset = -abs(k)).
    If advance is False: delay x[n-k], indices move right (offset = +abs(k)).
    If advance is None:
        positive k represents advance x[n+k] (offset = -k).
        negative k represents delay x[n-k] (offset = -k = +abs(k)).
    """
    if advance is True:
        offset = -abs(k)
        label = f"advance {abs(k)}"
    elif advance is False:
        offset = abs(k)
        label = f"delay {abs(k)}"
    else:
        offset = -k
        label = f"advance {k}" if k > 0 else f"delay {-k}"
    return Signal(
        indices=[i + offset for i in signal.indices],
        values=signal.values[:],
        name=f"{signal.name} {label}",
    )


def advance(signal: Signal, k: int) -> Signal:
    """Advance signal by k steps: y[n] = x[n+k] (indices shift left by k)."""
    return shift_signal(signal, k, advance=True)


def delay(signal: Signal, k: int) -> Signal:
    """Delay signal by k steps: y[n] = x[n-k] (indices shift right by k)."""
    return shift_signal(signal, k, advance=False)


def fold(signal: Signal) -> Signal:
    """Fold / reverse a signal around n = 0 (x[-n])."""
    return Signal(
        indices=[-i for i in signal.indices],
        values=signal.values[:],
        name=f"{signal.name} folded",
    )


# Aliases for backwards compatibility
add_signals = add
multiply_signal = multiply
subtract_signals = subtract
fold_signal = fold
