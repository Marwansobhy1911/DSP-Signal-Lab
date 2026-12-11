"""Run the supplied Correlation cases independently."""

import unittest

from core.lab_checks import correlation_checks
from main_task7 import Task7StandaloneApp


class TestTask7(unittest.TestCase):
    def test_lab_cases(self):
        for case, passed in correlation_checks():
            with self.subTest(case=case):
                self.assertTrue(passed)

    def test_standalone(self):
        app = Task7StandaloneApp()
        try:
            app.withdraw()
            app.task7_panel.correlate()
            self.assertTrue(app.task7_panel.status.get())
        finally:
            app.update_idletasks()
            app.destroy()


if __name__ == "__main__":
    unittest.main()
