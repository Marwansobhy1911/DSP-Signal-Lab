"""Standalone Correlation application."""

import tkinter as tk

from gui.task7_panel import Task7Panel


class Task7StandaloneApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DSP Signal Lab - Task 7: Correlation")
        self.geometry("1100x760")
        self.task7_panel = Task7Panel(self)
        self.task7_panel.pack(fill="both", expand=True)


if __name__ == "__main__":
    Task7StandaloneApp().mainloop()
