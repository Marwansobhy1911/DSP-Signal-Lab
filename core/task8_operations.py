"""Window-method FIR design and linear filtering using the framework transforms."""

import math
from pathlib import Path

from .signal_io import Signal
from .task5_operations import convolve_signals
from .task6_operations import fourier_transform


def read_specs(path):
    specs = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if line.strip():
            key, value = line.split("=", 1)
            specs[key.strip().lower()] = value.strip()
    return specs


def design_filter(specs):
    kind = specs["filtertype"].lower()
    fs, attenuation, transition = (float(specs[k]) for k in ("fs", "stopbandattenuation", "transitionband"))
    if not all(math.isfinite(v) and v > 0 for v in (fs, attenuation, transition)):
        raise ValueError("Fs, attenuation and transition width must be positive finite numbers.")
    windows = [(21, "Rectangular", 0.9), (44, "Hann", 3.1),
               (53, "Hamming", 3.3), (74, "Blackman", 5.5)]
    for limit, window, factor in windows:
        if attenuation <= limit:
            break
    else:
        raise ValueError("The lab windows support attenuation up to 74 dB.")
    half = transition / 2
    if kind in ("low pass", "high pass"):
        fc = float(specs["fc"])
        edges = [(fc + (half if kind == "low pass" else -half)) / fs]
        valid = 0 < fc < fs / 2
    elif kind in ("band pass", "band stop"):
        f1, f2 = float(specs["f1"]), float(specs["f2"])
        offset = half if kind == "band pass" else -half
        edges = [(f1 - offset) / fs, (f2 + offset) / fs]
        valid = 0 < f1 < f2 < fs / 2 and edges[0] < edges[1]
    else:
        raise ValueError("Unknown filter type.")
    if not valid or not all(0 < f < 0.5 for f in edges):
        raise ValueError("Check frequency order and transition width against Nyquist.")

    length = math.ceil(factor * fs / transition) | 1
    radius = length // 2
    indices = list(range(-radius, radius + 1))
    values = []
    for n in indices:
        lp = [2*f if n == 0 else math.sin(2*math.pi*f*n)/(math.pi*n) for f in edges]
        ideal = lp[0] if len(lp) == 1 else lp[1] - lp[0]
        if kind in ("high pass", "band stop"):
            ideal = int(n == 0) - ideal
        angle = 2 * math.pi * n / length
        weight = 1.0
        if window == "Hann":
            weight = 0.5 + 0.5 * math.cos(angle)
        elif window == "Hamming":
            weight = 0.54 + 0.46 * math.cos(angle)
        elif window == "Blackman":
            angle = 2 * math.pi * n / (length - 1)
            weight = 0.42 + 0.5 * math.cos(angle) + 0.08 * math.cos(2 * angle)
        values.append(ideal * weight)
    return Signal(indices, values, f"{kind.title()} FIR"), window


def filter_both(signal, taps):
    direct = convolve_signals(signal, taps)
    # Preserve the time origin and zero-fill missing indices before transforming.
    length = direct.indices[-1] - direct.indices[0] + 1
    def spectrum(record):
        padded = [0.0] * length
        for index, value in zip(record.indices, record.values):
            padded[index - record.indices[0]] = value
        return fourier_transform(padded)
    product = [a*b for a, b in zip(spectrum(signal), spectrum(taps))]
    values = fourier_transform(product, inverse=True)
    origin = direct.indices[0]
    frequency = Signal(direct.indices, [values[i-origin].real for i in direct.indices], "DFT product / IDFT")
    return direct, frequency
