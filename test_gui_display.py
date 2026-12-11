"""Exercise the mapped Tk widgets, including layouts after resizing."""

import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from core.signal_io import read_signal
from gui.app import SignalLabApp
from gui.plot import SignalPlot


ROOT = Path(__file__).resolve().parent


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class TestDisplay(unittest.TestCase):
    def setUp(self):
        self.app = SignalLabApp()
        self.addCleanup(self.app.destroy)
        self.errors = []
        self.app.report_callback_exception = lambda kind, error, trace: self.errors.append(error)
        self.app.update()

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def select(self, number):
        book = self.app.notebook
        for tab in book.tabs():
            if book.tab(tab, "text").startswith(f"Task {number}:"):
                book.select(tab)
                self.app.update()
                return self.app.nametowidget(tab)
        self.fail(f"Missing task {number}")

    def assert_plot(self, plot, expected):
        self.app.update()
        self.assertTrue(plot.winfo_viewable())
        self.assertEqual(len(plot._active_series()), expected)
        self.assertTrue(any(plot.type(i) == "oval" for i in plot.find_all()))
        labels = [plot.itemcget(i, "text") for i in plot.find_all() if plot.type(i) == "text"]
        self.assertIn(plot.x_axis_label, labels)
        self.assertTrue(any(plot.y_axis_label in label for label in labels))

    def test_tabs_scrollbars_and_fourier_axes_at_both_sizes(self):
        for size in ("1220x800", "980x660"):
            self.app.geometry(size)
            self.app.update()
            book = self.app.notebook
            reachable = set()
            for x in range(book.winfo_width()):
                try:
                    reachable.add(book.index(f"@{x},12"))
                except tk.TclError:
                    pass  # Empty space to the right of the tab labels.
            self.assertEqual(reachable, set(range(len(book.tabs()))))
            for number in (1, 2, 3, 5, 6, 7, 8):
                with self.subTest(size=size, task=number):
                    tab = self.select(number)
                    canvas = next(w for w in descendants(tab) if type(w) is tk.Canvas)
                    controls = canvas.winfo_children()[0]
                    buttons = [w for w in descendants(controls) if isinstance(w, ttk.Button)]
                    last = max(buttons, key=lambda w: w.winfo_rooty())
                    canvas.yview_moveto(1)
                    self.app.update()
                    self.assertTrue(last.winfo_viewable())
                    self.assertLessEqual(last.winfo_rooty() + last.winfo_height(),
                                         canvas.winfo_rooty() + canvas.winfo_height() + 1)
                    self.assertGreaterEqual(last.winfo_rooty(), canvas.winfo_rooty())
                    canvas.yview_moveto(0)
                    if number == 6:
                        panel = self.app.task6
                        panel.apply_dft_action(sampling_freq=8)
                        for plot in (panel.amp_plot, panel.phase_plot):
                            self.assert_plot(plot, 1)
                            self.assertLessEqual(plot.bbox("all")[3], plot.winfo_height())
                    self.assertTrue(any(isinstance(w, SignalPlot) and w.winfo_viewable()
                                        for w in descendants(tab)))

    def test_plotted_results_follow_task_actions(self):
        app = self.app
        self.select(1)
        path = ROOT / "test_1/Signal1.txt"
        with patch("tkinter.filedialog.askopenfilenames", return_value=[str(path)]):
            app.task1.load_signals()
        app.task1.scale_selected()
        self.assert_plot(app.plot, 1)
        self.assertEqual(app.plot.signal.values, read_signal(ROOT / "test_1/mul5.txt").values)
        self.assertEqual(len(app.data.get_children()), len(app.plot.signal.values))
        self.select(2)
        app.task2.load_demo_pair()
        self.assert_plot(app.task2.plot, 2)
        self.select(3)
        app.task3.run_quantization()
        self.assert_plot(app.task3.plot, 2)
        self.select(5)
        app.task5.load_fixture_preset("convolution")
        app.task5.run_convolution()
        self.assert_plot(app.task5.plot, 1)
        self.select(7)
        app.task7.correlate()
        self.assert_plot(app.task7.plot, 1)
        app.task7.classify_record()
        self.assertEqual(app.task7.plot.x_axis_label, "Class (1 = A, 2 = B)")
        self.select(8)
        app.task8.filter_signal()
        self.assert_plot(app.task8.plot, 2)
        self.assertLess(max(abs(a-b) for a,b in zip(app.task8.plot.signal1.values,
                                                    app.task8.plot.signal2.values)), 1e-8)


if __name__ == "__main__":
    unittest.main()
