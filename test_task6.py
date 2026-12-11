"""Comprehensive Test Suite for DSP Task 6 (Fourier Transform: DFT & IDFT).

Tests:
1. Official Test Cases fixtures:
   - Test Cases/DFT/input_Signal_DFT.txt -> Output_Signal_DFT_A,Phase.docx (bins k=1..7 + DC k=0)
   - IDFT reconstruction from DC + Input_Signal_IDFT_A,Phase.docx -> input_Signal_DFT.txt
   - Full DFT -> IDFT roundtrip reconstruction
2. Unified fourier_transform(..., inverse=False/True) mathematical properties:
   - Linearity, Parseval's theorem, impulse transform, cosine/sine spectral peaks
   - Arbitrary non-zero start indices preservation (e.g. Signal1.txt [-4..7])
   - Invalid Fs / empty signal / mismatched array validation
3. Frequency-domain File I/O (.txt course/simple formats, trailing 'f', .docx parsing).
4. Amplitude & Phase comparison helpers (including -pi vs +pi phase wrap-around).
5. Headless GUI tests for Task6StandaloneApp, Task6Panel, SignalPlot.show_xy, and SignalLabApp.
"""

from __future__ import annotations

import math
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.signal_io import Signal, read_signal
from core.task6_operations import (
    FourierResult,
    RoundPhaseShift,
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
from gui.app import SignalLabApp
from gui.task6_panel import Task6Panel
from main_task6 import Task6StandaloneApp


TESTCASES_DIR = PROJECT_ROOT / "Test Cases"


class TestTask6OfficialFixtures(unittest.TestCase):
    """Verify Task 6 DFT & IDFT against the official Test Cases/ fixtures."""

    def test_dft_against_official_docx_fixture(self):
        in_sig = read_signal(TESTCASES_DIR / "DFT" / "input_Signal_DFT.txt")
        dft_res = apply_dft(in_sig, sampling_freq=8.0)

        self.assertEqual(len(dft_res.amplitudes), 8)
        self.assertEqual(len(dft_res.phases), 8)
        self.assertEqual(dft_res.frequencies, [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])

        # DC component (k=0): sum([1, 3, 5, 7, 9, 11, 13, 15]) = 64, phase = 0
        self.assertAlmostEqual(dft_res.amplitudes[0], 64.0, places=9)
        self.assertAlmostEqual(dft_res.phases[0], 0.0, places=9)

        # Bins k=1..7 match Test Cases/DFT/Output_Signal_DFT_A,Phase.docx
        exp_amps_7, exp_phases_7 = read_frequency_signal(
            TESTCASES_DIR / "DFT" / "Output_Signal_DFT_A,Phase.docx"
        )
        self.assertEqual(len(exp_amps_7), 7)
        self.assertTrue(compare_amplitude(exp_amps_7, dft_res.amplitudes[1:]))
        self.assertTrue(compare_phase_shift(exp_phases_7, dft_res.phases[1:]))
        ok, detail = compare_fourier_detailed(
            exp_amps_7, exp_phases_7, dft_res.amplitudes[1:], dft_res.phases[1:]
        )
        self.assertTrue(ok, detail)

    def test_idft_reconstructs_official_signal(self):
        in_sig = read_signal(TESTCASES_DIR / "DFT" / "input_Signal_DFT.txt")
        idft_amps_7, idft_phases_7 = read_frequency_signal(
            TESTCASES_DIR / "IDFT" / "Input_Signal_IDFT_A,Phase.docx"
        )

        # Reconstruct full 8-point signal (including k=0 DC=64, Phase=0)
        rec_sig = apply_idft([64.0] + idft_amps_7, [0.0] + idft_phases_7)
        self.assertEqual(rec_sig.indices, in_sig.indices)
        self.assertTrue(compare_amplitude(in_sig.values, rec_sig.values, tolerance=0.001))
        for actual, expected in zip(rec_sig.values, in_sig.values):
            self.assertAlmostEqual(actual, expected, places=9)

    def test_dft_idft_full_roundtrip(self):
        in_sig = read_signal(TESTCASES_DIR / "DFT" / "input_Signal_DFT.txt")
        dft_res = apply_dft(in_sig, sampling_freq=16.0)
        reconstructed = dft_res.reconstruct()

        self.assertEqual(reconstructed.indices, in_sig.indices)
        for actual, expected in zip(reconstructed.values, in_sig.values):
            self.assertAlmostEqual(actual, expected, places=10)


class TestTask6MathAndEdgeCases(unittest.TestCase):
    """Test unified fourier_transform mathematical properties and edge cases."""

    def test_unified_kernel_parseval_and_linearity(self):
        x = [1.5, -2.0, 3.25, 0.0, -1.5, 4.0]
        y = [0.5, 1.0, -1.5, 2.0, 0.25, -0.75]
        a, b = 2.5, -1.5

        X = fourier_transform(x, inverse=False)
        Y = fourier_transform(y, inverse=False)
        combined = [a * xi + b * yi for xi, yi in zip(x, y)]
        Z = fourier_transform(combined, inverse=False)

        for zk, xk, yk in zip(Z, X, Y):
            self.assertAlmostEqual(zk.real, (a * xk + b * yk).real, places=10)
            self.assertAlmostEqual(zk.imag, (a * xk + b * yk).imag, places=10)

        # Parseval's theorem: sum |x[n]|^2 == (1/N) * sum |X[k]|^2
        time_energy = sum(v * v for v in x)
        freq_energy = sum(abs(c) ** 2 for c in X) / len(x)
        self.assertAlmostEqual(time_energy, freq_energy, places=9)

        # Direct inverse on complex spectrum recovers original x
        x_back = fourier_transform(X, inverse=True)
        for v_back, v_orig in zip(x_back, x):
            self.assertAlmostEqual(v_back.real, v_orig, places=10)
            self.assertAlmostEqual(v_back.imag, 0.0, places=10)

    def test_frequency_axis_and_sinusoidal_peak(self):
        # 5 Hz cosine + 10 Hz sine sampled at Fs = 40 Hz for 40 samples (df = 1 Hz)
        fs = 40.0
        n_pts = 40
        samples = [
            2.0 * math.cos(2.0 * math.pi * 5.0 * n / fs)
            + 3.0 * math.sin(2.0 * math.pi * 10.0 * n / fs)
            for n in range(n_pts)
        ]
        sig = Signal(indices=list(range(n_pts)), values=samples, name="DualTone")
        res = apply_dft(sig, sampling_freq=fs)

        self.assertAlmostEqual(res.delta_f, 1.0, places=9)
        self.assertAlmostEqual(res.frequencies[5], 5.0, places=9)
        self.assertAlmostEqual(res.frequencies[10], 10.0, places=9)
        self.assertAlmostEqual(res.amplitudes[5], 40.0, places=8)
        self.assertAlmostEqual(res.amplitudes[10], 60.0, places=8)
        self.assertAlmostEqual(res.phases[5], 0.0, places=8)
        self.assertAlmostEqual(res.phases[10], -math.pi / 2.0, places=8)

        rec = res.reconstruct()
        for a_val, e_val in zip(rec.values, sig.values):
            self.assertAlmostEqual(a_val, e_val, places=9)

    def test_preserves_nonzero_start_indices(self):
        s1 = read_signal(PROJECT_ROOT / "test_1" / "Signal1.txt")
        res = apply_dft(s1, sampling_freq=12.0)
        rec = res.reconstruct()
        self.assertEqual(rec.indices, s1.indices)
        for a_val, e_val in zip(rec.values, s1.values):
            self.assertAlmostEqual(a_val, e_val, places=10)

    def test_phase_wrap_and_comparison_helpers(self):
        self.assertAlmostEqual(round_phase_shift(-math.pi / 2.0), 1.5 * math.pi, places=9)
        self.assertAlmostEqual(RoundPhaseShift(-2.0 * math.pi), 0.0, places=9)
        self.assertTrue(compare_phase_shift([math.pi], [-math.pi]))
        self.assertFalse(compare_phase_shift([0.0], [0.5]))
        self.assertFalse(compare_amplitude([1.0, 2.0], [1.0]))

    def test_validation_errors(self):
        sig = Signal(indices=[0, 1], values=[1.0, 2.0])
        with self.assertRaises(ValueError):
            apply_dft(sig, 0.0)
        with self.assertRaises(ValueError):
            apply_dft(sig, -10.0)
        with self.assertRaises(ValueError):
            apply_dft(sig, float("nan"))
        with self.assertRaises(ValueError):
            apply_dft(sig, True)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            apply_dft(Signal([], []), 8.0)
        with self.assertRaises(ValueError):
            fourier_transform([], inverse=False)
        with self.assertRaises(ValueError):
            apply_idft([1.0, 2.0], [0.0])
        with self.assertRaises(ValueError):
            apply_idft([], [])

    def test_frequency_file_roundtrip_io(self):
        in_sig = read_signal(TESTCASES_DIR / "DFT" / "input_Signal_DFT.txt")
        dft_res = apply_dft(in_sig, sampling_freq=8.0)

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            course_file = tmp_path / "freq_course.txt"
            simple_file = tmp_path / "freq_simple.txt"

            write_frequency_signal(course_file, dft_res.amplitudes, dft_res.phases, header_format="course")
            write_frequency_signal(simple_file, dft_res.amplitudes, dft_res.phases, header_format="simple")

            a1, p1 = read_frequency_signal(course_file)
            a2, p2 = read_frequency_signal(simple_file)
            self.assertTrue(compare_amplitude(dft_res.amplitudes, a1, tolerance=1e-9))
            self.assertTrue(compare_phase_shift(dft_res.phases, p1, tolerance=1e-9))
            self.assertTrue(compare_amplitude(dft_res.amplitudes, a2, tolerance=1e-9))
            self.assertTrue(compare_phase_shift(dft_res.phases, p2, tolerance=1e-9))

            rec = apply_idft(a1, p1)
            for v_rec, v_orig in zip(rec.values, in_sig.values):
                self.assertAlmostEqual(v_rec, v_orig, places=9)


class TestTask6GUIHeadless(unittest.TestCase):
    """Headless GUI tests for Task6StandaloneApp, Task6Panel, and SignalLabApp."""

    def test_official_runner_class_method(self):
        results = Task6Panel.run_official_testcases()
        self.assertEqual(len(results), 4)
        for name, passed, detail in results:
            self.assertTrue(passed, f"{name} failed: {detail}")

    def test_standalone_task6_app_workflows(self):
        app = Task6StandaloneApp()
        app.withdraw()
        try:
            self.assertIn("Task 6", app.title())
            panel = app.task6_panel
            self.assertIsNotNone(panel)
            self.assertIsNotNone(panel.input_signal)

            res = panel.apply_dft_action(sampling_freq=8.0)
            self.assertIsNotNone(res)
            self.assertEqual(len(panel.amplitudes), 8)
            self.assertEqual(panel.freq_list, [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])

            rec = panel.reconstruct_idft_action()
            self.assertIsNotNone(rec)
            for actual, expected in zip(rec.values, panel.input_signal.values):
                self.assertAlmostEqual(actual, expected, places=9)

            for mode in ("discrete", "continuous", "both"):
                panel.rep_mode.set(mode)
                panel._update_plot_mode()
                self.assertEqual(panel.amp_plot.mode, mode)
                self.assertEqual(panel.phase_plot.mode, mode)

            for view in (
                "Freq vs Amplitude & Phase (Both)",
                "Frequency vs Amplitude",
                "Frequency vs Phase",
                "Reconstructed Signal (IDFT)",
                "Original vs Reconstructed (IDFT)",
                "Input Time Signal (x[n])",
            ):
                panel.plot_view.set(view)
                panel._render_plots()

            panel.run_tests_dialog()
        finally:
            app.update_idletasks()
            app.destroy()

    def test_unified_app_task6_integration(self):
        app = SignalLabApp()
        app.withdraw()
        try:
            self.assertIsNotNone(app.task6)
            self.assertGreaterEqual(len(app.notebook.tabs()), 5)

            app.on_menu_apply_dft(sampling_freq=8.0)
            current_tab = app.notebook.tab(app.notebook.select(), "text")
            self.assertIn("Task 6", current_tab)
            self.assertIsNotNone(app.task6.dft_result)

            app.on_menu_reconstruct_idft()
            self.assertIsNotNone(app.task6.reconstructed_signal)
            for a_val, e_val in zip(
                app.task6.reconstructed_signal.values,
                app.task6.input_signal.values,
            ):
                self.assertAlmostEqual(a_val, e_val, places=9)
        finally:
            app.update_idletasks()
            app.destroy()


def run_tests() -> bool:
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
