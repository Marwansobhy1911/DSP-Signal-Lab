"""Comprehensive Test Suite for DSP Task 3 (Signal Quantization & Encoding).

Tests:
1. Levels and Bits conversion math (L = 2^b and b = ceil(log2(L))).
2. Exact interval boundary calculation, midpoints, and binary codebooks.
3. Analytical verification on official Lab fixture (Signal1.txt) with:
   - 3 bits (8 levels)
   - 2 bits (4 levels)
4. Quantization error bound compliance: |e[n]| <= Delta / 2.
5. Error conventions: (x_q - x) and (x - x_q).
6. Performance metrics: Delta, MSE, Max Error, SQNR (dB).
7. Bitstream generation and bit counting.
8. Edge cases: constant signal, single sample, high bit depths, non-power-of-2 levels.
9. File I/O roundtrips (write_signal, read_signal, CSV table export, text report).
10. Headless GUI testing for:
    - Task3StandaloneApp lifecycle and menus.
    - Task3Panel controls, bi-directional sync, and plot rendering.
    - Unified SignalLabApp integration (Tab 3 & menu triggers).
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

from core.signal_io import Signal, read_signal, write_signal
from core.quantization import (
    QuantizationInterval,
    QuantizationResult,
    compute_levels_and_bits,
    quantize_signal,
    save_quantization_table,
)
from gui.task3_panel import Task3Panel
from main_task3 import Task3StandaloneApp
from gui.app import SignalLabApp


class TestQuantizationMath(unittest.TestCase):
    """Test levels, bits, intervals, and mathematical fidelity."""

    def test_compute_levels_and_bits_from_bits(self):
        cases = [(1, 2), (2, 4), (3, 8), (4, 16), (8, 256), (10, 1024)]
        for b, expected_l in cases:
            l, actual_b = compute_levels_and_bits(bits=b)
            self.assertEqual(l, expected_l)
            self.assertEqual(actual_b, b)

    def test_compute_levels_and_bits_from_levels(self):
        powers = [(2, 1), (4, 2), (8, 3), (16, 4), (256, 8)]
        for l, expected_b in powers:
            actual_l, b = compute_levels_and_bits(levels=l)
            self.assertEqual(actual_l, l)
            self.assertEqual(b, expected_b)

        # Non-power-of-2 levels
        non_powers = [(3, 2), (5, 3), (7, 3), (9, 4), (10, 4), (100, 7)]
        for l, expected_b in non_powers:
            actual_l, b = compute_levels_and_bits(levels=l)
            self.assertEqual(actual_l, l)
            self.assertEqual(b, expected_b)

    def test_compute_levels_and_bits_invalid(self):
        with self.assertRaises(ValueError):
            compute_levels_and_bits(bits=0)
        with self.assertRaises(ValueError):
            compute_levels_and_bits(bits=-2)
        with self.assertRaises(ValueError):
            compute_levels_and_bits(levels=1)
        with self.assertRaises(ValueError):
            compute_levels_and_bits(levels=0)
        with self.assertRaises(ValueError):
            compute_levels_and_bits()

    def test_signal1_quantization_3_bits(self):
        """Analytical verification on Signal1.txt with b = 3 bits (L = 8 levels)."""
        # Signal1 samples: [-2, 2, 0, 2, 4, 6, 3, 1, -1, -3, 0, 2]
        indices = list(range(-4, 8))
        samples = [-2.0, 2.0, 0.0, 2.0, 4.0, 6.0, 3.0, 1.0, -1.0, -3.0, 0.0, 2.0]
        sig = Signal(indices=indices, samples=samples, name="Signal1")

        res = quantize_signal(sig, bits=3)

        self.assertEqual(res.levels, 8)
        self.assertEqual(res.bits, 3)
        self.assertAlmostEqual(res.min_val, -3.0)
        self.assertAlmostEqual(res.max_val, 6.0)

        # Delta = (6 - (-3)) / 8 = 9 / 8 = 1.125
        self.assertAlmostEqual(res.delta, 1.125, places=5)

        # Expected intervals:
        # 1: [-3.0, -1.875] -> midpoint -2.4375 -> code '000'
        # 2: [-1.875, -0.75] -> midpoint -1.3125 -> code '001'
        # 3: [-0.75, 0.375] -> midpoint -0.1875 -> code '010'
        # 4: [0.375, 1.5] -> midpoint 0.9375 -> code '011'
        # 5: [1.5, 2.625] -> midpoint 2.0625 -> code '100'
        # 6: [2.625, 3.75] -> midpoint 3.1875 -> code '101'
        # 7: [3.75, 4.875] -> midpoint 4.3125 -> code '110'
        # 8: [4.875, 6.0] -> midpoint 5.4375 -> code '111'
        expected_midpoints = [
            -2.4375, -1.3125, -0.1875, 0.9375,
            2.0625, 3.1875, 4.3125, 5.4375,
        ]
        expected_codes = [
            "000", "001", "010", "011",
            "100", "101", "110", "111",
        ]
        for itv, exp_mid, exp_code in zip(res.intervals, expected_midpoints, expected_codes):
            self.assertAlmostEqual(itv.midpoint, exp_mid, places=4)
            self.assertEqual(itv.binary_code, exp_code)

        # Check sample-by-sample mapping
        # Sample -2 -> Interval 1 -> -2.4375 -> '000'
        self.assertAlmostEqual(res.quantized_signal.samples[0], -2.4375, places=4)
        self.assertEqual(res.encoded_signal[0], "000")

        # Sample 2 -> Interval 5 -> 2.0625 -> '100'
        self.assertAlmostEqual(res.quantized_signal.samples[1], 2.0625, places=4)
        self.assertEqual(res.encoded_signal[1], "100")

        # Sample 0 -> Interval 3 -> -0.1875 -> '010'
        self.assertAlmostEqual(res.quantized_signal.samples[2], -0.1875, places=4)
        self.assertEqual(res.encoded_signal[2], "010")

        # Sample 6 -> Interval 8 -> 5.4375 -> '111'
        self.assertAlmostEqual(res.quantized_signal.samples[5], 5.4375, places=4)
        self.assertEqual(res.encoded_signal[5], "111")

        # Sample -3 -> Interval 1 -> -2.4375 -> '000'
        self.assertAlmostEqual(res.quantized_signal.samples[9], -2.4375, places=4)
        self.assertEqual(res.encoded_signal[9], "000")

        # Error bound: |e| <= Delta / 2 = 1.125 / 2 = 0.5625
        max_bound = res.delta / 2.0
        for err in res.error_signal.samples:
            self.assertLessEqual(abs(err), max_bound + 1e-9)
        self.assertAlmostEqual(res.max_error, 0.5625, places=4)

        # Bitstream length
        self.assertEqual(len(res.bitstream), 12 * 3)
        self.assertEqual(res.total_bits, 36)

    def test_signal1_quantization_2_bits(self):
        """Analytical verification on Signal1 with b = 2 bits (L = 4 levels)."""
        samples = [-2.0, 2.0, 0.0, 2.0, 4.0, 6.0, 3.0, 1.0, -1.0, -3.0, 0.0, 2.0]
        sig = Signal(indices=list(range(len(samples))), samples=samples)

        res = quantize_signal(sig, levels=4)
        self.assertEqual(res.levels, 4)
        self.assertEqual(res.bits, 2)
        # Delta = 9 / 4 = 2.25
        self.assertAlmostEqual(res.delta, 2.25, places=5)

        # Midpoints: -1.875, 0.375, 2.625, 4.875
        expected_mids = [-1.875, 0.375, 2.625, 4.875]
        for itv, exp_m in zip(res.intervals, expected_mids):
            self.assertAlmostEqual(itv.midpoint, exp_m, places=4)

        # All codes must have length 2
        for code in res.encoded_signal:
            self.assertEqual(len(code), 2)

    def test_error_conventions(self):
        samples = [1.2, -0.8, 3.5]
        sig = Signal(indices=[0, 1, 2], samples=samples)

        res_q_minus_orig = quantize_signal(sig, bits=3, error_convention="quantized_minus_original")
        res_orig_minus_q = quantize_signal(sig, bits=3, error_convention="original_minus_quantized")

        for e1, e2 in zip(res_q_minus_orig.error_signal.samples, res_orig_minus_q.error_signal.samples):
            self.assertAlmostEqual(e1 + e2, 0.0, places=9)

    def test_constant_signal_edge_case(self):
        # All samples identical
        sig = Signal(indices=[0, 1, 2, 3], samples=[5.0, 5.0, 5.0, 5.0])
        res = quantize_signal(sig, bits=2)
        self.assertEqual(res.levels, 4)
        self.assertEqual(res.bits, 2)
        self.assertEqual(len(res.quantized_signal.samples), 4)
        self.assertEqual(len(res.encoded_signal), 4)

    def test_single_sample_edge_case(self):
        sig = Signal(indices=[0], samples=[3.14])
        res = quantize_signal(sig, bits=3)
        self.assertEqual(len(res.quantized_signal.samples), 1)
        self.assertEqual(len(res.encoded_signal), 1)

    def test_empty_signal_raises(self):
        sig = Signal(indices=[], samples=[])
        with self.assertRaises(ValueError):
            quantize_signal(sig, bits=3)

    def test_high_bit_depth_convergence(self):
        # 16-bit quantizer should have very small MSE
        samples = [math.sin(0.2 * n) for n in range(50)]
        sig = Signal(indices=list(range(50)), samples=samples)
        res = quantize_signal(sig, bits=16)
        self.assertLess(res.mse, 1e-7)
        self.assertLess(res.max_error, 1e-3)


class TestQuantizationIO(unittest.TestCase):
    """Test exporting, saving, and reporting."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_save_and_read_quantized_signal(self):
        sig = Signal(indices=[-2, 0, 1], samples=[-1.5, 0.0, 2.5])
        res = quantize_signal(sig, bits=3)

        out_path = self.temp_path / "quantized_out.txt"
        write_signal(out_path, res.quantized_signal, header_format="course")

        read_sig = read_signal(out_path)
        self.assertEqual(read_sig.indices, res.quantized_signal.indices)
        for a, b in zip(read_sig.samples, res.quantized_signal.samples):
            self.assertAlmostEqual(a, b, places=5)

    def test_save_quantization_table_csv(self):
        sig = Signal(indices=[0, 1, 2], samples=[1.0, 2.0, 3.0])
        res = quantize_signal(sig, bits=2)

        csv_path = self.temp_path / "table.csv"
        save_quantization_table(csv_path, res)
        self.assertTrue(csv_path.exists())

        content = csv_path.read_text(encoding="utf-8")
        lines = content.strip().splitlines()
        self.assertEqual(len(lines), 4)  # Header + 3 samples
        self.assertIn("EncodedBinary", lines[0])

    def test_export_text_report(self):
        sig = Signal(indices=[0, 1], samples=[0.5, -0.5])
        res = quantize_signal(sig, bits=2)
        report = res.export_text_report()
        self.assertIn("DSP SIGNAL QUANTIZATION REPORT", report)
        self.assertIn("QUANTIZATION INTERVALS", report)
        self.assertIn("TOTAL ENCODED BITSTREAM", report)


class TestTask3GUIHeadless(unittest.TestCase):
    """Test GUI headless lifecycle and interaction flows."""

    def test_standalone_and_panel_workflows(self):
        app = Task3StandaloneApp()
        app.withdraw()
        try:
            self.assertIn("Task 3", app.title())
            panel = app.task3_panel
            self.assertIsNotNone(panel)

            # Test changing bits updates levels
            panel.param_mode.set("bits")
            panel.bits_var.set("4")
            panel._on_bits_changed()
            self.assertEqual(panel.levels_var.get(), "16")

            # Test changing levels updates bits
            panel.param_mode.set("levels")
            panel.levels_var.set("32")
            panel._on_levels_changed()
            self.assertEqual(panel.bits_var.get(), "5")

            # Execute quantization
            panel.run_quantization()
            self.assertIsNotNone(panel.quant_result)
            self.assertEqual(panel.quant_result.levels, 32)
            self.assertEqual(panel.quant_result.bits, 5)

            # Switch view modes
            for view_name in [
                "Quantized Signal (x_q[n])",
                "Quantization Error (e[n])",
                "Original Signal (x[n])",
                "Overlaid (Original vs Quantized)",
            ]:
                panel.plot_view.set(view_name)
                panel._render_plot()
        finally:
            app.update_idletasks()
            app.destroy()

    def test_unified_app_integration(self):
        app = SignalLabApp()
        app.withdraw()
        try:
            # Check Tab 3 exists
            self.assertIsNotNone(app.task3)
            self.assertGreaterEqual(len(app.notebook.tabs()), 3)

            # Trigger quantization from menu helper
            app.on_menu_quantize(3)
            self.assertIsNotNone(app.task3.quant_result)
            self.assertEqual(app.task3.quant_result.bits, 3)
            self.assertEqual(app.task3.quant_result.levels, 8)
        finally:
            app.update_idletasks()
            app.destroy()


def run_tests():
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
