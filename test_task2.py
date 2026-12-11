"""Comprehensive Test Suite for DSP Task 2.

Tests:
1. Sinusoidal wave generation math (sine & cosine exact values).
2. Amplitude scaling, phase shifts (radians and degrees), frequency scaling.
3. Equivalence: sin(omega*n + pi/2) == cos(omega*n).
4. Nyquist-Shannon Sampling Theorem validation (Fs >= 2*F).
5. File I/O roundtrip for generated signals (.txt saving and reading).
6. Dual-signal plotting data alignment and visualization modes (continuous, discrete, both).
7. Standalone Task 2 GUI lifecycle, menus, and generation simulation.
8. Integrated Unified App (Task 1 + Task 2) lifecycle, tab switching, and cross-task transfer.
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
from core.generation import (
    generate_sinusoidal,
    check_sampling_theorem,
    generate_dense_analog_curve,
)
from core.task2_operations import generate_sine, generate_cosine
from gui.plot import SignalPlot
from main_task2 import Task2StandaloneApp
from gui.app import SignalLabApp


class TestTask2Math(unittest.TestCase):
    """Test the mathematical accuracy of signal generation functions."""

    def test_sine_wave_exact_samples(self):
        # F = 1 Hz, Fs = 4 Hz, A = 1, theta = 0 -> 4 samples per period
        # n = [0, 1, 2, 3]
        # x[n] = sin(2*pi * (1/4) * n) = [sin(0), sin(pi/2), sin(pi), sin(3pi/2)] = [0, 1, 0, -1]
        sig = generate_sine(amplitude=1.0, phase=0.0, analog_freq=1.0, sampling_freq=4.0, num_samples=4)
        self.assertEqual(sig.indices, [0, 1, 2, 3])
        expected = [0.0, 1.0, 0.0, -1.0]
        for a, e in zip(sig.samples, expected):
            self.assertAlmostEqual(a, e, places=5)

    def test_cosine_wave_exact_samples(self):
        # F = 1 Hz, Fs = 4 Hz, A = 2.5, theta = 0
        # x[n] = 2.5 * cos(pi/2 * n) = [2.5, 0, -2.5, 0]
        sig = generate_cosine(amplitude=2.5, phase=0.0, analog_freq=1.0, sampling_freq=4.0, num_samples=4)
        self.assertEqual(sig.indices, [0, 1, 2, 3])
        expected = [2.5, 0.0, -2.5, 0.0]
        for a, e in zip(sig.samples, expected):
            self.assertAlmostEqual(a, e, places=5)

    def test_amplitude_scaling(self):
        sig1 = generate_sine(amplitude=3.0, analog_freq=2.0, sampling_freq=20.0, duration=0.5)
        sig2 = generate_sine(amplitude=6.0, analog_freq=2.0, sampling_freq=20.0, duration=0.5)
        self.assertEqual(len(sig1.samples), len(sig2.samples))
        for v1, v2 in zip(sig1.samples, sig2.samples):
            self.assertAlmostEqual(v2, 2.0 * v1, places=5)

    def test_phase_shift_radians_and_degrees(self):
        # sin(theta + pi/2) == cos(theta)
        sig_sin_shifted = generate_sine(
            amplitude=1.0, phase=math.pi / 2, analog_freq=3.0, sampling_freq=30.0, duration=0.5, phase_unit="rad"
        )
        sig_cos = generate_cosine(
            amplitude=1.0, phase=0.0, analog_freq=3.0, sampling_freq=30.0, duration=0.5, phase_unit="rad"
        )
        for s, c in zip(sig_sin_shifted.samples, sig_cos.samples):
            self.assertAlmostEqual(s, c, places=5)

        # Same in degrees (90 deg)
        sig_sin_deg = generate_sine(
            amplitude=1.0, phase=90.0, analog_freq=3.0, sampling_freq=30.0, duration=0.5, phase_unit="deg"
        )
        for s, c in zip(sig_sin_deg.samples, sig_cos.samples):
            self.assertAlmostEqual(s, c, places=5)

    def test_sampling_theorem_validator(self):
        # F = 10 Hz, Nyquist = 20 Hz
        # Fs = 20 Hz -> Valid (on boundary)
        valid, msg = check_sampling_theorem(analog_freq=10.0, sampling_freq=20.0)
        self.assertTrue(valid)
        self.assertIn("Satisfies", msg)

        # Fs = 50 Hz -> Valid
        valid, msg = check_sampling_theorem(analog_freq=10.0, sampling_freq=50.0)
        self.assertTrue(valid)

        # Fs = 15 Hz -> Violates (Aliasing!)
        valid, msg = check_sampling_theorem(analog_freq=10.0, sampling_freq=15.0)
        self.assertFalse(valid)
        self.assertIn("Violates", msg)
        self.assertIn("Aliasing", msg)

        # Fs <= 0 -> Invalid
        valid, _ = check_sampling_theorem(analog_freq=10.0, sampling_freq=0.0)
        self.assertFalse(valid)

    def test_dense_analog_curve(self):
        t_pts, x_pts = generate_dense_analog_curve(
            wave_type="sine", amplitude=2.0, phase=0.0, analog_freq=2.0, sampling_freq=20.0, num_samples=20
        )
        self.assertGreater(len(t_pts), 100)
        self.assertEqual(len(t_pts), len(x_pts))
        self.assertAlmostEqual(max(x_pts), 2.0, delta=0.05)
        self.assertAlmostEqual(min(x_pts), -2.0, delta=0.05)


class TestTask2IO(unittest.TestCase):
    """Test saving and loading generated signals."""

    def test_save_and_reload(self):
        sig = generate_sine(amplitude=2.0, phase=0.0, analog_freq=4.0, sampling_freq=20.0, duration=0.5)
        with tempfile.TemporaryDirectory() as tmp_dir:
            path = Path(tmp_dir) / "generated_sine.txt"
            write_signal(path, sig, header_format="course")
            loaded = read_signal(path)

            self.assertEqual(loaded.indices, sig.indices)
            self.assertEqual(len(loaded.samples), len(sig.samples))
            for a, b in zip(loaded.samples, sig.samples):
                self.assertAlmostEqual(a, b, places=4)


class TestTask2GUIHeadless(unittest.TestCase):
    """Headless GUI tests verifying UI components, menus, and dual-signal plotting."""

    def test_standalone_task2_app(self):
        app = Task2StandaloneApp()
        app.update_idletasks()

        # Check menu bar
        menubar = app.nametowidget(app.cget("menu"))
        self.assertIsNotNone(menubar)

        # Look for "Signal Generation" menu
        menu_labels = []
        for i in range(menubar.index("end") + 1):
            try:
                menu_labels.append(menubar.entrycget(i, "label"))
            except Exception:
                pass
        self.assertIn("Signal Generation", menu_labels)

        # Trigger menu items
        app.on_menu_sine_wave()
        self.assertEqual(app.task2_panel.wave_type.get(), "sine")

        app.on_menu_cosine_wave()
        self.assertEqual(app.task2_panel.wave_type.get(), "cosine")

        # Test generation action into Channel 1
        app.task2_panel.target_channel.set("1")
        app.task2_panel.generate_signal_action()
        self.assertIsNotNone(app.task2_panel.signal1)

        # Test generation action into Channel 2
        app.task2_panel.target_channel.set("2")
        app.task2_panel.wave_type.set("sine")
        app.task2_panel.generate_signal_action()
        self.assertIsNotNone(app.task2_panel.signal2)

        # Test representations (Continuous, Discrete, Both)
        for mode in ("continuous", "discrete", "both"):
            app.task2_panel.rep_mode.set(mode)
            app.task2_panel._refresh_plot()
            self.assertEqual(app.task2_panel.plot.mode, mode)

        # Test display targets (both, sig1, sig2)
        for target in ("both", "sig1", "sig2"):
            app.task2_panel.display_target.set(target)
            app.task2_panel._refresh_plot()

        # Clean shutdown
        app.update_idletasks()
        app.destroy()

    def test_unified_app_both_tasks(self):
        app = SignalLabApp()
        app.update_idletasks()

        # Check tabs (at least Task 1 and Task 2)
        self.assertGreaterEqual(len(app.notebook.tabs()), 2)

        # Check menu "Signal Generation" in unified app
        menubar = app.nametowidget(app.cget("menu"))
        menu_labels = []
        for i in range(menubar.index("end") + 1):
            try:
                menu_labels.append(menubar.entrycget(i, "label"))
            except Exception:
                pass
        self.assertIn("Signal Generation", menu_labels)

        # Clicking "sine wave" menu item switches to Tab 2
        app.on_menu_sine_wave()
        current_tab = app.notebook.tab(app.notebook.select(), "text")
        self.assertIn("Task 2", current_tab)
        self.assertEqual(app.task2.wave_type.get(), "sine")

        # Test generating demo pair in Task 2
        app.task2.load_demo_pair()
        self.assertIsNotNone(app.task2.signal1)
        self.assertIsNotNone(app.task2.signal2)

        # Transfer from Task 2 to Task 1
        app.task2.send_to_task1()
        current_tab = app.notebook.tab(app.notebook.select(), "text")
        self.assertIn("Task 1", current_tab)
        self.assertGreater(len(app.task1.signals), 0)

        # Clean shutdown
        app.update_idletasks()
        app.destroy()


if __name__ == "__main__":
    unittest.main()
