"""Standalone FIR filters application."""

import tkinter as tk

from gui.task8_panel import Task8Panel


class Task8StandaloneApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("DSP Signal Lab - Task 8: FIR filters")
        self.geometry("1100x760")
        self.task8_panel = Task8Panel(self)
        self.task8_panel.pack(fill="both", expand=True)


if __name__ == "__main__":
    Task8StandaloneApp().mainloop()
