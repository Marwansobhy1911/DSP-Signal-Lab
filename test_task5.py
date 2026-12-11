"""Comprehensive Test Suite for DSP Task 5 (Moving Average, Derivatives & Convolution).

Tests:
1. Official Task 5 test fixtures verified directly with CompareSignals:
   - Moving Average (Window = 3) -> MovingAvg_out1.txt
   - Moving Average (Window = 5) -> MovingAvg_out2.txt
   - First Derivative -> 1st_derivative_out.txt
   - Second Derivative -> 2nd_derivative_out.txt
   - Convolution (Signal 1 * Signal 2) -> Conv_output.txt
2. Moving average mathematical properties & validation (M=1 identity, M=N mean, negative indices, invalid M).
3. First & Second derivative properties & validation (constant, linear ramp, quadratic, short signals).
4. Convolution mathematical properties (commutativity, impulse identity, shift, associativity, sum rule, empty error).
5. CompareSignals behavior (pass, length mismatch, index mismatch, value mismatch, tolerance boundary).
6. File I/O roundtrip preserving fixture compatibility.
7. Headless GUI testing for Task5StandaloneApp, Task5Panel, and unified SignalLabApp integration.
"""

from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.signal_io import Signal, read_signal, write_signal
from core.operations import delay
from core.task5_operations import (
    CompareSignals,
    compare_signals,
    compare_signals_detailed,
    convolve_signals,
    first_derivative,
    moving_average,
    second_derivative,
)
from gui.task5_panel import Task5Panel
from gui.app import SignalLabApp
from main_task5 import Task5StandaloneApp


TESTCASES_DIR = PROJECT_ROOT / "task5" / "testcases"


class TestTask5OfficialFixtures(unittest.TestCase):
    """Verify all 5 official Task 5 test cases using CompareSignals."""

    def test_moving_average_window_3(self):
        in_sig = read_signal(TESTCASES_DIR / "Moving Average testcases" / "MovingAvg_input.txt")
        out_sig = moving_average(in_sig, 3)
        exp_path = TESTCASES_DIR / "Moving Average testcases" / "MovingAvg_out1.txt"
        buf = io.StringIO()
        with redirect_stdout(buf):
            passed = CompareSignals(exp_path, out_sig.indices, out_sig.values)
        self.assertTrue(passed)
        self.assertIn("passed", buf.getvalue().lower())

    def test_moving_average_window_5(self):
        in_sig = read_signal(TESTCASES_DIR / "Moving Average testcases" / "MovingAvg_input.txt")
        out_sig = moving_average(in_sig, 5)
        exp_path = TESTCASES_DIR / "Moving Average testcases" / "MovingAvg_out2.txt"
        buf = io.StringIO()
        with redirect_stdout(buf):
            passed = CompareSignals(exp_path, out_sig.indices, out_sig.values)
        self.assertTrue(passed)
        self.assertIn("passed", buf.getvalue().lower())

    def test_first_derivative(self):
        in_sig = read_signal(TESTCASES_DIR / "Derivative testcases" / "Derivative_input.txt")
        out_sig = first_derivative(in_sig)
        exp_path = TESTCASES_DIR / "Derivative testcases" / "1st_derivative_out.txt"
        passed = CompareSignals(exp_path, out_sig.indices, out_sig.values, verbose=False)
        self.assertTrue(passed)

    def test_second_derivative(self):
        in_sig = read_signal(TESTCASES_DIR / "Derivative testcases" / "Derivative_input.txt")
        out_sig = second_derivative(in_sig)
        exp_path = TESTCASES_DIR / "Derivative testcases" / "2nd_derivative_out.txt"
        passed = CompareSignals(exp_path, out_sig.indices, out_sig.values, verbose=False)
        self.assertTrue(passed)

    def test_convolution(self):
        s1 = read_signal(TESTCASES_DIR / "Convolution testcases" / "Signal 1.txt")
        s2 = read_signal(TESTCASES_DIR / "Convolution testcases" / "Signal 2.txt")
        out_sig = convolve_signals(s1, s2)
        exp_path = TESTCASES_DIR / "Convolution testcases" / "Conv_output.txt"
        passed = CompareSignals(exp_path, out_sig.indices, out_sig.values, verbose=False)
        self.assertTrue(passed)


class TestTask5MathAndEdgeCases(unittest.TestCase):
    """Test mathematical invariants, edge cases, and error handling."""

    def test_moving_average_properties_and_validation(self):
        sig = Signal(indices=[-2, -1, 0, 1, 2], values=[2.0, 4.0, 6.0, 8.0, 10.0])

        # Window size 1 returns identical values & indices
        ma1 = moving_average(sig, 1)
        self.assertEqual(ma1.indices, sig.indices)
        self.assertEqual(ma1.values, sig.values)

        # Window size N returns single sample equal to signal mean
        ma_full = moving_average(sig, 5)
        self.assertEqual(ma_full.indices, [-2])
        self.assertAlmostEqual(ma_full.values[0], 6.0, places=9)

        # Validation errors
        with self.assertRaises(ValueError):
            moving_average(sig, 0)
        with self.assertRaises(ValueError):
            moving_average(sig, -3)
        with self.assertRaises(ValueError):
            moving_average(sig, 6)
        with self.assertRaises(ValueError):
            moving_average(sig, True)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            moving_average(Signal([], []), 1)

    def test_derivatives_properties_and_validation(self):
        # Constant signal -> both 1st and 2nd derivatives are zero
        const = Signal(indices=[0, 1, 2, 3, 4], values=[7.0, 7.0, 7.0, 7.0, 7.0])
        d1_const = first_derivative(const)
        d2_const = second_derivative(const)
        self.assertEqual(d1_const.values, [0.0, 0.0, 0.0, 0.0])
        self.assertEqual(d2_const.values, [0.0, 0.0, 0.0])

        # Quadratic x[n] = n^2 -> 2nd derivative is constant 2
        quad = Signal(indices=[0, 1, 2, 3, 4], values=[0.0, 1.0, 4.0, 9.0, 16.0])
        d1_quad = first_derivative(quad)
        d2_quad = second_derivative(quad)
        self.assertEqual(d1_quad.values, [1.0, 3.0, 5.0, 7.0])
        self.assertEqual(d2_quad.values, [2.0, 2.0, 2.0])

        # Validation errors for short signals
        with self.assertRaises(ValueError):
            first_derivative(Signal([0], [5.0]))
        with self.assertRaises(ValueError):
            second_derivative(Signal([0, 1], [5.0, 6.0]))

    def test_convolution_properties_and_validation(self):
        a = Signal(indices=[-1, 0, 1], values=[2.0, -1.0, 3.0])
        b = Signal(indices=[0, 1, 2], values=[1.0, 4.0, -2.0])
        c = Signal(indices=[-2, -1], values=[0.5, 1.5])
        delta = Signal(indices=[0], values=[1.0])
        shifted_delta = Signal(indices=[3], values=[1.0])

        # Commutativity
        ab = convolve_signals(a, b)
        ba = convolve_signals(b, a)
        self.assertEqual(ab.indices, ba.indices)
        for v1, v2 in zip(ab.values, ba.values):
            self.assertAlmostEqual(v1, v2, places=9)

        # Impulse identity
        ad = convolve_signals(a, delta)
        self.assertEqual(ad.indices, a.indices)
        self.assertEqual(ad.values, a.values)

        # Shift property: x * delta[n-3] == delay(x, 3)
        a_shifted = convolve_signals(a, shifted_delta)
        a_delayed = delay(a, 3)
        self.assertEqual(a_shifted.indices, a_delayed.indices)
        self.assertEqual(a_shifted.values, a_delayed.values)

        # Associativity: (a * b) * c == a * (b * c)
        lhs = convolve_signals(ab, c)
        rhs = convolve_signals(a, convolve_signals(b, c))
        self.assertEqual(lhs.indices, rhs.indices)
        for v1, v2 in zip(lhs.values, rhs.values):
            self.assertAlmostEqual(v1, v2, places=9)

        # Sum rule: sum(a * b) == sum(a) * sum(b)
        self.assertAlmostEqual(sum(ab.values), sum(a.values) * sum(b.values), places=9)

        # Empty signal error
        with self.assertRaises(ValueError):
            convolve_signals(a, Signal([], []))

    def test_compare_signals_failure_cases_and_roundtrip(self):
        exp_path = TESTCASES_DIR / "Convolution testcases" / "Conv_output.txt"
        exp = read_signal(exp_path)

        # Exact match
        self.assertTrue(compare_signals(exp_path, exp.indices, exp.values, verbose=False))

        # Length mismatch (even if one list length differs)
        ok, msg = compare_signals_detailed(exp_path, exp.indices[:-1], exp.values[:-1])
        self.assertFalse(ok)
        self.assertIn("length", msg.lower())

        # Index mismatch
        bad_indices = [i + 1 for i in exp.indices]
        ok, msg = compare_signals_detailed(exp_path, bad_indices, exp.values)
        self.assertFalse(ok)
        self.assertIn("index", msg.lower())

        # Value mismatch exceeding tolerance
        bad_values = exp.values[:]
        bad_values[0] += 0.05
        ok, msg = compare_signals_detailed(exp_path, exp.indices, bad_values)
        self.assertFalse(ok)
        self.assertIn("value", msg.lower())

        # Roundtrip save & CompareSignals
        s1 = read_signal(TESTCASES_DIR / "Convolution testcases" / "Signal 1.txt")
        s2 = read_signal(TESTCASES_DIR / "Convolution testcases" / "Signal 2.txt")
        conv = convolve_signals(s1, s2)
        with tempfile.TemporaryDirectory() as tmp:
            saved_path = Path(tmp) / "conv_saved.txt"
            write_signal(saved_path, conv, header_format="course")
            reloaded = read_signal(saved_path)
            self.assertTrue(CompareSignals(exp_path, reloaded.indices, reloaded.values, verbose=False))


class TestTask5GUIHeadless(unittest.TestCase):
    """Test Task 5 GUI panel, standalone app, and unified SignalLabApp integration."""

    def test_official_runner_class_method(self):
        results = Task5Panel.run_official_testcases()
        self.assertEqual(len(results), 5)
        for name, _, _, passed, detail in results:
            self.assertTrue(passed, f"{name} failed: {detail}")

    def test_standalone_task5_app_workflows(self):
        app = Task5StandaloneApp()
        app.withdraw()
        try:
            self.assertIn("Task 5", app.title())
            panel = app.task5_panel
            self.assertIsNotNone(panel)

            # Moving Average M=3 on MovingAvg_input preset
            panel.load_fixture_preset("moving_avg")
            panel.window_size_var.set("3")
            ma3 = panel.run_moving_average()
            self.assertIsNotNone(ma3)
            self.assertTrue(
                CompareSignals(
                    TESTCASES_DIR / "Moving Average testcases" / "MovingAvg_out1.txt",
                    ma3.indices,
                    ma3.values,
                    verbose=False,
                )
            )

            # Moving Average M=5
            panel.window_size_var.set("5")
            ma5 = panel.run_moving_average()
            self.assertIsNotNone(ma5)
            self.assertTrue(
                CompareSignals(
                    TESTCASES_DIR / "Moving Average testcases" / "MovingAvg_out2.txt",
                    ma5.indices,
                    ma5.values,
                    verbose=False,
                )
            )

            # Derivatives on Derivative_input preset
            panel.load_fixture_preset("derivative")
            d1 = panel.run_first_derivative()
            d2 = panel.run_second_derivative()
            self.assertIsNotNone(d1)
            self.assertIsNotNone(d2)
            self.assertTrue(
                CompareSignals(
                    TESTCASES_DIR / "Derivative testcases" / "1st_derivative_out.txt",
                    d1.indices,
                    d1.values,
                    verbose=False,
                )
            )
            self.assertTrue(
                CompareSignals(
                    TESTCASES_DIR / "Derivative testcases" / "2nd_derivative_out.txt",
                    d2.indices,
                    d2.values,
                    verbose=False,
                )
            )

            # Dual derivatives view
            both = panel.run_both_derivatives()
            self.assertIsNotNone(both)
            self.assertEqual(panel.plot_view.get(), "Dual Derivatives (1st vs 2nd)")

            # Convolution preset
            panel.load_fixture_preset("convolution")
            conv = panel.run_convolution()
            self.assertIsNotNone(conv)
            self.assertTrue(
                CompareSignals(
                    TESTCASES_DIR / "Convolution testcases" / "Conv_output.txt",
                    conv.indices,
                    conv.values,
                    verbose=False,
                )
            )

            # Representation modes & views
            for mode in ("discrete", "continuous", "both"):
                panel.rep_mode.set(mode)
                panel._update_plot_mode()
                self.assertEqual(panel.plot.mode, mode)

            for view in (
                "Output Signal (y[n])",
                "Overlay (Input x[n] vs Output y[n])",
                "Dual Derivatives (1st vs 2nd)",
                "Input Signal 1 (x[n])",
                "Input Signal 2 (h[n])",
            ):
                panel.plot_view.set(view)
                panel._render_plot()
        finally:
            app.update_idletasks()
            app.destroy()

    def test_unified_app_task5_integration(self):
        app = SignalLabApp()
        app.withdraw()
        try:
            self.assertIsNotNone(app.task5)
            self.assertGreaterEqual(len(app.notebook.tabs()), 4)

            # Trigger Task 5 menu actions
            app.on_menu_moving_average(3)
            self.assertIsNotNone(app.task5.output_signal)
            current_tab = app.notebook.tab(app.notebook.select(), "text")
            self.assertIn("Task 5", current_tab)

            app.on_menu_first_derivative()
            self.assertIn("1st Derivative", app.task5.output_signal.name)

            app.on_menu_second_derivative()
            self.assertIn("2nd Derivative", app.task5.output_signal.name)

            app.task5.load_fixture_preset("convolution")
            app.on_menu_convolution()
            self.assertTrue(
                CompareSignals(
                    TESTCASES_DIR / "Convolution testcases" / "Conv_output.txt",
                    app.task5.output_signal.indices,
                    app.task5.output_signal.values,
                    verbose=False,
                )
            )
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

