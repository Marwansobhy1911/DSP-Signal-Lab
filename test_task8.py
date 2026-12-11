"""Run the supplied FIR filters cases independently."""

import unittest

from core.lab_checks import fir_checks
from main_task8 import Task8StandaloneApp


class TestTask8(unittest.TestCase):
    def test_lab_cases(self):
        for case, passed in fir_checks():
            with self.subTest(case=case):
                self.assertTrue(passed)

    def test_standalone(self):
        app = Task8StandaloneApp()
        try:
            app.withdraw()
            app.task8_panel.filter_signal()
            self.assertTrue(app.task8_panel.status.get())
        finally:
            app.update_idletasks()
            app.destroy()


if __name__ == "__main__":
    unittest.main()
