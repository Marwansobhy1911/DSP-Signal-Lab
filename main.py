"""DSP Signal Lab - Unified Multi-Task Desktop Application.

Run python main.py for all tasks. Standalone apps use main_taskN.py
for tasks 2, 3, 5, 6, 7 and 8.
"""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

LOCAL_LIBS = PROJECT_ROOT / "libs"
if LOCAL_LIBS.exists() and str(LOCAL_LIBS) not in sys.path:
    sys.path.insert(0, str(LOCAL_LIBS))

# Re-export core DSP primitives so any script or test can import from `main`
from dsp.signal import Signal, read_signal, write_signal
from dsp.operations import (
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
from core.quantization import (
    QuantizationInterval,
    QuantizationResult,
    compute_levels_and_bits,
    quantize_signal,
    save_quantization_table,
)
from core.task6_operations import (
    FourierResult,
    fourier_transform,
    apply_dft,
    apply_idft,
    read_frequency_signal,
    write_frequency_signal,
    compare_amplitude,
    compare_phase_shift,
)
from core.task5_operations import (
    moving_average,
    first_derivative,
    second_derivative,
    convolve_signals,
    CompareSignals,
    compare_signals,
)

# Re-export GUI applications and panels
from gui.app import SignalLabApp
from gui.plot import SignalPlot
from gui.task1_panel import Task1Panel
from gui.task2_panel import Task2Panel
from gui.task3_panel import Task3Panel
from gui.task6_panel import Task6Panel
from gui.task7_panel import Task7Panel
from gui.task8_panel import Task8Panel
from gui.task5_panel import Task5Panel
from main_task2 import Task2StandaloneApp
from main_task3 import Task3StandaloneApp
from main_task6 import Task6StandaloneApp
from main_task7 import Task7StandaloneApp
from main_task8 import Task8StandaloneApp
from main_task5 import Task5StandaloneApp

# Aliases
SignalLab = SignalLabApp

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
    "SignalPlot",
    "Task1Panel",
    "Task2Panel",
    "Task3Panel",
    "Task6Panel",
    "Task7Panel",
    "Task8Panel",
    "Task5Panel",
    "SignalLabApp",
    "SignalLab",
    "Task2StandaloneApp",
    "Task3StandaloneApp",
    "Task6StandaloneApp",
    "Task7StandaloneApp",
    "Task8StandaloneApp",
    "Task5StandaloneApp",
]


if __name__ == "__main__":
    app = SignalLabApp()
    app.mainloop()
