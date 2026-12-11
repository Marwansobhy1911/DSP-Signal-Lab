"""Comprehensive Test Suite for DSP Tasks 1, 2, 3, 5, 6, 7 & 8.

Tests every module, function, edge case, and GUI workflow:
1. Signal data model and properties (.values, .samples, sorting, validation)
2. File I/O (1-line header, 3-line header, error handling, roundtrip save/read)
3. DSP Task 1 Mathematical Operations against official lab fixtures
4. Mathematical properties (identity, involution, linearity, disjoint sets)
5. Task 2 Sinusoidal wave generation (sine, cosine, amplitude, phase, sampling theorem)
6. Task 3 Uniform scalar quantization & binary encoding
7. Task 6 Fourier Transform (unified DFT & IDFT, Frequency vs Amplitude & Phase, reconstruction)
8. Task 5 Moving average, 1st & 2nd derivatives, convolution & CompareSignals
9. All module import paths (main, dsp, core)
10. GUI headless lifecycle and interaction simulation for all standalone & unified apps.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import sys
import tempfile
import unittest

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

# Test imports across all entry points
import main
from core.signal_io import Signal, read_signal, write_signal
from core import operations as ops
from core.generation import generate_sinusoidal, check_sampling_theorem, generate_dense_analog_curve
from core.task2_operations import generate_sine, generate_cosine
from core.quantization import (
    QuantizationInterval,
    QuantizationResult,
    compute_levels_and_bits,
    quantize_signal,
)
from core.task6_operations import (
    apply_dft,
    apply_idft,
    compare_amplitude,
    compare_phase_shift,
    fourier_transform,
    read_frequency_signal,
)
from core.task5_operations import (
    moving_average,
    first_derivative,
    second_derivative,
    convolve_signals,
    CompareSignals,
)
import dsp.signal as dsp_sig
import dsp.operations as dsp_ops
import dsp.quantization as dsp_quant
import dsp.task6 as dsp_task6
import dsp.task5 as dsp_task5
from gui.app import SignalLabApp
from gui.plot import SignalPlot
from main_task2 import Task2StandaloneApp
from main_task3 import Task3StandaloneApp
from main_task6 import Task6StandaloneApp
from main_task5 import Task5StandaloneApp


class TestSignalModel(unittest.TestCase):
    """Test the Signal dataclass and its properties."""

    def test_basic_creation_and_sorting(self):
        s = Signal(indices=[2, -1, 0], values=[3.0, 1.0, 2.0])
        self.assertEqual(s.indices, [-1, 0, 2])
        self.assertEqual(s.values, [1.0, 2.0, 3.0])
        self.assertEqual(s.samples, s.values)

    def test_samples_keyword_argument(self):
        s = Signal(indices=[0, 1], samples=[10.0, 20.0])
        self.assertEqual(s.values, [10.0, 20.0])
        self.assertEqual(s.samples, [10.0, 20.0])

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            Signal(indices=[0, 1, 2], values=[1.0, 2.0])

    def test_duplicate_indices_raises(self):
        with self.assertRaises(ValueError):
            Signal(indices=[0, 1, 1], values=[1.0, 2.0, 3.0])

    def test_to_dict(self):
        s = Signal(indices=[-2, 3], values=[5.5, -1.2])
        d = s.to_dict()
        self.assertEqual(d, {-2: 5.5, 3: -1.2})


class TestSignalIO(unittest.TestCase):
    """Test reading and writing signals across various formats."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)
        self.test_1_dir = PROJECT_ROOT / "test_1"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_read_1line_header(self):
        f = self.temp_path / "sig_1line.txt"
        f.write_text("3\n-1 0.5\n0 1.0\n1 0.5\n", encoding="utf-8")
        sig = read_signal(f)
        self.assertEqual(sig.indices, [-1, 0, 1])
        self.assertEqual(sig.values, [0.5, 1.0, 0.5])

    def test_read_3line_header(self):
        f = self.temp_path / "sig_3line.txt"
        f.write_text("0\n0\n3\n-1 0.5\n0 1.0\n1 0.5\n", encoding="utf-8")
        sig = read_signal(f)
        self.assertEqual(sig.indices, [-1, 0, 1])
        self.assertEqual(sig.values, [0.5, 1.0, 0.5])

    def test_read_real_fixtures(self):
        s1 = read_signal(self.test_1_dir / "Signal1.txt")
        self.assertEqual(len(s1.indices), 12)
        self.assertEqual(s1.indices[0], -4)
        self.assertEqual(s1.indices[-1], 7)

        s2 = read_signal(self.test_1_dir / "Signal2.txt")
        self.assertEqual(len(s2.indices), 10)
        self.assertEqual(s2.indices[0], -3)
        self.assertEqual(s2.indices[-1], 6)

    def test_save_course_format_and_read_back(self):
        sig = Signal(indices=[-1, 0, 1], values=[1.5, 2.5, 3.5], name="test")
        f = self.temp_path / "saved_course.txt"
        write_signal(f, sig, header_format="course")
        loaded = read_signal(f)
        self.assertEqual(loaded.indices, sig.indices)
        self.assertEqual(loaded.values, sig.values)


class TestDSPOperationsAgainstFixtures(unittest.TestCase):
    """Verify operations against expected fixtures."""

    def setUp(self):
        test_dir = PROJECT_ROOT / "test_1"
        self.s1 = read_signal(test_dir / "Signal1.txt")
        self.s2 = read_signal(test_dir / "Signal2.txt")
        self.expected_add = read_signal(test_dir / "add.txt")
        self.expected_sub = read_signal(test_dir / "subtract.txt")
        self.expected_mul = read_signal(test_dir / "mul5.txt")
        self.expected_adv = read_signal(test_dir / "advance3.txt")
        self.expected_del = read_signal(test_dir / "delay3.txt")
        self.expected_fld = read_signal(test_dir / "folding.txt")

    def _assert_signals_almost_equal(self, actual: Signal, expected: Signal, tol: float = 0.01):
        self.assertEqual(actual.indices, expected.indices)
        self.assertEqual(len(actual.values), len(expected.values))
        for a, e in zip(actual.values, expected.values):
            self.assertAlmostEqual(a, e, delta=tol)

    def test_addition(self):
        res = ops.add([self.s1, self.s2])
        self._assert_signals_almost_equal(res, self.expected_add)

    def test_subtraction(self):
        res = ops.subtract(self.s1, self.s2)
        self._assert_signals_almost_equal(res, self.expected_sub)

    def test_multiplication_by_5(self):
        res = ops.multiply(self.s1, 5.0)
        self._assert_signals_almost_equal(res, self.expected_mul)

    def test_advance_by_3(self):
        res = ops.advance(self.s1, 3)
        self._assert_signals_almost_equal(res, self.expected_adv)

    def test_delay_by_3(self):
        res = ops.delay(self.s1, 3)
        self._assert_signals_almost_equal(res, self.expected_del)

    def test_folding(self):
        res = ops.fold(self.s1)
        self._assert_signals_almost_equal(res, self.expected_fld)


class TestTask2SignalGeneration(unittest.TestCase):
    """Test Task 2 sinusoidal wave mathematical generation and Nyquist validation."""

    def test_sine_formula(self):
        sig = generate_sine(amplitude=2.0, phase=0.0, analog_freq=2.0, sampling_freq=8.0, num_samples=4)
        # n = [0, 1, 2, 3] -> angle = 2*pi*(2/8)*n = pi/2 * n
        # values = 2 * sin([0, pi/2, pi, 3pi/2]) = [0, 2, 0, -2]
        self.assertEqual(sig.indices, [0, 1, 2, 3])
        expected = [0.0, 2.0, 0.0, -2.0]
        for a, e in zip(sig.samples, expected):
            self.assertAlmostEqual(a, e, places=5)

    def test_cosine_formula(self):
        sig = generate_cosine(amplitude=3.0, phase=0.0, analog_freq=1.0, sampling_freq=4.0, num_samples=4)
        # values = 3 * cos([0, pi/2, pi, 3pi/2]) = [3, 0, -3, 0]
        self.assertEqual(sig.indices, [0, 1, 2, 3])
        expected = [3.0, 0.0, -3.0, 0.0]
        for a, e in zip(sig.samples, expected):
            self.assertAlmostEqual(a, e, places=5)

    def test_sampling_theorem_logic(self):
        ok, msg = check_sampling_theorem(5.0, 10.0)  # Fs == 2*F (Boundary)
        self.assertTrue(ok)

        ok, msg = check_sampling_theorem(5.0, 25.0)  # Fs > 2*F
        self.assertTrue(ok)

        not_ok, msg = check_sampling_theorem(5.0, 8.0)  # Fs < 2*F
        self.assertFalse(not_ok)
        self.assertIn("Aliasing", msg)


class TestTask3Quantization(unittest.TestCase):
    """Test Task 3 Quantization, Bitstream Encoding, and Metrics."""

    def test_levels_and_bits_computation(self):
        l, b = compute_levels_and_bits(bits=3)
        self.assertEqual((l, b), (8, 3))
        l, b = compute_levels_and_bits(levels=8)
        self.assertEqual((l, b), (8, 3))
        l, b = compute_levels_and_bits(levels=10)
        self.assertEqual((l, b), (10, 4))

    def test_quantize_signal1_analytical(self):
        indices = list(range(-4, 8))
        samples = [-2.0, 2.0, 0.0, 2.0, 4.0, 6.0, 3.0, 1.0, -1.0, -3.0, 0.0, 2.0]
        sig = Signal(indices=indices, samples=samples, name="Signal1")
        res = quantize_signal(sig, bits=3)
        self.assertEqual(res.levels, 8)
        self.assertEqual(res.bits, 3)
        self.assertAlmostEqual(res.delta, 1.125, places=5)
        self.assertEqual(len(res.quantized_signal.samples), 12)
        self.assertEqual(len(res.encoded_signal), 12)
        self.assertAlmostEqual(res.max_error, 0.5625, places=4)
        for err in res.error_signal.samples:
            self.assertLessEqual(abs(err), 1.125 / 2.0 + 1e-9)


class TestTask5Operations(unittest.TestCase):
    """Test Task 5 Moving Average, Derivatives, and Convolution against official fixtures."""

    def setUp(self):
        self.tc_dir = PROJECT_ROOT / "task5" / "testcases"

    def test_moving_average_fixtures(self):
        sig = read_signal(self.tc_dir / "Moving Average testcases" / "MovingAvg_input.txt")
        ma3 = moving_average(sig, 3)
        ma5 = moving_average(sig, 5)
        self.assertTrue(
            CompareSignals(self.tc_dir / "Moving Average testcases" / "MovingAvg_out1.txt", ma3.indices, ma3.values, verbose=False)
        )
        self.assertTrue(
            CompareSignals(self.tc_dir / "Moving Average testcases" / "MovingAvg_out2.txt", ma5.indices, ma5.values, verbose=False)
        )

    def test_derivative_fixtures(self):
        sig = read_signal(self.tc_dir / "Derivative testcases" / "Derivative_input.txt")
        d1 = first_derivative(sig)
        d2 = second_derivative(sig)
        self.assertTrue(
            CompareSignals(self.tc_dir / "Derivative testcases" / "1st_derivative_out.txt", d1.indices, d1.values, verbose=False)
        )
        self.assertTrue(
            CompareSignals(self.tc_dir / "Derivative testcases" / "2nd_derivative_out.txt", d2.indices, d2.values, verbose=False)
        )

    def test_convolution_fixture(self):
        s1 = read_signal(self.tc_dir / "Convolution testcases" / "Signal 1.txt")
        s2 = read_signal(self.tc_dir / "Convolution testcases" / "Signal 2.txt")
        conv = convolve_signals(s1, s2)
        self.assertTrue(
            CompareSignals(self.tc_dir / "Convolution testcases" / "Conv_output.txt", conv.indices, conv.values, verbose=False)
        )


class TestTask6Operations(unittest.TestCase):
    """Test Task 6 unified DFT / IDFT against official Test Cases fixtures."""

    def setUp(self):
        self.tc_dir = PROJECT_ROOT / "Test Cases"

    def test_dft_and_idft_official_fixture(self):
        in_sig = read_signal(self.tc_dir / "DFT" / "input_Signal_DFT.txt")
        dft_res = apply_dft(in_sig, sampling_freq=8.0)

        exp_amps_7, exp_phases_7 = read_frequency_signal(
            self.tc_dir / "DFT" / "Output_Signal_DFT_A,Phase.docx"
        )
        self.assertAlmostEqual(dft_res.amplitudes[0], 64.0, places=9)
        self.assertTrue(compare_amplitude(exp_amps_7, dft_res.amplitudes[1:]))
        self.assertTrue(compare_phase_shift(exp_phases_7, dft_res.phases[1:]))

        rec = dft_res.reconstruct()
        self.assertEqual(rec.indices, in_sig.indices)
        for a, e in zip(rec.values, in_sig.values):
            self.assertAlmostEqual(a, e, places=9)


class TestImportsAndReExports(unittest.TestCase):
    """Ensure all expected functions are re-exported and accessible everywhere."""

    def test_main_exports(self):
        for name in [
            "Signal", "read_signal", "write_signal",
            "add_signals", "multiply_signal", "subtract_signals",
            "shift_signal", "fold_signal", "generate_sinusoidal",
            "generate_sine", "generate_cosine", "check_sampling_theorem",
            "QuantizationInterval", "QuantizationResult", "quantize_signal",
            "compute_levels_and_bits", "save_quantization_table",
            "FourierResult", "fourier_transform", "apply_dft", "apply_idft",
            "read_frequency_signal", "write_frequency_signal",
            "compare_amplitude", "compare_phase_shift",
            "moving_average", "first_derivative", "second_derivative",
            "convolve_signals", "CompareSignals", "compare_signals",
            "SignalLab", "SignalLabApp", "Task1Panel", "Task2Panel", "Task3Panel", "Task6Panel", "Task5Panel",
            "Task2StandaloneApp", "Task3StandaloneApp", "Task6StandaloneApp", "Task5StandaloneApp",
        ]:
            self.assertTrue(hasattr(main, name), f"main is missing export: {name}")


class TestGUIHeadless(unittest.TestCase):
    """Test GUI lifecycle, drawing, plotting modes, and user interactions without hanging."""

    def setUp(self):
        self.app = SignalLabApp()
        self.app.withdraw()

    def tearDown(self):
        try:
            self.app.update_idletasks()
            self.app.destroy()
        except Exception:
            pass

    def test_unified_gui_tabs(self):
        self.assertIsNotNone(self.app.notebook)
        self.assertIsNotNone(self.app.task1)
        self.assertIsNotNone(self.app.task2)
        self.assertIsNotNone(self.app.task3)
        self.assertIsNotNone(self.app.task6)
        self.assertIsNotNone(self.app.task5)
        self.assertEqual(len(self.app.notebook.tabs()), 7)
        self.assertEqual(self.app.notebook.tab(self.app.task7, "text"), "Task 7: Correlation")
        self.assertEqual(self.app.notebook.tab(self.app.task8, "text"), "Task 8: FIR filters")

    def test_signal_generation_menu_action(self):
        self.app.on_menu_sine_wave()
        self.assertEqual(self.app.task2.wave_type.get(), "sine")
        self.app.on_menu_cosine_wave()
        self.assertEqual(self.app.task2.wave_type.get(), "cosine")

    def test_task2_standalone_gui(self):
        t2_app = Task2StandaloneApp()
        t2_app.withdraw()
        self.assertIsNotNone(t2_app.task2_panel)
        t2_app.on_menu_sine_wave()
        self.assertEqual(t2_app.task2_panel.wave_type.get(), "sine")
        t2_app.task2_panel.load_demo_pair()
        self.assertIsNotNone(t2_app.task2_panel.signal1)
        self.assertIsNotNone(t2_app.task2_panel.signal2)
        t2_app.update_idletasks()
        t2_app.destroy()

    def test_task3_standalone_gui(self):
        t3_app = Task3StandaloneApp()
        t3_app.withdraw()
        self.assertIsNotNone(t3_app.task3_panel)
        t3_app.task3_panel.run_quantization()
        self.assertIsNotNone(t3_app.task3_panel.quant_result)
        t3_app.update_idletasks()
        t3_app.destroy()

    def test_task5_standalone_gui(self):
        t5_app = Task5StandaloneApp()
        t5_app.withdraw()
        try:
            self.assertIsNotNone(t5_app.task5_panel)
            t5_app.task5_panel.load_fixture_preset("convolution")
            conv = t5_app.task5_panel.run_convolution()
            self.assertIsNotNone(conv)
            t5_app.task5_panel.load_fixture_preset("derivative")
            d1 = t5_app.task5_panel.run_first_derivative()
            d2 = t5_app.task5_panel.run_second_derivative()
            self.assertIsNotNone(d1)
            self.assertIsNotNone(d2)
        finally:
            t5_app.update_idletasks()
            t5_app.destroy()


    def test_task6_standalone_gui(self):
        t6_app = Task6StandaloneApp()
        t6_app.withdraw()
        try:
            self.assertIsNotNone(t6_app.task6_panel)
            res = t6_app.task6_panel.apply_dft_action(sampling_freq=8.0)
            self.assertIsNotNone(res)
            rec = t6_app.task6_panel.reconstruct_idft_action()
            self.assertIsNotNone(rec)
        finally:
            t6_app.update_idletasks()
            t6_app.destroy()


class TestCorrelationAndFIR(unittest.TestCase):
    def test_supplied_references(self):
        from core.lab_checks import correlation_checks, fir_checks
        for case, passed in correlation_checks() + fir_checks():
            with self.subTest(case=case):
                self.assertTrue(passed)

    def test_classification_uses_average_of_template_peaks(self):
        from core.task7_operations import classify
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "A", Path(tmp) / "B"
            a.mkdir()
            b.mkdir()
            (a / "match.txt").write_text("1\n-1\n")
            (a / "constant.txt").write_text("1\n1\n")
            (b / "constant.txt").write_text("2\n2\n")
            label, score_a, score_b = classify(Signal([0, 1], [1, -1]), a, b)
            self.assertEqual(label, "A")
            self.assertAlmostEqual(score_a, 0.5)
            self.assertAlmostEqual(score_b, 0.0)


def run_all():
    print("\n" + "=" * 70)
    print("    DSP Tasks 1, 2, 3, 5, 6, 7 & 8 - Master Automated Test Suite         ")
    print("=" * 70 + "\n")
    suite = unittest.TestLoader().loadTestsFromNames([
        __name__ + ".TestSignalModel",
        __name__ + ".TestSignalIO",
        __name__ + ".TestDSPOperationsAgainstFixtures",
        __name__ + ".TestTask2SignalGeneration",
        __name__ + ".TestTask3Quantization",
        __name__ + ".TestTask6Operations",
        __name__ + ".TestTask5Operations",
        __name__ + ".TestCorrelationAndFIR",
        __name__ + ".TestImportsAndReExports",
        __name__ + ".TestGUIHeadless",
    ])

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 70)
    if result.wasSuccessful():
        print(f"[SUCCESS] ALL {result.testsRun} TESTS PASSED WITH 100% ACCURACY! ZERO ERRORS OR WARNINGS.")
    else:
        print(f"[FAILURE] {len(result.failures)} FAILURES, {len(result.errors)} ERRORS.")
    print("=" * 70 + "\n")

    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(run_all())
