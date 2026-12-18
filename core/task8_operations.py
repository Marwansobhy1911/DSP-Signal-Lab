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


def select_window(attenuation):
    """Return the window and its length factor for the requested dB attenuation."""
    windows = [(21, "Rectangular", 0.9), (44, "Hann", 3.1),
               (53, "Hamming", 3.3), (74, "Blackman", 5.5)]
    for limit, window, factor in windows:
        if attenuation <= limit:
            return window, factor
    raise ValueError("The lab windows support attenuation up to 74 dB.")


def filter_length(factor, fs, transition):
    """Round the estimated tap count upward to the next odd integer."""
    length = math.ceil(factor * fs / transition)
    if length % 2 == 0:
        length += 1
    return length


def normalized_edges(kind, specs, fs, transition):
    """Shift each edge by half the transition width, then convert Hz to cycles/sample."""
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

    return edges


def ideal_response(kind, edges, n):
    """Combine ideal low-pass responses and use spectral inversion where needed."""
    def low_pass(frequency):
        if n == 0:
            return 2 * frequency
        return math.sin(2 * math.pi * frequency * n) / (math.pi * n)

    response = low_pass(edges[0])
    if len(edges) == 2:
        response = low_pass(edges[1]) - response
    if kind in ("high pass", "band stop"):
        impulse = 1 if n == 0 else 0
        return impulse - response
    return response


def window_weight(window, n, length):
    """Centered window w[n] using the lab's denominators."""
    angle = 2 * math.pi * n / length
    if window == "Hann":
        return 0.5 + 0.5 * math.cos(angle)
    if window == "Hamming":
        return 0.54 + 0.46 * math.cos(angle)
    if window == "Blackman":
        angle = 2 * math.pi * n / (length - 1)
        return 0.42 + 0.5 * math.cos(angle) + 0.08 * math.cos(2 * angle)
    return 1.0


def design_filter(specs):
    """Design symmetric FIR taps h[n] = hd[n] * w[n]."""
    kind = specs["filtertype"].lower()
    fs = float(specs["fs"])
    attenuation = float(specs["stopbandattenuation"])
    transition = float(specs["transitionband"])
    if not all(math.isfinite(v) and v > 0 for v in (fs, attenuation, transition)):
        raise ValueError("Fs, attenuation and transition width must be positive finite numbers.")
    window, factor = select_window(attenuation)
    edges = normalized_edges(kind, specs, fs, transition)
    length = filter_length(factor, fs, transition)
    radius = length // 2
    indices = list(range(-radius, radius + 1))
    right_half = []
    for n in range(radius + 1):
        ideal = ideal_response(kind, edges, n)
        weight = window_weight(window, n, length)
        right_half.append(ideal * weight)
    values = right_half[:0:-1] + right_half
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
    signal_spectrum = spectrum(signal)
    filter_spectrum = spectrum(taps)
    product = [a * b for a, b in zip(signal_spectrum, filter_spectrum)]
    values = fourier_transform(product, inverse=True)
    origin = direct.indices[0]
    frequency = Signal(direct.indices, [values[i-origin].real for i in direct.indices], "DFT product / IDFT")
    return direct, frequency
